# Module 02-04: Dynamic Prioritization, KPI Drift Monitoring & Exploration

**Concept Card:** [T-28 — LangGraph Internals, Full-Spec FastMCP & Prioritization](../../teaching/concept-cards/T-28-langgraph-internals-mcp-and-priority.md)  
**Challenge:** [CHALLENGE.md](./CHALLENGE.md) (Autonomous Triage & Budget-Constrained Research Planner — unsolved)  
**Source Alignment:** Mark Kashef Patterns #10 (*Goal Setting & Monitoring*), #19 (*Prioritization*), #20 (*Exploration & Discovery*) & Dr. Maryam Miradi #13 (*Critic-Actor Checklist*)

---

## Core Ideas

Static `Plan-and-Solve` (`02-02`) fails when production shocks arrive mid-flight, budgets drift, or open-ended problems require probing before committing:

1. **Dependency-Aware Dynamic Prioritization (`Pattern 19`):** Maintain a dependency DAG + quantitative score `(value * urgency) / max(0.1, effort * risk) + 0.25 * age_ticks`. When a mid-run SEV-1 incident arrives, re-scoring immediately preempts lower-value backlog tasks once prerequisites clear.
2. **SMART Goal & KPI Drift Gate (`Pattern 10`):** Evaluate live `(tokens_used, latency_ms, accuracy)` against thresholds after each step, switching smoothly between `ON_TRACK`, `CONTRACT_SCOPE` (budget/latency tightening), and `ESCALATE_HUMAN` (accuracy drop).
3. **Exploration Clustering (`Pattern 20`) + `Critic-Actor` Issue Checklist (`Miradi #13`):** Cluster exploratory leads into root-cause themes, then run a typed `CriticChecklist` loop fixing explicit missing items until `approved=True` or `max_rounds` escalates to a human.

---

## 5-Stage Learning Loop

1. **Read Concept Card:** Study [T-28](../../teaching/concept-cards/T-28-langgraph-internals-mcp-and-priority.md).
2. **Run Live Patterns Demo:**
   ```powershell
   python "02-agent-patterns/04-prioritization-goal-monitoring-and-discovery/main.py"
   ```
3. **Verify Deterministic DAG, KPI & Critic-Actor Tests:**
   ```powershell
   pytest "02-agent-patterns/04-prioritization-goal-monitoring-and-discovery/test_lesson.py" -v
   ```
4. **Solve Challenge:** Implement [CHALLENGE.md](./CHALLENGE.md).

---

## What We Learned (Observed From Live Run)

Running [main.py](./main.py) live against `gemini-2.5-flash` (exit code `0`) and [test_lesson.py](./test_lesson.py) (`3/3` passed in `1.13s`):

| Experiment | Observed Live Result |
| :--- | :--- |
| **Part A (Dynamic Priority DAG)** | Ran root `T-1`, injected `T-SEV1` shock mid-run, and immediately preempted blocked/lower tasks with **`T-SEV1` (`score=500.0`)** |
| **Part B (SMART KPI Drift Gate)** | Routed cleanly across **`ON_TRACK`** (budget OK), **`CONTRACT_SCOPE`** (`4600 > 4000` tokens), and **`ESCALATE_HUMAN`** (`0.60 < 0.85` accuracy) |
| **Part C (Exploration + `Critic-Actor`)** | Clustered `4` raw telemetry leads into `2` root-cause themes; `Critic-Actor` caught missing rollback/idempotency steps on Round 1 and converged **`APPROVED` in `2` round(s)** |
