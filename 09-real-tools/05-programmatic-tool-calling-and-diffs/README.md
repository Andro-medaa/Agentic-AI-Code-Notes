# Module 09-05: Programmatic Tool Calling (`CodeAct`), Unified Diffs & Credential Brokering

**Concept Card:** [T-25 — Programmatic Tools, Unified Diffs & Credential Brokering](../../teaching/concept-cards/T-25-programmatic-tools-and-diffs.md)  
**Challenge:** [CHALLENGE.md](./CHALLENGE.md) (Sandboxed SWE Patch & Batch Schedule Agent — unsolved)  
**CMU 11-768 Alignment:** Lecture 2 (`CodeAct`, `XGrammar` PDA, `FastMCP` Brokering, Orphaned `tool_call_id`s, `FP4` vs. `FP8`) · Lecture 6 (`Aider` Simplified Unified Diffs) · Lecture 13 (Zero-Secret Sandboxing)

---

## Core Ideas

Production coding and tool-use agents win or lose at the **harness boundary**, not just on raw model IQ:

1. **Aider Simplified Unified Diffs vs. `SEARCH/REPLACE` (`L06`):** Ignoring brittle hunk line numbers (`@@ ... @@`) and matching purely by surrounding `-`/context lines avoids count arithmetic and lazy `# ...` omissions, lifting refactoring solve rates `20% -> 61%` on Aider's Python benchmark.
2. **`CodeAct` (`run_python`) Sandbox + Out-of-Sandbox Credential Brokering (`L02`, `L13`):** Batch iterative loops (`6` schedule simulations) into one isolated `python -I` subprocess while stripping `UPSTREAM_API_KEY` from `os.environ` completely. The sandbox sends only an ephemeral `MCP_API_KEY` to a local HTTP broker proxy, which verifies scope (`401`/`403` on misuse) and injects upstream credentials out-of-band.
3. **Orphaned `tool_call_id` Crash Recovery (`L02`):** When an agent crashes after storing an assistant `tool_calls` message before saving its `ToolMessage` response, thread APIs reject future resumes unless `sanitize_orphaned_tool_calls` patches dangling IDs with safe recovery tombstones.

---

## 5-Stage Learning Loop (Step-by-Step)

### Step 1: Read the Concept Card
Study [T-25: Programmatic Tool Calling, Unified Diffs & Credential Brokering](../../teaching/concept-cards/T-25-programmatic-tools-and-diffs.md), plus [Agent Analogies Master](../../teaching/analogies/agent-analogies-master.md) and [All Self-Checks](../../teaching/study-questions/all-self-checks.md).

### Step 2: Run the Live Harness Shootout
Run [main.py](./main.py) against `gemini-2.5-flash`:
```powershell
python "09-real-tools/05-programmatic-tool-calling-and-diffs/main.py"
```
Observe:
- **Part A:** Gemini fixing `SAMPLE_BILLING_MODULE` using both strict `SEARCH/REPLACE` and **simplified unified diff** (`@@ ... @@` without line-number rigidity).
- **Part B:** `6` sequential tool round-trips compressed into **1 `CodeAct` subprocess run**, logging `6` brokered calls while proving `upstream_secret_leaked=False`.
- **Part C:** Repairing crashed `call_ord_56` via `sanitize_orphaned_tool_calls` and resuming Gemini seamlessly.

### Step 3: Verify Sandbox, Broker & Diff Invariants
Run the deterministic `pytest` suite (`3` offline invariant tests verifying bogus-line-number unified diff patching, lazy-ellipsis rejection, `tool_call_id` ordering, scrubbed subprocess env, and HTTP `403` scope enforcement):
```powershell
pytest "09-real-tools/05-programmatic-tool-calling-and-diffs/test_lesson.py" -v
```

### Step 4: Optional Platform Lab — `FastMCP` Bearer Brokering & Provider Quantization Checks
1. **FastMCP Production Verification:** Compare our local `start_credential_broker` pattern with [09-04 (`04-mcp-server`)](../04-mcp-server/README.md) by enabling FastMCP `TokenVerifier` bearer checks (`Mcp-Session-Id` bound to client/subject so leaked session IDs without bearer tokens fail `401`/`404`).
2. **Quantization & Grammar Trap Audit:** When deploying tool-calling endpoints on inference routers (e.g., OpenRouter), log malformed JSON tool calls alongside provider quantization (`FP4` vs. `FP8`) and ensure `max_tokens` never truncates mid-grammar object under `XGrammar`.

### Step 5: Solve the Real-World Challenge
Open [CHALLENGE.md](./CHALLENGE.md) and build the **Sandboxed SWE Patch & Batch Schedule Agent** (3-file unified diff refactor, `15 -> 1` brokered `CodeAct` batching with `403` scope denial on PII export, and multi-turn orphan ID recovery).

---

## Senior Engineer Contract

- **Never Place Upstream Secrets Inside Sandbox `env`:** Scrub `os.environ` in `subprocess.run`, pass only scoped ephemeral `MCP_API_KEY`, and enforce allowlisted actions inside the out-of-sandbox broker.
- **Reject Lazy Ellipses Before Patching:** Fail closed on `# ... existing code ...` placeholders in both `SEARCH/REPLACE` and unified diffs.
- **Sanitize Thread History Before Every Resume:** Run `sanitize_orphaned_tool_calls` at checkpointer load time so worker `SIGTERM`s never brick user threads.

---

## What We Learned (Observed From Live Run)

Running [main.py](./main.py) live against `gemini-2.5-flash` (exit code `0`) and [test_lesson.py](./test_lesson.py) (`3/3` passed in `1.73s`):

| Experiment | Naive / Baseline | Frontier Harness Result |
| :--- | :--- | :--- |
| **Part A (Edit Formats)** | Strict exact `SEARCH/REPLACE` | Simplified unified diff + `SEARCH/REPLACE` both applied cleanly and passed `calculate_seat_bill` tests |
| **Part B (`CodeAct` + Broker)** | `6` sequential tool round-trips | `1` isolated `python -I` execution (`rc=0`), `6` HTTP `200` brokered calls, `total_usd = 166.37`, **`upstream_secret_leaked = false`** |
| **Part C (Crash Recovery)** | Unresumable thread missing `call_ord_56` `ToolMessage` | `sanitize_orphaned_tool_calls` recovered `['call_ord_56']`; Gemini resumed cleanly (`resumed_ok = True`) flagging `ORD-55` PAID & `ORD-56` retry needed |
