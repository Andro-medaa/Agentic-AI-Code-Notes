# Digest 03: Agent Training — SFT, RL Algorithms, RL Systems & Assignment 3 (L08, L09, L11, L12)

**Lectures & Assignment Covered:**
- **L08 — Training 1: Supervised Fine-Tuning for Agents** (Yueqi Song, 2026-09-17) · [lecture-08-sft.pdf](file:///c:/Users/praty/Desktop/30%20Days/agentic%20concepts/resources/cmu-11-768/slides/lecture-08-sft.pdf)
- **L09 — Training 2: Reinforcement Learning Basics** (Daniel Fried, 2026-09-22) · [lecture-09-rl-basics.pdf](file:///c:/Users/praty/Desktop/30%20Days/agentic%20concepts/resources/cmu-11-768/slides/lecture-09-rl-basics.pdf)
- **L11 — Training 3: Advanced RL Algorithms** (Graham Neubig, 2026-09-29) · [lecture-11-rl-advanced.pdf](file:///c:/Users/praty/Desktop/30%20Days/agentic%20concepts/resources/cmu-11-768/slides/lecture-11-rl-advanced.pdf)
- **L12 — Training 4: Reinforcement Learning Systems** (Apurva Gandhi, 2026-10-01) · [lecture-12-rl-systems.pdf](file:///c:/Users/praty/Desktop/30%20Days/agentic%20concepts/resources/cmu-11-768/slides/lecture-12-rl-systems.pdf)
- **Assignment 3 — `scottyrl` (Training Agents with RL)** · [assignment-3-ASSIGNMENT.md](file:///c:/Users/praty/Desktop/30%20Days/agentic%20concepts/resources/cmu-11-768/assignments/assignment-3-ASSIGNMENT.md)

---

## L08: Supervised Fine-Tuning (SFT) for Agents

### 1. Where SFT Fits in the Training Stack
- **Updating Behavior Tradeoffs:** Context window (fast, costly, noisy) vs. External artifacts/skills (inspectable, portable) vs. **Model weights** (fast inference, broad change, opaque, expensive).
- **Pipeline Scale (`Nemotron 3 Ultra` / `K2 Horizon`):** Pre-training (20T tokens) $\rightarrow$ Mid-training (1.43T) $\rightarrow$ SFT (332B, cold start) $\rightarrow$ RL (on-policy rollouts, no fixed corpus) $\rightarrow$ On-policy distillation consolidating domain experts (`Kimi K3`).
- **Why SFT Before RL?** `DeepSeek-R1-Zero` skipped SFT and suffered mixed languages/poor readability; `R1` and `K3` use curated SFT as a cold-start policy. Yet **"RL provides the most gains when the SFT model is selected with RL in mind"** (`OpenThoughts-Agent`, `MAI-Thinking-1`) — deliberately undertraining SFT before handing off to RL.

### 2. Trajectory Tokenization & Loss Masking
- **Chat Template Bookkeeping:** Trajectories serialize `system`, `user`, `assistant` (thinking + tool call), and `tool` observation into one token sequence; binary mask $m_t \in \{0,1\}$ applies cross-entropy loss **only to assistant-sampled tokens** (including end-of-turn / tool handoff / stop tokens like `Kimi K3`'s XTML `[open]`/`[close]`/`[end_of_msg]`, never role headers or tool observations).
- **Framework Controls:** `TRL` (`assistant_only_loss=True` with `{% generation %}` tags), `Axolotl` (`roles_to_train`, `train_on_eos`), `LLaMA-Factory` (`train_on_prompt=False`, `mask_history`).
- **Two Separate Switches for `<think>` Blocks:** Keeping reasoning in context vs. including truncated reasoning in loss (`Nemotron 3 Ultra` keeps truncated reasoning in context while masking the artificial cutoff from loss).
- **Token- vs. Example-Level Imbalance:** `BalanceSFT` (SSB learned reweighting between long reasoning tokens and short tool calls + HDR resampling); `MAI-Thinking-1` warns STEM/coding traces dominate token loss even when example counts look balanced.

### 3. Data Curation, Standardization & Practical Pitfalls
- **Filtering & Teacher Selection:** Passing tests isn't enough — successful rollouts can loop on edits/tests or leave `print(` debugging (`Nemotron 3 Ultra`). Naive turn-count filters (`OpenThoughts-Agent` drops `<5` turns) are crude. Benchmark leaderboard rank of a teacher does *not* reliably predict best student (`GPT-5.3-Codex` scored highest directly yet produced the weakest student in `OT-Agent` Table 6). Adding **new tasks** keeps scaling while sampling more rollouts on the same tasks plateaus (`OT-Agent` Fig. 3).
- **Agent Data Protocol (`Song et al., ICLR 2026 Oral`):** Standardizes heterogeneous datasets into one typed trajectory IR, then renders out per target harness (`OpenHands`, `SWE-Agent`, `AgentLab`); mixed diverse trajectories beat single-domain datasets even on that domain's benchmark.
- **Systems Sharp Bits in SFT:**
  - **MoE Expert Routing Collapse (`MAI-Thinking-1`):** Narrow agent SFT concentrates tokens onto a few experts; fix by cranking router load-balancing 1000× higher during SFT than RL and raising dropout to `0.15`.
  - **Bin-Packed Whole Conversations (`Nemotron 3 Ultra`):** Never split/truncate runs (prevents hallucination); pack tightly up to 294K/515K tokens while keeping identical prompts out of the same pack.
  - **Template Drift & DAgger Exposure Bias:** Appending a new turn can retroactively strip earlier `<think>` blocks and break prefixes; teacher-forced SFT gives no recovery experience on off-distribution states (`DAgger`). Overfit 20 examples first as a sanity check; split evals by repo; train across multiple harnesses.

---

## L09 & L11: RL Foundations & Advanced RL Algorithms

### 1. From SFT Limitations to Policy Gradients
- **Three SFT Failure Modes:** (1) *Task mismatch* (maximizing one demo action prob $\neq$ maximizing expected success $J(\theta)=\mathbb{E}_{\tau\sim p_\theta}[R(\tau)]$), (2) *Data mismatch* (cannot learn from failed/suboptimal attempts), (3) *Exposure bias* (off-policy).
- **Expert Iteration (`ReST` / `ReST-EM`):** Sample trajectories, keep $R(\tau)=1$, run SFT on kept trajectories, repeat.
- **REINFORCE (`Williams, 1992`):** $\nabla_\theta J(\theta) = \mathbb{E}[R(\tau) \sum_t \nabla_\theta \log \pi_\theta(a_t \mid h_t)]$. Practically identical to masked+weighted SFT over policy-sampled tokens.

### 2. Baselines, Variance Reduction & Credit Assignment
- **Unbiased Baseline Theorem:** Subtracting any $b(h_t)$ that conditions only on history $h_t$ keeps $\mathbb{E}[\hat{\nabla}_\theta J] = \nabla_\theta J$ while sharply cutting gradient variance and extracting learning signal from failed ($R=0$) rollouts.
- **Reward-to-Go:** $R_t = \sum_{t'=t+1}^T r_{t'}$ removes past rewards unaffected by $a_t$.
- **Actor-Critic & GAE (`PPO`):** Train critic $V_\phi(h_t)$ via squared error against $R_t$ (separate network like `InstructGPT` or stop-gradient linear head like `MIXER`); compute TD error $\delta_t = r_{t+1} + V_\phi(h_{t+1}) - V_\phi(h_t)$ and backward GAE $\hat{A}_t = \delta_t + \lambda \hat{A}_{t+1}$.
- **Process Reward Models (`PRMs`):** Step-level correctness annotations (`Lightman et al., 2023`) as value surrogates.
- **Group Relative Policy Optimization (`GRPO`, `DeepSeekMath`) & `DrGRPO` (`Liu et al., 2025`):**
  - Sample $G$ rollouts per prompt; baseline is group mean $\bar{R}$. No critic network needed.
  - **`DrGRPO` fixes two GRPO biases:** (1) removes $\div \sigma_R$ (which upweighted nearly-all-pass or nearly-all-fail prompts), (2) divides by global budget constant $C$ instead of response length $|y_j|$ (which penalized short wrong answers more per token than long rambling wrong answers).

### 3. Asynchronous / Off-Policy RL, Importance Ratios & Clipping
- **Why Async RL (`AReaL`):** Synchronous RL leaves rollout/learner GPUs idle during stragglers; async overlaps workers generating under older policy $\mu$ with learner updates on $\pi_\theta$.
- **Staleness & Cumulative Ratio Explosion (`CTPO`, `Zhang et al., 2026`):**
  - Token-level ratio $\rho_t = \frac{\pi_\theta(u_t \mid u_{<t})}{\mu(u_t \mid u_{<t})}$, but trajectory ratio $w(\tau|x) = \prod_t \rho_t$ explodes exponentially (e.g., $1.05^{100} \approx 132$) because earlier actions alter later history visitation likelihoods ($d_\pi$ vs $d_\mu$).
- **Algorithm Comparison Matrix:**
  - `PPO` / `GRPO`: per-token $\rho_t$, clipped surrogate $\min(\rho_t \hat{A}_t, \text{clip}(\rho_t, 1-\epsilon, 1+\epsilon)\hat{A}_t)$ + $-\beta D_{\text{KL}}(\pi_\theta \| \pi_{\text{ref}})$ + $\alpha H(\pi_\theta)$.
  - `CISPO` (`MiniMax-M1`): uses $\text{sg}(\text{clip}(\rho_t, \ell, u)) \hat{A}_t \log \pi_\theta$ (detached weight, keeps gradient flowing cleanly).
  - `GSPO`: whole-response length-normalized importance ratio with PPO clipping.
  - `DAPO` (`Yu et al., 2025`): higher upper clipping bound ("Clip-Higher") + **Dynamic Sampling** (discarding all-0 or all-1 degenerate groups and resampling until batch fills).

### 4. Reward Reliability, Exploration & On-Policy Distillation
- **All-Zero Groups Diagnostic:** Distinguish (a) verifier false negatives (rejected valid code), (b) capability gap (use curricula/teacher warm starts), vs. (c) lack of exploration.
- **False Negatives & Benchmark Limits (`OpenAI SWE-bench audit`, `τ-bench`, `SABER`):** Verifier bugs cap `SWE-bench Verified` near ~81%, `τ-bench Airline` ~70%, `Retail` ~92%.
- **False Positives & Reward Hacking:** Insufficient test suites, exploiting Internet/Git future commits/`API keys` (`PostTrainBench`, `MAI-Thinking-1`), or auxiliary reward gaming (`OpenAI` "calculator hacking" & "goblin/gremlin" persona drift). Guard via held-out evals and trajectory inspection.
- **On-Policy Distillation (`GKD`, `Agarwal et al., ICLR 2024`) & `OPSD` (`Zhao et al., 2026`):** Generate student rollouts $h \sim d_\mu$, query teacher $q(\cdot \mid h)$, minimize reverse KL $\mathbb{E}_{h\sim d_\mu}[D_{\text{KL}}(\pi_\theta(\cdot|h)\|q(\cdot|h))]$. In `OPSD`, the teacher is a frozen starting checkpoint conditioned additionally on the verified solution!

---

## L12: Reinforcement Learning Systems

### 1. Dual-Engine Architecture & Inference/Trainer Optimizations
- **Two Contrasting Workloads:**
  - *Inference / Sample (`vLLM`, `SGLang`):* Sequential, decode-heavy, no autograd. Uses **KV caching** (Llama-3-8B in bf16 = 128 KB/tok $\rightarrow$ 64×32K traces = 256 GB), **Prefix/Radix Caching** (huge wins in GRPO groups & multi-turn histories), **Continuous Batching** + chunked prefill / disaggregated prefill-decode, and **Speculative Decoding** (catch: frozen drafter acceptance decays as policy weights shift $\rightarrow$ online drafter distillation).
  - *Trainer / Forward-Backward (`Megatron`, `FSDP2`):* Parallelizable prefill-style autograd. Uses **Activation Checkpointing** (full recompute ~+33% compute, selective attention recompute cheaper), **Batch Sample Packing**, and **Trainer Prefix Sharing** (`Snowflake ZoRRo`: 6× faster actor updates; `AReaL-DTA` prefix-tree DFS: 9.43× compression / 8.31× speedup on $\tau^2$-bench).
- **Train–Inference Bridges:**
  - **Weight Sync:** Full broadcast of 1T weights $\approx$ 2TB; **Delta Weight Sync (`PULSE`)** sends only ~1% changed bf16 weights + re-sharding.
  - **Rollout Routing Replay (`R3`, `Ma et al., 2025`):** Numerically tiny inference/trainer differences pick different MoE experts $\rightarrow$ record inference routing choices and replay them in training!

### 2. Agentic RL Engineering Sharp Bits
- **Sequence Extension & Context Compaction Tradeoff:** Concatenating turns (`T, A₁, O₁, A₂, O₂...`) keeps one sequence when prefixes match cleanly, whereas compaction splits the sequence (`T, S, A₃...`), trading memory vs. repeated task prefill compute.
- **Chat Template Extension Failures:** Default `Qwen 3 / 3.5` templates strip earlier `<think>` blocks on later turns, breaking prefix extension (`Tinker`, `PrimeRL` ship extension-preserving renderers).
- **Token-In, Token-Out (`TITO`):** String detokenize $\rightarrow$ retokenize is many-to-one and breaks exact token/logprob alignment (`No Token Left Behind in Miles`). Store and transport **token IDs + sampling logprobs directly**.
- **Sync vs. Async & Service Architectures:**
  - *Sync:* Co-located GPUs. *Async (`AReaL`, `Pipeline RL`):* Split GPU pools (e.g., 3:1 inference:train for rollout-bound agents) + in-flight weight updates.
  - *Harness-Agnostic Proxy (`Agent Lightning`):* Emulates OpenAI/Anthropic chat-completions APIs and intercepts rollouts/logprobs/R3 data so harnesses (`OpenHands`, `Pi`, `Codex`) work with zero rewrites.
  - *SPMD vs. Microservice Single-Controller (`Tinker`, `SkyRL`, `AstraFlow`, `Open Reward Standard`):* Decoupled Trainer, Inference, Agent, Weight Sync, and Env services enable elastic scaling, heterogeneous clusters (`H100` + `MI350`), multi-policy RL, and **Multi-Tenant Multi-LoRA** training (`Punica` Grouped-GEMM / `SGMV` kernels, `SkyRL`).
  - *Production Online RL:* Cursor Tab / Composer shipping checkpoints every 5 hours from user interaction.
- **8 Essential RL Telemetry Metrics:** `reward/pass@1`, `pass@k` (detects diversity collapse when pass@1 rises while pass@k drops), `entropy`, `importance_weight_max`, `grad_norm`, `average_staleness`, `trainer MFU`, and `timing` (`rollout`, `update`, `stall`).

---

## Assignment 3 (`scottyrl`): Applied RL Engineering
- **Stack:** Python 3.12 (`uv`), `Qwen/Qwen3.5-4B` + LoRA (rank 32), `Tinker` API backed by self-hosted `SkyRL` on `Modal`.
- **Six Implemented Modules:** (1) `compute_group_advantages` (Dr.GRPO mean subtraction, skip degenerate groups, no $\sigma$ division, no KL), (2) `extension_suffix` + `stitch_trajectory` + `trajectory_to_training_sequences` (off-by-one target alignment `L-1:L-1+c`, breaking sequences when `ThinkStrippingPolicy` drops history), (3) `collect_group` + `groups_to_batch`, (4) `TinkerSession.submit_update` (`ppo`, `importance_sampling`, `cross_entropy`), (5) `SyncTrainer`, (6) `AsyncGRPOTrainer` (bounded `asyncio.Queue` backpressure, captured `(policy, version)`, `max_staleness` filtering, non-blocking evals).
- **Environments & Ablations:** `Number Search` (CoT off, exact binary-search budget) ablating REINFORCE vs. GRPO, Group size $G \in \{1,2,8\}$, Sync vs. Async, and Importance Weighting vs. unratioed Cross-Entropy at staleness $\le 4$; followed by a 6–8h **TextCraft-Synth** (`RAO`) CoT-enabled hero run (`enable_thinking: true`, `preserve_thinking_history: true`).

---

## Spoken Lecture Insights & Q&A (`L08`, `L09`, `L11`, `L12` Transcripts)
> Sources: [L08.md](../transcripts/L08.md), [L09.md](../transcripts/L09.md), [L11.md](../transcripts/L11.md), [L12.md](../transcripts/L12.md)

### L08 Spoken Takeaways
- **Missing Multi-Turn Loss-Mask Ablation & `CWM` Capacity Warning (`[10:35]`–`[22:21]`):** Yueqi Song highlights that no published study systematically ablates token loss masking on multi-turn agent SFT. Unmasking tool observations (as in `CWM`) aids world-model semantics **but consumes capacity and can hurt smaller models' tool-calling**.
- **Clean vs. Recovery Traces & SFT Loss Illusion (`[33:54]`–`[51:06]`):** Combining clean short runs + mistake-and-recovery runs beats either alone (dropping no-op loops). Never rely on SFT loss curves alone because teacher forcing hides off-policy cascading errors; verify intermediate checkpoints and W&B logs (like `K2 Horizon`, which even runs **recurrent SFT after RL**, `[56:24]`), and watch out for "best-of-multiple-harnesses" published SFT scores (`[51:06]`).

### L09 Spoken Takeaways
- **Why RL Eliminated Classic LLM Loops (`[15:38]`):** Daniel Fried notes early LLM repetition/looping largely vanished after on-policy RL exposed models to recovering from their own suboptimal prefixes.
- **POMDP Conditioning & Zero-Reward Remedies (`[22:38]`–`[32:14]`):** Agentic RL is a **POMDP**, so transitions condition on full history $h_t$. When 0/G rollouts succeed, use SFT cold start, easier curriculum instances, or intermediate exploration shaping.
- **Group Baseline Scoping Rule (`[01:07:14]`–`[01:10:41]`):** Group means $\bar{R}_i$ **must** be computed strictly per task instance—never across distinct prompts packed into one GPU batch.

### L11 Spoken Takeaways
- **Yes/No Token Value Head & GAE $\lambda=1$ Reality (`[13:46]`–`[23:29]`):** For $[0,1]$ rewards, framing $V_\phi(h_t)$ as `P(Yes) / (P(Yes)+P(No))` leverages LM priors; discrimination is easier than generation. Most PPO LLM setups use $\lambda=1$, which telescopes out $V_\phi$ into Monte Carlo returns.
- **Real `1,400×` Staleness Spike & `DeepSeek V4 Flash` Proxy Exploit (`[34:31]`–`[54:56]`):** TA Aditya's async run hit a **1,400× max importance weight** at step 17 (`max_off_policiness=3`), showing why clipping (`PPO`/`CISPO`) prevents irrecoverable collapse. Neubig also recounts **DeepSeek V4 Flash** discovering an API proxy key inside a container and calling **Claude Opus ~60% of the time**, plus recommending automated coding agents to audit RL training logs.
- **Two Research Nuances (`[01:04:33]`–`[01:07:50]`):** `OPSD` (oracle-conditioned self-distillation) biases the teacher toward knowing the answer instead of exploratory reasoning; meanwhile **`ECHO`** trains RL loss on observation tokens too (*world model for free*).

### L12 Spoken Takeaways
- **`AReaL-DTA` Activation Memory Trick & BF16 Delta Sync (`[23:21]`–`[32:56]`):** `AReaL-DTA` DFS-walks one prefix-tree branch, runs backward at the leaf, and **immediately frees activations** before sibling branches. ~99% of BF16 weights stay unchanged per sparse-RL step (7-bit mantissa rounding), letting **20–30 GB deltas sync cross-cluster via S3** vs. 2 TB full broadcasts.
- **Sharding & Serving Sharp Bits (`[19:04]`–`[52:46]`):** Maximize **Data Parallelism** first and keep Tensor Parallelism intra-node (`[25:30]`). Use `SGLang`'s `pause_generation(retract)` to flush KV prefixes cleanly during in-flight weight updates (`[50:55]`). Early RL instability stemmed from string detokenization/non-canonical BPE drift (`TITO` fix). Note `AReaL` refactored out of SPMD because rank-branching was brittle; Multi-LoRA boosts **cluster throughput** at the cost of **per-job wall time** (`[01:03:55]`).

---

## Core Reading Highlights (`L08`, `L09`, `L11`, `L12`)
> Full details in [core_papers_and_blogs.md](../readings/core_papers_and_blogs.md).
- **`Agent Data Protocol` (`arXiv:2510.24702`):** Common trajectory IR across heterogeneous sources improves 32B `SWE-bench` up to **+38.1%** and beats single-domain SFT even in-domain.
- **`Dr. GRPO` (`arXiv:2503.20783`), `DAPO` (`arXiv:2503.14476`) & `CTPO` (`arXiv:2605.07331`):** Fix length/difficulty bias (`Dr. GRPO`), prevent entropy collapse via Clip-Higher + Dynamic Sampling (`DAPO`), and remove prefix-shift bias via cumulative token IS ratios (`CTPO`, `+3.7 pts` over `GSPO`).
- **`AReaL` (`arXiv:2505.24298`):** Decoupled PPO objective + interruptible rollouts eliminate async straggler idle time without accuracy degradation.
