# Module 09-06: Deep Tools, Full-Spec `FastMCP` & Inter-Agent TTL

**Concept Card:** [T-28 — LangGraph Internals, Full-Spec FastMCP & Prioritization](../../teaching/concept-cards/T-28-langgraph-internals-mcp-and-priority.md) *(added with Module 02-04)*  
**Challenge:** [CHALLENGE.md](./CHALLENGE.md) (Federated Dual-Server MCP Ops Assistant — unsolved)  
**Source Alignment:** CampusX Playlist #18–#19 (`Tools` & `MCP Client/Server`), Mark Kashef Pattern 14 (`Inter-Agent Communication` TTL/Deadlocks) & Dr. Miradi Pattern 14 (`ReflectAndRetry`)

---

## Core Ideas

Beyond wrapping one `@mcp.tool()` over stdio (`09-04`, `13-02`), production MCP & multi-tool systems need:

1. **All 3 `FastMCP` Primitives + `.streamable_http_app()`:** Expose read-only live data via **`@mcp.resource("config://{env}/limits")`** (`read_resource`), reusable prompt playbooks via **`@mcp.prompt()`** (`get_prompt`), and executable actions via `@mcp.tool()`, plus Starlette ASGI support via `mcp.streamable_http_app()`.
2. **Multi-Server Namespace Prefixing:** Connecting to two independent MCP servers (`server_ops.py` & `server_billing.py`) that both expose `health_check` collides silently unless tools are prefixed cleanly (`ops__health_check` vs. `billing__health_check`).
3. **`ReflectAndRetry` Error Feedback + `TTLEnvelope` Loop Hygiene:** Return `MCP_TOOL_ERROR` validation hints back to the agent instead of crashing, and enforce `ttl_s` deadlines + `visited` cycle checks on inter-agent messages (`EXPIRED_TTL`, `CYCLE_DETECTED`).

---

## 5-Stage Learning Loop

1. **Run Dual-Server Live Session:**
   ```powershell
   python "09-real-tools/06-advanced-tools-and-fastmcp/main.py"
   ```
2. **Verify All 3 Primitives, ASGI App & Guards Offline:**
   ```powershell
   pytest "09-real-tools/06-advanced-tools-and-fastmcp/test_lesson.py" -v
   ```
3. **Inspect `server_ops.py` vs. `server_billing.py`:** Notice neither server logs to `stdout`, keeping stdio JSON-RPC frames spotless.
4. **Solve Challenge:** Implement [CHALLENGE.md](./CHALLENGE.md).

---

## What We Learned (Observed From Live Run)

Running [main.py](./main.py) live against `gemini-2.5-flash` (`14s`, exit code `0`) and [test_lesson.py](./test_lesson.py) (`2/2` passed in `6.39s`):

| Experiment | Observed Live Result |
| :--- | :--- |
| **Part A (`Resources` & `Prompts` + Streamable HTTP)** | Loaded `config://prod/limits` (`max_pool=64`), fetched `triage_runbook('checkout-api')`, verified `.streamable_http_app()` Starlette ASGI routes |
| **Part B (Multi-Server Federation & `ReflectAndRetry`)** | Discovered `['billing__health_check', 'billing__refund_quote', 'ops__health_check', 'ops__scale_worker_pool']`; caught `-25.0` error (`err_reflected=True`) & recovered `$98.00` net refund; Gemini invoked `ops__health_check`, `billing__health_check` & `ops__scale_worker_pool` cleanly |
| **Part C (`TTLEnvelope` Deadline & Cycle Guard)** | Accepted fresh message; blocked expired TTL (`elapsed=60.0s > 10.0s`) and cyclic ping-pong (`CYCLE_DETECTED`) |
