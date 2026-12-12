# Module 23-01: Agent Post-Training (`SFT`, `GRPO`/`Dr. GRPO`, `Async RL` & `TITO`)

**Concept Card:** [T-26 — Agent Post-Training (`SFT`, `GRPO`/`Dr. GRPO`, `Async RL`, `TITO` & Serving)](../../teaching/concept-cards/T-26-agent-sft-rl-and-systems.md)  
**Challenge:** [CHALLENGE.md](./CHALLENGE.md) (Craft-Environment RL & Targeted Turn-Level Feedback Trainer — unsolved)  
**CMU 11-768 Alignment:** Lectures 3, 8, 9, 11, 12 & 23 · Assignment 3 (`scottyrl`: Sequence Extension, Sync/Async `GRPO`, `TextCraft-Synth`)

---

## Core Ideas

Training tool-calling agents requires co-designing the **loss mask**, **token pipeline**, **advantage estimator**, and **async queue**:

1. **Assistant-Only Trajectory Masking (`m_t`) + `Sequence Extension` + `TITO` (`L08`, `L12`, `A3`):** Shift targets off-by-one (`tokens[:-1] -> tokens[1:]`) with `m_t = 1` strictly on assistant actions/handoffs (`0` on `system`/`user`/`env`). Reusing multi-turn KV prefixes (`Sequence Extension`) breaks whenever templates strip earlier `<think>` tokens, and detokenize-then-retokenize loops break importance ratios $\rho_t = \pi_\theta / \mu$ (`TITO` keeps exact integer token IDs).
2. **`Dr. GRPO` + `DAPO` Dynamic Sampling (`L09`, `L11`, `arXiv:2503.20783`, `arXiv:2503.14476`):** Vanilla `GRPO` divides by group $\sigma_R$ and $|y_i|$—giving wrong short answers `3×` harsher penalty than wrong long answers (`-0.354` vs. `-0.118`). **`Dr. GRPO`** removes both biases (`-0.056` equal penalty), and **`DAPO`** resamples degenerate `all-0`/`all-1` groups instead of wasting optimizer steps.
3. **Bounded-Staleness Async RL + `Composer 2.5` Turn Feedback (`L11`, `L12`, `L23`):** Unclipped sequence importance weights explode exponentially (`1.05^{80} = 49.56`), whereas bounded `max_staleness` `asyncio.Queue` filtering + `PPO` clipping (`1.2`) keep async RL stable, paired with targeted turn-level textual feedback (`Composer 2.5`).

---

## 5-Stage Learning Loop (Step-by-Step)

### Step 1: Read the Concept Card
Study [T-26: Agent Post-Training (`SFT`, `GRPO`/`Dr. GRPO`, `Async RL`, `TITO` & Serving)](../../teaching/concept-cards/T-26-agent-sft-rl-and-systems.md) plus its entries in [Agent Analogies Master](../../teaching/analogies/agent-analogies-master.md) and [All Self-Checks](../../teaching/study-questions/all-self-checks.md).

### Step 2: Run the Live PyTorch + Gemini RL Lab
Execute [main.py](./main.py) locally on CPU/GPU PyTorch + `gemini-2.5-flash`:
```powershell
python "23-agent-training-and-rl/01-sft-grpo-and-async-rl-lab/main.py"
```
Observe:
- **Part A:** Off-by-one target alignment (`13` tokens $\rightarrow$ `12` pairs, `5` assistant loss tokens), `<think>`-stripping prefix break detection, and `TITO` retokenization drift (`len 3 -> 2`).
- **Part B:** `REINFORCE` vs. `GRPO` vs. **`Dr. GRPO + DAPO`** training on `TinyNumberSearchPolicy`.
- **Part C:** Bounded `asyncio.Queue` staleness rejection + `1.05^{80} = 49.56` vs. `PPO` clip `1.2` + `Composer 2.5` turn-level textual critique.

### Step 3: Verify Loss Masking, Unbiased Advantages & Async Bounds
Run the deterministic `pytest` suite:
```powershell
pytest "23-agent-training-and-rl/01-sft-grpo-and-async-rl-lab/test_lesson.py" -v
```

### Step 4: Optional Platform Lab — Scaling via `SkyRL` / `Tinker` + Serving Flags
When moving from this miniature local lab to multi-GPU post-training (`Qwen`/`Llama` tool agents):
1. **Training Stack (`SkyRL` / `verl` / `TRL` + `Tinker`):** Pass `TITO` token IDs + sampler logprobs directly from inference workers, enable `FSDP2` + dynamic padding-free micro-batching (`AReaL`), and turn on `DAPO` dynamic sampling + `Clip-Higher` (`[0.8, 1.28]`).
2. **Inference Engine Co-Design (`vLLM` / `SGLang`):** Enable **`RadixAttention`** (LRU KV prefix tree across multi-turn rollouts), split prefill/decode pools (`DistServe`), preserve `XGrammar` CFG masks, and verify deterministic MoE routing replay (`R3`) or BF16 delta weight sync (`~99%` bit-identical layers).

### Step 5: Solve the Real-World Challenge
Open [CHALLENGE.md](./CHALLENGE.md) and build the **Craft-Environment RL & Targeted Turn-Level Feedback Trainer** for `TextCraft-lite` (`loss_mask == 0` on observations, `Dr. GRPO + DAPO` training loop, `Clip-Higher` bounds, and `Composer 2.5` turn critique).

---

## Senior Engineer Contract

- **Mask Observations (`m_t = 0`) and Verify Off-by-One Shifts:** Never spend policy gradient capacity predicting deterministic tool output logs.
- **Pass Exact Token IDs (`TITO`), Never Strings Between Rollout & Trainer:** Eliminate tokenization boundary drift before computing importance ratios $\rho_t$.
- **Prefer `Dr. GRPO + DAPO` Over Vanilla `GRPO`:** Avoid response-length inflation and stale degenerate batches.

---

## What We Learned (Observed From Live Run)

Running [main.py](./main.py) locally on PyTorch `2.11.0+cu130` + `gemini-2.5-flash` (`16s`, exit code `0`) and [test_lesson.py](./test_lesson.py) (`4/4` passed in `3.47s`):

| Experiment | Naive / Baseline Result | Frontier Method Result |
| :--- | :--- | :--- |
| **Part A (`SFT` / `SeqExt` / `TITO`)** | `<think>` stripping breaks prefix (`True`); naive retokenization drifts `len 3 -> 2` | Off-by-one `m_t` isolates `5` assistant tokens out of `12` pairs; `TITO` preserves exact rollout IDs |
| **Part B (PyTorch RL Policy)** | `REINFORCE`: `0.433 -> 0.267`; `GRPO`: `0.356 -> 0.544` (`37` degen skipped, asymmetric penalty `-0.354` vs `-0.118`) | **`Dr. GRPO + DAPO`**: **`0.433 -> 0.678`** (`243` degen groups resampled cleanly; equal penalty `-0.056` vs `-0.056`) |
| **Part C (Async RL & `Composer`)** | Unclipped sequence IS at `len=80`: **`49.56`** | `asyncio.Queue` (`max_staleness=2`) dropped `2/8` stale rollouts + `PPO` clip **`1.2`**; `Composer 2.5` localized Turn `1` contradiction |
