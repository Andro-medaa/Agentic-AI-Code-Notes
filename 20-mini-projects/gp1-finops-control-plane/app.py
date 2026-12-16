"""
GP-1: Crash-Safe FinOps Disbursement & Procurement Control Plane (Milestone Gate after 01–04).

Your goal: Implement every TODO below so all tests in `test_project.py` pass without modifying the test file.
Each function maps explicitly back to modules `01-01` through `04-04` (see `README.md`).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Literal, TypedDict

from dotenv import load_dotenv
from pydantic import BaseModel, Field

load_dotenv()

CHAT_MODEL = "gemini-2.5-flash"
HITL_APPROVAL_THRESHOLD_USD = 500.0

# ---------------------------------------------------------------------------
# Contracts & Schemas (Keep Signatures Intact for Grading Suite)
# ---------------------------------------------------------------------------


class RouteDecision(BaseModel):
    """Structured intent routing output (02-01)."""

    intent: Literal["VENDOR_PAYOUT", "BULK_AUDIT", "POLICY_QA"]
    confidence: float = Field(ge=0.0, le=1.0)
    reason: str = ""


class CritiqueVerdict(BaseModel):
    """Reflection critic verdict over a proposed execution plan (02-03)."""

    approved: bool
    violations: list[str] = Field(default_factory=list)
    revised_notes: str = ""


@dataclass
class HandoffEnvelope:
    """Typed multi-agent baton passed between Creator, Verifier, and Treasury workers (03-02)."""

    task_id: str
    from_role: str
    to_role: str
    payload: dict[str, Any]
    hop_count: int = 0


class DisbursementState(TypedDict, total=False):
    """Persistent LangGraph state stored via SqliteSaver (04-02 / 04-03 / 04-04)."""

    request_text: str
    vendor_id: str
    invoice_id: str
    amount_usd: float
    idempotency_key: str
    status: str  # "PLANNED" | "AWAITING_APPROVAL" | "PAID" | "ROLLED_BACK" | "REJECTED"
    approver: str
    tx_ref: str
    audit_log: list[str]


# ---------------------------------------------------------------------------
# Starter Stubs to Implement (One Per Core Capability 01–04)
# ---------------------------------------------------------------------------


def route_request(request_text: str, llm: Any = None) -> RouteDecision:
    """
    [02-01] Classify `request_text` into `VENDOR_PAYOUT`, `BULK_AUDIT`, or `POLICY_QA`.
    If confidence < 0.70, default safely to `POLICY_QA` so risky payouts do not auto-trigger.
    """
    raise NotImplementedError("TODO (02-01): Implement structured request router.")


def trim_history_preserving_invariants(
    messages: list[dict[str, Any]],
    pinned_invariants: dict[str, Any],
    max_recent_messages: int = 4,
) -> list[dict[str, Any]]:
    """
    [01-03] Trim chat history to a bounded window WITHOUT:
      1. Losing `pinned_invariants` (inject/keep a pinned system summary at index 0), OR
      2. Splitting an assistant message with `tool_calls` from its matching `tool` replies.
    """
    raise NotImplementedError("TODO (01-03): Implement invariant-pinned, tool-pair-safe context window.")


def run_bounded_react(
    goal: str,
    tools: dict[str, Callable[..., Any]],
    step_llm: Callable[[list[dict[str, Any]]], dict[str, Any]],
    *,
    max_steps: int = 5,
) -> dict[str, Any]:
    """
    [01-01 & 01-02] Execute a ReAct loop calling registered `tools`.
    Stop cleanly if `step_llm` emits final answer OR break early with status='CIRCUIT_BREAKER' if:
      - step count exceeds `max_steps`, OR
      - the agent repeats the exact same (tool, serialized_args) call consecutively.
    """
    raise NotImplementedError("TODO (01-01 / 01-02): Implement bounded ReAct loop with circuit breaker.")


def build_and_reflect_plan(
    invoice_id: str,
    requested_amount_usd: float,
    db_path: Path,
) -> CritiqueVerdict:
    """
    [02-02 & 02-03] Inspect vendor budget & invoice status in `db_path`, propose a payout plan,
    and run reflection checks rejecting plans when:
      - invoice status != 'APPROVED', OR
      - requested_amount_usd > vendor available_budget_usd, OR
      - requested_amount_usd <= 0.
    """
    raise NotImplementedError("TODO (02-02 / 02-03): Implement budget/status reflection check.")


def run_orchestrator_with_handoff(
    task_id: str,
    payload: dict[str, Any],
    *,
    max_hops: int = 3,
) -> HandoffEnvelope:
    """
    [03-01 & 03-02] Coordinate Creator -> Verifier -> Treasury handoffs using `HandoffEnvelope`.
    Reject or halt with ValueError if `hop_count >= max_hops` (anti-ping-pong guard).
    """
    raise NotImplementedError("TODO (03-01 / 03-02): Implement typed HandoffEnvelope orchestration.")


def execute_idempotent_disbursement_saga(
    db_path: Path,
    *,
    vendor_id: str,
    amount_usd: float,
    idempotency_key: str,
    rail_fn: Callable[[str, float], str],
) -> dict[str, Any]:
    """
    [04-04] Perform crash-safe disbursement with Saga rollback:
      1. If `idempotency_key` already exists in `idempotency_ledger`, return stored result immediately
         with `replayed=True` (never reserve or wire funds twice!).
      2. Reserve `amount_usd` (`available_budget_usd -= amount`, `reserved_usd += amount`).
      3. Call `rail_fn(vendor_id, amount_usd)`.
      4. On success: commit `reserved_usd -= amount`, insert `idempotency_ledger`, return `status='PAID'`.
      5. On exception from `rail_fn`: run Saga compensating action restoring `available_budget_usd += amount`
         and `reserved_usd -= amount`, returning `status='ROLLED_BACK'`.
    """
    raise NotImplementedError("TODO (04-04): Implement idempotent reservation + Saga compensating rollback.")


def build_disbursement_graph(db_path: Path, rail_fn: Callable[[str, float], str]) -> Any:
    """
    [04-01 / 04-02 / 04-03] Compile a LangGraph `StateGraph` backed by `SqliteSaver(db_path)`:
      - Validate invoice & reflect (`build_and_reflect_plan`)
      - Pause with `interrupt(...)` whenever `amount_usd > HITL_APPROVAL_THRESHOLD_USD` (`$500`),
        resuming via `Command(resume={"approved": True/False, "approver": "..."})`
      - On approval (or `<= $500`), execute `execute_idempotent_disbursement_saga(...)`.
    Return `(compiled_graph, sqlite_connection_or_checkpointer)`.
    """
    raise NotImplementedError("TODO (04-01 / 04-02 / 04-03): Implement durable SqliteSaver HITL StateGraph.")
