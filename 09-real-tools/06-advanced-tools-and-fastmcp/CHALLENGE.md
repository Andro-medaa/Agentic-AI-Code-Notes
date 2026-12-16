# Challenge 09-06: Federated Dual-Server MCP Ops Assistant

> **Status:** Unsolved Challenge — Implement this yourself using the full-spec `FastMCP` (`@mcp.tool`, `@mcp.resource`, `@mcp.prompt`), dual-server namespacing, `ReflectAndRetry`, and TTL guards from [main.py](./main.py).

## Real-World Scenario
Your platform engineering team runs separate `FastMCP` servers for **Kubernetes Infra** and **Customer Billing**. Earlier integrations broke in three ways:
1. Both servers exposed identically named `get_status` / `health_check` tools, silently colliding in a flat tool map.
2. Config thresholds (`max_pool`, `rate_limits`) were copy-pasted into system prompts instead of fetched dynamically via MCP `@mcp.resource(...)` URIs and `@mcp.prompt(...)` runbooks.
3. Transient argument typos (`pool_size=0`) crashed loops instead of feeding `MCP_TOOL_ERROR` back for self-repair, and inter-agent messages lacked TTL expiration.

---

## Requirements

Create `challenge_solution.py` inside this folder implementing:
1. **Two Standalone `FastMCP` Servers** exposing `@mcp.tool()`, **`@mcp.resource("limits://{env}")`**, and **`@mcp.prompt()`**, plus exposing `.streamable_http_app()` cleanly.
2. **Federated Multi-Server Client:** Discover tools, resources, and prompts across both servers over stdio (`AsyncExitStack`), prefix tools cleanly (`infra__...` vs `billing__...`), and prove zero naming collision.
3. **LLM `ReflectAndRetry` Self-Repair + TTL Guard:** Bind all federated tools to `gemini-2.5-flash`, handle at least 1 intentionally invalid tool invocation (`isError=True`), recover cleanly on the next turn, and drop expired/cyclic `TTLEnvelope`s.

---

## Acceptance Criteria
1. Local `pytest` test file (`test_challenge.py`) deterministically verifies both MCP resources/prompts, zero namespace collision, `MCP_TOOL_ERROR` handling, and `EXPIRED_TTL` / `CYCLE_DETECTED` guards.
2. Live run logs both federated server calls + recovered quote/scaling action.
