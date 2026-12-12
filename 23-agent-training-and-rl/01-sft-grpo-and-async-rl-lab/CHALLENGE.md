# Challenge 23-01: Craft-Environment RL & Targeted Turn-Level Feedback Trainer

> **Status:** Unsolved Challenge — Implement this yourself using the exact SFT masking + `Dr. GRPO` + `DAPO` + async queue + `Composer 2.5` feedback pattern from [main.py](./main.py) and [T-26](../../teaching/concept-cards/T-26-agent-sft-rl-and-systems.md).

## Real-World Scenario
You are building a post-training RL loop for a miniature **TextCraft-lite** crafting/tool agent (`collect_wood`, `craft_plank`, `craft_stick`, `craft_torch`, `INVALID_SYNTAX` penalty). Your earlier trainer failed in three ways:
1. SFT accidentally computed cross-entropy loss on long `[ENV ERROR]` observation strings (`m_t = 1` instead of `0`).
2. Vanilla `GRPO` rewarded verbose failed trajectories (`|y_i|` normalization bias) and stalled on degenerate `all-0` groups.
3. Terminal reward `R = 0` gave zero hint *which turn* caused a multi-step craft failure (`Composer 2.5` sparse credit assignment problem).

---

## Requirements

Create `challenge_solution.py` inside this folder implementing:

### Part 1 — Multi-Turn SFT Masking + `Sequence Extension` Regression Check
- Build 4-turn crafting trajectories `(system, user, assistant_think_and_tool, env_obs, assistant_tool, ...)` and compute exact off-by-one targets (`input_ids = tokens[:-1]`, `target_ids = tokens[1:]`, `loss_mask = 1` strictly on assistant actions + end-of-turn tokens).
- Assert zero gradient contribution from `env_obs` tokens, and test `detect_sequence_extension_break` before/after stripping `<think>` tokens.

### Part 2 — `TextCraft-lite` PyTorch Policy (`REINFORCE` vs. `Dr. GRPO` + `DAPO` Dynamic Sampling)
- Implement a 3-step `TextCraft-lite` PyTorch environment (states: `inventory = {wood, plank, stick}`, goal: craft `torch`).
- Train a compact GRU policy (`nn.Module`) under `REINFORCE` vs. **`Dr. GRPO` + `DAPO` dynamic group sampling** (backfilling whenever `is_degenerate_group(rewards)` triggers, using `ppo_clipped_surrogate` with `Clip-Higher` `[0.8, 1.28]`).
- Log early vs. late solve rates, skipped degenerate groups, and average episode turns.

### Part 3 — `Composer 2.5` Targeted Turn-Level Textual Critique + Async Queue
- Simulate an `asyncio.Queue` rollout buffer with `max_staleness = 2` rejecting stale rollouts (`version < trainer_version - 2`).
- Feed failing 3-step crafting trajectories into `gemini-2.5-flash` to localize the exact bad turn (`turn_idx`) and emit a teacher hint suitable for KL-regularized turn-level distillation.

---

## Acceptance Criteria
1. Local `pytest` suite (`test_challenge.py`) deterministically verifies:
   - `loss_mask` equals `0` on every `system`, `user`, and `env_obs` target position.
   - `Dr. GRPO` gives identical penalty magnitudes to short vs. long `reward=0` craft failures.
   - Stale rollouts exceeding `max_staleness` are dropped cleanly without crashing the async queue.
2. Live run prints a comparison table (`REINFORCE` vs `Dr. GRPO + DAPO`) showing late solve-rate lift and exact Composer turn critiques.
