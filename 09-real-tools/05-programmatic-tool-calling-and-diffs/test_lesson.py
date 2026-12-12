"""Deterministic unit tests for 09-05 Programmatic Tool Calling, Unified Diffs & Credential Brokering."""

from __future__ import annotations

import importlib.util
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parent / "main.py"
SPEC = importlib.util.spec_from_file_location("programmatic_tools_0905", MODULE_PATH)
assert SPEC and SPEC.loader
mod = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = mod
SPEC.loader.exec_module(mod)


def test_simplified_unified_diff_applies_without_line_numbers_and_rejects_lazy_ellipsis():
    src = "def total(x):\n    rate = 0.90\n    return round(x * rate, 2)\n"
    good_diff = (
        "--- a/calc.py\n+++ b/calc.py\n"
        "@@ -999,2 +999,2 @@\n"  # deliberately bogus line numbers ignored by simplified diff!
        " def total(x):\n"
        "-    rate = 0.90\n"
        "+    rate = 0.85\n"
        "     return round(x * rate, 2)\n"
    )
    ok, patched, _ = mod.apply_simplified_unified_diff(src, good_diff)
    assert ok is True
    assert "rate = 0.85" in patched

    lazy_sr = mod.apply_search_replace_blocks(src, [("    rate = 0.90", "    # ... existing code ...")])
    assert lazy_sr[0] is False


def test_sanitize_orphaned_tool_calls_inserts_tombstone_before_later_turns():
    crashed = [
        {"role": "user", "content": "Run checks"},
        {
            "role": "assistant",
            "content": "",
            "tool_calls": [{"id": "tc_1", "name": "a"}, {"id": "tc_2", "name": "b"}],
        },
        {"role": "tool", "tool_call_id": "tc_1", "content": "ok"},
        {"role": "user", "content": "Continue"},
    ]
    repaired, recovered = mod.sanitize_orphaned_tool_calls(crashed)
    assert recovered == ["tc_2"]
    assert repaired[3]["role"] == "tool"
    assert repaired[3]["tool_call_id"] == "tc_2"
    assert repaired[4]["role"] == "user"


def test_sandbox_strips_secrets_and_broker_enforces_token_and_scope(monkeypatch):
    monkeypatch.setenv("UPSTREAM_API_KEY", "sk_live_MUST_NOT_LEAK")
    server, url, audit = mod.start_credential_broker(
        expected_mcp_token="mcp_good_123",
        upstream_secret="sk_live_MUST_NOT_LEAK",
        allowed_scopes={"simulate_schedule"},
    )
    try:
        # 1. Isolated sandbox must NOT see UPSTREAM_API_KEY, and valid call gets 200 via broker
        script = (
            "import os, json, urllib.request\n"
            "assert 'UPSTREAM_API_KEY' not in os.environ\n"
            "req = urllib.request.Request(os.environ['BROKER_URL'], "
            "data=json.dumps({'action':'simulate_schedule','schedule_id':'S1','units':10,'tier':'enterprise'}).encode(), "
            "headers={'Authorization':'Bearer '+os.environ['MCP_API_KEY'], 'Content-Type':'application/json'})\n"
            "with urllib.request.urlopen(req) as r: print(r.read().decode())\n"
        )
        res = mod.run_python_sandboxed(script, mcp_api_key="mcp_good_123", broker_url=url)
        assert res["returncode"] == 0, res["stderr"]
        out = json.loads(res["stdout"])
        assert out["estimated_usd"] == 21.25
        assert out["secret_exposed_to_sandbox"] is False

        # 2. Disallowed scope returns HTTP 403
        req_bad = urllib.request.Request(
            url,
            data=json.dumps({"action": "drop_database"}).encode(),
            headers={"Authorization": "Bearer mcp_good_123", "Content-Type": "application/json"},
        )
        try:
            urllib.request.urlopen(req_bad)
            raise AssertionError("Expected 403 for disallowed action scope")
        except urllib.error.HTTPError as err:
            assert err.code == 403
        assert len(audit) == 2
    finally:
        server.shutdown()
