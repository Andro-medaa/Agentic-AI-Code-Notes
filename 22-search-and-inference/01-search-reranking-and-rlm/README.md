# Module 22-01: Test-Time Search, Execution Consensus (`MBR-Exec`), `PDR` & `RLM` Context Offloading

**Concept Card:** [T-23 — Search, Reranking, Parallel Refinement & RLM](../../teaching/concept-cards/T-23-search-reranking-and-rlm.md)  
**Challenge:** [CHALLENGE.md](./CHALLENGE.md) (200KB Outage & SQL Billing Investigator — unsolved)  
**CMU 11-768 Alignment:** Lecture 20 (Test-Time Inference & Search) + Lecture 21 (RLM, Memory & Long-Horizon Tool Use)

---

## Core Ideas

Scaling test-time compute beats scaling a single greedy prompt only when you pair **diversity**, **cheap verifiers**, and **externalized memory**:

1. **Repeated Sampling + `MBR-Exec` (Minimum Bayes Risk over Execution):** Sample $k$ diverse implementations via mode-conditioned prompts, execute them against unlabeled probe inputs in a restricted sandbox, cluster outputs by equivalence class, and pick the largest valid execution consensus cluster instead of trusting raw token likelihood.
2. **`RLM` (Recursive Language Models — Context Offloading):** Never stuff 300KB logs into LLM context or rely on lossy chunk prose summaries. Bind the corpus to an in-memory Python variable (`CORPUS`) inside a persistent REPL, have the root LLM write inspection code (`grep_lines`, `slice_lines`, `sub_lm`), and feed only exact retrieved evidence slices back to the model.
3. **`PDR` (Parallel-Distill-Refine) Recursive Tournament Voting + `WebDreamer` 1-Step Lookahead:** Reduce $N$ parallel hypotheses pairwise ($4 \to 2 \to 1$) while preserving concrete telemetry at each merge, then run a 1-step predicted-state safety guard (`reversible` + `safety_risk <= threshold`) before touching production state.

---

## 5-Stage Learning Loop (Step-by-Step)

### Step 1: Read the Concept Card
Open and study [T-23: Test-Time Search, Reranking, Parallel Refinement & RLM](../../teaching/concept-cards/T-23-search-reranking-and-rlm.md) plus the matching entry in [Agent Analogies Master](../../teaching/analogies/agent-analogies-master.md) and Phase 9 of [All Self-Checks](../../teaching/study-questions/all-self-checks.md).

### Step 2: Run the Live Baseline-vs-Method Evaluation
Execute [main.py](./main.py) against `gemini-2.5-flash` and inspect the 3-part comparison:
```powershell
python "22-search-and-inference/01-search-reranking-and-rlm/main.py"
```
Observe:
- **Part A:** Single-shot greedy vs. $k=4$ mode-conditioned sampling + `MBR-Exec` consensus + unbiased `pass@k`.
- **Part B:** Naive 4-chunk lossy prose compaction vs. `RLM` persistent Python REPL inspection on a 2,200-line log bundle.
- **Part C:** 4-way `PDR` pairwise tournament reduction ($4 \to 2 \to 1$) + `WebDreamer` 1-step `lookahead_guard`.

### Step 3: Run Automated Deterministic Verification
Verify all five core primitives (`unbiased_pass_at_k`, `mbr_exec_select`, `recursive_tournament_vote`, `rlm_repl_exec`, `lookahead_guard`) locally without API calls:
```powershell
pytest "22-search-and-inference/01-search-reranking-and-rlm/test_lesson.py" -v
```

### Step 4: Optional Platform Lab — Inspect Traces in LangSmith
To inspect latency, prompt character budgets, and each tournament judge call visually on the platform:
1. Ensure `LANGSMITH_TRACING=true` and `LANGSMITH_API_KEY` are set in your workspace `.env`.
2. Re-run `python "22-search-and-inference/01-search-reranking-and-rlm/main.py"`.
3. Open your LangSmith project dashboard and compare the **4 chunk-summary spans** (~49.5K prompt chars, zero exact trace IDs surviving) against the **RLM planner + single exact evidence call** (~1.2K chars, 4/4 exact clues).

### Step 5: Solve the Real-World Challenge
Open [CHALLENGE.md](./CHALLENGE.md) and implement all four parts for the **200KB Outage & SQL Billing Investigator** (`unbiased_pass_at_k` / `MBR-Exec` over SQL generators, AST-guarded `RLM` REPL over 200KB outage logs + DuckDB ledger, `PDR` tournament voting over root-cause hypotheses, and reversible-only remediation gating).

---

## Senior Engineer Contract

- **No Untrusted `exec` Without Guards:** Isolate candidate code and REPL scripts inside restricted `__builtins__`, stripping or blocking module imports cleanly and handling list-typed Gemini thinking content blocks (`_extract_text`) instead of blind `str(response.content)`.
- **Mode-Conditioning Over `temperature` Tweaks:** Reasoning models like `gemini-2.5-flash` ignore custom `temperature` values; generate genuine candidate diversity via distinct algorithmic strategy prompts.
- **Externalize Large Artifacts Before Reasoning:** Keep bulky logs/tables in REPL memory (`CORPUS`) rather than truncating prompts or burning tokens on lossy summaries.
- **Verify Reversibility Before Side Effects:** Gate state-mutating tool calls with an explicit 1-step simulated outcome check (`lookahead_guard`).

---

## What We Learned (Observed From Live Run)

Running [main.py](./main.py) live against `gemini-2.5-flash` produced (`26s`, exit code `0`) and [test_lesson.py](./test_lesson.py) passed (`5/5` in `2.47s`):

| Experiment | Metric / Baseline | Frontier Method Result |
| :--- | :--- | :--- |
| **Part A (`MBR-Exec`, $k=4$)** | Greedy single-shot: `5/5` hidden tests | `MBR-Exec` winner (`#0`): `5/5` hidden tests, `1` consensus cluster (`4/4` votes), `pass@4 = 1.00` |
| **Part B (`RLM` vs. Compaction)** | Lossy Compaction on `297,521` bytes (`2,200` lines): `0/4` exact clues (`49,501` prompt chars) | `RLM` REPL: **`4/4` exact clues** using **`1,167` prompt chars** (**`97.6%` fewer prompt chars**) |
| **Part C (`PDR` + Lookahead)** | Pairwise 4-way tournament ($4 \to 2 \to 1$) | Winning diagnosis: Hypothesis 4 (`STRIPE_POOL_ACQUIRE_TIMEOUT_MS=150`, `$18,450` impact); `lookahead_guard` picked `dry_run_canary_v42_9_rollback` (`risk=0.05`, `reversible=True`) over `drop_and_restart_prod_db` |
