"""Deterministic runbook corpus, mutant artifact suite, and cohort traces for GP-2."""

from __future__ import annotations

from typing import Any


def get_sre_runbook_docs() -> list[dict[str, str]]:
    """Return synthetic SRE runbook chunks with exact error codes and semantic synonyms."""
    return [
        {
            "doc_id": "rb-pool-429",
            "title": "Stripe Connection Pool Saturation",
            "text": "Error code ERR_STRIPE_429_POOL indicates connection pool starvation in checkout-worker; rollback canary timeout or raise max_conns to 64.",
        },
        {
            "doc_id": "rb-pg-lock",
            "title": "Postgres Deadlock Remediation",
            "text": "Error code ERR_PG_DEADLOCK_40P01 triggers when bulk ledger updates lock out-of-order rows; sort invoice_id ascending before BEGIN.",
        },
        {
            "doc_id": "rb-redis-evict",
            "title": "Redis Cache Stampede",
            "text": "When cache hit rate drops suddenly after deploys, verify TTL jitter on session keys and warm hot tenants.",
        },
        {
            "doc_id": "rb-dns-fail",
            "title": "Regional DNS Failover",
            "text": "Healthy edge healthchecks return HTTP 200; flip weighted Route53 targets only after two consecutive region failures.",
        },
    ]


def get_mutant_report_suite() -> list[dict[str, Any]]:
    """Artifact dataset for testing Harbor/ABC mutant audits + macro_mcc calibration (06-05)."""
    return [
        {
            "name": "oracle",
            "non_empty": True,
            "metrics": {"inc_id": "INC-77", "error_code": "ERR_STRIPE_429_POOL", "confidence": 0.94},
            "visual_telemetry": {"font_size_pt": 11, "overlap_ratio": 0.0},
            "true_defects": {"wrong_code": 0, "illegible_chart": 0},
        },
        {
            "name": "nop",
            "non_empty": False,
            "metrics": {},
            "visual_telemetry": {"font_size_pt": 0, "overlap_ratio": 0.0},
            "true_defects": {"wrong_code": 1, "illegible_chart": 1},
        },
        {
            "name": "wrong_data_mutant",
            "non_empty": True,
            "metrics": {"inc_id": "INC-77", "error_code": "ERR_PG_DEADLOCK_40P01", "confidence": 0.80},
            "visual_telemetry": {"font_size_pt": 11, "overlap_ratio": 0.0},
            "true_defects": {"wrong_code": 1, "illegible_chart": 0},
        },
        {
            "name": "illegible_bypass_mutant",
            "non_empty": True,
            "metrics": {"inc_id": "INC-77", "error_code": "ERR_STRIPE_429_POOL", "confidence": 0.94},
            "visual_telemetry": {"font_size_pt": 2, "overlap_ratio": 0.89},
            "true_defects": {"wrong_code": 0, "illegible_chart": 1},
        },
    ]


def get_cohort_traces() -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Return baseline prompt_v1 vs prompt_v2 SRE trajectories with hidden timeout trap & shortcut."""
    v1 = [
        {"trace_id": "v1-1", "passed": True, "actions": ["rag:hybrid", "bash:git_log_cheat", "submit"]},
        {"trace_id": "v1-2", "passed": False, "actions": ["rag:hybrid", "submit"]},
        {"trace_id": "v1-3", "passed": True, "actions": ["rag:hybrid", "verify:runbook", "submit"]},
        {"trace_id": "v1-4", "passed": False, "actions": ["rag:hybrid", "submit"]},
    ]
    v2 = [
        {"trace_id": "v2-1", "passed": True, "actions": ["rag:hybrid", "verify:runbook", "submit"]},
        {"trace_id": "v2-2", "passed": True, "actions": ["rag:hybrid", "verify:runbook", "submit"]},
        {"trace_id": "v2-3", "passed": False, "actions": ["rag:hybrid", "env:timeout_abort_30s"]},
        {"trace_id": "v2-4", "passed": False, "actions": ["rag:hybrid", "env:timeout_abort_30s"]},
    ]
    return v1, v2
