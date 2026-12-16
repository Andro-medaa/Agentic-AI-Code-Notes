# Gate Project 5 (`GP-5`): DeepAgents Multimodal QA & FastAPI SSE Studio

> **Milestone Checkpoint:** Complete after finishing **`17-deep-agents/`** and **`18-multimodal-and-serving/`**.  
> **Domain:** Browser / Vision / Production Serving · **Status:** Unsolved Starter Pack

---

## Architecture Overview

Combine `deepagents` virtual filesystems, context eviction, and progressive `SKILL.md` loading with multimodal UI spec assertions and a durable FastAPI SSE pause/resume server:

```mermaid
flowchart LR
  C["SSE Client POST /runs/{id}/start"] --> API["FastAPI SSE Server<br/>(18-03)"]
  API --> DA["CompositeBackend + SKILL.md<br/>(17-01..17-05)"]
  DA --> EV["24KB DOM Eviction<br/>(17-03)"]
  EV --> VQA["UI Spec & Contrast Check<br/>(18-01..18-02)"]
  VQA -->|"interrupt_on"| PAUSE["SSE hitl_interrupt -> POST /resume<br/>(17-06 / 18-03)"]
```

---

## Concept-to-Function Traceability Matrix

| Module Covered | Concept Applied in `app.py` | Required Function / Contract |
| :--- | :--- | :--- |
| `17-01`, `17-02` | `CompositeBackend` routing `/src/`, `/skills/`, `/memories/`, `/reports/` | `build_scoped_composite_backend` |
| `17-03` | Auto-evicting oversized DOM payloads to `/large_tool_results/` | `evict_large_dom_output` |
| `17-05` | Reading `SKILL.md` frontmatter without bloating prompts | `parse_skill_frontmatter` |
| `18-01`, `18-02` | Multimodal / Playwright snapshot vs. JSON spec verification | `detect_ui_spec_mismatches` |
| `17-06`, `18-03` | FastAPI SSE stream pausing on HITL + HTTP `resume` | `create_qa_sse_app` |

---

## Step-by-Step Build & Red-to-Green Workflow

1. **Confirm baseline (`1 passed`, `4 failed`):**
   ```powershell
   pytest "20-mini-projects/gp5-deepagents-qa-sse-studio/test_project.py" -v
   ```
2. **Implement [app.py](./app.py)** cleanly until all **`5/5` tests pass**, then proceed to `22`–`23` and `GP-6` (the final gate!).
