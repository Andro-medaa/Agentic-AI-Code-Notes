# Challenge 02-04: Autonomous Triage & Budget-Constrained Research Planner

> **Status:** Unsolved Challenge — Implement this yourself using the Dynamic Prioritization DAG, SMART KPI Drift Monitor, Exploration Clustering, and `Critic-Actor` loop from [main.py](./main.py) and [T-28](../../teaching/concept-cards/T-28-langgraph-internals-mcp-and-priority.md).

## Real-World Scenario
Your SRE / R&D ops assistant starts every morning with 8 queued investigation tickets, strict token/latency SLAs, and mid-day production shocks arriving unpredictably. A static Plan-and-Solve agent either works on the wrong blocked ticket, blows its token budget without scaling back scope, or ships incomplete postmortems missing key audit sections.

---

## Requirements

Create `challenge_solution.py` inside this folder implementing:
1. **Dependency-Aware Dynamic Priority Scheduler:** Model 6 tasks with multi-level dependencies (`deps`), score ready tasks dynamically (`value * urgency / (effort * risk) + aging`), execute 2 tasks, inject an unscheduled P0 outage ticket mid-run, and prove automatic re-ordering.
2. **SMART KPI Drift Controller:** Track token burn and latency after every task; switch to `CONTRACT_SCOPE` (halving exploration depth) when tokens exceed 80% budget, and `ESCALATE_HUMAN` if grounded verification accuracy drops `< 0.80`.
3. **Exploration Clustering + 3-Round `Critic-Actor` Review:** Cluster 6 incident telemetry snippets via `gemini-2.5-flash`, draft an executive postmortem, and enforce an itemized `CriticChecklist` (`root_cause`, `customer_impact`, `rollback_steps`, `owner`) capped at `max_rounds = 3`.

---

## Acceptance Criteria
1. Local `pytest` test file (`test_challenge.py`) deterministically verifies DAG dependency blocking, shock preemption, `CONTRACT_SCOPE` / `ESCALATE_HUMAN` triggers, and `Critic-Actor` max-round escalation.
2. Live run completes cleanly with printed priority traces and final audited postmortem.
