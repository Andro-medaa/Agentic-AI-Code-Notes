# Concept Card `T-25`: Programmatic Tool Calling, Unified Diffs & Credential Brokering

**CMU 11-768 Alignment:** Lecture 2 (`CodeAct`, `XGrammar` PDA, `FastMCP` Brokering, Orphaned `tool_call_id`s, `FP4` vs `FP8` Spread) · Lecture 6 (`Aider` Simplified Unified Diffs) · Lecture 13 (`OpenShell` / Secret Boundary)  
**Builds On:** [T-01: What Is a Tool?](./T-01-what-is-a-tool.md) · [T-14: Agent Security](./T-14-security.md)  
**Companion Lesson:** [09-real-tools/05-programmatic-tool-calling-and-diffs/README.md](../../09-real-tools/05-programmatic-tool-calling-and-diffs/README.md)

---

## 🧠 The One-Line Idea
Replace brittle multi-turn JSON tool ping-pong and raw secret exposure with **in-sandbox `CodeAct` Python loops**, **line-number-free unified diffs**, **orphaned `tool_call_id` crash recovery**, and **out-of-sandbox credential brokering**.

---

## 🌍 Real-World Analogy
Think of a **subcontractor renovating a bank vault**:
1. **`CodeAct` (`run_python`):** Instead of walking back to the foreman after tightening every single bolt (`8` round-trips), you give the worker one clear work order and a locked workbench (`subprocess` sandbox) to loop over all `8` bolts in one trip.
2. **Simplified Unified Diffs vs. `SEARCH/REPLACE`:** Telling a carpenter *"saw 2 inches off the frame between lines 142 and 149"* causes miscount disasters (`20%` success). Showing `- old trim` / `+ new trim` with 2 surrounding boards (`@@ ... @@` context without line numbers) triples accuracy (`61%`).
3. **`FastMCP` Credential Brokering (`MCP_API_KEY` vs. `UPSTREAM_SECRET`):** You never hand the subcontractor the master vault combination (`UPSTREAM_SECRET`). They show a temporary gate badge (`MCP_API_KEY`) to a guard outside the room (`broker proxy`), who opens only the approved safety deposit box.

---

## 🤔 Why Does This Matter in Production Agents?
- **Structured Decoding (`XGrammar`) ≠ Correct Semantics (`L02`):** `XGrammar` (`arXiv:2411.15100`) splits vocabulary tokens into cached byte-state masks (`80×` serving speedup), guaranteeing syntactically valid JSON/CFGs—**until** generation hits `max_tokens` mid-object or emits semantically wrong arguments. Quantization also drives tool error spreads (`FP4` vs. `FP8`: `15%` vs `0.01%` on OpenRouter!).
- **Programmatic Composition (`CodeAct`, `arXiv:2402.01030`):** Passing intermediate data via Python variables inside an isolated `run_python` sandbox beats serializing loops through LLM chat turns (`+20 pp` higher task success, `~30%` fewer actions).
- **Edit Format Multiplier (`Aider`, `L06`):** On 89 Python refactoring tasks, switching GPT-4 Turbo from `SEARCH/REPLACE` to **simplified unified diffs** jumped solve rate **`20% -> 61%`**.
- **Orphaned `tool_call_id` Crash Recovery (`L02`):** If a worker crashes after emitting an assistant `tool_call` before storing its `ToolMessage`, Anthropic/OpenAI APIs reject every future resume call unless a sanitizer injects a synthetic error `ToolMessage`.

---

## 👀 What It Looks Like in Code (10 lines max)
```python
# Out-of-sandbox broker verifies ephemeral MCP_API_KEY; sandbox env never sees UPSTREAM_SECRET
clean_env = {"PATH": os.environ.get("PATH", ""), "MCP_API_KEY": ephemeral_token, "BROKER_URL": url}
res = subprocess.run(
    [sys.executable, "-I", "-c", agent_python_script],
    env=clean_env, capture_output=True, text=True, timeout=5,
)
# Crash recovery: pair any dangling assistant tool_call with a synthetic tool result
```

---

## ❓ Questions to Ask Yourself After
1. *Why do simplified unified diffs (`@@ ... @@` without exact line numbers) beat `SEARCH/REPLACE` blocks on multi-hunk code edits?*
2. *If `XGrammar` guarantees valid JSON token-by-token, what two failure modes can still break an agent's tool call in production?*

---

## 🔗 Next Concept to Read
- Practical Lesson: [Module 09-05 — Programmatic Tool Calling, Unified Diffs & Credential Brokering](../../09-real-tools/05-programmatic-tool-calling-and-diffs/README.md)
- Next Card (coming in Module 6): `T-26: Agent Post-Training (SFT, GRPO/DrGRPO, Async RL & TITO)`
