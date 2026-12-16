"""Deterministic unit tests for 09-06 Deep Tools & Full-Spec FastMCP."""

from __future__ import annotations

import asyncio
import importlib.util
import sys
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("deep_mcp_0906", MODULE_PATH / "main.py")
assert SPEC and SPEC.loader
mod = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = mod
SPEC.loader.exec_module(mod)


def test_ttl_and_cycle_guard_blocks_stale_and_looping_messages():
    ok = mod.deliver_with_ttl_and_cycle_guard(
        mod.TTLEnvelope("1", "ops", "billing", "hi", created_at_s=10.0, ttl_s=20.0),
        now_s=25.0,
    )
    assert ok["accepted"] is True

    expired = mod.deliver_with_ttl_and_cycle_guard(
        mod.TTLEnvelope("2", "ops", "billing", "stale", created_at_s=10.0, ttl_s=5.0),
        now_s=25.0,
    )
    assert expired["accepted"] is False and "EXPIRED_TTL" in expired["reason"]

    cyc = mod.deliver_with_ttl_and_cycle_guard(
        mod.TTLEnvelope("3", "billing", "ops", "bounce", created_at_s=10.0, visited=("ops",)),
        now_s=12.0,
    )
    assert cyc["accepted"] is False and "CYCLE_DETECTED" in cyc["reason"]


def test_fastmcp_streamable_http_app_and_full_stdio_federation():
    ops_spec = importlib.util.spec_from_file_location("ops_srv_0906", MODULE_PATH / "server_ops.py")
    assert ops_spec and ops_spec.loader
    ops_mod = importlib.util.module_from_spec(ops_spec)
    sys.modules[ops_spec.name] = ops_mod
    ops_spec.loader.exec_module(ops_mod)
    asgi_app = ops_mod.mcp.streamable_http_app()
    assert len(asgi_app.routes) >= 1

    res = asyncio.run(mod.run_federated_mcp_session(run_live_llm=False))
    assert res["prod_max_pool_resource"] == 64
    assert res["prompt_template_loaded"] is True
    assert "ops__health_check" in res["federated_tools"]
    assert "billing__health_check" in res["federated_tools"]
    assert res["mcp_error_reflected"] is True
    assert res["repaired_quote"]["net_refund"] == 98.0
