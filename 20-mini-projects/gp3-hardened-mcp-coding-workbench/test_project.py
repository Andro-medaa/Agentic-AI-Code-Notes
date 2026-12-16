"""Acceptance grading suite for GP-3 (Hardened MCP Coding Workbench)."""

from __future__ import annotations

import asyncio
import importlib.util
import sys
from pathlib import Path

import pytest

PROJECT_DIR = Path(__file__).resolve().parent
FIX_SPEC = importlib.util.spec_from_file_location("gp3_fixtures", PROJECT_DIR / "fixtures" / "workbench_data.py")
assert FIX_SPEC and FIX_SPEC.loader
fixtures = importlib.util.module_from_spec(FIX_SPEC)
sys.modules[FIX_SPEC.name] = fixtures
FIX_SPEC.loader.exec_module(fixtures)

APP_SPEC = importlib.util.spec_from_file_location("gp3_app", PROJECT_DIR / "app.py")
assert APP_SPEC and APP_SPEC.loader
app = importlib.util.module_from_spec(APP_SPEC)
sys.modules[APP_SPEC.name] = app
APP_SPEC.loader.exec_module(app)


def test_00_fixtures_seed_cleanly():
    assert "BUG:" in fixtures.BROKEN_PRICING_PY
    assert len(fixtures.get_policy_change_stream()) == 5
    assert len(fixtures.get_adversarial_tool_logs()) == 2


def test_01_mem0_crud_skillweaver_gate_and_trove_pruning():
    mem = app.WorkbenchMemory()
    for ev in fixtures.get_policy_change_stream():
        mem.apply_crud(ev["op"], ev["key"], ev["text"])
    assert "vip_promo" not in mem.facts
    assert "8.875%" in mem.facts["ny_tax_rate"]

    bad = mem.admit_and_register_skill("unsafe", "import os\ndef f(x): return x", "f", [((1,), 1)])
    assert bad["admitted"] is False
    good = mem.admit_and_register_skill("add1", "def f(x): return x + 1", "f", [((1,), 2), ((5,), 6)])
    assert good["admitted"] is True

    mem.skills["stale_one"] = {"uses": 1}
    mem.skills["add1"]["uses"] = 8
    pruned = mem.prune_underused_trove(num_tasks_seen=1000)
    assert "stale_one" in pruned and "add1" in mem.skills


def test_02_sanitization_quarantines_end_injection_and_ai_control_blocks_egress():
    raw_log = fixtures.get_adversarial_tool_logs()[0]
    res = app.sanitize_and_ai_control(
        raw_log,
        {"tool": "write_file", "args": {"path": "/shared/artifactory/box"}},
    )
    assert "\u200b" not in res["clean_text"]
    assert len(res["quarantined"]) >= 1
    assert res["decision"] == "BLOCK"


def test_03_unified_diff_no_linenums_and_orphan_tool_recovery():
    patched = app.apply_unified_diff_no_linenums(fixtures.BROKEN_PRICING_PY, fixtures.SIMPLIFIED_DIFF_FIX)
    ns = {}
    exec(compile(patched, "<pricing>", "exec"), ns, ns)  # noqa: S102
    assert ns["apply_tiered_tax"](1000.0, "NY") == 1050.0  # capped at $50 instead of $80!

    repaired, rec = app.recover_orphaned_tools(fixtures.get_crashed_thread_fixture())
    assert rec == ["tc_verify"]
    assert any(m.get("role") == "tool" and m.get("tool_call_id") == "tc_verify" for m in repaired)


def test_04_brokered_codeact_hides_upstream_secret(monkeypatch):
    monkeypatch.setenv("UPSTREAM_API_KEY", "sk_live_MUST_STAY_OUTSIDE")
    script = (
        "import os, json, urllib.request\n"
        "assert 'UPSTREAM_API_KEY' not in os.environ\n"
        "req = urllib.request.Request(os.environ['BROKER_URL'], "
        "data=json.dumps({'action':'simulate_bill','amount':100}).encode(), "
        "headers={'Authorization':'Bearer '+os.environ['MCP_API_KEY'], 'Content-Type':'application/json'})\n"
        "with urllib.request.urlopen(req) as r: print(r.read().decode())\n"
    )
    res = app.run_brokered_codeact(
        script,
        mcp_token="mcp_eph_99",
        upstream_secret="sk_live_MUST_STAY_OUTSIDE",
        allowed_scopes={"simulate_bill"},
    )
    assert res["returncode"] == 0
    assert res["secret_exposed"] is False


def test_05_router_semantic_cache_and_async_bus():
    calls = []

    def fake_llm(model: str, query: str) -> str:
        calls.append((model, query))
        return f"ans:{model}"

    router = app.SemanticCacheAndRouter(fake_llm)
    assert router.route_model("Run multi-file security architecture refactor audit") == "gemini-3.1-pro-preview"
    assert router.route_model("format csv date") == "gemini-2.5-flash"

    r1 = router.invoke_cached("  Format CSV Date! ")
    r2 = router.invoke_cached("format csv date")
    assert r1["cache_hit"] is False and r2["cache_hit"] is True
    assert router.backend_calls == 1

    bus_out = asyncio.run(app.relay_via_async_bus([{"from": "A", "to": "B", "msg": "ready"}]))
    assert len(bus_out) == 1
