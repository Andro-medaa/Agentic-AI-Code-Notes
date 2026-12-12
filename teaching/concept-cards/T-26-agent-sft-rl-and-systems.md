# Concept Card `T-26`: Agent Post-Training (`SFT`, `GRPO`/`Dr. GRPO`, `Async RL`, `TITO` & Serving)

**CMU 11-768 Alignment:** Lectures 3, 8, 9, 11, 12 & 23 · Assignment 3 (`scottyrl`: Sequence Extension, Sync/Async `GRPO`, `TextCraft-Synth`)  
**Builds On:** [T-23: Test-Time Search & `RLM`](./T-23-search-reranking-and-rlm.md) · [T-24: Reliability (`pass^k`) & Forensics](./T-24-reliability-and-forensics.md)  
**Companion Lesson:** [23-agent-training-and-rl/01-sft-grpo-and-async-rl-lab/README.md](../../23-agent-training-and-rl/01-sft-grpo-and-async-rl-lab/README.md)

---

## 🧠 The One-Line Idea
Training tool-using agents with RL requires co-designing **loss masking (`m_t = 0` on observations)**, **exact `TITO` token identity**, **unbiased group advantages (`Dr. GRPO` + `DAPO`)**, and **bounded-staleness clipped async queues**—not blindly running vanilla next-token loss over chat strings.

---

## 🌍 Real-World Analogy
Think of coaching a **chess player reviewing game tapes**:
1. **Assistant-Only Loss Masking (`m_t`):** You grade *only your own moves* (`m_t = 1`, including announcing check/handoff), never penalizing yourself for the *opponent's board moves* (`m_t = 0`, environment tool outputs).
2. **`Sequence Extension` & `<think>`-Stripping Breaks:** Studying Turn 1 + Move 2 + Move 3 from one continuous notebook saves copying the board every move (`O(T)` vs `O(T^2)`). If someone erases earlier scratchpad notes mid-game (`<think>` stripping), you must re-read from move 1!
3. **`TITO` (Token-In, Token-Out):** Grading the exact algebraic move codes written during play avoids transcription typos from translating back to English (`detokenize -> retokenize` drift corrupting importance ratios $\rho_t = \pi_\theta / \mu$).
4. **`Dr. GRPO` vs `GRPO`:** Don't multiply grades by `1 / group_std` (making trivial puzzles scream louder than hard ones) or divide wrong answers by essay length (`1 / |y_i|`, rewarding long rambling wrong guesses over short wrong ones).

---

## 🤔 Why Does This Matter in Agent Training & Serving?
- **Off-by-One Trajectory Alignment (`L08`, `A3`):** `logits[L-1 : L-1+c]` predicts `tokens[L : L+c]`. Masking out observation tokens keeps the policy from wasting capacity memorizing unpredictable web HTML or stack traces.
- **Reward Bias & Degenerate Groups (`L09`, `L11`):** Plain `GRPO` inflates response length via `/ |y_i|` and amplifies noise near zero variance via `/ \sigma_G`. **`Dr. GRPO`** (`arXiv:2503.20783`) removes both, while **`DAPO`** (`arXiv:2503.14476`) skips `all-0` / `all-1` degenerate groups where relative gradient is zero.
- **Async Staleness & Importance Ratios (`L11`, `L12`, `CTPO`, `AReaL`):** Long-horizon trajectories (`77K` mean tokens in OpenHands!) stall synchronous GPUs. Async rollout pools (`asyncio.Queue` with `max_staleness`) decouple inference from training, using per-token/cumulative **`PPO`/`CTPO` clipping** so $\prod_{t=1}^T \rho_t$ doesn't explode (`1.05^{100} \approx 131.5`).
- **Serving & Credit Assignment Co-Design (`L03`, `L12`, `L23`):** `SGLang RadixAttention` shares prefix KV trees (`6.4×` throughput), `DistServe` splits prefill vs. decode, `R3` replays MoE routing identically between trainer & vLLM, and Cursor **`Composer 2.5`** pairs sparse outcome rewards with **targeted turn-level textual-feedback KL distillation**!

---

## 👀 What It Looks Like in Code (10 lines max)
```python
# Dr. GRPO unbiased group advantages + DAPO degenerate group filter + PPO clipping
mean_r = sum(rewards) / len(rewards)
is_degenerate = (max(rewards) - min(rewards)) == 0.0
advs = [r - mean_r for r in rewards]          # NO / std, NO / len(y_i)

ratio = torch.exp(new_logp - old_logp) * mask # TITO exact token IDs, mask=1 on assistant tokens only
clipped = torch.clamp(ratio, 0.8, 1.2)        # Prevent trajectory IS explosion under async staleness
loss = -(torch.minimum(ratio * adv, clipped * adv)).sum() / constant_budget
```

---

## ❓ Questions to Ask Yourself After
1. *Why do vanilla `GRPO` normalization factors (`/ sigma_group` and `/ |y_i|`) artificially lengthen wrong answers and distort task difficulty weighting — and how does `Dr. GRPO` fix both?*
2. *Why do inference/trainer `TITO` token identity and `Sequence Extension` fail silently when chat templates strip earlier `<think>` blocks mid-conversation?*

---

## 🔗 Next Step in Track
- Hands-On Lab: [Module 23-01 — Agent Post-Training (`SFT`, `GRPO`/`Dr. GRPO`, `Async RL` & `TITO`)](../../23-agent-training-and-rl/01-sft-grpo-and-async-rl-lab/README.md)
- Curriculum Roadmap: [CURRICULUM_ROADMAP.md](../../CURRICULUM_ROADMAP.md)
