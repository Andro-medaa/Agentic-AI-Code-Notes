# Gate Project 1 (`GP-1`): Crash-Safe FinOps Disbursement & Control Plane

> **Milestone Checkpoint:** Complete after finishing **Part 1 (`01-fundamentals/` through `04-production-and-control/`)**.  
> **Domain:** FinOps / Transactional Control Plane · **Status:** Unsolved Starter Pack (`0/6` capability checks implemented)

---

## Architecture Overview

Build an end-to-end vendor invoice disbursement agent that routes incoming ops requests, guards budgets with reflection + handoff checks, maintains an invariant-safe context window, pauses cleanly across restarts for human sign-off (`SqliteSaver` + `interrupt()`), and guarantees zero double-charges or leaked reservations via idempotency keys and Saga rollbacks.

```mermaid
flowchart LR
  R["Request<br/>(02-01 Router)"] --> W["Pinned Context + ReAct<br/>(01-01..01-03)"]
  W --> P["Planner + Critic Reflection<br/>(02-02..02-03)"]
  P --> H["Handoff Envelope Guard<br/>(03-01..03-02)"]
  H -->|"> $500"| HITL["SqliteSaver interrupt()<br/>(04-01..04-03)"]
  H -->|"<= $500"| SAGA["Idempotent Ledger + Saga<br/>(04-04)"]
  HITL -->|"Command(resume)"| SAGA
```

---

## Concept-to-Function Traceability Matrix

| Module Covered | Concept Applied in `app.py` | Required Function / Contract |
| :--- | :--- | :--- |
| `01-01`, `01-02` | Validated tool execution + loop circuit breaker | `run_bounded_react` |
| `01-03` | Pinned invariant slot + tool-call/result pair safety | `trim_history_preserving_invariants` |
| `02-01` | Structured intent routing + low-confidence fallback | `route_request` -> `RouteDecision` |
| `02-02`, `02-03` | Decomposition + pre-exec critic rejecting bad invoices/budgets | `build_and_reflect_plan` -> `CritiqueVerdict` |
| `03-01`, `03-02` | Worker handoffs + anti-ping-pong max-hop check | `run_orchestrator_with_handoff` -> `HandoffEnvelope` |
| `04-01`..`04-03` | Durable `StateGraph`, `SqliteSaver`, `interrupt()` & `Command(resume=...)` | `build_disbursement_graph` |
| `04-04` | `idempotency_key` replay guard + Saga budget rollback | `execute_idempotent_disbursement_saga` |

---

## Files in This Gate Pack
- [fixtures/seed_data.py](./fixtures/seed_data.py) — Local SQLite vendor accounts, invoices (`INV-901`..`INV-903`), `idempotency_ledger`, and failure-injectable `mock_wire_rail_transfer`.
- [app.py](./app.py) — Starter skeleton with typed contracts and `TODO` stubs (no solution code).
- [test_project.py](./test_project.py) — Deterministic grading suite (`test_00` verifies fixtures immediately; `test_01`–`test_06` stay red until you implement `app.py`).

---

## Step-by-Step Build & Red-to-Green Workflow

1. **Confirm baseline:** Verify fixtures pass cleanly and starter TODOs raise `NotImplementedError`:
   ```powershell
   pytest "20-mini-projects/gp1-finops-control-plane/test_project.py" -v
   ```
   Expected baseline before coding: **`1 passed` (`test_00`), `6 failed` (`test_01`–`test_06`)**.
2. **Implement [app.py](./app.py) one capability at a time** (`route_request` $\rightarrow$ `trim_history_preserving_invariants` $\rightarrow$ `run_bounded_react` $\rightarrow$ `build_and_reflect_plan` $\rightarrow$ `run_orchestrator_with_handoff` $\rightarrow$ `execute_idempotent_disbursement_saga` $\rightarrow$ `build_disbursement_graph`).
3. **Pass the gate (`7/7` tests green):** Re-run `pytest "20-mini-projects/gp1-finops-control-plane/test_project.py" -v` before advancing to Phase `05-rag/` and `GP-2`.
