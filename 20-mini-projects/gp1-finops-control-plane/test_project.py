"""Acceptance grading suite for GP-1 (FinOps Disbursement & Control Plane)."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

PROJECT_DIR = Path(__file__).resolve().parent
FIXTURES_SPEC = importlib.util.spec_from_file_location("gp1_fixtures", PROJECT_DIR / "fixtures" / "seed_data.py")
assert FIXTURES_SPEC and FIXTURES_SPEC.loader
fixtures = importlib.util.module_from_spec(FIXTURES_SPEC)
sys.modules[FIXTURES_SPEC.name] = fixtures
FIXTURES_SPEC.loader.exec_module(fixtures)

APP_SPEC = importlib.util.spec_from_file_location("gp1_app", PROJECT_DIR / "app.py")
assert APP_SPEC and APP_SPEC.loader
app = importlib.util.module_from_spec(APP_SPEC)
sys.modules[APP_SPEC.name] = app
APP_SPEC.loader.exec_module(app)


@pytest.fixture()
def finops_db(tmp_path: Path) -> Path:
    db_path = tmp_path / "finops_gp1.sqlite3"
    fixtures.seed_finops_db(db_path)
    return db_path


def test_00_fixtures_seed_and_rail_work(finops_db: Path):
    bal = fixtures.get_vendor_balance(finops_db, "V-100")
    assert bal == {"available_budget_usd": 2000.0, "reserved_usd": 0.0}
    tx = fixtures.mock_wire_rail_transfer("V-100", 350.0, simulate_failure=False)
    assert tx.startswith("WIRE-V-100-")
    with pytest.raises(ConnectionError):
        fixtures.mock_wire_rail_transfer("V-100", 350.0, simulate_failure=True)


def test_01_router_dispatches_intents_safely():
    res = app.route_request("Please pay INV-901 for vendor V-100 ($350).")
    assert res.intent == "VENDOR_PAYOUT"
    assert res.confidence >= 0.70

    qa = app.route_request("What is our travel meal per-diem limit?")
    assert qa.intent == "POLICY_QA"


def test_02_pinned_window_keeps_invariants_and_tool_pairs():
    msgs = [
        {"role": "user", "content": "old msg 1"},
        {"role": "assistant", "content": "", "tool_calls": [{"id": "tc1", "name": "lookup"}]},
        {"role": "tool", "tool_call_id": "tc1", "content": "ok"},
        {"role": "user", "content": "latest question"},
    ]
    trimmed = app.trim_history_preserving_invariants(
        msgs,
        pinned_invariants={"request_id": "REQ-42", "budget_cap": 2000.0},
        max_recent_messages=2,
    )
    assert "REQ-42" in str(trimmed[0]["content"])
    # Tool call and its ToolMessage must never be severed!
    tool_ids = [m["tool_call_id"] for m in trimmed if m.get("role") == "tool"]
    call_ids = [tc["id"] for m in trimmed if m.get("tool_calls") for tc in m["tool_calls"]]
    assert set(tool_ids) == set(call_ids)


def test_03_bounded_react_circuit_breaker_stops_repeat_loop():
    def looping_llm(_hist):
        return {"tool": "ping_vendor", "args": {"vendor_id": "V-100"}}

    res = app.run_bounded_react(
        "Check V-100",
        tools={"ping_vendor": lambda vendor_id: f"ok:{vendor_id}"},
        step_llm=looping_llm,
        max_steps=5,
    )
    assert res["status"] == "CIRCUIT_BREAKER"
    assert res["steps_executed"] < 5


def test_04_planner_reflection_and_handoff_guard(finops_db: Path):
    bad_status = app.build_and_reflect_plan("INV-903", 400.0, finops_db)
    assert bad_status.approved is False
    over_budget = app.build_and_reflect_plan("INV-901", 9999.0, finops_db)
    assert over_budget.approved is False
    valid = app.build_and_reflect_plan("INV-901", 350.0, finops_db)
    assert valid.approved is True

    with pytest.raises(ValueError):
        app.run_orchestrator_with_handoff("T-1", {"hop_count": 3}, max_hops=3)


def test_05_idempotency_and_saga_rollback(finops_db: Path):
    # 1. Successful payout records idempotency key; second call replays cleanly without charging twice
    r1 = app.execute_idempotent_disbursement_saga(
        finops_db,
        vendor_id="V-100",
        amount_usd=350.0,
        idempotency_key="idem-gp1-001",
        rail_fn=lambda v, a: fixtures.mock_wire_rail_transfer(v, a, simulate_failure=False),
    )
    assert r1["status"] == "PAID"
    r2 = app.execute_idempotent_disbursement_saga(
        finops_db,
        vendor_id="V-100",
        amount_usd=350.0,
        idempotency_key="idem-gp1-001",
        rail_fn=lambda v, a: fixtures.mock_wire_rail_transfer(v, a, simulate_failure=False),
    )
    assert r2["replayed"] is True
    assert fixtures.get_vendor_balance(finops_db, "V-100") == {"available_budget_usd": 1650.0, "reserved_usd": 0.0}

    # 2. Failed rail triggers Saga rollback restoring 1650.0 available and 0.0 reserved
    r3 = app.execute_idempotent_disbursement_saga(
        finops_db,
        vendor_id="V-100",
        amount_usd=500.0,
        idempotency_key="idem-gp1-fail",
        rail_fn=lambda v, a: fixtures.mock_wire_rail_transfer(v, a, simulate_failure=True),
    )
    assert r3["status"] == "ROLLED_BACK"
    assert fixtures.get_vendor_balance(finops_db, "V-100") == {"available_budget_usd": 1650.0, "reserved_usd": 0.0}


def test_06_durable_sqlite_hitl_interrupt_and_resume(finops_db: Path):
    from langgraph.types import Command

    graph, _conn = app.build_disbursement_graph(
        finops_db,
        rail_fn=lambda v, a: fixtures.mock_wire_rail_transfer(v, a, simulate_failure=False),
    )
    cfg = {"configurable": {"thread_id": "gp1-hitl-thread"}}
    paused = graph.invoke(
        {
            "request_text": "Pay INV-902 ($850) to V-100",
            "vendor_id": "V-100",
            "invoice_id": "INV-902",
            "amount_usd": 850.0,
            "idempotency_key": "idem-gp1-hitl",
        },
        config=cfg,
    )
    assert "__interrupt__" in paused
    resumed = graph.invoke(Command(resume={"approved": True, "approver": "cfo@corp.test"}), config=cfg)
    assert resumed["status"] == "PAID"
    assert resumed["approver"] == "cfo@corp.test"
