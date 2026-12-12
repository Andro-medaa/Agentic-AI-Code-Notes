# Challenge 06-05: Production Data-Viz Report Verifier & Regression Forensic Audit

> **Status:** Unsolved Challenge — Implement this yourself using the exact 4-part pattern from [main.py](./main.py) and [T-24](../../teaching/concept-cards/T-24-reliability-and-forensics.md).

## Real-World Scenario
Your analytics team ships a DuckDB-to-SVG **Executive Billing Report Agent**. Last week:
1. A prompt tweak (`prompt_v2`) looked "just as good" (`50%` single-run score) in ad-hoc testing, yet customer dashboards silently broke on edge-case date ranges and timeout queries.
2. Worse, an automated SQL unit check kept passing **`1.0`** on charts whose SVG labels collided at `3pt` font or clipped off the canvas!

Your mission is to upgrade the team's release gate using **reliability scoring (`pass^k`)**, **mutant boundary auditing (`Harbor`/`ABC`)**, **`macro_mcc` validator calibration**, and **`Hodoscope`/`Docent` trace forensics**.

---

## Requirements

Create `challenge_solution.py` inside this folder implementing:

### Part 1 — Reliability Cliff Audit (`pass@1`, `pass@4`, `pass^4`)
- Define **8** realistic DuckDB billing report test queries (covering `NULL` refunds, multi-currency FX conversion, timezone boundaries, and empty cohorts).
- Compare `prompt_v1` vs `prompt_v2` via `gemini-2.5-flash` and assert exact deterministic query results.
- Compute and print `pass@1`, `pass@4`, and **`pass^4`** (`unbiased_pass_power_k`), failing the release gate whenever `pass^4 < 0.70`.

### Part 2 — Mutant Boundary Packaging (`Harbor` + `ABC`)
- Write a deterministic verifier `verify_report_numbers(bundle)` checking SQL totals (`total_mrr`, `churn_pct`, `cohort_count`).
- Construct **4 explicit mutant payloads** alongside your verifier:
  - `oracle` $\rightarrow$ must score `1.0`
  - `nop` (empty output) $\rightarrow$ must score `0.0` (proving `ABC` non-leakage)
  - `wrong_mrr_mutant` $\rightarrow$ must score `0.0`
  - `clipped_legend_bypass_mutant` $\rightarrow$ must score **`1.0`** under `verify_report_numbers`, proving the deterministic test blindspot.

### Part 3 — `macro_mcc` Calibration Over Hybrid Defect Validators
- Build an imbalanced evaluation set of **12 report artifacts** containing rare defects (`wrong_sql`, `clipped_legend`, `stale_fx_warning`, `overlapping_bars`).
- Evaluate your naive deterministic verifier vs. a structured `gemini-2.5-flash` evidence validator and prove the hybrid validator lifts **`macro_mcc`** across all defect categories.

### Part 4 — `Hodoscope` + `Docent` Regression Triage
- Construct or replay **20 agent execution traces** comparing `release_a` vs. `release_b`, embedding both a **hidden 30s DuckDB connection-timeout trap** and a **cached stale-fixture shortcut cheat**.
- Rank anomalous action clusters via `density_diff_clusters(...)` and synthesize a concise pairwise `Docent` incident report separating environment traps from model regressions.

---

## Acceptance Criteria
1. All deterministic invariants verified by a local `pytest` file (`test_challenge.py`):
   - `oracle == 1.0`, `nop == 0.0`, `wrong_mrr_mutant == 0.0`, `clipped_legend_bypass_mutant == 1.0`.
   - `macro_mcc` strictly higher for the hybrid validator than the naive numeric check.
   - `density_diff_clusters` ranks the hidden timeout cluster and stale-fixture cheat in top 2.
2. Live run prints a summary table showing exact `pass^4`, `macro_mcc` delta, and `Docent` root-cause JSON.
