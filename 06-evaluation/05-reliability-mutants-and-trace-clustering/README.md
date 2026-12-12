# Module 06-05: Agent Reliability (`pass^k`), Mutant Verifier Auditing & Trace Forensics

**Concept Card:** [T-24 — Reliability (`pass^k`), Mutant Auditing & Trace Forensics](../../teaching/concept-cards/T-24-reliability-and-forensics.md)  
**Challenge:** [CHALLENGE.md](./CHALLENGE.md) (Production Data-Viz Report Verifier & Regression Audit — unsolved)  
**CMU 11-768 Alignment:** Lecture 15 (`Docent`, `Hodoscope`) · Lecture 22 (`pass^k`, `τ-bench`, `ABC` Checklist, Trust Ladder) · Assignment 2 (`macro_mcc` & `Harbor` Mutant Auditing)

---

## Core Ideas

Single-run `LLM-as-a-Judge` and naive unit tests routinely certify broken production agents. This module closes three evaluation blindspots:

1. **`pass^k` Reliability vs. `pass@k` Capability (`τ-bench`):** `pass@k` asks if *at least one* trial out of $k$ succeeds (`1.000` even at 4/6!). `pass^k = C(c, k) / C(n, k)` measures whether **all $k$** independent runs pass without a single policy error (`0.067` at 4/6).
2. **`Harbor` Mutant Boundary Auditing + `macro_mcc` (`Assignment 2` & `ABC`):** Always audit your verifier against four artifacts: `oracle` (`1.0`), `nop` (`0.0` — catching `ABC` baseline inflation), `wrong_data_mutant` (`0.0`), and an intentionally defective **`illegible_bypass_mutant`** (`1.0` under naive unit tests). Replace blind checks with an evidence-grounded validator calibrated by **`macro_mcc`** across rare defect classes.
3. **`Hodoscope` Action Density-Diffing + `Docent` Pairwise Trace Forensics (`L15`):** Embed/normalize execution steps and rank clusters by `|rate_A - rate_B|` (`Hodoscope`), then synthesize failed-vs-passed trace pairs (`Docent`) to separate environment timeout traps from true model regressions and reward-hacking cheats (`git log` history inspection).

---

## 5-Stage Learning Loop (Step-by-Step)

### Step 1: Read the Concept Card
Study [T-24: Agent Reliability (`pass^k`), Mutant Verifier Auditing & Trace Forensics](../../teaching/concept-cards/T-24-reliability-and-forensics.md) plus its analogy in [Agent Analogies Master](../../teaching/analogies/agent-analogies-master.md) and Phase 9 check in [All Self-Checks](../../teaching/study-questions/all-self-checks.md).

### Step 2: Run the Live Baseline-vs-Method Evaluation
Run [main.py](./main.py) against `gemini-2.5-flash` and inspect all three evaluation experiments:
```powershell
python "06-evaluation/05-reliability-mutants-and-trace-clustering/main.py"
```
Observe:
- **Part A:** `v1_terse` vs `v2_policy_checklist` across 6 refund cases (`pass@1` vs `pass@4` vs **`pass^4`**).
- **Part B:** Mutant audit (`oracle`, `nop`, `wrong_data_mutant`, `illegible_bypass_mutant`) + naive deterministic `macro_mcc` vs hybrid evidence-grounded Gemini `macro_mcc`.
- **Part C:** `Hodoscope` density-diff clusters + `Docent` pairwise synthesis isolating `env:timeout_abort` and `bash:git_history_inspect`.

### Step 3: Verify Deterministic Math & Auditing Invariants
Run the offline `pytest` suite (`pass^k` combinatorics, zero-marginal `MCC`, mutant blindspot flags, `Hodoscope` cluster ranking):
```powershell
pytest "06-evaluation/05-reliability-mutants-and-trace-clustering/test_lesson.py" -v
```

### Step 4: Optional Platform Lab — Harbor Mutant Packaging & Docent Querying
To mirror how real benchmarks package and audit traces at scale:
1. **Harbor Mutant Layout:** Store each evaluation task as `tasks/<task_id>/{instruction.md, verify.py, mutants/{oracle,nop,wrong_data,bypass}/}` and gate CI on `oracle == 1.0` and `nop == 0.0` before accepting new eval tasks.
2. **Docent Forensics (`transluce.org`):** When comparing prompt or model cohorts across >100 trajectories, export structured step logs `(trace_id, model, passed, normalized_actions)` and filter non-timeout cohorts separately from infra timeout aborts before scoring regressions.

### Step 5: Solve the Real-World Challenge
Open [CHALLENGE.md](./CHALLENGE.md) and implement the **Production Data-Viz Report Verifier & Regression Audit** (`pass^4 >= 0.70` release gate, 4 mutant bundles, `macro_mcc` over 12 imbalanced artifacts, and `Hodoscope` + `Docent` trace regression triage).

---

## Senior Engineer Contract

- **Never Ship on `pass@k` Alone:** Recurring business workflows require `pass^k` (or per-step `p^T` compounding checks) tied to a deterministic policy verifier.
- **Audit Every Benchmark Verifier With `nop` + a Bypass Mutant:** If an empty artifact scores `> 0.0` (`ABC` violation) or an illegible artifact scores `1.0`, your unit suite is giving false confidence.
- **Calibrate Judges With `macro_mcc`, Not Raw Accuracy:** On skewed pass/fail distributions, raw accuracy hides completely dead defect detectors (`MCC = 0.0`).
- **Isolate Infra Timeouts Before Calling a Model Regression:** Pair `Hodoscope` action density-diffing with pairwise `Docent` synthesis before rolling back a model upgrade.

---

## What We Learned (Observed From Live Run)

Running [main.py](./main.py) live against `gemini-2.5-flash` (`16s`, exit code `0`) and [test_lesson.py](./test_lesson.py) (`4/4` passed in `1.03s`):

| Experiment | Naive / Baseline Result | Frontier Method Result |
| :--- | :--- | :--- |
| **Part A (`pass@1` vs. `pass^4`)** | `v1_terse`: `4/6` (`pass@1=0.667`, `pass@4=1.000`, **`pass^4=0.067`**) | `v2_policy_checklist`: `6/6` (`pass@1=1.000`, `pass@4=1.000`, **`pass^4=1.000`**) |
| **Part B (Mutants & `macro_mcc`)** | Mutant check gave `illegible_bypass_mutant=1.0`; Naive Det `macro_mcc = 0.333` | Hybrid LLM validator achieved **`macro_mcc = 1.000`** (`1.0` across `wrong_numbers`, `illegible_layout`, `truncated_labels`) |
| **Part C (`Hodoscope` + `Docent`)** | Naive pass rates tied: `v1=0.500`, `v2=0.500` | `Hodoscope` surfaced `env:timeout_abort` (`diff=0.50`) + `bash:git_history_inspect` (`diff=0.33`); `Docent` identified `v2` (`1.000` non-timeout rate) as superior and flagged `v1` history cheating |
