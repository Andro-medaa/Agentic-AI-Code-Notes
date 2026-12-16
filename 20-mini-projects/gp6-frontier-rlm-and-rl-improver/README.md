# Gate Project 6 (`GP-6`): Frontier `RLM` Incident Investigator & `Dr. GRPO` Self-Trainer

> **Final Milestone Checkpoint:** Complete after finishing **`22-search-and-inference/`** and **`23-agent-training-and-rl/`**.  
> **Domain:** Frontier Search / Data SQL / Agent RL · **Status:** Unsolved Starter Pack

---

## Architecture Overview

Unify inference-time scaling (`RLM` REPL over 160KB logs, `MBR-Exec` SQL consensus over DuckDB, `PDR` tournament voting, 1-step `WebDreamer` lookahead) with offline PyTorch self-improvement (`m_t` masking, `Sequence Extension` / `TITO` invariants, `Dr. GRPO + DAPO`, and bounded-staleness `PPO` clipping):

```mermaid
flowchart LR
  LOG["160KB Logs + DuckDB"] --> RLM["AST-Guarded RLM REPL<br/>(22-01)"]
  RLM --> MBR["MBR-Exec SQL Consensus<br/>(22-01)"]
  MBR --> PDR["PDR Voting + 1-Step Lookahead<br/>(22-01)"]
  PDR --> TRAJ["m_t Mask + SeqExt + TITO Check<br/>(23-01)"]
  TRAJ --> RL["Dr. GRPO + DAPO + Async PPO Clip<br/>(23-01)"]
```

---

## Concept-to-Function Traceability Matrix

| Module Covered | Concept Applied in `app.py` | Required Function / Class |
| :--- | :--- | :--- |
| `22-01` (`T-23`) | AST-guarded `RLM` REPL (`CORPUS`, `grep_lines`, `slice_lines`) | `rlm_investigate_corpus` |
| `22-01` (`T-23`) | Execution equivalence consensus (`MBR-Exec`) over DuckDB SQL | `mbr_exec_duckdb_consensus` |
| `22-01` (`T-23`) | Recursive pairwise `PDR` voting + `reversible=True` lookahead guard | `pdr_and_lookahead` |
| `23-01` (`T-26`) | Off-by-one `m_t` mask, `Sequence Extension` break, `TITO` check | `sft_mask_seq_ext_and_tito` |
| `23-01` (`T-26`) | Bounded-staleness `Dr. GRPO` + `DAPO` filter + `PPO` PyTorch update | `drgrpo_dapo_update_step`, `TinyToolPolicy` |

---

## Step-by-Step Build & Red-to-Green Workflow

1. **Confirm baseline (`1 passed`, `5 failed`):**
   ```powershell
   pytest "20-mini-projects/gp6-frontier-rlm-and-rl-improver/test_project.py" -v
   ```
2. **Implement [app.py](./app.py)** cleanly until all **`6/6` tests pass**, then tackle any remaining standalone `19-challenges/` or portfolio `21-capstones/`.
