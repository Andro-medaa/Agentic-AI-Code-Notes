"""Acceptance grading suite for GP-4 (Durable Multi-Tenant Supply-Chain & Compliance Mesh)."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

PROJECT_DIR = Path(__file__).resolve().parent
FIX_SPEC = importlib.util.spec_from_file_location("gp4_fixtures", PROJECT_DIR / "fixtures" / "tenant_mesh_data.py")
assert FIX_SPEC and FIX_SPEC.loader
fixtures = importlib.util.module_from_spec(FIX_SPEC)
sys.modules[FIX_SPEC.name] = fixtures
FIX_SPEC.loader.exec_module(fixtures)

APP_SPEC = importlib.util.spec_from_file_location("gp4_app", PROJECT_DIR / "app.py")
assert APP_SPEC and APP_SPEC.loader
app = importlib.util.module_from_spec(APP_SPEC)
sys.modules[APP_SPEC.name] = app
APP_SPEC.loader.exec_module(app)


def test_00_fixtures_load_cleanly():
    assert "acme-corp" in fixtures.TENANT_REGISTRY
    assert len(fixtures.get_compliance_files()) == 4


def test_01_tool_runtime_and_pii_offload_middleware():
    fake_rt = SimpleNamespace(context=app.TenantContext(tenant_id="globex-io", actor_email="sec@globex.io", role="admin"))
    info = app.inspect_tenant_warehouses_via_runtime(fake_rt)
    assert info["tenant_id"] == "globex-io"
    assert "eu-central-1" in info["warehouses"]

    mw = app.build_offloading_pii_tool_wrapper(max_chars=120)
    assert callable(mw)


def test_02_send_map_reduce_processes_all_files():
    graph = app.build_send_audit_graph()
    out = graph.invoke({"files": fixtures.get_compliance_files(), "findings": []})
    assert len(out["findings"]) == 4
    flagged = [f for f in out["findings"] if f.get("flagged")]
    assert len(flagged) >= 2  # dual_use_encrypted_lidar_module + PII billing_webhook


def test_03_nested_subgraph_command_parent_escalation():
    graph = app.build_nested_escalation_graph()
    escalated = graph.invoke({"shipment_id": "SHP-99", "cargo_description": "dual_use_encrypted_lidar_module", "trail": []})
    assert escalated["status"] == "HUMAN_REVIEW_ESCALATED"

    cleared = graph.invoke({"shipment_id": "SHP-100", "cargo_description": "cotton t-shirts", "trail": []})
    assert cleared["status"] == "CLEARED"


def test_04_functional_api_entrypoint_replays_step1_without_reexecuting(tmp_path: Path):
    calls = {"step1": 0, "step2": 0}
    fail_once = {"boom": True}

    def step1(order_id: str) -> str:
        calls["step1"] += 1
        return f"RESERVED-{order_id}"

    def step2(order_id: str, res_id: str) -> str:
        calls["step2"] += 1
        if fail_once["boom"]:
            fail_once["boom"] = False
            raise RuntimeError("Transient network drop in step 2!")
        return f"DONE-{res_id}"

    ep = app.build_durable_batch_entrypoint(tmp_path / "gp4_func.sqlite3", step1, step2)
    cfg = {"configurable": {"thread_id": "gp4-replay-1"}}
    with pytest.raises(RuntimeError):
        ep.invoke("ORD-77", config=cfg)
    assert calls["step1"] == 1

    # Resuming same thread_id must replay step1 from SQLite without incrementing calls['step1']!
    result = ep.invoke("ORD-77", config=cfg)
    assert "DONE-RESERVED-ORD-77" in str(result)
    assert calls["step1"] == 1
    assert calls["step2"] == 2


def test_05_remaining_steps_guard_wraps_up_cleanly():
    res = app.step_budget_guard_node(
        {"items_remaining": ["A", "B", "C"], "processed": ["0"], "remaining_steps": 2, "status": "CONTINUE"}
    )
    assert res["status"] == "PARTIAL_WRAP_UP"
