# Gate Project 3 (`GP-3`): Hardened MCP Coding & Self-Improving Data-Ops Workbench

> **Milestone Checkpoint:** Complete after finishing **Phases `09`–`14`** (`09-real-tools/`, `10-security/`, `11-prompting/`, `12-memory/`, `13-protocols/`, `14-cost/`).  
> **Domain:** SWE / Security / FinOps · **Status:** Unsolved Starter Pack

---

## Architecture Overview

Combine runtime sandboxing, memory hygiene, MCP tool isolation, and cost optimization into a cohesive coding-ops workbench:

```mermaid
flowchart LR
  Q["Incoming Query"] --> RC["Router + Semantic Cache<br/>(14-01..14-02)"]
  RC --> MEM["Mem0 CRUD + SkillWeaver + TroVE<br/>(12-01..12-05)"]
  MEM --> SEC["Zero-Width Strip + AgentDojo + AI Control<br/>(10-01..10-04)"]
  SEC --> CODE["CodeAct Sandbox + MCP_API_KEY Broker + Diffs<br/>(09-01..09-05 / 13-01..13-02)"]
```

---

## Concept-to-Function Traceability Matrix

| Module Covered | Concept Applied in `app.py` | Required Function / Class |
| :--- | :--- | :--- |
| `09-01`..`09-05` | Line-number-free unified diff, orphan `tool_call_id` healing, `CodeAct` + HTTP broker | `apply_unified_diff_no_linenums`, `recover_orphaned_tools`, `run_brokered_codeact` |
| `10-01`..`10-04` | Unicode smuggling strip, trailing injection quarantine, pre-exec `AI Control` | `sanitize_and_ai_control` |
| `11-01`..`11-03` | Pydantic structured output schema | `PatchProposal` |
| `12-01`..`12-05` | `Mem0` CRUD, `SkillWeaver` AST+unit gate, `TroVE` pruning | `WorkbenchMemory` |
| `13-01`..`13-02` | `asyncio.Queue` agent bus & brokered MCP requests | `relay_via_async_bus`, `run_brokered_codeact` |
| `14-01`..`14-02` | Complexity model routing + normalized semantic cache | `SemanticCacheAndRouter` |

---

## Step-by-Step Build & Red-to-Green Workflow

1. **Confirm baseline (`1 passed`, `5 failed`):**
   ```powershell
   pytest "20-mini-projects/gp3-hardened-mcp-coding-workbench/test_project.py" -v
   ```
2. **Implement [app.py](./app.py)** cleanly until all **`6/6` tests pass**, then proceed to `15`–`16` and `GP-4`.
