# Module 12-05: Online Skill Induction (`ASI`/`SkillWeaver`), `Mem0` CRUD & `TroVE` Pruning

**Foundation Concept Card:** [T-21 — `SKILL.md` Progressive Disclosure & `BaseStore`](../../teaching/concept-cards/T-21-skills-and-base-store.md) *(extended via L04 self-evolving skill & CRUD patterns)*  
**Challenge:** [CHALLENGE.md](./CHALLENGE.md) (Self-Improving Data-Cleaning Ops Agent — unsolved)  
**CMU 11-768 Alignment:** Lecture 4 (`Mem0`, `AWM`, `ASI`, `SkillWeaver`, `ReasoningBank`, `TroVE`, `SAGE`, `SkillsBench`)

---

## Core Ideas

Static `SKILL.md` files and append-only vector stores (`12-02`, `12-04`, `17-05`) hit two real-world ceilings: **contradictory policy drift** over time and **repeated multi-step execution waste**. This module turns memory and skills into a closed self-evolving loop:

1. **`Mem0` Conflict-Resolving CRUD (`ADD` / `UPDATE` / `DELETE` / `NOOP`):** Appending new policy rules creates stale contradictions in retrieval context. Resolving incoming facts via explicit CRUD operations keeps only canonical active keys (`6` raw bullets $\rightarrow$ `2` active keys).
2. **`ASI` / `SkillWeaver` Executable Skill Induction + Admission Gate:** Instead of storing verbose prose workflow recipes (`AWM`), synthesize reusable pure-Python functions, reject imports/bugs via an AST + unit-test gate (`verify_and_admit_skill`), debug any test failure once, and invoke the compiled Python skill in `1` call per task (`20` steps $\rightarrow$ `4` steps).
3. **`ReasoningBank` Cautions + `TroVE` Usage Pruning (`0.5 * log10(n)`):** Distill compact abstract cautions from *failed* runs rather than dumping raw logs, and prune under-used skills below `0.5 * math.log10(num_tasks_seen)` so the skill library stays sharp.

---

## 5-Stage Learning Loop (Step-by-Step)

### Step 1: Review `T-21` & the `12-05` Addendum
Re-read [T-21: `SKILL.md` Progressive Disclosure & `BaseStore`](../../teaching/concept-cards/T-21-skills-and-base-store.md) plus the `12-05` entries in [Agent Analogies Master](../../teaching/analogies/agent-analogies-master.md) and [All Self-Checks](../../teaching/study-questions/all-self-checks.md).

### Step 2: Run the Live Baseline-vs-Method Evaluation
Execute [main.py](./main.py) against `gemini-2.5-flash`:
```powershell
python "12-memory/05-online-skill-induction-and-mem0/main.py"
```
Observe:
- **Part A:** Naive append (`6` contradictory rules) vs. live Gemini `Mem0` CRUD resolver (`ADD`/`UPDATE`/`DELETE`/`NOOP`) on a `$200.00` SaaS billing calculation.
- **Part B:** Intentional buggy candidate rejection + 2-attempt `SkillWeaver` induce-verify-debug cycle + `80%` trajectory step reduction across 4 currency/credit invoices.
- **Part C:** `ReasoningBank` abstract failure cautions + `TroVE` cutoff pruning at `n=1000` (`cutoff = 1.50`).

### Step 3: Verify Deterministic Memory & Gate Invariants
Run the offline `pytest` suite (`Mem0` CRUD semantics, AST/unit-test admission rejection, and `TroVE` pruning math):
```powershell
pytest "12-memory/05-online-skill-induction-and-mem0/test_lesson.py" -v
```

### Step 4: Optional Platform Lab — Persist `Mem0` Records in LangGraph `BaseStore`
To connect this pattern across restarts with LangGraph:
1. Reuse `InMemoryStore` (or `PostgresStore` in production) from [12-04](../04-langgraph-store/main.py) under namespace `("finops", "active_policies")`.
2. Map each `Mem0` operation directly to store calls: `ADD`/`UPDATE` $\rightarrow$ `store.put(ns, key, {"text": ...})`, `DELETE` $\rightarrow$ `store.delete(ns, key)`, `NOOP` $\rightarrow$ skip write.
3. Inspect stored records across thread resets or in **LangSmith** (`LANGSMITH_TRACING=true`) to verify deleted promotions (`vip20_coupon`) never re-enter prompts.

### Step 5: Solve the Real-World Challenge
Open [CHALLENGE.md](./CHALLENGE.md) and implement the **Self-Improving Data-Cleaning Ops Agent** (6-event policy stream, dual `clean_iso_date` + `compute_net_usd` induced skills with AST/unit-test gates, 10-row CSV benchmark, and `ReasoningBank` + `TroVE` maintenance).

---

## Senior Engineer Contract

- **Never Append Contradicting Rules Blindly:** Always route mutable policy facts through `ADD` / `UPDATE` / `DELETE` / `NOOP` conflict resolution.
- **Gate Every Induced Skill Before Registration:** Never add LLM-generated code to an agent's toolbelt unless it passes AST safety checks (`no imports`, `no eval/exec`) AND deterministic unit tests (with bounded self-repair retries on failure).
- **Compact Cautions Beat Raw Failure Trajectories:** Store concise rule-trigger abstractions (`ReasoningBank`), not multi-page error dumps.
- **Prune Dead Skills Logarithmically (`TroVE`):** Sweep skills falling under `0.5 * log10(n)` so tool selection prompts stay compact (`SkillsBench`).

---

## What We Learned (Observed From Live Run)

Running [main.py](./main.py) live against `gemini-2.5-flash` (`12s`, exit code `0`) and [test_lesson.py](./test_lesson.py) (`3/3` passed in `1.00s`):

| Experiment | Naive / Baseline Result | Frontier Method Result |
| :--- | :--- | :--- |
| **Part A (`Mem0` CRUD)** | Naive append (`6` conflicting bullets) answered **`221.00`** | `Mem0` (`ADD`, `UPDATE`, `DELETE`, `NOOP`) kept `2` clean keys and answered **`233.00`** (exact) |
| **Part B (`ASI` / `SkillWeaver`)** | Primitive execution: `20` steps (`5/task`); buggy candidate rejected cleanly | Induced skill admitted on **attempt 2** (AST + `3/3` tests); `4` steps (**`80.0%` step reduction**, **`4/4` score**) |
| **Part C (`ReasoningBank` + `TroVE`)** | Raw error logs + unbounded registry growth | Extracted `2` abstract cautions; `TroVE` (`n=1000`, cutoff `1.50`) kept `2` active skills and pruned `legacy_strip_v1`, `one_off_csv_hotfix` |
