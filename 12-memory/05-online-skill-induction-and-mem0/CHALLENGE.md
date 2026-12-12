# Challenge 12-05: Self-Improving Data-Cleaning Ops Agent

> **Status:** Unsolved Challenge — Implement this yourself using the exact `Mem0` + `ASI`/`SkillWeaver` + `ReasoningBank`/`TroVE` pattern from [main.py](./main.py) and [T-21](../../teaching/concept-cards/T-21-skills-and-base-store.md).

## Real-World Scenario
Your data-ops team ingests messy vendor CSVs every week. Rules change mid-quarter (new EU VAT exemptions, revised rounding policies, deprecated legacy discounts), while agents repeatedly burn **6+ LLM turns** manually calling small string-cleaning tools on every invoice row.

Your job is to build a self-improving ops pipeline that:
1. Reconciles shifting policy facts via **`Mem0` CRUD** (`ADD`, `UPDATE`, `DELETE`, `NOOP`) instead of letting stale rules contradict current policy.
2. Induces reusable pure-Python normalization skills (`ASI` / `SkillWeaver`) **only after passing AST + unit-test admission gates**, proving multi-step reduction across a 10-task CSV batch.
3. Distills **`ReasoningBank`** abstract failure cautions and prunes under-used one-off skills using **`TroVE`** (`0.5 * log10(n)`).

---

## Requirements

Create `challenge_solution.py` inside this folder implementing:

### Part 1 — `Mem0` Policy Stream Reconciler
- Stream **6** chronological policy updates affecting `eu_vat_rate`, `rounding_mode`, and `promo_discount` (including at least 1 overwrite `UPDATE`, 1 `DELETE`, and 1 `NOOP`).
- Contrast a **naive append list** vs. `Mem0MemoryStore` (or LangGraph `BaseStore` persistence) on a concrete test invoice calculation and verify zero stale-rule hallucinations.

### Part 2 — `ASI` / `SkillWeaver` CSV Skill Induction + Safety Gate
- Define a 10-row messy CSV benchmark (`sku`, `gross_amount`, `date_str`, `country_code`) with mixed date formats (`2026/05/01`, `01-05-2026`), whitespace, commas, and currency markers.
- Synthesize **two** Python skills (`clean_iso_date`, `compute_net_usd`) via `gemini-2.5-flash` and gate both with `verify_and_admit_skill`:
  - Reject any skill using `import`, `eval`, or failing edge-case unit tests.
  - Measure step count (`primitive 6 steps/row` vs `1 compiled call/row`) across all 10 tasks.

### Part 3 — `ReasoningBank` Failure Cautions + `TroVE` + `SAGE`-Style Credit Check
- Feed 3 failed trace snippets into Gemini to extract compact **abstract cautions** (<= 25 words each).
- Track skill reuse across tasks (`uses` counter) so skills reused cleanly on downstream tasks survive `TroVE` pruning at `n=500`, while un-reused one-off helpers are pruned.

---

## Acceptance Criteria
1. Local `pytest` test file (`test_challenge.py`) deterministically verifies:
   - `Mem0` store contains zero deleted/superseded rules after the 6-event stream.
   - `verify_and_admit_skill` rejects an unsafe `import os` candidate and a wrong-rounding candidate, while admitting valid functions.
   - `TroVE` pruning removes skills with `uses < 0.5 * log10(500)`.
2. Live run logs step reduction (`>= 75%` fewer steps), `10/10` normalized CSV accuracy, and pruned skill list.
