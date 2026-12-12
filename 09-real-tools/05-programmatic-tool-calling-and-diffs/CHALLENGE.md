# Challenge 09-05: Sandboxed SWE Patch & Batch Schedule Agent

> **Status:** Unsolved Challenge — Implement this yourself using the exact `CodeAct` + simplified unified diff + credential broker + orphan recovery pattern from [main.py](./main.py) and [T-25](../../teaching/concept-cards/T-25-programmatic-tools-and-diffs.md).

## Real-World Scenario
Your FinTech platform team maintains a 3-file Python pricing engine (`discounts.py`, `tax.py`, `prorate.py`) and an internal schedule-simulation REST service authenticated by `UPSTREAM_SECRET`. Earlier agents failed in three ways:
1. `SEARCH/REPLACE` edits broke on whitespace and lazy `# ... existing code ...` omissions.
2. Calling 15 schedule simulations one JSON tool call at a time hit latency and cost ceilings (`15` LLM turns).
3. A worker crash mid-tool-batch left persisted threads permanently blocked on orphaned `tool_call_id`s—and putting `UPSTREAM_SECRET` in sandbox `os.environ` failed security review.

---

## Requirements

Create `challenge_solution.py` inside this folder implementing:

### Part 1 — Multi-File Simplified Unified Diff Refactor
- Given a 3-file pricing repo (`discounts.py`, `tax.py`, `prorate.py`) containing 3 planted bugs (off-by-one tier threshold, missing tax cap, rounding precision drift), ask `gemini-2.5-flash` for **simplified unified diffs** (`@@ ... @@` without needing line numbers).
- Reject lazy `# ...` hunks cleanly, apply the diffs across all 3 files via `apply_simplified_unified_diff`, and verify every pricing unit test passes.

### Part 2 — Brokered `CodeAct` (`run_python`) Batch Simulator (`15 -> 1` Round-Trip)
- Spin up an out-of-sandbox credential broker (`start_credential_broker` or extended FastMCP/HTTP server) accepting ONLY ephemeral `MCP_API_KEY` and restricting allowed scopes to `{"simulate_schedule", "query_ledger"}` (returning `403` on `"export_pii"` or `"delete_ledger"`).
- Have `gemini-2.5-flash` emit ONE base64-encoded Python script executed in `run_python_sandboxed(...)` to batch-simulate **15** schedules, compute aggregate revenue delta, and prove `UPSTREAM_SECRET` is absent from sandbox `os.environ`.

### Part 3 — Crashed Trajectory Sanitizer (`tool_call_id` Recovery)
- Replay a multi-turn trajectory with **two** dangling `tool_call_id`s across separate assistant turns, sanitize with `sanitize_orphaned_tool_calls`, and prove live Gemini turn resumption succeeds cleanly without API rejection.

---

## Acceptance Criteria
1. Local `pytest` suite (`test_challenge.py`) deterministically verifies:
   - Multi-hunk simplified unified diff applies cleanly across all 3 pricing files even with dummy `@@ -1,1 +1,1 @@` headers.
   - Isolated subprocess proves `"UPSTREAM_SECRET" not in os.environ`, HTTP `401` on bad `MCP_API_KEY`, and HTTP `403` on unauthorized scope.
   - `sanitize_orphaned_tool_calls` restores all dangling `tool_call_id`s in exact turn order.
2. Live run outputs a clear metric summary (`diff apply rate`, `round-trips: 15 -> 1`, `broker calls: 15`, `recovered IDs`).
