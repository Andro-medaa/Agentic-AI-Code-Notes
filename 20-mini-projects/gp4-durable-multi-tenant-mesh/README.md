# Gate Project 4 (`GP-4`): Durable Multi-Tenant Supply-Chain & Compliance Mesh

> **Milestone Checkpoint:** Complete after finishing **Part 3 Modern Frameworks (`15-langchain-v1-harness/` & `16-langgraph-advanced/`)**.  
> **Domain:** Logistics / SWE Compliance · **Status:** Unsolved Starter Pack

---

## Architecture Overview

Upgrade your `GP-1`–`GP-3` primitives to modern **LangChain v1+ Middleware** (`create_agent`, `ToolRuntime`, `@wrap_tool_call`) and **LangGraph Advanced Orchestration** (`Send(...)` dynamic map-reduce, `Command(graph=Command.PARENT)` subgraph escalations, `@entrypoint`/`@task` crash replay, and `RemainingSteps` safety).

```mermaid
flowchart LR
  IN["Tenant Request + Files<br/>(15-03 ToolRuntime)"] --> MW["@wrap_tool_call PII + Offload<br/>(15-01 / 15-02 / 15-04)"]
  MW --> FAN["Send() Dynamic Map-Reduce<br/>(16-01)"]
  FAN --> SUB["Nested Subgraph + Command.PARENT<br/>(16-02 / 16-03)"]
  SUB --> EP["@entrypoint + @task Crash Replay<br/>(16-04)"]
  EP --> LIM["RemainingSteps Partial Wrap-Up<br/>(16-05)"]
```

---

## Concept-to-Function Traceability Matrix

| Module Covered | Concept Applied in `app.py` | Required Function / Contract |
| :--- | :--- | :--- |
| `15-01`, `15-02`, `15-04` | `@wrap_tool_call` middleware for PII redaction & output offloading | `build_offloading_pii_tool_wrapper` |
| `15-03`, `15-05` | `ToolRuntime` server-injected tenant scope + structured schema escalation | `inspect_tenant_warehouses_via_runtime`, `DetailedComplianceAudit` |
| `16-01` | Dynamic `Send(...)` parallel worker fan-out + `operator.add` reducer | `build_send_audit_graph` |
| `16-02`, `16-03` | Nested subgraphs escalating via `Command(graph=Command.PARENT)` | `build_nested_escalation_graph` |
| `16-04` | Functional API `@entrypoint` + `@task` crash-safe deterministic replay | `build_durable_batch_entrypoint` |
| `16-05` | `RemainingSteps` graceful wrap-up before `GraphRecursionError` | `step_budget_guard_node` |

---

## Step-by-Step Build & Red-to-Green Workflow

1. **Confirm baseline (`1 passed`, `5 failed`):**
   ```powershell
   pytest "20-mini-projects/gp4-durable-multi-tenant-mesh/test_project.py" -v
   ```
2. **Implement [app.py](./app.py)** cleanly until all **`6/6` tests pass**, then proceed to `17`–`18` and `GP-5`.
