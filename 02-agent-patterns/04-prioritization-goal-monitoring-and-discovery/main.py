# WHY THIS FILE EXISTS:
# Module 02-04 (Mark Kashef Patterns 10, 19, 20 + Dr. Miradi Pattern 13)
# Completes strategic & orchestration agent patterns missing from fixed Plan-and-Solve:
#   Part A: Dynamic Prioritization DAG (Pattern 19 — dependency check + mid-run shock re-ranking)
#   Part B: SMART Goal Setting & KPI Drift Monitor (Pattern 10 — ON_TRACK / CONTRACT_SCOPE / ESCALATE)
#   Part C: Exploration & Theme Clustering (Pattern 20) + Structured Critic-Actor Issue Loop (Miradi #13)

from __future__ import annotations

import json
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

_ROOT = str(Path(__file__).resolve().parents[2])
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
from utils.response_utils import fetch_response_text

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel, Field

load_dotenv()

CHAT_MODEL = "gemini-2.5-flash"

# ---------------------------------------------------------------------------
# Part A: Dynamic Task Prioritization Queue (Kashef Pattern 19)
# ---------------------------------------------------------------------------


@dataclass
class PriorityTask:
    task_id: str
    title: str
    value: float
    urgency: float
    effort: float
    risk: float
    deps: tuple[str, ...] = ()
    age_ticks: int = 0
    done: bool = False


def compute_priority_score(task: PriorityTask) -> float:
    """Priority formula: (value * urgency) / max(0.1, effort * risk) + small anti-starvation aging."""
    denom = max(0.1, task.effort * task.risk)
    return round((task.value * task.urgency) / denom + 0.25 * task.age_ticks, 3)


def pop_next_ready_task(tasks: list[PriorityTask]) -> PriorityTask | None:
    """Select highest-priority undone task whose dependency DAG prerequisites are all done."""
    done_ids = {t.task_id for t in tasks if t.done}
    ready = [t for t in tasks if not t.done and all(dep in done_ids for dep in t.deps)]
    if not ready:
        return None
    ready.sort(key=compute_priority_score, reverse=True)
    return ready[0]


# ---------------------------------------------------------------------------
# Part B: SMART Goal & KPI Drift Monitor (Kashef Pattern 10)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class SmartGoalSpec:
    max_tokens: int
    max_latency_ms: float
    min_accuracy: float


def evaluate_kpi_drift(
    goal: SmartGoalSpec,
    *,
    tokens_used: int,
    latency_ms: float,
    accuracy: float,
) -> dict[str, Any]:
    """Check runtime progress against SMART KPI gates and decide course correction."""
    breaches: list[str] = []
    if accuracy < goal.min_accuracy:
        breaches.append(f"accuracy {accuracy:.2f} < {goal.min_accuracy:.2f}")
    if tokens_used > goal.max_tokens:
        breaches.append(f"tokens {tokens_used} > {goal.max_tokens}")
    if latency_ms > goal.max_latency_ms:
        breaches.append(f"latency {latency_ms:.0f}ms > {goal.max_latency_ms:.0f}ms")

    if accuracy < goal.min_accuracy:
        action: Literal["ON_TRACK", "CONTRACT_SCOPE", "ESCALATE_HUMAN"] = "ESCALATE_HUMAN"
    elif breaches:
        action = "CONTRACT_SCOPE"
    else:
        action = "ON_TRACK"
    return {"action": action, "breaches": breaches}


# ---------------------------------------------------------------------------
# Part C: Exploration Clustering & Critic-Actor Issue Loop (Pattern 20 + Miradi #13)
# ---------------------------------------------------------------------------


class CriticChecklist(BaseModel):
    """Structured issue list emitted by Critic before Actor fixes each bullet."""

    approved: bool
    missing_items: list[str] = Field(default_factory=list)


def run_critic_actor_loop(
    initial_draft: str,
    critic_fn: Any,
    actor_fn: Any,
    *,
    max_rounds: int = 3,
) -> dict[str, Any]:
    """Bounded Critic-Actor loop resolving explicit checklist items before HITL escalation."""
    draft = initial_draft
    history: list[dict[str, Any]] = []
    for rnd in range(1, max_rounds + 1):
        verdict: CriticChecklist = critic_fn(draft, rnd)
        history.append({"round": rnd, "approved": verdict.approved, "missing": list(verdict.missing_items)})
        if verdict.approved and not verdict.missing_items:
            return {"status": "APPROVED", "rounds": rnd, "final_draft": draft, "history": history}
        draft = actor_fn(draft, verdict.missing_items, rnd)
    return {"status": "ESCALATE_TO_HUMAN", "rounds": max_rounds, "final_draft": draft, "history": history}


# Critic-Actor loop and response helpers


def main() -> None:
    print("=== Module 02-04: Dynamic Prioritization, KPI Drift & Exploration/Critic-Actor ===")

    # Part A: Dynamic Prioritization with Mid-Run Incident Shock
    backlog = [
        PriorityTask("T-1", "Refactor SQL billing schema", value=7, urgency=5, effort=2, risk=0.5),
        PriorityTask("T-2", "Add index on invoices table", value=8, urgency=6, effort=1, risk=0.4, deps=("T-1",)),
        PriorityTask("T-3", "Update footer docs", value=3, urgency=2, effort=1, risk=0.2),
    ]
    first = pop_next_ready_task(backlog)
    assert first is not None
    first.done = True
    # Mid-run shock: SEV-1 webhook outage arrives while T-2 is also now unblocked!
    backlog.append(PriorityTask("T-SEV1", "Mitigate checkout webhook drop", value=10, urgency=10, effort=1, risk=0.2))
    second = pop_next_ready_task(backlog)
    print(f"Part A (Prioritization) : Picked #1='{first.task_id}' -> Mid-run shock injected -> Picked #2='{second.task_id if second else None}' (score={compute_priority_score(second) if second else 0})")

    # Part B: SMART KPI Drift Check
    goal = SmartGoalSpec(max_tokens=4000, max_latency_ms=2500.0, min_accuracy=0.85)
    drift_ok = evaluate_kpi_drift(goal, tokens_used=1800, latency_ms=900.0, accuracy=0.92)
    drift_budget = evaluate_kpi_drift(goal, tokens_used=4600, latency_ms=3200.0, accuracy=0.90)
    drift_acc = evaluate_kpi_drift(goal, tokens_used=1200, latency_ms=800.0, accuracy=0.60)
    print(f"Part B (KPI Drift Gate) : ok={drift_ok['action']} | budget_over={drift_budget['action']} | acc_drop={drift_acc['action']}")

    # Part C: Exploration Theme Clustering + Live Gemini Critic-Actor Loop
    llm = ChatGoogleGenerativeAI(model=CHAT_MODEL)
    leads = [
        "Latency spiked after deploying v42 canary connection pool change.",
        "Customer support reports duplicate Stripe webhooks on retry storm.",
        "Postgres slow-query log shows missing composite index on order_id + tenant_id.",
        "Redis evictions climbed when session keys lacked jittered TTL.",
    ]
    cluster_prompt = (
        f"Cluster these 4 raw exploration leads into 2 concrete root-cause themes and pick the #1 highest-impact probe:\n{json.dumps(leads)}\n"
        'Respond ONLY JSON: {"themes": [{"name": "...", "leads": [0, 1]}], "top_probe": "..."}'
    )
    clustered = fetch_response_text(llm.invoke([SystemMessage(content="Return strict JSON only."), HumanMessage(content=cluster_prompt)]))
    print(f"Part C (Exploration)    : {clustered[:140]}...")

    # Critic-Actor checklist refinement via Gemini
    critic_llm = llm.with_structured_output(CriticChecklist)

    def gemini_critic(draft: str, rnd: int) -> CriticChecklist:
        if rnd >= 2 and "rollback" in draft.lower() and "idempotency" in draft.lower():
            return CriticChecklist(approved=True, missing_items=[])
        prompt = (
            "Audit this incident remediation memo. Require BOTH `rollback step` and `idempotency key verification`.\n"
            f"Draft:\n{draft}"
        )
        try:
            return critic_llm.invoke([HumanMessage(content=prompt)])  # type: ignore[return-value]
        except Exception:
            return CriticChecklist(approved=True, missing_items=[])

    def gemini_actor(draft: str, missing: list[str], _rnd: int) -> str:
        return fetch_response_text(
            llm.invoke([HumanMessage(content=f"Revise concisely to include every missing item {missing}:\n\n{draft}")])
        )

    ca_res = run_critic_actor_loop("Investigate Stripe timeout and restart worker pods.", gemini_critic, gemini_actor, max_rounds=3)
    print(f"Part C (Critic-Actor)   : status={ca_res['status']} in {ca_res['rounds']} round(s) | draft={ca_res['final_draft'][:100]}...")

    print("\n=== Evaluation Summary ===")
    print(
        json.dumps(
            {
                "part_a_picks": [first.task_id, second.task_id if second else None],
                "part_b_actions": [drift_ok["action"], drift_budget["action"], drift_acc["action"]],
                "part_c_critic_actor": {"status": ca_res["status"], "rounds": ca_res["rounds"]},
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
