"""Deterministic unit tests for 16-06 LangGraph Production Primitives."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

from langchain_core.messages import HumanMessage, ToolMessage

MODULE_PATH = Path(__file__).resolve().parent / "main.py"
SPEC = importlib.util.spec_from_file_location("lg_primitives_1606", MODULE_PATH)
assert SPEC and SPEC.loader
mod = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = mod
SPEC.loader.exec_module(mod)


def test_toolnode_catches_validation_error_and_recovers():
    graph = mod.build_toolnode_agent_graph(llm=None)
    out = graph.invoke({"messages": [HumanMessage(content="Scale api cleanly")]})
    tool_msgs = [str(m.content) for m in out["messages"] if isinstance(m, ToolMessage)]
    assert any("Error" in txt or "Invalid replica" in txt for txt in tool_msgs)
    assert any("Scaled api to 3 replicas" in txt for txt in tool_msgs)


def test_sqlite_time_travel_fork_and_thread_listing(tmp_path: Path):
    db_path = tmp_path / "tt.sqlite3"
    graph, conn = mod.build_time_travel_graph(db_path)
    try:
        orig = graph.invoke(
            {"service": "billing", "target_env": "prod-risky", "steps_run": []},
            {"configurable": {"thread_id": "t-1"}},
        )
        graph.invoke(
            {"service": "billing", "target_env": "dev", "steps_run": []},
            {"configurable": {"thread_id": "t-2"}},
        )
        assert orig["applied_target"] == "prod-risky"

        forked = mod.fork_and_replay_from_plan(graph, "t-1", "staging-safe")
        assert forked["replayed"]["applied_target"] == "staging-safe"

        from langgraph.checkpoint.sqlite import SqliteSaver
        threads = mod.list_persisted_threads(SqliteSaver(conn))
        assert set(threads) == {"t-1", "t-2"}
    finally:
        conn.close()


def test_retry_policy_recovers_and_cache_policy_dedupes():
    res = mod.run_retry_and_cache_demo()
    # Invoke 1 fails twice & succeeds on attempt 3; Invoke 2 runs flaky_rpc once (total=4)
    # while cached_lookup stays at 1 execution thanks to CachePolicy(InMemoryCache)!
    assert res["rpc_attempts"] == 4
    assert res["cached_compute_calls"] == 1
    assert res["out1_rpc"] == "rpc_ok_attempt_3"
    assert res["out2_cached"] == "computed:tenant-42"
