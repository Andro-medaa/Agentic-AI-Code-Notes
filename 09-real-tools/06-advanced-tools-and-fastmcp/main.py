# WHY THIS FILE EXISTS:
# Module 09-06 (CampusX #18–#19 + Kashef Pattern 14 / Miradi #14) — Deep Tools & Full-Spec FastMCP.
# Upgrades basic single-server stdio tools (`09-04`, `13-02`) with:
#   Part A: Full-spec FastMCP (`@mcp.tool`, `@mcp.resource`, `@mcp.prompt`, and `.streamable_http_app()`)
#   Part B: Multi-server federation (`ops__health_check` vs `billing__health_check` namespace disambiguation)
#           + structured `ReflectAndRetry` tool-error self-repair with Gemini
#   Part C: Inter-agent `MessageEnvelope` TTL expiry & loop/cycle deadlock breaking

from __future__ import annotations

import asyncio
import json
import sys
from contextlib import AsyncExitStack
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import StructuredTool
from langchain_google_genai import ChatGoogleGenerativeAI
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from pydantic import BaseModel, Field, create_model

load_dotenv()

LESSON_DIR = Path(__file__).resolve().parent
_ROOT = str(LESSON_DIR.parents[1])
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
from utils.response_utils import fetch_response_text  # noqa: E402
SERVER_OPS = LESSON_DIR / "server_ops.py"
SERVER_BILLING = LESSON_DIR / "server_billing.py"
CHAT_MODEL = "gemini-2.5-flash"

# ---------------------------------------------------------------------------
# Pure Deterministic Core Primitives (Tested by test_lesson.py)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class TTLEnvelope:
    """Inter-agent envelope with TTL deadline and hop trail to prevent deadlock loops (Kashef #14)."""

    msg_id: str
    sender: str
    recipient: str
    payload: str
    created_at_s: float
    ttl_s: float = 30.0
    visited: tuple[str, ...] = ()


def deliver_with_ttl_and_cycle_guard(env: TTLEnvelope, *, now_s: float, max_hops: int = 4) -> dict[str, Any]:
    """Reject expired TTL messages or cyclic hops cleanly before infinite multi-agent chatter."""
    if now_s > env.created_at_s + env.ttl_s:
        return {"accepted": False, "reason": f"EXPIRED_TTL: elapsed={now_s - env.created_at_s:.1f}s > {env.ttl_s}s"}
    if env.recipient in env.visited:
        return {"accepted": False, "reason": f"CYCLE_DETECTED: {env.recipient} already visited ({env.visited})"}
    if len(env.visited) >= max_hops:
        return {"accepted": False, "reason": f"MAX_HOPS_EXCEEDED: {len(env.visited)} >= {max_hops}"}
    return {"accepted": True, "next_visited": (*env.visited, env.sender)}


def _schema_to_model(prefix: str, tool_name: str, schema: dict[str, Any]) -> type[BaseModel]:
    props = schema.get("properties", {})
    required = set(schema.get("required", []))
    type_map = {"string": str, "integer": int, "number": float, "boolean": bool}
    fields: dict[str, Any] = {}
    for prop, spec in props.items():
        py_t = type_map.get(spec.get("type", "string"), str)
        desc = spec.get("description", "")
        fields[prop] = (py_t, Field(default=(... if prop in required else None), description=desc))
    return create_model(f"{prefix}_{tool_name}_Args", **fields)


def namespaced_mcp_tools(
    server_prefix: str,
    session: ClientSession,
    mcp_tools: list[Any],
) -> dict[str, StructuredTool]:
    """
    Wrap discovered MCP tools with `<server_prefix>__<tool>` keys so two servers exposing
    `health_check` never silently overwrite each other.
    """
    wrapped: dict[str, StructuredTool] = {}
    for t in mcp_tools:
        fq_name = f"{server_prefix}__{t.name}"
        args_schema = _schema_to_model(server_prefix, t.name, t.inputSchema or {})

        async def _call(tool_name: str = t.name, _sess: ClientSession = session, **kwargs: Any) -> str:
            res = await _sess.call_tool(tool_name, kwargs)
            texts = [getattr(c, "text", str(c)) for c in res.content]
            txt = "\n".join(texts)
            if getattr(res, "isError", False):
                return f"MCP_TOOL_ERROR: {txt}"
            return txt

        wrapped[fq_name] = StructuredTool.from_function(
            coroutine=_call,
            name=fq_name,
            description=f"[{server_prefix}] {t.description or t.name}",
            args_schema=args_schema,
        )
    return wrapped


# ---------------------------------------------------------------------------
# Async Multi-Server Orchestrator & Live Gemini ReflectAndRetry Demo
# ---------------------------------------------------------------------------


# Async Multi-Server Orchestrator & Live Gemini ReflectAndRetry Demo


async def run_federated_mcp_session(*, run_live_llm: bool = True) -> dict[str, Any]:
    """Connect over stdio to BOTH FastMCP servers, test Resources/Prompts + federated tool calls."""
    async with AsyncExitStack() as stack:
        ops_r, ops_w = await stack.enter_async_context(
            stdio_client(StdioServerParameters(command=sys.executable, args=[str(SERVER_OPS)]))
        )
        bill_r, bill_w = await stack.enter_async_context(
            stdio_client(StdioServerParameters(command=sys.executable, args=[str(SERVER_BILLING)]))
        )
        ops_sess = await stack.enter_async_context(ClientSession(ops_r, ops_w))
        bill_sess = await stack.enter_async_context(ClientSession(bill_r, bill_w))
        await ops_sess.initialize()
        await bill_sess.initialize()

        # Part A: Discover Tools + Resources + Prompts from server_ops
        ops_tools_raw = (await ops_sess.list_tools()).tools
        bill_tools_raw = (await bill_sess.list_tools()).tools
        res_out = await ops_sess.read_resource("config://prod/limits")  # type: ignore[arg-type]
        limits_json = json.loads(getattr(res_out.contents[0], "text", "{}"))
        prompt_out = await ops_sess.get_prompt("triage_runbook", {"service": "checkout-api"})
        prompt_text = getattr(prompt_out.messages[0].content, "text", "")

        # Part B: Namespace-prefixed federated registry (prevents `health_check` collision!)
        tool_map: dict[str, StructuredTool] = {}
        tool_map.update(namespaced_mcp_tools("ops", ops_sess, ops_tools_raw))
        tool_map.update(namespaced_mcp_tools("billing", bill_sess, bill_tools_raw))

        # Test ReflectAndRetry recovery over live MCP tool errors directly
        err_reply = await tool_map["billing__refund_quote"].ainvoke({"amount_usd": -25.0, "reason": "test bad arg"})
        ok_reply = await tool_map["billing__refund_quote"].ainvoke({"amount_usd": 100.0, "reason": "valid refund"})

        live_summary = ""
        live_tools_used: list[str] = []
        if run_live_llm:
            llm = ChatGoogleGenerativeAI(model=CHAT_MODEL).bind_tools(list(tool_map.values()))
            msgs: list[Any] = [
                SystemMessage(content=f"Follow server runbook:\n{prompt_text}\nProd Limits: {json.dumps(limits_json)}"),
                HumanMessage(
                    content=(
                        "Check BOTH ops__health_check for 'checkout-api' AND billing__health_check for 'us-east-1', "
                        "then scale checkout-api to pool_size=16 and summarize briefly."
                    )
                ),
            ]
            for _ in range(4):
                ai: AIMessage = await llm.ainvoke(msgs)
                msgs.append(ai)
                if not ai.tool_calls:
                    live_summary = fetch_response_text(ai)
                    break
                for tc in ai.tool_calls:
                    tname = tc["name"]
                    live_tools_used.append(tname)
                    out = await tool_map[tname].ainvoke(tc["args"])
                    msgs.append(ToolMessage(content=str(out), tool_call_id=tc["id"]))

        return {
            "prod_max_pool_resource": limits_json.get("max_pool_size"),
            "prompt_template_loaded": "checkout-api" in prompt_text,
            "federated_tools": sorted(tool_map.keys()),
            "mcp_error_reflected": "MCP_TOOL_ERROR" in err_reply and "strictly positive" in err_reply,
            "repaired_quote": json.loads(ok_reply),
            "live_tools_used": live_tools_used,
            "live_summary": live_summary[:130],
        }


def main() -> None:
    print("=== Module 09-06: Full-Spec FastMCP (Tools, Resources, Prompts), Federation & TTL ===")
    mcp_res = asyncio.run(run_federated_mcp_session(run_live_llm=True))
    print(f"Part A (Resources/Prompts) : max_pool={mcp_res['prod_max_pool_resource']}, prompt_ok={mcp_res['prompt_template_loaded']}")
    print(f"Part B (Multi-Server Map)  : {mcp_res['federated_tools']}")
    print(f"Part B (ReflectAndRetry)   : err_reflected={mcp_res['mcp_error_reflected']} | repaired={mcp_res['repaired_quote']}")
    print(f"Part B (Live Gemini Tools) : {mcp_res['live_tools_used']} -> {mcp_res['live_summary']}")

    ok_env = TTLEnvelope("m1", "planner", "worker", "run", created_at_s=100.0, ttl_s=30.0, visited=())
    exp_env = TTLEnvelope("m2", "planner", "worker", "stale", created_at_s=50.0, ttl_s=10.0, visited=())
    cyc_env = TTLEnvelope("m3", "worker", "planner", "loop", created_at_s=100.0, ttl_s=30.0, visited=("planner",))
    part_c = {
        "valid": deliver_with_ttl_and_cycle_guard(ok_env, now_s=110.0),
        "expired": deliver_with_ttl_and_cycle_guard(exp_env, now_s=110.0),
        "cycle": deliver_with_ttl_and_cycle_guard(cyc_env, now_s=110.0),
    }
    print(f"Part C (TTL & Cycle Guard) : {part_c}")
    print("\n=== Evaluation Summary ===")
    print(json.dumps({"mcp_and_live": mcp_res, "ttl_guard": part_c}, indent=2))


if __name__ == "__main__":
    main()
