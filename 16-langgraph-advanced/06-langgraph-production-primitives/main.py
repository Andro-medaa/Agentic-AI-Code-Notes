# WHY THIS FILE EXISTS:
# Module 16-06 (aHCDrAbH_go + CampusX #11, #14, #18 + Miradi #14 / Kashef #11)
# Demonstrates core LangGraph production primitives missing from manual loops:
#   Part A: Prebuilt ToolNode(handle_tool_errors=True) + tools_condition automatic error recovery
#   Part B: True Time-Travel Forking (get_state_history -> update_state -> invoke(None, forked_cfg))
#           plus multi-thread resume index via checkpointer.list(None)
#   Part C: Node-level RetryPolicy + CachePolicy (InMemoryCache) + Prompt Chaining With Code Gates

from __future__ import annotations

import json
import operator
import sqlite3
import sys
import tempfile
from pathlib import Path
from typing import Annotated, Any, Literal, TypedDict

_ROOT = str(Path(__file__).resolve().parents[2])
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
from utils.response_utils import fetch_response_text

from dotenv import load_dotenv
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import tool
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.cache.memory import InMemoryCache
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.types import CachePolicy, RetryPolicy

load_dotenv()

CHAT_MODEL = "gemini-2.5-flash"


# Response extraction uses utils.response_utils.fetch_response_text


# ---------------------------------------------------------------------------
# Part A: Prebuilt ToolNode + tools_condition + handle_tool_errors
# ---------------------------------------------------------------------------


@tool
def scale_service(service: str, replicas: int) -> str:
    """Scale a microservice deployment. Raises ValueError if replicas < 1 or > 20."""
    if replicas < 1 or replicas > 20:
        raise ValueError(f"Invalid replica count {replicas}: must be between 1 and 20.")
    return f"Scaled {service} to {replicas} replicas."


@tool
def get_service_status(service: str) -> str:
    """Return current replica count and latency status of a service."""
    return f"{service}: replicas=3, p99=110ms, healthy=True"


class ToolAgentState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]


def build_toolnode_agent_graph(*, llm: Any = None) -> Any:
    """Compile standard LangGraph ReAct agent using prebuilt ToolNode & tools_condition."""
    tools = [get_service_status, scale_service]
    bound_llm = llm.bind_tools(tools) if llm is not None else None

    def assistant_node(state: ToolAgentState) -> dict[str, Any]:
        if bound_llm is None:
            # Deterministic offline mock behavior for tests
            last = state["messages"][-1]
            if isinstance(last, ToolMessage) and "Error" in str(last.content):
                return {
                    "messages": [
                        AIMessage(
                            content="",
                            tool_calls=[{"id": "tc_fix", "name": "scale_service", "args": {"service": "api", "replicas": 3}}],
                        )
                    ]
                }
            if isinstance(last, ToolMessage):
                return {"messages": [AIMessage(content=f"Completed cleanly: {last.content}")]}
            return {
                "messages": [
                    AIMessage(
                        content="",
                        tool_calls=[{"id": "tc_bad", "name": "scale_service", "args": {"service": "api", "replicas": -1}}],
                    )
                ]
            }
        return {"messages": [bound_llm.invoke(state["messages"])]}

    g = StateGraph(ToolAgentState)
    g.add_node("assistant", assistant_node)
    g.add_node("tools", ToolNode(tools, handle_tool_errors=True))
    g.add_edge(START, "assistant")
    g.add_conditional_edges("assistant", tools_condition)
    g.add_edge("tools", "assistant")
    return g.compile()


# ---------------------------------------------------------------------------
# Part B: Time-Travel State Forking & Multi-Thread Checkpointer Index
# ---------------------------------------------------------------------------


class DeployFlowState(TypedDict):
    service: str
    target_env: str
    applied_target: str
    steps_run: Annotated[list[str], operator.add]


def build_time_travel_graph(db_path: Path) -> tuple[Any, sqlite3.Connection]:
    """Build SQLite-backed graph supporting checkpoint history, update_state forking & thread listing."""
    conn = sqlite3.connect(str(db_path), check_same_thread=False)
    saver = SqliteSaver(conn)

    def plan_rollout(state: DeployFlowState) -> dict[str, Any]:
        return {"steps_run": [f"planned:{state['target_env']}"]}

    def apply_stage(state: DeployFlowState) -> dict[str, Any]:
        return {"applied_target": state["target_env"], "steps_run": [f"applied:{state['target_env']}"]}

    g = StateGraph(DeployFlowState)
    g.add_node("plan_rollout", plan_rollout)
    g.add_node("apply_stage", apply_stage)
    g.add_edge(START, "plan_rollout")
    g.add_edge("plan_rollout", "apply_stage")
    g.add_edge("apply_stage", END)
    return g.compile(checkpointer=saver), conn


def list_persisted_threads(saver: SqliteSaver) -> list[str]:
    """List distinct thread_ids stored inside SqliteSaver (CampusX #14 Resume Chat)."""
    seen: list[str] = []
    for ckpt in saver.list(None):
        tid = str(ckpt.config.get("configurable", {}).get("thread_id", ""))
        if tid and tid not in seen:
            seen.append(tid)
    return seen


def fork_and_replay_from_plan(graph: Any, thread_id: str, new_target_env: str) -> dict[str, Any]:
    """
    Time-Travel (CampusX #11): find the post-'plan_rollout' checkpoint (right before 'apply_stage'),
    mutate `target_env` via update_state(..., as_node='plan_rollout'), and replay via invoke(None, forked_cfg).
    """
    cfg = {"configurable": {"thread_id": thread_id}}
    history = list(graph.get_state_history(cfg))
    target_snap = next(
        snap for snap in history if tuple(snap.next) == ("apply_stage",)
    )
    forked_cfg = graph.update_state(
        target_snap.config,
        {"target_env": new_target_env},
        as_node="plan_rollout",
    )
    replayed = graph.invoke(None, forked_cfg)
    return {"forked_checkpoint_id": forked_cfg["configurable"]["checkpoint_id"], "replayed": replayed}


# ---------------------------------------------------------------------------
# Part C: Node RetryPolicy, CachePolicy (InMemoryCache) & Code-Gated Chaining
# ---------------------------------------------------------------------------


class OpsChainState(TypedDict, total=False):
    ticket_id: str
    draft: str
    gate_passed: bool
    final_note: str
    rpc_result: str


def run_retry_and_cache_demo() -> dict[str, int | str]:
    """Prove RetryPolicy recovers transient node crashes & CachePolicy skips duplicate compute."""
    counters = {"rpc_attempts": 0, "cached_compute_calls": 0}

    class PolicyState(TypedDict):
        key: str
        rpc_val: str
        cached_val: str

    def flaky_rpc_node(state: PolicyState) -> dict[str, Any]:
        counters["rpc_attempts"] += 1
        if counters["rpc_attempts"] < 3:
            raise ConnectionError(f"Transient 503 on attempt {counters['rpc_attempts']}")
        return {"rpc_val": "rpc_ok_attempt_3"}

    def cached_lookup_node(state: PolicyState) -> dict[str, Any]:
        counters["cached_compute_calls"] += 1
        return {"cached_val": f"computed:{state['key']}"}

    g = StateGraph(PolicyState)
    g.add_node(
        "flaky_rpc",
        flaky_rpc_node,
        retry_policy=RetryPolicy(max_attempts=3, initial_interval=0.01, backoff_factor=1.0),
    )
    g.add_node(
        "cached_lookup",
        cached_lookup_node,
        cache_policy=CachePolicy(ttl=60),
    )
    g.add_edge(START, "flaky_rpc")
    g.add_edge("flaky_rpc", "cached_lookup")
    g.add_edge("cached_lookup", END)

    compiled = g.compile(cache=InMemoryCache())
    out1 = compiled.invoke({"key": "tenant-42"})
    out2 = compiled.invoke({"key": "tenant-42"})
    return {
        "rpc_attempts": counters["rpc_attempts"],
        "cached_compute_calls": counters["cached_compute_calls"],
        "out1_rpc": out1["rpc_val"],
        "out2_cached": out2["cached_val"],
    }


def build_gated_prompt_chain(*, use_llm: bool = True) -> Any:
    """Anthropic Pattern 1 (aHCDrAbH_go): Sequential Prompt Chaining with deterministic code gate."""
    llm = ChatGoogleGenerativeAI(model=CHAT_MODEL) if use_llm else None

    def draft_node(state: OpsChainState) -> dict[str, Any]:
        if llm is None:
            return {"draft": f"[{state['ticket_id']}] Rollback canary completed safely."}
        raw = _extract_text(
            llm.invoke([HumanMessage(content=f"Draft a short release note under 25 words referencing [{state['ticket_id']}] canary fix.")])
        )
        return {"draft": raw}

    def code_gate_check(state: OpsChainState) -> Literal["polish", "fix_format"]:
        txt = state.get("draft", "")
        has_ticket = f"[{state['ticket_id']}]" in txt
        within_limit = len(txt.split()) <= 35
        return "polish" if (has_ticket and within_limit) else "fix_format"

    def fix_format_node(state: OpsChainState) -> dict[str, Any]:
        words = state.get("draft", "").split()[:20]
        return {"draft": f"[{state['ticket_id']}] " + " ".join(words), "gate_passed": False}

    def polish_node(state: OpsChainState) -> dict[str, Any]:
        return {"final_note": state["draft"], "gate_passed": state.get("gate_passed", True)}

    g = StateGraph(OpsChainState)
    g.add_node("draft_step", draft_node)
    g.add_node("fix_format", fix_format_node)
    g.add_node("polish", polish_node)
    g.add_edge(START, "draft_step")
    g.add_conditional_edges("draft_step", code_gate_check, {"polish": "polish", "fix_format": "fix_format"})
    g.add_edge("fix_format", "polish")
    g.add_edge("polish", END)
    return g.compile()


def main() -> None:
    print("=== Module 16-06: LangGraph Production Primitives ===")

    # Part A: Live ToolNode + tools_condition recovery
    llm = ChatGoogleGenerativeAI(model=CHAT_MODEL)
    tool_graph = build_toolnode_agent_graph(llm=llm)
    pa = tool_graph.invoke(
        {"messages": [HumanMessage(content="First check status of checkout-api, then scale checkout-api to 4 replicas.")]}
    )
    tool_msgs = [m.content for m in pa["messages"] if isinstance(m, ToolMessage)]
    print(f"Part A (ToolNode)       : tool_outputs={tool_msgs} | final={fetch_response_text(pa['messages'][-1])[:95]}")

    # Part B: Time-travel state fork + multi-thread checkpointer index
    with tempfile.TemporaryDirectory() as tmp:
        db_path = Path(tmp) / "lg_timetravel.sqlite3"
        tt_graph, conn = build_time_travel_graph(db_path)
        try:
            orig = tt_graph.invoke(
                {"service": "payments", "target_env": "prod-risky", "steps_run": []},
                {"configurable": {"thread_id": "thread-alpha"}},
            )
            tt_graph.invoke(
                {"service": "search", "target_env": "staging", "steps_run": []},
                {"configurable": {"thread_id": "thread-beta"}},
            )
            forked = fork_and_replay_from_plan(tt_graph, "thread-alpha", "staging-safe")
            saver = SqliteSaver(conn)
            threads = list_persisted_threads(saver)
            print(
                f"Part B (Time-Travel)    : orig_applied={orig['applied_target']} -> "
                f"forked_applied={forked['replayed']['applied_target']} | saved_threads={threads}"
            )
        finally:
            conn.close()

    # Part C: RetryPolicy + CachePolicy + Code-gated prompt chain
    pc = run_retry_and_cache_demo()
    print(f"Part C (Retry & Cache)  : {pc}")
    chain = build_gated_prompt_chain(use_llm=True)
    chained = chain.invoke({"ticket_id": "REL-404"})
    print(f"Part C (Gated Chain)    : {chained['final_note'][:110]}")

    print("\n=== Evaluation Summary ===")
    print(
        json.dumps(
            {
                "part_a_tools_called": len(tool_msgs),
                "part_b_fork_resumed_to": forked["replayed"]["applied_target"],
                "part_b_threads_listed": threads,
                "part_c_retry_and_cache": pc,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
