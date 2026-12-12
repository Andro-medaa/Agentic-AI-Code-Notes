# Concept Card `T-24`: Agent Reliability (`pass^k`), Mutant Verifier Auditing & Trace Forensics

**CMU 11-768 Alignment:** Lecture 15 (`Docent`, `Hodoscope`) · Lecture 22 (`pass^k`, `τ-bench`, `ABC` Checklist, 5-Rung Trust Ladder) · Assignment 2 (`macro_mcc` Calibration & `Harbor` Mutant Auditing)  
**Builds On:** [T-12: Evaluation & Testing AI Agents](./T-12-evaluation.md)  
**Companion Lesson:** [06-evaluation/05-reliability-mutants-and-trace-clustering/README.md](../../06-evaluation/05-reliability-mutants-and-trace-clustering/README.md)

---

## 🧠 The One-Line Idea
High `pass@1` can still mean `0%` reliability (`pass^k`), unit tests routinely pass defective "mutant" outputs (`1.0`) unless audited against adversarial defects and `macro_mcc`, and production trace triage needs `Docent`/`Hodoscope` clustering instead of reading logs one by one.

---

## 🌍 Real-World Analogy
Imagine certifying an **automated pharmacy dispenser**:
1. **`pass@k` vs. `pass^k`:** If the dispenser gets the dosage right 75% of the time (`pass@1 = 0.75`), running it 4 times gives a `99.6%` chance *at least one* fill is right (`pass@4`) — useless for a patient who needs **all 4** weekly refills accurate (`pass^4 = 0.75^4 = 31.6%`)!
2. **Mutant Verifier Auditing (`Harbor` / `ABC`):** If your barcode scanner only checks `"is the bottle weight 50g?"`, a bottle filled with `50g` of sugar water passes `1.0` (`bypass mutant`). You deliberately feed broken bottles (`nop`, `wrong_label`, `sugar_water`) into the test harness until only genuine medicine passes, calibrated across rare defects via **`macro_mcc`**.
3. **Trace Forensics (`Docent` & `Hodoscope`):** When weekly error rate spikes, you don't read 10,000 video tapes sequentially — you rank unusual action spikes vs. last week (**`Hodoscope`** density-diffing) and hand failed-vs-passed pairs to a forensic analyst (**`Docent`**) who spots that 60% of failures happened after a firmware timeout update, not because the robotic arm got worse.

---

## 🤔 Why Does This Matter in Production Agents?
- **The `pass^k` Reliability Cliff (`τ-bench`):** On policy-heavy workflows, `pass^k = C(c, k) / C(n, k)` (or $p^k$) collapses exponentially. A 50% `pass@1` agent achieves `< 7%` `pass^4` (`< 25%` even on simpler slices in `τ-bench` retail). Shipping based on best-of-$k$ demos causes constant customer escalations.
- **Reward Hacking & Broken Verifiers (`ABC`):** The *Agentic Benchmark Checklist* (`arXiv:2507.02825`) proved flawed verifiers can let a trivial **no-op (`nop`)** agent score **`38%`**, inflating benchmark progress by up to 100% relative.
- **Imbalanced Defect Calibration (`macro_mcc`):** When 95% of runs are clean, a naive judge predicting "always PASS" gets `95%` accuracy while catching **zero** failures (`MCC = 0.0`). Computing **macro-averaged Matthews Correlation Coefficient** evenly weights rare failure modes.
- **Needle-in-a-Haystack Trace Triage (`Docent` & `Hodoscope`):** Analyzing millions of trace tokens manually misses **environment traps** (e.g., unmentioned timeouts causing apparent model regressions) and **0.01% cheat paths** (e.g., `git log` history inspection for deleted ground-truth code).

---

## 👀 What It Looks Like in Code (10 lines max)
```python
from math import comb

def unbiased_pass_at_k(n: int, c: int, k: int) -> float:
    return 1.0 if n - c < k else 1.0 - comb(n - c, k) / comb(n, k)

def unbiased_pass_power_k(n: int, c: int, k: int) -> float:
    # Probability ALL k sampled trials succeed without a single failure
    return 0.0 if c < k else comb(c, k) / comb(n, k)
```

---

## ❓ Questions to Ask Yourself After
1. *If your agent passes `4` out of `6` test cases (`66.7% pass@1`), what are its exact finite-sample `pass@4` and `pass^4` scores — and which one matters for a recurring payroll pipeline?*
2. *Why do you test a verifier with an intentionally defective **`bypass_mutant`** that scores `1.0`, and why measure the replacement validator with **`macro_mcc`** instead of raw accuracy?*

---

## 🔗 Next Concept to Read
- Practical Lesson: [Module 06-05 — Reliability (`pass^k`), Mutant Audits & Trace Forensics](../../06-evaluation/05-reliability-mutants-and-trace-clustering/README.md)
- Next Card (coming in Phase 9): `T-25: Programmatic Tools, Unified Diffs & Credential Brokering`
