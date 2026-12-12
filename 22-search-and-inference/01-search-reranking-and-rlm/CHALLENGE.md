# Challenge 22-01 · 200KB Outage & SQL Billing Investigator (`RLM` + `PDR` + Lookahead)

> **Domain:** Production SRE & Billing Analytics · **Builds on:** [main.py](main.py) · **Pattern:** Exact 4-part workflow (`RLM` REPL $\rightarrow$ `MBR-Exec` $\rightarrow$ `PDR` Tournament Voting $\rightarrow$ 1-Step Lookahead Guard)

## Why This Matters

During a real multi-service incident, logs and SQL telemetry easily exceed 200KB across thousands of lines. Summarizing chunks drops exact invoice IDs, SQL rounding mismatches, and microsecond timestamps—and executing unverified remediation scripts can wipe customer ledger state.

## Your Real-World Mission

Apply the exact pattern from [main.py](main.py) to build an **Outage & Billing Reconciler** in a new script `challenge_solution.py` (leave `main.py` untouched) that satisfies all four deliverables:

1. **Generate a 200KB Mixed Incident + DuckDB Ledger Dataset (`>= 3,500` log lines + `50` billing rows):**
   - Seed 4 correlated root-cause clues across distant log offsets (broken rounding decimal, retry multiplier, affected tenant ID, and exact USD discrepancy) plus a mock DuckDB ledger table.
2. **Enforce an `RLM` Root Context Ceiling (`<= 4,000` tokens / `<= 16,000` chars per LLM call):**
   - Keep the 200KB log corpus strictly inside `CORPUS` in `rlm_repl_exec(...)`.
   - Have the agent write Python inspection + `sub_lm(snippet, question)` calls to retrieve all 4 exact clues without hitting the root token ceiling (verify via a character/token assertion!).
3. **Select a Patch via `MBR-Exec` ($k=4$) & Remediate via `PDR` Tournament Voting ($4 \rightarrow 1$):**
   - Sample 4 candidate Python billing-fix functions (`reconcile_invoice(amount_cents, tax_bps)`), pick the consensus winner using `mbr_exec_select(...)`, and run a 4-hypothesis `recursive_tournament_vote(...)` for the final postmortem action plan.
4. **Gate Execution with `lookahead_guard` + Verify with `pytest`:**
   - Assert the chosen remediation passes `safety_risk <= 0.20` and `reversible == True` before modifying any ledger rows, and add 3 `pytest` assertions proving your `RLM` prompt ceiling, `MBR-Exec` fix accuracy, and lookahead safety check pass.
