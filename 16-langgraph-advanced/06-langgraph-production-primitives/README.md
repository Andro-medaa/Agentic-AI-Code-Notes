# Module 16-06: LangGraph Production Primitives (`ToolNode`, Time-Travel, `RetryPolicy` & `CachePolicy`)

**Concept Card:** [T-28 — LangGraph Production Internals, Full-Spec FastMCP & Prioritization](../../teaching/concept-cards/T-28-langgraph-internals-mcp-and-priority.md) *(added with Module 5)*  
**Challenge:** [CHALLENGE.md](./CHALLENGE.md) (Multi-Thread Time-Travel Incident Replay Console — unsolved)  
**Source Alignment:** Lance Martin (`aHCDrAbH_go`), CampusX Videos #11 (`Time Travel`), #14 (`Resume Chat`), #18 (`Tools`), Dr. Miradi (#14 `Self-Healing`) & Mark Kashef (#11)

---

## Core Ideas

Writing raw tool dispatch loops or rebuilding custom SQLite history queries misses built-in LangGraph primitives designed for production reliability:

1. **`ToolNode(handle_tool_errors=True)` + `tools_condition` (`langgraph.prebuilt`):** Automatically executes requested tools in parallel, catches raised tool exceptions as readable `ToolMessage` errors so the LLM can self-correct arguments, and routes cleanly back to `"assistant"` or `END`.
2. **True Time-Travel Forking + Thread Index (`SqliteSaver`):** Inspect checkpoints with `graph.get_state_history(cfg)`, pick a past snapshot (`snap.next == ("apply_stage",)`), mutate state cleanly via `graph.update_state(snap.config, ..., as_node=...)`, and replay a forked timeline with `graph.invoke(None, forked_cfg)` — plus list persisted `thread_id`s via `saver.list(None)`.
3. **Node `RetryPolicy` & `CachePolicy(InMemoryCache)`:** Attach exponential/transient backoff directly to nodes (`retry_policy=RetryPolicy(...)`) and deduplicate expensive deterministic calls (`cache_policy=CachePolicy(ttl=60)` + `compile(cache=InMemoryCache())`).
4. **Prompt Chaining With Deterministic Code Gates (`aHCDrAbH_go`):** Enforce format/ticket/length invariants between chained LLM steps without trusting prompt instructions alone.

---

## 5-Stage Learning Loop

1. **Run Live Primitives Demo:**
   ```powershell
   python "16-langgraph-advanced/06-langgraph-production-primitives/main.py"
   ```
2. **Verify Deterministic Unit Tests:**
   ```powershell
   pytest "16-langgraph-advanced/06-langgraph-production-primitives/test_lesson.py" -v
   ```
3. **Inspect Forked Checkpoints:** Trace `thread-alpha` original vs. forked checkpoint IDs.
4. **Solve Challenge:** Implement [CHALLENGE.md](./CHALLENGE.md).

---

## What We Learned (Observed From Live Run)

Running [main.py](./main.py) live against `gemini-2.5-flash` (`16s`, exit code `0`) and [test_lesson.py](./test_lesson.py) (`3/3` passed in `4.51s`):

| Experiment | Observed Live Result |
| :--- | :--- |
| **Part A (`ToolNode` + `tools_condition`)** | Executed `2` tools (`get_service_status` $\rightarrow$ `scale_service(replicas=4)`) cleanly; offline unit test caught `ValueError(-1)` inside `ToolNode` and recovered to `replicas=3` |
| **Part B (Time-Travel & Thread Index)** | Original `thread-alpha` applied **`prod-risky`**; rewinding & forking via `update_state(..., as_node="plan_rollout")` replayed **`staging-safe`**; `saver.list(None)` listed `['thread-alpha', 'thread-beta']` |
| **Part C (`RetryPolicy`, `CachePolicy` & Gate)** | Transient `ConnectionError` recovered on attempt 3 (`rpc_attempts=4` across 2 runs), `cached_lookup` ran **`1` time across `2` invokes**, and gated prompt chain included `[REL-404]` cleanly |
