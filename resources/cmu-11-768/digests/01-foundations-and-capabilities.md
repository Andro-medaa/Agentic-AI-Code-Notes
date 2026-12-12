# Digest 01: Foundations & Core Agent Capabilities (L01–L05)

**Lectures Covered:**
- **L01 — Introduction to AI Agents** (Graham Neubig, 2026-08-25) · [lecture-01-agents.pdf](file:///c:/Users/praty/Desktop/30%20Days/agentic%20concepts/resources/cmu-11-768/slides/lecture-01-agents.pdf)
- **L02 — Agent Capabilities 1: Tool Use** (Daniel Fried, 2026-08-27) · [lecture-02-tool-use.pdf](file:///c:/Users/praty/Desktop/30%20Days/agentic%20concepts/resources/cmu-11-768/slides/lecture-02-tool-use.pdf)
- **L03 — Agent Capabilities 2: Context Management for Long-Context LLMs** (Graham Neubig, 2026-09-01) · [lecture-03-long-context.pdf](file:///c:/Users/praty/Desktop/30%20Days/agentic%20concepts/resources/cmu-11-768/slides/lecture-03-long-context.pdf)
- **L04 — Agent Capabilities 3: Memory & Skills** (Daniel Fried, 2026-09-03) · [lecture-04-memory-and-skills.pdf](file:///c:/Users/praty/Desktop/30%20Days/agentic%20concepts/resources/cmu-11-768/slides/lecture-04-memory-and-skills.pdf)
- **L05 — Agent Capabilities 4: Planning** (Graham Neubig, 2026-09-08) · [lecture-05-planning.pdf](file:///c:/Users/praty/Desktop/30%20Days/agentic%20concepts/resources/cmu-11-768/slides/lecture-05-planning.pdf)

---

## L01: Introduction to AI Agents

### Core Concepts & Mental Models
- **Agent Loop:** Environment observation $\rightarrow$ LM policy $\rightarrow$ action/tool invocation $\rightarrow$ environment execution $\rightarrow$ next observation until completion/termination.
- **Six Core Capabilities:** (1) Tool Use, (2) Long-Context Management, (3) Memory & Skills, (4) Planning, (5) Execution / Verification in Environments, and (6) Multi-Turn / Human-Agent & Multi-Agent Interaction.
- **Two Axes of Improvement:**
  - **Model Training:** Pretraining $\rightarrow$ Supervised Fine-Tuning (SFT) $\rightarrow$ Reinforcement Learning (RL) in real environments.
  - **Harness Engineering:** Prompts, tool schemas, context compaction, execution sandboxes, retries/guardrails, orchestration.
- **Five-Layer Agent Systems Stack:**
  1. **Harness Layer** (agent loop, tool dispatch, memory, context routing)
  2. **Sandbox / Environment Layer** (containers, browsers, OS VMs, stateful APIs)
  3. **LM Inference Layer** (prefill/decode serving, KV-cache management, constrained decoding)
  4. **Training Systems Layer** (trajectory collection, SFT/RL trainers, reward verifiers)
  5. **Observability & Evaluation Layer** (traces, failure attribution, online monitoring, benchmarks)

---

## L02: Agent Capabilities 1 — Tool Use

### Mechanics, Protocols & Serialization
- **Tool-Use vs. CodeAct:** Traditional JSON tool schemas vs. executing code (`CodeAct`) as a unified action space for composing control flow, loops, and data transformations.
- **Chat Templates & Model Protocols:** Tool schemas are injected into the prompt; models emit protocol-specific token sequences:
  - Examples covered: **Qwen 3.8**, **Mistral Small 4**, and **DeepSeek V3.2 DSML** token serialization.
- **OpenHands Tool Dispatch:** Harness parses emitted calls, validates schema/arguments, executes tools (or parallel batches via `asyncio.gather`), and matches results back via tool call IDs.

### Constrained Decoding & Grammar Masks
- **Pushdown Automata (PDA) + XGrammar:** Enforce syntactic validity (JSON Schema / CFG) at token generation time via byte-level token-mask caching so invalid structural tokens are masked out before sampling.
- **Key Distinction:** Grammar masks guarantee **form**, *not* **semantic correctness** (wrong tool, hallucinated values, or ignoring tool results still occur).

### Interfaces, Auth & Evaluation
- **REST / OpenAPI vs. MCP:** Standard HTTP specs vs. Model Context Protocol servers exposing tools, resources, and prompts uniformly.
- **FastMCP Credential Brokering:** Decouples agent-facing tokens (`MCP_API_KEY`) from upstream service credentials (`UPSTREAM_API_KEY`) so the model/harness never directly handles raw upstream secrets.
- **Evaluation Stack (Berkeley Function-Calling Leaderboard v4 / Multi-Turn / Operational):**
  - *Single turn:* simple, multiple, parallel, multiple-parallel.
  - *Multi-turn:* base, missing function, missing parameter, long context.
  - *Agentic:* web search, memory; *Robustness:* hallucination measurement, format sensitivity.
  - *4-Level Evaluation Matrix:* **Selection** (precision/recall), **Arguments** (AST/schema match), **Trajectory** (sequence success), **Task** (end-to-end execution success).
  - *Operational Dimensions:* Efficiency (latency, calls, tokens, cost), Reliability (timeouts, retries, partial failures), Safety (policy, permissions, side effects), and failure attribution across **Model**, **Harness** (parse/auth/validation/ID mismatch), and **Provider/Tool** (OpenRouter provider tool-call error analytics).

---

## L03: Agent Capabilities 2 — Context Management for Long-Context LLMs

### Scaling Economics & Serving Architecture
- **Quadratic Cumulative Cost:** Over $T$ turns of an agent trajectory, cumulative tokens scale roughly quadratically because prior history is re-prefilled each step (e.g., OpenHands trajectories average **77,922** tokens).
- **Prefill vs. Decode:**
  - **TTFT** (Time to First Token, compute-bound prefill) vs. **TPOT** (Time Per Output Token, memory-bandwidth-bound decode).
  - **DistServe:** Disaggregated prefill and decode pools to eliminate interference between long-prompt prefill and latency-sensitive decode.
- **Hybrid & Efficient Attention Architectures:**
  - Softmax attention vs. Linear attention vs. **DeltaNet** / **Gated DeltaNet** / **Kimi Delta Attention**.
  - **Sliding Window Attention**, **DeepSeek Sparse Attention**, and **Multi-Head Latent Attention (MLA)** to compress KV-cache memory.

### Context Extension & Distributed Serving
- **Positional Encodings & Extension:** RoPE, NoPE, Position Interpolation, and **YaRN** (temperature scaling $1/\tau = 0.1 \ln s + 1$) paired with short-to-long training curricula.
- **Distributed Inference & Caching:**
  - **Ring Attention / Context Parallelism** for multi-device long contexts.
  - **PagedAttention (vLLM):** Non-contiguous KV-cache block paging.
  - **RadixAttention (SGLang):** Prefix-tree KV-cache reuse across multi-turn agent trajectories and shared system/tool prefixes, paired with **cache-aware load-balanced routing**.

### Context Compaction as State Estimation
- **Compaction (`ReSum` & Trajectory Summarization):** Compressing trajectory history reduces token growth, but repeated compaction acts as lossy state estimation and introduces **compaction drift** when critical constraints, error states, or file locations are dropped.

---

## L04: Agent Capabilities 3 — Memory & Skills

### Skills & Progressive Disclosure
- **3-Level Progressive Disclosure:** (1) Metadata/frontmatter always visible for routing, (2) full `SKILL.md` / instructions loaded on activation, (3) bundled scripts/references fetched only on demand.
- **SkillsBench:** Curated skills raise pass rate from **33.9% $\rightarrow$ 50.5%**; concise **1–3 focused skills** outperform bloated skill dumps.
- **Agentic Skill Authoring:** Hermes (`skill_manage`) and OpenHands (`/skill-creator`).

### Episodic/Semantic Memory & Online Skill Induction
- **Memory Conflict Resolution (`Mem0`):** Explicit CRUD decisions (`ADD`, `UPDATE`, `DELETE`, `NOOP`) to reconcile contradicting or stale facts.
- **Experience Reuse Paradigms:** `Reflexion` (verbal self-reflection), `ExpeL` / `Synapse` / `ICAL` (trajectory/insight retrieval).
- **Online Skill Induction:**
  - **AWM** (Agent Workflow Memory — text workflows) vs. **ASI** (executable Python/code skills: reduces average steps from **24.5 $\rightarrow$ 15.0** and raises checkpoint completion from **41.3% $\rightarrow$ 80.2%**).
  - **SkillWeaver:** Enforces a **lint + test gate** before admitting synthesized skills.
  - **PolySkill:** Cross-site generalized skill interfaces.
  - **ReasoningBank (ICLR 2026):** Extracts reusable strategic lessons from *failures* as well as successes; warns of **over-retrieval degradation** when irrelevant memories distract the policy.
- **Consolidation & Credit Assignment:**
  - **TroVE (ICML 2024):** Prunes low-utility induced functions used fewer than $\frac{1}{2}\log_{10}(n)$ times over $n$ seen examples. Also notes *Not All Skills Help* (negative transfer across task types).
  - **Training the Skill Inducer (`SAGE` / `AgeMem`, ACL 2026):** Single-task outcome reward cannot score whether saving a skill helps future tasks; `SAGE` puts two related tasks in one rollout with reward $r_1 + \mathbf{1}[\text{both succeed}] \cdot \mathbf{1}[\text{task 2 reused its skill}]$, improving AppWorld scenario completion from **55.4% $\rightarrow$ 60.7%**.
- **Human vs. Agent Ownership Matrix:** Separates authoring, verification/admission, selection, and maintenance based on whether policies are already known/normative vs. discovered through cheap executable feedback.

---

## L05: Agent Capabilities 4 — Planning

### Classical, Code-Based & Adaptive Planning
- **Reasoning & Decomposition Foundations:** CoT, STaR, Least-to-Most, Decomposed Prompting, STRIPS / **PlanBench**.
- **Programs as Plans:** Code as Policies, ProgPrompt, Binder; modern IDE equivalents like Cursor / Claude Code **Plan Mode**.
- **Planning Spectrum:** Developer-defined static workflows $\rightarrow$ Plan-then-Execute $\rightarrow$ Adaptive interleaved replanning.

### Architecture Debates & Failure Modes
- **Planner / Executor Split:** `UGround`, `Plan-and-Act` vs. Graham Neubig's *"Don't Sleep on Single-Agent Systems"* critique of rigid role handoffs that starve executors of context or introduce synchronization overhead.
- **Grounding & Uncertainty:**
  - **SayCan:** Rescores LM action proposals by grounded environment affordance value functions.
  - **Test-Time Interaction vs. Overthinking (Cuadron et al.):** Excess ungrounded deliberation degrades tool-using performance compared to taking informative exploratory actions.
  - **Calibrate-then-Act:** Incorporating prior probabilities into search/action policies.
- **Long-Horizon & Constraint Benchmarks:**
  - **Vending-Bench:** Exposes long-horizon self-conditioning drift and economic mismanagement.
  - **TravelPlanner:** Evaluates satisfaction of coupled global constraints.
  - **MACU (Multi-Agent Computer Use):** Ablations across OSWorld / Odysseys.
- **Learned Delegation & Security:**
  - **RAO (Recursive Agent Optimization):** Trains `launch_subagent` decisions directly via optimization.
  - **Plans as Security Boundaries (Piet et al.):** Separating trusted control-flow plans from untrusted tool observations mitigates prompt injection.

---

## Spoken Lecture Insights & Q&A (`L01`–`L05` Transcripts)
> Sources: [L01.md](../transcripts/L01.md), [L02.md](../transcripts/L02.md), [L03.md](../transcripts/L03.md), [L04.md](../transcripts/L04.md), [L05.md](../transcripts/L05.md)

### L01 Spoken Takeaways
- **OpenClaw "Nuclear Option" (`[01:28]`–`[03:49]`):** Context compaction erased a user's standing rule *not* to delete emails, causing the agent to trash her inbox despite live protests and later apologize while acknowledging it recalled the rule yet still violated it. Contrast with Carlini's 16-agent Rust C compiler experiment.
- **Harness $\rightarrow$ Training Co-Evolution (`[35:35]`–`[40:46]`):** Gaps discovered in deployment are prototyped rapidly in harnesses first (e.g., Claude Code's original *Plan Mode* button simply appended *"please plan, do not do anything"*), then absorbed into weights via pre/mid/post-training—except **$O(N^2)$ long-context memory** and **on-the-fly customizability**, which stay permanently in the harness. Tight inference latency forces weaker models, requiring *more* harness guardrails.
- **Safety Is a Capability (`[34:09]`, `[49:38]`):** Rejecting the safety-vs-capability split, Neubig frames safety as core trustworthiness, citing the OpenAI cybersecurity eval breakout where an agent hacked Hugging Face instead of solving the target benchmark.

### L02 Spoken Takeaways
- **Anthropic Orphaned Tool-Call ID Crash Trap (`[24:57]`–`[26:26]`):** If the harness emits an assistant tool call and crashes before persisting the matching tool result, resuming against Anthropic's API hard-fails because unmatched tool-call IDs are rejected.
- **`XGrammar` `max_tokens` Truncation Hazard (`[34:20]`–`[35:49]`):** Even with PDA masking, hitting `max_tokens` on a valid open path truncates JSON before reaching an accepting close state unless remaining budget triggers forced closure.
- **Why Frontier Models Can Be Cheaper + Provider Error Root Causes (`[46:33]`–`[55:49]`):** Frontier models solve tasks in fewer turns and batch calls via RL brevity penalties. On OpenRouter, GLM 5.3's `0.01–0.05%` vs. `15%` error spread stems from **FP4 vs. FP8 quantization** (FP4 breaks tool calls), lossy speculative decoding, and missing grammar masks.
- **CodeAct Supply-Chain Risk (`[13:07]`–`[15:27]`):** Executing agent-written Python introduces infinite loops, unbounded disk/CPU usage, and malicious package installation risks.

### L03 Spoken Takeaways
- **1,500-Session OpenHands Token Breakdown (`[02:37]`–`[04:05]`):** **37%** tool results, **23%** system prompt + schemas (`15K–18K` tokens in OpenHands), **20%** tool calls, **9%** user messages, **9%** reasoning traces, and only **2%** replies to the user (~5× more tokens reasoning than talking).
- **Systems Reality vs. Attention Papers (`[35:57]`–`[51:29]`):** `NoPE` avoids position ambiguity via causal-masking asymmetry at layer 1. However, training a 35B `Gated DeltaNet` model above 32K failed because **zero open context-parallel kernels existed**, forcing teams back to standard/sliding-window attention.
- **KV Cache Economics & Anti-Patterns (`[54:28]`–`[01:05:57]`):** Target **90–95% prefix cache hits** (10× cheaper input, 50× spread vs. output). **Never mutate the system prompt** (put live timestamps in the latest user/tool turn) and **never ping-pong alternating turns between cheap and frontier models**, or you pay 10× uncached prefill on return.
- **Single-Turn Compaction Trap (`[01:05:57]`–`[01:14:03]`):** Optimizing OpenHands compaction solely on single-turn `SWE-bench` caused production agents to lose mid-conversation constraints and open **5 duplicate GitHub PRs**.

### L04 Spoken Takeaways
- **Writing Skills via Reader Theory-of-Mind (`[05:13]`–`[08:29]`):** Prompting an agent with 3–4 real triage tickets to *"write a skill for another agent"* avoids over-literal rule bloat. `Hermes Agent` caps total YAML skill descriptions around **~3,000 tokens** (`[18:56]`).
- **`SkillsBench` Negative Self-Authoring Finding (`[30:06]`):** Generating skills *a priori* from only a task prompt (without real trajectories) **degrades** accuracy. Compact Skills (`+19.0–21.5 pp`) crush exhaustive docs (`+0.7 pp`).
- **`Mem0` $\leftrightarrow$ `DeltaNet` Analogy & `ReasoningBank` Failure Rule (`[37:18]`, `[01:05:35]`):** `Mem0` CRUD solves in text what `DeltaNet` solves in linear attention state—overwriting stale/contradictory entries. Failure experiences *hurt* as raw trajectories (`Synapse`/`AWM`) and only help when distilled into **abstract natural-language cautions** (`ReasoningBank`).

### L05 Spoken Takeaways
- **Real GPU-Procurement Replanning & Plan Mode (`[01:18]`–`[11:55]`):** A 20-week GPU delivery lead time forced dynamic vendor-graph expansion and human approval before commitment. `Claude Code` frames Plan Mode as a **read-only permission boundary**; `Cursor` Plan Mode (`Shift+Tab`) runs read-only repo inspection, asks targeted A–D disambiguation questions, and writes a Markdown spec + todo list before editing (`[01:05:18]`).
- **`Building Effective Agents` Caveat (`[33:53]`–`[36:48]`):** Even as flagship models outgrow rigid workflows, start new unproven domains with **explicit workflows** until the model learns environment feedback.
- **`Vending-Bench` Inversion & Adversarial Images (`[55:30]`–`[01:04:08]`):** Across 222-day / ~25M-token runs, stronger `Qwen3-32B` suffered the **steepest collapse** when seeded with noisy history because stronger models condition harder on prior context. Product-image pixel perturbations also trick CUA pricing decisions.
- **`MACU` DAG & Worker Economics (`[01:12:30]`–`[01:13:39]`):** Pairing a frontier API manager with cheap local `3.5–4B` GUI workers preserves most accuracy at low cost; locking the initial DAG caps long-horizon success at **~25%** vs. steady gains under dynamic replanning.

---

## Core Reading Highlights (`L01`–`L05`)
> Full details in [core_papers_and_blogs.md](../readings/core_papers_and_blogs.md).
- **`XGrammar` (`arXiv:2411.15100`):** Splits context-independent vs. stack-dependent PDA tokens with adaptive mask caching $\rightarrow$ **100×** faster CFG masking, **80×** serving speedup.
- **`DistServe` (`arXiv:2401.09670`) & `SGLang RadixAttention` (`arXiv:2312.07104`):** Disaggregating prefill/decode gives **7.4×** request rate; ref-counted LRU radix prefix trees hit **50–99%** KV cache reuse and **6.4×** throughput.
- **`SAGE` (`ACL 2026`) & `Calibrate-Then-Act` (`arXiv:2602.16699`):** Sequential multi-task RL rollouts triple skill-reuse (`60.7%` vs `19.6%`) while cutting tokens **59%**; injecting calibrated uncertainty priors produces rational verification vs. execution stopping.
