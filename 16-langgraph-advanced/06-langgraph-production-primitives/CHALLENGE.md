# Challenge 16-06: Multi-Thread Time-Travel Incident Replay Console

> **Status:** Unsolved Challenge — Implement this yourself using `ToolNode`, `SqliteSaver` checkpoint forking, `RetryPolicy`, and `CachePolicy` from [main.py](./main.py).

## Real-World Scenario
Your SRE team wants an interactive deployment & incident recovery console supporting:
1. Automated tool recovery when an agent supplies an invalid port or replica limit (`ToolNode(handle_tool_errors=...)` + `tools_condition`).
2. Rewinding past bad deployment steps via `get_state_history`, patching parameters with `update_state`, and listing all persisted sessions cleanly (`checkpointer.list(None)`).
3. Protecting unstable cloud APIs via `RetryPolicy` and caching expensive repeated lookups via `CachePolicy`.

---

## Requirements

Create `challenge_solution.py` inside this folder implementing:
1. **`ToolNode` + `tools_condition` ReAct Graph:** Wrap 3 SRE tools (`fetch_metrics`, `scale_replicas`, `rotate_canary`) inside `ToolNode(handle_tool_errors=True)` and verify live self-correction on invalid inputs.
2. **Thread Index + Time-Travel Replay:** Persist at least `3` `thread_id` runs into `SqliteSaver`, expose a helper listing threads with their latest node & timestamp, and fork an earlier `checkpoint_id` cleanly into a new validated timeline.
3. **Node Resilience + Cache Matrix:** Configure one flaky RPC node (`RetryPolicy(max_attempts=4)` recovering transient errors) and one expensive schema-lookup node (`CachePolicy(ttl=120)` proving cache hit skips duplicate calls), plus a deterministic prompt-chaining check gate (`<= 30 words` & ticket tag required).

---

## Acceptance Criteria
1. Local `pytest` test file (`test_challenge.py`) passes without network access, proving:
   - Flaky RPC node succeeds after transient failures without crashing.
   - `CachePolicy` executes expensive node `1` time for `3` repeated identical calls.
   - `fork_and_replay` preserves the original thread history intact while branching cleanly.
2. Live run completes end-to-end with `gemini-2.5-flash`.
