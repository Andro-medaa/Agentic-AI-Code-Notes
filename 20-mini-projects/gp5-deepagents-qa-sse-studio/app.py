"""
GP-5: DeepAgents Multimodal QA & FastAPI SSE Studio (Milestone Gate after 17–18).

Builds cumulatively on GP-1..GP-4 (`01–16`) by mastering DeepAgents & Multimodal/Serving (`17`–`18`):
  - `17-01`: `write_todos` planning discipline (`TodoListMiddleware`)
  - `17-02`: `CompositeBackend` (`FilesystemBackend` / `StoreBackend` / `FilesystemPermission` scoping)
  - `17-03`: Large tool-result context eviction (`/large_tool_results/`) + targeted summary
  - `17-04`: `SubAgent(mode='isolated')` vs `SubAgent(mode='fork')` & `CompiledSubAgent`
  - `17-05`: `SKILL.md` progressive disclosure frontmatter loader
  - `17-06 & 18-03`: `interrupt_on` HITL pause + FastAPI SSE stream (`POST /runs/{id}/start`, `POST /runs/{id}/resume`)
  - `18-01 & 18-02`: Multimodal UI spec-vs-snapshot defect verification & Playwright act-verify state assertions
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from fastapi import FastAPI
from langgraph.store.base import BaseStore

load_dotenv()


def build_scoped_composite_backend(root_dir: Path, store: BaseStore) -> Any:
    """
    [17-02] Construct a `deepagents.backends.CompositeBackend` where:
      - default is `StateBackend`
      - `"/src/"` and `"/skills/"` mount `FilesystemBackend(root_dir=..., virtual_mode=True)` (read-only permissions)
      - `"/memories/"` mounts `StoreBackend(namespace=lambda _rt: ("qa-studio", "global"))`
      - `"/reports/"` mounts a writable `FilesystemBackend` under `root_dir / "reports"`.
    """
    raise NotImplementedError("TODO (17-02): Implement CompositeBackend with read-only /src/ & /skills/ routes.")


def evict_large_dom_output(
    raw_text: str,
    *,
    threshold_chars: int = 4000,
    eviction_dir: Path,
    filename: str = "dom_snapshot.txt",
) -> dict[str, Any]:
    """
    [17-03] When `len(raw_text) > threshold_chars`, persist full content to `eviction_dir / filename`
    and return `{"evicted": True, "path": str(...), "total_chars": len(raw_text), "tail_preview": raw_text[-200:]}`.
    Otherwise return `{"evicted": False, "content": raw_text}`.
    """
    raise NotImplementedError("TODO (17-03): Implement automatic large tool-result eviction.")


def parse_skill_frontmatter(skill_md_path: Path) -> dict[str, str]:
    """
    [17-05] Extract ONLY YAML frontmatter keys (`name`, `description`) from `SKILL.md`
    for low-token progressive disclosure (must NOT include the full markdown body!).
    """
    raise NotImplementedError("TODO (17-05): Implement SKILL.md YAML frontmatter progressive loader.")


def detect_ui_spec_mismatches(
    expected_spec: dict[str, Any],
    observed_snapshot: dict[str, Any],
) -> list[str]:
    """
    [18-01 / 18-02] Compare multimodal/DOM snapshot against `expected_spec`. Return list of clear defect strings
    catching missing required elements, contrast violations (`contrast_ratio < min_contrast_ratio`),
    element overlap when `allow_overlap is False`, or numeric `expected_total_usd` mismatch.
    """
    raise NotImplementedError("TODO (18-01 / 18-02): Implement UI spec vs. snapshot defect detector.")


def create_qa_sse_app(store: dict[str, Any] | None = None) -> FastAPI:
    """
    [17-06 & 18-03] Build a FastAPI app implementing a durable SSE workflow:
      - `POST /runs/{thread_id}/start` -> streams SSE events (`event: todo`, `event: hitl_interrupt`)
        pausing at `interrupt_on` BEFORE deploying QA report fixes (`state[thread_id] = "INTERRUPTED"`).
      - `POST /runs/{thread_id}/resume` with JSON `{"approved": bool, "reviewer": str}` -> marks
        thread `COMPLETED` (if approved) or `REJECTED` (if False) and returns `{"thread_id": ..., "status": ...}`.
    """
    raise NotImplementedError("TODO (17-06 / 18-03): Implement FastAPI SSE + HITL resume server.")
