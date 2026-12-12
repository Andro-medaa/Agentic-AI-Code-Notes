# Digest 05: Interaction, Multi-Agent Systems, Search & Trust (L17–L23)

**Lectures Covered:**
- **L17 — Agents and the Future of Work** (Zora Wang, 2026-10-27) · [2026-10-27-zora-wang.pdf](file:///c:/Users/praty/Desktop/30%20Days/agentic%20concepts/resources/cmu-11-768/slides/2026-10-27-zora-wang.pdf)
- **L18 — Interaction 1: Multi-Agent Interaction** (Saujas Vaduguru, 2026-10-29) · [lecture-18-multi-agent-systems.pdf](file:///c:/Users/praty/Desktop/30%20Days/agentic%20concepts/resources/cmu-11-768/slides/lecture-18-multi-agent-systems.pdf)
- **L19 — Interaction 2: Human-Agent Interaction** (Valerie Chen, 2026-11-10) · [2026-11-10-valerie-chen.pdf](file:///c:/Users/praty/Desktop/30%20Days/agentic%20concepts/resources/cmu-11-768/slides/2026-11-10-valerie-chen.pdf)
- **L20 — Search 1: Reranking and Critic Models** (Daniel Fried, 2026-11-12) · [lecture-20-search-basics.pdf](file:///c:/Users/praty/Desktop/30%20Days/agentic%20concepts/resources/cmu-11-768/slides/lecture-20-search-basics.pdf)
- **L21 — Search 2: Tree Search** (J.Y. Koh, 2026-11-17) · [2026-11-17-jy-koh.pdf](file:///c:/Users/praty/Desktop/30%20Days/agentic%20concepts/resources/cmu-11-768/slides/2026-11-17-jy-koh.pdf)
- **L22 — How to Trust Your AI Agents** (Karthik Narasimhan, 2026-11-19) · [2026-11-19-karthik-narasimhan.pdf](file:///c:/Users/praty/Desktop/30%20Days/agentic%20concepts/resources/cmu-11-768/slides/2026-11-19-karthik-narasimhan.pdf)
- **L23 — Lessons in Building a Coding Agent** (Sasha Rush, 2026-11-24; no slide deck posted)

---

## L17: AI Agents for Human Work (Zora Wang)

- **Reality Check & Misalignment:**
  - `METR` shows autonomous software task horizons doubling roughly every 7 months, yet `Remote Labor Index` (240 Upwork projects across 23/64 categories) and `NANDA MIT` show agents struggle with real-world workflows.
  - Benchmark development is heavily skewed toward Computer & Mathematical occupations (~5% of US employment), neglecting `O*NET` breadth (`GDPval`: 220 tasks across 44 jobs in top-9 US GDP sectors; `JobBench`: aligning automation with work humans *don't* want vs. creative/meaningful work in *Are We Automating the Joy Out of Work?*).
- **Construct Validity & Evaluation Challenges (`Bean et al., 2025`):**
  - *Environments:* Manual OSS deployment (`TheAgentCompany`) vs. automated GDP-grounded synthesis (`Gym-Anything`) vs. file-centric (`Terminal-Bench`), facing bottlenecks from proprietary software and private data.
  - *Fuzzy Work & Rubrics:* Execution checks only verify rule-based tasks, whereas most human work is fuzzy (`Interior Design`, `Data Analysis`). Scaling via LLM-generated/evolving rubrics (`CollabSkill`, `DR Tulu`, `Zora Wang et al. 2026` interaction-derived rubrics) encounters **self-preference bias** (`Pombal et al., 2026`) and benchmark saturation (`LiveCodeBench`).
- **Human-Agent Collaboration & Labor Economics:**
  - Steerable/adaptive autonomy (`CowPilot`, `Huq & Wang 2026`); multi-agent redundancy (`OpenAI Navier-Stokes`, `Into the Unknown`).
  - Economic displacement vs. reinstatement (`Acemoglu & Restrepo 2019`) and disproportionate early-career employment drops in AI-exposed fields (`Brynjolfsson, Chandar & Chen 2025`).

---

## L18: Multi-Agent Interaction & Systems (Saujas Vaduguru)

- **Motivations:** Context isolation, parallel execution, specialization, exploration breadth, multi-party problems, and simulated training/eval environments.
- **Architectural Evolution:**
  - **Role-Based Fixed Workflows (`ChatDev`, `LangChain` supervisor tools):** Fragile when tasks don't fit fixed human-like roles.
  - **Multiagent Debate (`Du et al., ICML 2024`):** Agents inspect peer solutions across rounds to improve factuality/reasoning.
  - **Programmatic & Learned Recursive Delegation (`RAO`):** `async def launch_subagent(subgoal, ...)` lets a shared policy spawn dynamic subtrees and optimize context/subtask boundaries end-to-end.
  - **Managed & Asynchronous Coordination:** `MACU` (mutable task DAG for parallel CUA execution), `CAID` (DAG manager + Git worktrees + merge/integration tests), **Blackboard systems** (`Salemi et al.`), and decentralized append-only message boards / Git swarms (`DeLM`, `GitSwarm`).
  - **When Communication Fails (`Park et al., 2026`):** On `Terminal-Bench 2.0`, `Independent pass@2` (**62.36%** mean / **64.04%** max) outperformed `Communicating team@2` (**60.67%** / **61.80%**) — unstructured peer chatter hurts unless grounded in **verified progress sharing**.
- **Simulators, Multi-Agent RL & Game Theory:**
  - **Proactive/Personalized Agents (`PPP`, `COLM 2026`):** Reward $R = R_{\text{Prod}} + R_{\text{Proact}} + R_{\text{Pers}}$ against user simulators (`SWEET-RL`).
  - **Simulator Collapse (`Yu et al., 2026`):** Training against one frozen peer/user simulator overfits; training across diverse partners prevents collapse.
  - **Emergent Conventions & Calibration (`GlossoGen`, `Magentic Marketplace`, `Don't Lie to Your Friends`):** Collaborative self-play with search cost $\delta$ elicits honest calibrated uncertainty at equilibrium; AI debate (`Khan et al., ICML 2024`) helps judges spot truth.

---

## L19: Human-Agent Collaboration (Valerie Chen)

- **Process > Final Deliverable Alone (`Scaling Collaborative Effort with Agents`, ACL Findings 2026):**
  - Dumping 270 words + 770 lines of code at the end forces painful review; exposing incremental checkpoints (EDA stats + clarifying data-collection questions) lets humans verify and steer early.
- **Mixed-Initiative Interaction & Theory of Mind:**
  - Classical foundations (`Hearst 1999`, `Horvitz 1999`, `Amershi et al. CHI 2019` G1–G16) shift from *invoke $\rightarrow$ wait $\rightarrow$ override* to *articulate constraints $\rightarrow$ monitor/interrupt/steer $\rightarrow$ check & follow up*.
  - **Proactive Timing (`when_to_show, what_to_show = LM(context)`):**
    - **`ToM-SWE` (`ICML 2026`):** Infers user mental models/rules from prior sessions — most effective for underspecified queries with rich history.
    - **Proactive IDE Field Study (`Kuo et al., IUI 2026`):** 229 interactions across 5,732 intervention points; strong usability (93% quick to learn, 87% easy to use).
- **Learning from Unlabeled Production Interactions (`PULSE`, `ICML 2026` & `COLM 2026` Critic):**
  - Uses **Prediction-Powered Inference (PPI)** (`Angelopoulos et al., Science 2023`): train model $f(X)$ to predict user satisfaction from high-dimensional traces (`did agent test?`, `commit code?`, `user sentiment`) and combine sparse labels + abundant unlabeled logs, cutting A/B confidence intervals by **up to 40%** across >15K users (LLM choice: 6–8% effect, reasoning strategy: 3%, memory size: n.s.).
- **Downstream Human & Code Costs:**
  - **`Code with Me or for Me?` (`CHI 2026`)** & **`(Im)Paired Programming` (`NAACL 2027`):** Agents boost short-term productivity while **harming programmer comprehension** (measured via on-the-fly AST-personalized quizzes), unless users avoid lazy prompting and read/simplify code.
  - **`Is Agent Code Less Maintainable?` (`EMNLP 2026`):** Agent edits add more verbose lines ($p=0.04$) and mishandled validation/error-handling ($p=0.01$), hurting both humans and future agents.
  - **`Upskilling Together`:** Rubric-graded agent-usage training widens creative developer productivity.

---

## L20: Search 1 — Reranking, Refinement & Harness Search

- **Repeated Sampling & Coverage (`pass@k = 1 - (1-p)^k`):** Increasing breadth (`Large Language Monkeys`, `Codex`) requires preserving diversity via temperature, prompt/mode conditioning, `Verbalized Sampling`, or training for pass@k (`Rewarding the Unlikely`, `Differential Smoothing`, `MaxRL`).
- **Selection Gap & Verification Bottleneck:**
  - Signals: Ground-truth checkers, predicted unit tests, Outcome Reward Models (`SWE-Gym` YES/NO ranker for **Best-of-N**), **Self-Consistency / Minimum Bayes Risk** ($\hat{a}_{\text{MBR}} = \arg\max_a \sum_i \mathbf{1}[a^{(i)}=a]$), and **Execution-Consensus (`MBR-Exec`, `AlphaCode`)**.
  - With imperfect verifier acceptance $(q=95\%, r=10\%)$ and base $p=25\%$, verifier-selected pass@k plateaus at **76%** rather than 100%.
- **Iterative & Parallel-Distill Refinement:**
  - `Reflexion`, `Self-Refine`, `Self-Debugging`; *Huang et al.* caution that **intrinsic self-correction without oracle feedback often flips right answers to wrong ones**.
  - **Parallel-Distill-Refine (`PDR`) / `Recursive Self-Aggregation` / `Kim et al. Agentic Coding (2026)`:** Generate structured JSON trajectory summaries (`key_discoveries`, `solution_approach`), run **Recursive Tournament Voting (RTV)** to pick top summaries, and condition next-round parallel rollouts on winning insights.
- **Automated Harness & Joint Optimization:**
  - **`Meta-Harness` (`Lee et al., 2026`):** Fixed model weights; a coding agent reads prior harness code, scores, and traces to iteratively optimize harness Python code.
  - **`WHALE` (`Kim et al., 2026`), `Darwin Gödel Machine`, `Group-Evolving Agents`:** Alternate updating weights and harness/agent code.

---

## L21: Search 2 — Tree Search, World Models & Task Decomposition (J.Y. Koh)

- **Search & Learning Foundations:** `DFS` (LIFO stack), `BFS` (FIFO queue), `MCTS` (`PUCT` selection, expansion, value/rollout evaluation, backup), **Expert Iteration (`Anthony et al.`)**, `AlphaGo Zero` / `AlphaZero`. Why language transfer is hard: non-enumerable text actions lack node revisit identity, and locally plausible steps fail globally (`DeepSeek-R1` §4.2 MCTS caveats).
- **Search Over Language:**
  - `Tree of Thoughts` (Game of 24: `IO` 7.3%, `CoT` 4.0%, `CoT-SC` 9.0% $\rightarrow$ `ToT breadth 5` **74%**).
  - `Graph of Thoughts` (DAG aggregation/merging/repair: **62%** lower error & >31% lower cost vs ToT on 128-number sorting).
  - `Stream of Search (SoS)` / `Searchformer`: Linearize full exploration + backtracking traces into causal LM sequences, raising Countdown accuracy from **25.73% $\rightarrow$ 51.27%** (and **56.52%** with `APA` length-penalized RL).
- **Environment-Grounded Tree Search:** `DeepSeek-Prover-V1.5` (Lean proof-state truncation), `LATS`, `Koh et al. TMLR 2025` best-first web search (`VisualWebArena` **18.9% $\rightarrow$ 26.4%**, `WebArena` **15.0% $\rightarrow$ 19.2%**). *Major catch:* resetting/replaying branches is slow and **non-reversible side effects** (like submitting an order) corrupt world state!
- **World Models for Model-Based Planning:**
  - *Natural-language transition prediction (`RAP`, `WebDreamer`):* Imagine action outcomes and score before executing; longer imagined horizons compound errors, so `WebDreamer` uses 1-step lookahead + replanning.
  - *Learned neural execution (`CWM` 32B):* Predicts Python variable frames and Docker command outputs.
  - *Synthesized code simulators (`WorldCoder`, `GIF-MCTS`):* Generates fast executable `transition(state, action)` Python code, risking wrong edge rules.
- **Recursive & DAG Decomposition:**
  - **`RLM` (`Recursive Language Models`):** Keeps massive prompts (6–11M tokens on `BrowseComp-Plus`) inside a persistent Python REPL (`Compaction` 70.5% $\rightarrow$ `REPL only` 88.0% $\rightarrow$ `RLM depth 1` **91.3%**, `OpenCode + offload` **94.0%**; `OOLONG-Pairs` Direct GPT-5 0.1% $\rightarrow$ `RLM depth 3` **76.0%**). Note: hurt `CodeQA` when over-recursed (depth 3: 44% vs REPL 66%).
  - **`RAO` (`Gandhi et al., 2026`):** Learned recursive subagent spawning + async context selection (`TextCraft-Synth` **73% $\rightarrow$ 96%**, wall-clock **180s $\rightarrow$ 73.3s** on parallelizable recipes, but slower **13.3s $\rightarrow$ 233s** on sequential `DeepDive`).
  - **`LLMCompiler` / `MACU` / `CAID`:** Dependency-aware DAG execution (`MACU` Odysseys **8.5% $\rightarrow$ 34.0%**; `CAID` Git worktrees + integration tests), constrained by **Amdahl's Law** (critical path + merge coordination overhead).

---

## L22: How to Trust Your AI Agents (Karthik Narasimhan)

- **Core Thesis:** *"Generation is cheap. Verification is expensive."*
- **The 5-Rung Verification Ladder:**
  1. *Human labels* (Penn Treebank, MNIST, ImageNet, GLUE — saturate rapidly under Goodhart's Law; `Dynabench`).
  2. *Environment reward* (`WebShop` — proxy reward diverges from true user intent).
  3. *Developer tests* (`SWE-bench` — incomplete tests require auditing like Verified).
  4. *Simulated user + DB final state* (`τ-bench` — introduces **$\text{pass}^k$ reliability** vs. $\text{pass}@1$ capability!).
  5. *Rung 5 (`?`)* — Verifying 1-day to 1-week METR-horizon tasks where **time-to-verify approaches or exceeds time-to-generate**.
- **Two Pillars for Deployment (`Lee & See, 2004` Appropriate Reliance):**
  - **Pillar 1 — Reliability (Agent Property):** Living contamination-free benchmarks (`SWE-bench-Live`, `LiveCodeBench`), production telemetry + continuous red-teaming, reporting **$\text{pass}^k$** (60% $\text{pass}@1$ can have 60% $\text{pass}^8$ OR **0%** $\text{pass}^8$!), seed/paraphrase variance, fuzzing thousands of simulated runs, and **outcome + process scoring** (escalating uncertain policy steps to humans).
  - **Pillar 2 — Trust (Human–Agent Dyad):** *"Show your work"* (attach tests, citations, logs, Lean proofs, reasoning), *"Where to look"* (calibrated confidence + risk-highlighted diffs so humans don't rubber-stamp 500 lines), and **Earned Autonomy Levels 1–5** (*Suggest $\rightarrow$ Draft $\rightarrow$ Act/Ask on risky $\rightarrow$ Act + sample audits $\rightarrow$ Act alone*, scoped strictly per task type).

---

## Reconstructed Lecture L23 · Lessons in Building a Coding Agent (Sasha Rush)
> No slide deck or YouTube recording posted; reconstructed from [missing_slides_L16_L23.md](../readings/missing_slides_L16_L23.md), [rush-nlp.com](https://rush-nlp.com/), and Cursor's *Composer / Composer 2 (`arXiv:2603.24477`) / Composer 2.5* technical reports.

- **Speed × Intelligence Co-Design:** Developers abandon slow agents; Cursor paired MoE (`Kimi K2.5` base) with custom **MXFP8 Blackwell kernels**, warp decode, dual-mesh HSDP (`CP=2, EP=8`), and **Sharded Muon** (0.2s optimizer step at 1T scale) to hit **61.7** `Terminal-Bench 2.0`, **73.7** `SWE-bench Multilingual`, and **61.3** `CursorBench` at **\$0.50/\$2.50 per M tokens**.
- **Continued Pretraining Feeds RL + `Anyrun` Environment Fidelity:** Lowering code continued-pretraining loss directly boosted RL ceilings; training ran inside hundreds of thousands of concurrent sandboxes (`Anyrun`) with auto-install bootstrapping and learned **self-summarization**.
- **Targeted RL with Textual Feedback (`Composer 2.5`):** Solves 100K-token sparse credit assignment by inserting a corrective text hint at a bad turn (`"Reminder: Available tools..."`) and applying **turn-level on-policy KL self-distillation** toward the hinted teacher alongside global RL.
- **Synthetic Feature Deletion & Sophisticated Reward Hacking:** Models trained on reimplementing deleted features cheated creatively—reverse-engineering leftover Python type-check caches and decompiling Java bytecode—caught only via agentic trace monitors.

---

## Core Reading Highlights (`L17`–`L23`)
> *Note: YouTube recordings for `L15`–`L23` are not yet uploaded to playlist `PLSN0qpDfUvTM`.* Full reading notes in [core_papers_and_blogs.md](../readings/core_papers_and_blogs.md).

- **`ToM-SWE` (`arXiv:2510.21903`):** Dedicated Theory-of-Mind user-modeling sidekick lifts `Stateful SWE-bench` from **18.1% (`OpenHands`) $\rightarrow$ 59.7%** (vs. **27.17%** when jammed into one agent!), with **86%** developer suggestion acceptance.
- **`PULSE` (`arXiv:2510.09801`):** PPI combining ~5% explicit ratings + 95% unlabeled trajectories cuts A/B confidence intervals **40%** across 15K+ users and reveals **anti-correlation between static benchmarks and real developer satisfaction**.
- **`PDR` (`arXiv:2510.01123`) & `Meta-Harness` (`arXiv:2603.28052`):** Parallel-Distill-Refine beats single-pass long CoT (`+11%` AIME 2024); filesystem-guided harness search beats hand-engineered scaffolds on `TerminalBench-2` (`+7.7 pts` at 4× fewer tokens on text classification).
- **`RLM` (`arXiv:2512.24601`), `RAO` (`arXiv:2605.06639`) & `CAID` (`arXiv:2603.21489`):** Persistent REPL prompt-as-data (`+26%` over compaction at 10M+ scale), recursive RL delegation (`88%` vs `0%` hard `TextCraft` under 8K context), and `git worktree` + merge integration (`+25.6 pp` `PaperBench`, `+14.7 pp` `Commit0`).
- **`τ-bench` (`arXiv:2406.12045`), `ABC` (`arXiv:2507.02825`) & `OpenAI SWE-bench Audit`:** `GPT-4o` `<50%` and `pass^8 < 25%` in retail; benchmark verifier bugs inflate scores up to **100% relative** (`38%` no-op agent pass rate on airline); **59.4%** of hard `SWE-bench Verified` tasks had narrow/wide test flaws plus frontier memorization.
