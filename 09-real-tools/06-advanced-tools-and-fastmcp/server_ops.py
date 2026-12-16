"""Ops FastMCP server exposing Tools, Resources, Prompts, and Streamable-HTTP ASGI app."""

from __future__ import annotations

import json

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("ops-mcp")


@mcp.tool()
def health_check(service: str) -> str:
    """Inspect live worker latency and pool health for an ops microservice."""
    return json.dumps({"server": "ops-mcp", "service": service, "status": "DEGRADED", "p99_ms": 1450})


@mcp.tool()
def scale_worker_pool(service: str, pool_size: int) -> str:
    """Set worker connection pool size (must be between 1 and 64)."""
    if pool_size < 1 or pool_size > 64:
        raise ValueError(f"pool_size={pool_size} out of bounds: choose integer in [1, 64].")
    return json.dumps({"server": "ops-mcp", "service": service, "new_pool_size": pool_size, "ok": True})


@mcp.resource("config://{env}/limits")
def get_env_limits(env: str) -> str:
    """Return environment concurrency & SLA limits as JSON."""
    configs = {
        "prod": {"env": "prod", "max_pool_size": 64, "p99_sla_ms": 500, "require_ticket": True},
        "staging": {"env": "staging", "max_pool_size": 16, "p99_sla_ms": 1500, "require_ticket": False},
    }
    return json.dumps(configs.get(env, {"error": f"Unknown env: {env}"}))


@mcp.prompt()
def triage_runbook(service: str) -> str:
    """Reusable server-hosted prompt workflow for triaging degraded microservices."""
    return (
        f"Triage Protocol for `{service}`:\n"
        "1. Read `config://prod/limits` resource.\n"
        "2. Run `ops__health_check` and compare against SLA.\n"
        "3. Adjust `scale_worker_pool` safely within limits."
    )


if __name__ == "__main__":
    mcp.run()
