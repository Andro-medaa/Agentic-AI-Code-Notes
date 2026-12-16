# Gate Project 2 (`GP-2`): Hybrid Runbook Triage & Self-Auditing Eval Bench

> **Milestone Checkpoint:** Complete after finishing **Part 2 Core (`05-rag/`, `06-evaluation/`, `07-async/`, `08-observability/`)**.  
> **Domain:** SRE / Observability & Eval · **Status:** Unsolved Starter Pack

---

## Architecture Overview

Upgrade your `GP-1` control habits by adding **hybrid sparse+dense retrieval**, **async concurrent streaming**, **structured JSONL trace logging**, and a **rigorous evaluation release gate** (`pass^k`, `Harbor` mutant audits, `macro_mcc`, and `Hodoscope` density-diff forensics).

```mermaid
flowchart LR
  Q["Incident Query<br/>ERR_STRIPE_429_POOL"] --> R["BM25 + RRF Hybrid Retriever<br/>(05-01..05-04)"]
  R --> S["Async Concurrent Stream<br/>(07-01..07-04)"]
  S --> T["Trajectory Order Check<br/>(06-01..06-03)"]
  T --> G["pass^k + Mutant Audit + macro_mcc + Hodoscope<br/>(06-04..06-05)"]
  G --> L["Structured JSONL Telemetry<br/>(08-01..08-03)"]
```

---

## Concept-to-Function Traceability Matrix

| Module Covered | Concept Applied in `app.py` | Required Function / Contract |
| :--- | :--- | :--- |
| `05-01`..`05-04` | BM25 lexical + dense RRF fusion + confidence gate | `rrf_hybrid_search` |
| `06-01`..`06-03` | Ordered trajectory verification & structured judge | `verify_triage_trajectory`, `JudgeVerdict` |
| `06-04`, `06-05` | `pass@k` vs. `pass^k`, mutant audit (`nop`/`bypass`), `macro_mcc`, `Hodoscope` diff | `evaluate_reliability_and_mutants`, `hodoscope_density_diff` |
| `07-01`..`07-04` | Concurrent `asyncio` fetch + multi-mode streaming | `stream_concurrent_triage` |
| `08-01`..`08-03` | Append-only JSONL telemetry & latency capture | `log_structured_eval_run` |

---

## Step-by-Step Build & Red-to-Green Workflow

1. **Confirm baseline (`1 passed`, `5 failed`):**
   ```powershell
   pytest "20-mini-projects/gp2-hybrid-runbook-and-eval-gate/test_project.py" -v
   ```
2. **Implement [app.py](./app.py)** using fixtures in [runbooks_and_traces.py](./fixtures/runbooks_and_traces.py) until all **`6/6` tests pass**.
3. Advance to Phases `09`–`14` and `GP-3`.
