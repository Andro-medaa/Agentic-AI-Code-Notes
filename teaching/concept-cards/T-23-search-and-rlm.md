# Concept Card: T-23 · Test-Time Search, Tournament Voting (`PDR`) & `RLM` Context Offloading

## 🧠 The One-Line Idea
Instead of trusting a **single expensive rollout** over a bloated context window, scale test-time compute by **voting on executable outcomes (`MBR-Exec`)**, **refining summaries across parallel branches (`PDR` + Recursive Tournament Voting)**, **simulating 1-step lookahead (`WebDreamer`)** before irreversible actions, and **keeping massive inputs out of context in a Python REPL (`RLM`)**.

## 🌍 Real-World Analogy
Think of **four detectives investigating a 10,000-page financial ledger**:
- **Single-Shot CoT + Naive Compaction** is one detective trying to skim all 10,000 pages into a tiny notepad summary from page 1—forgetting exact invoice IDs by page 8,000 and taking one guess.
- **`RLM` (Recursive Language Models)** keeps the 10,000-page ledger in a locked filing room (`repl_env` string) and lets the detective send quick Python scripts (`grep`, regex, slices) to pull *only* the matching receipts onto their desk before making recursive sub-calls on suspicious chunks.
- **`MBR-Exec` & `PDR` Tournament Voting** dispatch 4 detectives in parallel (`breadth`), run their proposed audit scripts on sample data (`execution consensus`), pair them in head-to-head brackets to merge their best leads, and only commit after a dry-run **1-step simulation** confirms no irreversible wire transfer triggers by mistake.

## 🤔 Why Does This Matter in AI Agents?
1. **Coverage $\ne$ Selection (`pass@k` vs. Greedy):** Raising sampling breadth ($k$ attempts) sharply boosts $1 - (1-p)^k$, yet majority text voting fails when different valid programs share outputs—**`MBR-Exec`** clusters candidates by *executed return value / test results*.
2. **Parallel-Distill-Refine (`PDR`) & Recursive Tournament Voting (`RTV`):** Summarizing trajectories into structured discoveries and voting pairwise in small tournament brackets beats noisy full-list ranking and beats single long-CoT traces at matched sequential latency.
3. **`RLM` Beats Lossy Compaction:** Repeated LLM summarization (`ReSum`) drifts when exact strings/numbers are dropped; keeping the full prompt as a Python REPL variable lets the model inspect, slice, loop, and dispatch recursive `sub_lm(snippet)` calls cleanly (`91–94%` vs `70.5%` compaction on `BrowseComp-Plus`).
4. **World-Model 1-Step Lookahead (`WebDreamer`):** Executing tree-search branches directly on live APIs/web apps causes irreversible mutations (duplicate orders, emails sent); imagining the next state score (`score(o_hat)` before committing) cuts risk and runs 4–5× faster than live backtracking.

## 👀 What It Looks Like in Code (10 lines max)
```python
# 1) RLM: Keep 200KB corpus in Python REPL namespace instead of LLM messages
ns = {"CORPUS": huge_200kb_logs, "sub_lm": lambda snippet, q: llm.invoke(f"{q}\n{snippet}").content}
exec(agent_python_script, {}, ns)  # filters/slices exact lines -> zero compaction loss!

# 2) MBR-Exec: Run k candidate patches/functions and pick the output cluster with highest consensus
results = [safe_exec(cand, test_inputs) for cand in candidates]
winner = max(candidates, key=lambda c: sum(1 for r in results if r == safe_exec(c, test_inputs)))
```

## ❓ The Question to Ask Yourself After
*Why does clustering candidates by execution output (`MBR-Exec`) outperform text-level majority voting on coding tasks—and why does keeping a 200KB log inside a Python REPL variable (`RLM`) outperform repeatedly summarizing that log into the chat history?*

## 🔗 Next Concept to Read
`T-24: Reliability (pass^k), Mutant Audits & Trace Forensics` *(coming in `06-evaluation/05-...`)*
