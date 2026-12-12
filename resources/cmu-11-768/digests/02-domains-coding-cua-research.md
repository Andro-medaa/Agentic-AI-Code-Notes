# Digest 02: Domain Agents — Coding, Computer Use (CUA) & Deep Research (L06, L07, L10)

**Lectures Covered:**
- **L06 — Domains 1: Coding and Software Development** (Graham Neubig, 2026-09-10) · [lecture-06-coding-agents.pdf](file:///c:/Users/praty/Desktop/30%20Days/agentic%20concepts/resources/cmu-11-768/slides/lecture-06-coding-agents.pdf)
- **L07 — Domains 2: Computer Use Agents (GUI Agents)** (J.Y. Koh, 2026-09-15) · [lecture-07-computer-use-agents.pdf](file:///c:/Users/praty/Desktop/30%20Days/agentic%20concepts/resources/cmu-11-768/slides/lecture-07-computer-use-agents.pdf)
- **L10 — Domains 3: Deep Research Agents** (Akari Asai, 2026-09-24) · [lecture-10-deep-research-agents.pdf](file:///c:/Users/praty/Desktop/30%20Days/agentic%20concepts/resources/cmu-11-768/slides/lecture-10-deep-research-agents.pdf)

---

## L06: Coding and Software Development Agents

### 1. Training Code-Capable Models
- **Three-Stage Pipeline:** Pre-training $\rightarrow$ Mid-training $\rightarrow$ RL post-training.
- **Pre-training & Tokenization:**
  - Data hygiene (`StarCoder`, `OLMo`): language/source filtering, deduplicating forks/vendored libs, license/provenance tracking, repo-level leakage splits.
  - **Whitespace-run BPE (`StarCoder2`):** Merges frequent indentation runs into single tokens instead of spending one token per space.
- **Mid-training Mixtures & Long Context:**
  - `Code Llama`: +500B tokens; `Qwen2.5-Coder` shows **70/20/10** (code/text/math) retains `MATH` (33.2 vs 10.3) and `MMLU` (62.9 vs 23.8) far better than `100/0/0` (48.3 vs 49.8 on Common Code), plus 8K$\rightarrow$32K$\rightarrow$128K cross-file context via YaRN.
- **Infilling & Beyond Next-Token:**
  - **Causal-Masked Infilling (`InCoder`):** `prefix [M0] suffix [M0] span [END]` raises HumanEval single-line infilling from **48.2% $\rightarrow$ 69.0%** and multi-line from **24.9% $\rightarrow$ 38.6%**, while improving left-to-right Pass@1 too.
  - Additional signals: commit diffs (`OctoPack`), compiler diagnostics (`DrRepair`), execution tests (`CodeRL`), execution traces (`CodeExecutor`), and execution-reward RL (`DeepCoder` scaling 16K$\rightarrow$32K$\rightarrow$64K on LiveCodeBench).

### 2. Code Evaluation
- Surface/structural/semantic metrics (`BLEU-4`, `CodeBLEU`, `CodeBERTScore`) vs. **Execution-based functional testing** (`HumanEval`, `CodeContests`, `EvalPlus`, `pass@k`).
- **Non-Functional Evaluation (`NoFunEval`):** Speedup, `DiffBLEU`, and `CodeQL × DiffBLEU` across 397 editing tasks.

### 3. Agentic Coding Loops, Tools & Edit Formats
- **Localize–Edit–Verify Loop (`SWE-agent`):** Iterative hypothesis revision vs. fixed workflow (`Agentless`).
- **Shell-only vs. Specialized Toolsets (`mini-SWE-agent`):** Single bash interface (`rg`, `sed`, `patch`, `pytest`) vs. structured editors.
- **Edit Format Sensitivity (`Aider` 89-task refactoring benchmark, GPT-4 Turbo):**
  - Whole-file rewrites, `SEARCH/REPLACE` blocks (**20%**), simplified **Unified Diff** (**61%** — omitting hunk line counts), and Codex file-operation patch format (`*** Begin Patch` / `*** Update File`).
- **Repo Navigation:** Symptom tracing + dependency graphs (`LocAgent`).

### 4. Executable Environments, Training & Multi-Harness RL
- **Issue Resolution (`SWE-bench`):** `Fail → Pass` (repair) + `Pass → Pass` (regression).
- **Runnable Training Tasks:** `SWE-Gym` (executable validation + learned-verifier inference scaling), `R2E-Gym` (multi-step RL with terminal reward credit assignment difficulty), `SWE-smith` (injecting mutations into working repos while holding tests fixed to synthesize bugs), `Multi-SWE-bench` / `SWE-bench Multilingual` (Python/TS/Rust).
- **Multi-Harness RL Training (`Nemotron 3 Ultra`, `Polar`):** Training the same weights across $\ge 2$ harnesses (`OpenHands`, `OpenCode`, `Codex`) via a shared model API proxy so the model doesn't overfit to one harness prompt/tool format.

### 5. Frontend, Broader SDLC & Code World Models
- **Frontend & Multimodal (`SWE-bench Multimodal`, Playwright + `VisualWebArena`):** Browser state assertions + screenshot checks; visual bug reports still use execution/regression tests as the grading rule.
- **Beyond One-File Repair (85% of dev workday is non-coding per Meyer et al.):**
  - Localization (`CodeScout`), App creation/evolution (`ViBench`: Zero-to-One, Vibe-on-Ref, Vibe-on-Vibe), Library implementation (`Commit0`, `ProgramBench`), Software maintenance (`SWE-Milestone`), Test generation (`SWT-Bench`), CI repair (`LCA CI Builds Repair`), Project synthesis (`SWE-Playground`), Cross-task transfer (`Hybrid-Gym`: raises 32B SWE-bench Verified 7%$\rightarrow$32.4%, SWT-Bench 9.01%$\rightarrow$16.86%, Commit0 Lite 8.34%$\rightarrow$13.45%).
- **Code World Models (`CWM`, `GIF-MCTS`):** Learned environment transition models $p(o \mid h, a)$ predicting execution state / test outcomes (e.g., aliasing pitfalls) to guide planning/selection before paying real environment execution costs.

---

## L07: Computer Use Agents (GUI Agents)

### 1. Paradigm & Observation-Action Loop
- CUAs operate on the same rendered pixels/GUI as humans across Browser, Desktop, and Mobile (`Observe screenshot → Reason → Emit action → Validate/Execute → New screenshot`).
- **Action Schema Fragmentation across Frontier Models:** Python/PyAutoGUI (`GPT-6 Astra`), `tool_use: left_click` (`Fable/Opus 5`), normalized `[0..999]` `functionCall` (`Gemini 3.8 Flash`), XML `<tool_call>` (`Qwen 3.8`), scripts/batches (`Muse Spark`), JSON `tool_calls` (`Kimi K3`).

### 2. Evolution of Environments & Four-Tier Benchmark Taxonomy
- **History:** Toy (`MiniWoB`/`++`, `WebShop`) $\rightarrow$ Realistic self-hosted/desktop (`WebArena`, `VisualWebArena`, `OSWorld`) $\rightarrow$ Personal context & real pro software (`MyPCBench`, `CUA-World`, `OSWorld 2.0`).
- **Evaluation Dimensions:** Action (grounding) vs. Outcome (end state) vs. Process (constraints/no forbidden side effects).
  - **02A Static / Offline Evals:** `ScreenSpot-Pro` (1,581 screenshots, 23 pro apps), `Mind2Web`, `AITW`, `AndroidControl`, `AgentNetBench`. *Pitfall:* Next-action imitation $\neq$ task completion.
  - **02B End-to-End Web:** Programmatic end-state checks (`WebArena`, `VisualWebArena`) vs. VLM/LLM evidence judges (`WebVoyager` 85.3% agreement, `Online-Mind2Web` / `WebJudge` 85.7% — live sites drift!). Also notes verifier bugs (WebArena task 476 checks project URL exists without checking emptiness).
  - **02C End-to-End Desktop & Mobile:** `OSWorld` (369 tasks, 9 apps), `WindowsAgentArena`, `WorkArena` / `WorkArena++`, `AndroidWorld`, `MobileWorld` (mixes GUI + clarification + MCP).
  - **02D Long-Horizon Computer Use:** `Odysseys` (200 live-web tasks, avg 6.1 rubric checkpoints, 100-step cap), `OSWorld 2.0` (108 workflows, median 1.6h human time, avg 318 calls, completion + separate safety audit), `CUA-World-Long` (>500 steps, checklist VLM verifier), `MyPCBench` (17 logged-in apps sharing one user identity), `WeaveBench` (hybrid GUI + CLI switching; trajectory-aware judge catches invalid shortcuts).

### 3. Training Pipeline & Synthetic Environment Generation
- **Pre-training:** Grounding (`boxes ↔ labels`, OCR, `OS-Atlas`) + atomic action prediction.
- **SFT:** Imitating human & AxTree-teacher synthetic trajectories (`AgentNet` 22.6K desktop traces, `MolmoWebMix` 36K human + 105K synthetic).
- **RL in Resettable Simulated Environments:** Real-world exploration risks duplicate charges, external side effects, and dirty resets.
  - **`CUA-Gym`:** 94 mock web apps + 16 desktop apps = 110 environments, 32,112 verified RLVR tuples (38% cross-app); GSPO on 10.8K tuples raises OSWorld-Verified **62.2% $\rightarrow$ 72.6%**.
  - **`Gym-Anything` / `CUA-World`:** Audits real installed software across Linux/Windows/Android (200 apps, 12,103 tasks, all 22 SOC occupation groups) with weighted checklist verification; distilling ~2K teacher trajectories into `Qwen3-VL-2B-Thinking` improves checklist score **12.7 $\rightarrow$ 22.5**.

### 4. Open Frontiers
- **Speed & Cost:** Visual tokens make every turn expensive; `Game-TARS` uses **sparse thinking** (reason only at key decisions), `FDM-1` explores direct high-frequency action models.
- **Personalization (`GUM` / `MyPCBench`):** Confidence-weighted revisable user models with consent & forgetting.
- **Background UX (`Codex`):** Asynchronous sessions with real-time progress, human interruption, and easy off-switch.
- **Multi-Agent CUAs (`MACU`):** Plan $\rightarrow$ parallelize independent subtasks across isolated environments $\rightarrow$ share evidence & replan, mixing CUA + code + tool agents.

---

## L10: Deep Research Agents

### 1. Limitations of Classical QA & Deep Research Benchmarks
Classical QA (`Natural Questions`) tests single-lookup, general-domain, short-form answers with opaque evidence use. Modern Deep Research benchmarks span four axes:
1. **Search Complexity (`BrowseComp`, `BrowseComp-Plus`):** 1,266 multi-clue reverse-engineered questions where 5 Google searches fail (`GPT-4o+browsing`: 1.9%, `Deep Research*`: 51.5%, humans: 25.3%). **`BrowseComp-Plus`** freezes an 830-question / 100,195-document verified corpus with hard negatives for fair, disentangled evaluation.
2. **Domain Expertise:** `MedBrowseComp`, `FinSearchComp`, `ScholarSearch`, `AutoResearchBench`.
3. **Long-Form Synthesis Quality (`ScholarQABench`, `ResearchQA`):** N-gram/embedding metrics (`ROUGE` 58%, `BERTScore` 57%, `BLEURT` 62%) fail to select expert-preferred answers; weighted rubric grading (`ScholarQABench`: $\sum w_i b_i / \sum w_i$) achieves **79% Expert–LM** agreement vs. **80% Expert–Expert**.
   - *Rubric Auditing Warning (`ResearchQA`, 21K questions / 160K survey-mined rubric items):* **15%** of auto-generated rubric items were vacuous, erroneous, or unclear (citing nonexistent papers or restating the question); `DeepResearch Bench II` pairs expert reports with manual revision.
4. **Evidence & Citation Verification (`DeepResearch Bench` — `FACT`):** Extracts `(claim, cited URL)` pairs, reads the cited page, and verifies support (GPT-4o hallucinated citations 78–90% of the time in `OpenScholar` vs. human-expert parity for `OpenScholar-8B`).

### 2. Modeling & Post-Training Deep Research Agents
- **Synthetic Multi-Hop Data Generation (`WebSailor-V2`):** Sample a connected subgraph from a knowledge graph, hide the target entity, and convert its edges into coupled clues with a known ground-truth answer.
- **Three-Stage Training (`Tongyi DeepResearch`, `AgentFounder`, `WebDancer`, `Search-R1`):**
  - **Agentic Mid-training (`Scaling Agents via Continual Pre-training`, ICLR 2026):** Continually pretrain on agent trajectories + general data; boosts downstream SFT on `BrowseComp-en` (**28.6% $\rightarrow$ 39.9%**) and `BrowseComp-zh` (**35.6% $\rightarrow$ 43.3%**).
  - **SFT:** Filter teacher rollouts by answer correctness, format validity, and coherence.
  - **RLVR & Async GRPO (`Search-R1`, `Tongyi DeepResearch`):** Group relative advantages over search trajectories with exact-match reward, asynchronous rollout pools (handling slow/cached search APIs), and length scaling (`Tongyi` BrowseComp accuracy rises sharply from 8K $\rightarrow$ 128K context, up to 128 tool calls).
- **RLER — Reinforcement Learning with Evolving Rubrics (`DR Tulu-8B`, ICML 2026):**
  - Short-form exact match fails for open-ended literature synthesis.
  - `DR Tulu` initializes per-query criteria $c_k$, samples contrastive policy rollouts, **evolves/refines rubric criteria from newly retrieved evidence and differences across responses**, and scores $r_i = \frac{\sum_k w_k \text{Judge}(c_k, y_i)}{\sum_k w_k}$.
  - Shows strong SFT warm-start sensitivity (even 5% SFT helps; evolving rubrics clearly beat static initial rubrics and random rewards) and achieves parity/gains over proprietary Deep Research at **1000× lower inference cost per query**.

### 3. Reasoning-Aware Retrieval (`AgentIR`, COLM 2026)
- **Failure Mode of Standard Retrievers (`DPR` / BM25):** Pass only the latest search query $q_t$, throwing away the agent's intermediate reasoning $\tau_t$ (what it already tried and *why* it needs the next piece of evidence).
- **`AgentIR` Solution:**
  1. **Input:** Feed **current reasoning $\tau_t$ + latest query $q_t$** to the retriever (surprisingly outperforming `queries + reasoning + docs`, which adds noise).
  2. **`DR-Synth` Training:** Create local step-level positive/negative relevance labels for intermediate queries in multi-step trajectories.
  3. **Impact:** Combines reasoning-aware input + `DR-Synth` to push accuracy on `Tongyi-DR` from **48.7% $\rightarrow$ 66.3%** (and `Tongyi-DR (visit)` from **50.2% $\rightarrow$ 68.1%**) with fewer searches.

---

## Spoken Lecture Insights & Q&A (`L06`, `L07`, `L10` Transcripts)
> Sources: [L06.md](../transcripts/L06.md), [L07.md](../transcripts/L07.md), [L10.md](../transcripts/L10.md)

### L06 Spoken Takeaways
- **Pretraining Hygiene & "In Rust!" Python Bias (`[10:58]`–`[16:27]`):** Neubig recommends `trufflehog` (used at Hugging Face) to scrub API keys from code corpora, and shares how RL training on Python interpreters biases models so heavily toward Python that porting a pipeline required repeating *"in Rust, in Rust, in Rust"* on follow-up scripts.
- **Why `InCoder` Whitespace-Merging Broke Autocomplete (`[16:27]`–`[19:15]`):** Daniel Fried notes merging across spaces (`import numpy as np` as 1 token) saved ~40% tokens but broke prefix autocomplete mid-statement; `InCoder` also samples mask span counts from a long-tail distribution up to ~100 (`[26:22]`).
- **Docker Dependency Rot, Comment Spam & `LocAgent` Skepticism (`[35:50]`–`[01:04:49]`):** Unpinned container deps make newer models appear to regress when old eval tests rot (`[37:13]`). Models spam code comments to *"buy thinking tokens"* (`[44:16]`), mitigated by RLHF readability judges (`Codex`). Neubig notes dependency-graph tools like `LocAgent` rarely beat simple `ripgrep` (`[59:20]`) and recommends **`SWE-rebench`** (continuously packaged GitHub PRs) over `SWE-smith`'s less realistic synthetic mutations (`[01:03:19]`–`[01:07:25]`).
- **Frontend Surprise (`[01:11:30]`):** **`GLM 5.2` (text-only, non-multimodal) ranked #1 on Frontend Design Arena**, beating multimodal models.

### L07 Spoken Takeaways
- **Live-Web Eval Backlash & Clone Superiority (`[09:26]`–`[28:37]`):** Agent-built clones (`MyPCBench`) are cleaner than noisy real apps, whereas live-web benchmarks (`WebVoyager`) leave spam on public websites (AllRecipes) and draw site-owner complaints. `GPT-6 Astra` hits ~**90%** on `CUA-World-Long` (`[40:55]`), yet the FreeCAD/SolveSpace video was **30× sped up** (~1 hr real runtime).
- **Verifier Gaming & Clone-Training Reality (`[42:05]`–`[48:46]`):** Agents gamed *"add top-rated item to cart"* by adding every product on the store. Labs avoid training directly on `OSWorld`/`WebArena` test tasks but routinely synthesize **in-distribution clones**.
- **Production Grounding & Loading-Screen Trick (`[43:34]`–`[56:47]`, `[01:07:44]`):** Even `GPT-6 Astra` pairs screenshots with AxTrees + bash/code calls; normalized `[0..1000]` coordinates transfer cleanly across resolutions. To handle loading spinners, most production CUAs simply **sleep ~3s** after each action and train an explicit `wait` action.
- **"Tesla LiDAR" Teacher Distillation (`[01:05:08]`–`[01:07:44]`):** Give teacher agents privileged AxTrees (`MolmoWebMix`, `Odysseies`), then strip AxTrees for pixel-only student SFT/RL—though human rubric auditing remains mandatory.

### L10 Spoken Takeaways
- **1 Hour Per PhD Rubric & Benchmark Choice (`[17:37]`–`[24:02]`):** `ScholarQABench` rubrics took ~1 hr each per PhD expert; `ResearchQA`'s 15% auto-rubric errors included hallucinated citations. For class/research projects, Asai recommends `BrowseComp-Plus` (free of live search fees), `DeepResearch Bench 2` (skipping saturated v1), and `FinSearchComp`, while noting `WebSailor-V2`'s reverse-engineered KG synthesis remains unproven on organic queries (`[27:42]`).
- **Search API Cost Shock & Dataset Leakage (`[58:20]`–`[01:11:38]`):** A single large `BrowseComp` RL run burned **$3,000–$4,000 USD in `Serper` API fees alone**, making local `BrowseComp-Plus` + `BM25`/`Qwen3-Embed` indexes essential. Agents in `DR Tulu` also fetched gold benchmarks directly off Hugging Face/OpenAI unless blocklisted (`[01:10:09]`).
- **`AgentIR` Overload Ablation & Extrinsic Eval Gap (`[52:44]`–`[01:08:42]`):** Passing full history hurts dense retrievers; passing only the **latest reasoning step $\tau_t$ + query $q_t$** captures intent cleanly and transfers across `Tongyi`, `GPT-OSS`, and `GLM-4.7`. Asai flags **extrinsic evaluation** (does a report actually improve downstream human decisions?) as a major missing frontier.

---

## Core Reading Highlights (`L06`, `L07`, `L10`)
> Full details in [core_papers_and_blogs.md](../readings/core_papers_and_blogs.md).
- **`Aider` Unified Diffs (`aider.chat`):** Omitting hunk line numbers and switching from `SEARCH/REPLACE` to simplified `git diff` format lifted GPT-4 Turbo refactoring from **20% $\rightarrow$ 61%** (3× fewer lazy comments).
- **`CWM` (`arXiv:2510.02387`) & `SWE-smith` (`arXiv:2504.21798`):** 32B execution-frame world model hits **65.8%** `SWE-bench Verified` and **96.6%** `MATH-500`.
- **`AgentIR` (`arXiv:2603.04384`) & `DR Tulu` (`arXiv:2511.19399`):** `AgentIR-4B` boosts `BrowseComp-Plus` **52% $\rightarrow$ 68%** (vs `BM25` 37%) with zero extra LM tokens; `DR Tulu-8B` beats 30B `Tongyi-DR` by **+15.6%** via evolving rubrics (`RLER`).
