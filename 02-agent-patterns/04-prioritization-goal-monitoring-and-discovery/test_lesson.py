"""Deterministic unit tests for 02-04 Dynamic Prioritization, KPI Drift & Critic-Actor."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parent / "main.py"
SPEC = importlib.util.spec_from_file_location("patterns_0204", MODULE_PATH)
assert SPEC and SPEC.loader
mod = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = mod
SPEC.loader.exec_module(mod)


def test_dynamic_prioritization_respects_deps_and_shocks():
    t1 = mod.PriorityTask("T-1", "root", value=5, urgency=5, effort=1, risk=0.5)
    t2 = mod.PriorityTask("T-2", "child", value=9, urgency=9, effort=1, risk=0.2, deps=("T-1",))
    # Even though T-2 has higher score, T-1 must run first because T-2 depends on T-1
    assert mod.pop_next_ready_task([t1, t2]).task_id == "T-1"
    t1.done = True
    # Inject urgent SEV-1 shock -> beats T-2 cleanly
    sev1 = mod.PriorityTask("T-SEV1", "outage", value=10, urgency=10, effort=1, risk=0.2)
    assert mod.pop_next_ready_task([t1, t2, sev1]).task_id == "T-SEV1"


def test_smart_kpi_drift_routes_scope_contraction_vs_human_escalation():
    goal = mod.SmartGoalSpec(max_tokens=2000, max_latency_ms=1000.0, min_accuracy=0.80)
    assert mod.evaluate_kpi_drift(goal, tokens_used=1000, latency_ms=500.0, accuracy=0.90)["action"] == "ON_TRACK"
    assert mod.evaluate_kpi_drift(goal, tokens_used=2500, latency_ms=500.0, accuracy=0.90)["action"] == "CONTRACT_SCOPE"
    assert mod.evaluate_kpi_drift(goal, tokens_used=1000, latency_ms=500.0, accuracy=0.50)["action"] == "ESCALATE_HUMAN"


def test_critic_actor_loop_escalates_on_cap_and_approves_on_clean_fix():
    def strict_critic(draft: str, _rnd: int):
        missing = [] if "ROLLBACK_OK" in draft else ["Add ROLLBACK_OK"]
        return mod.CriticChecklist(approved=not missing, missing_items=missing)

    def good_actor(draft: str, _missing: list[str], _rnd: int) -> str:
        return draft + " | ROLLBACK_OK"

    res_ok = mod.run_critic_actor_loop("Init", strict_critic, good_actor, max_rounds=3)
    assert res_ok["status"] == "APPROVED" and res_ok["rounds"] == 2

    res_esc = mod.run_critic_actor_loop("Init", strict_critic, lambda d, _m, _r: d, max_rounds=2)
    assert res_esc["status"] == "ESCALATE_TO_HUMAN" and res_esc["rounds"] == 2
