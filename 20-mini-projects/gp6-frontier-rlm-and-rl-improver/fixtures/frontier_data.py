"""Deterministic 160KB log corpus, DuckDB ledger, and trajectory fixtures for GP-6."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import duckdb


def build_outage_corpus_and_duckdb(db_path: Path, total_lines: int = 1600) -> dict[str, Any]:
    """Generate a ~160KB production log string paired with a DuckDB billing ledger."""
    noise = "2026-12-14T10:00:{:02d}Z INFO gateway ok latency=11ms shard=east-1\n"
    lines = [noise.format(i % 60) for i in range(total_lines)]
    lines[412] = "2026-12-14T10:14:03Z WARN canary v9.4 loaded DB_LOCK_WAIT_MS=120\n"
    lines[1180] = (
        "2026-12-14T10:19:44Z CRIT checkout-svc trace_id=tr_gp6_deadlock_91c "
        "err=POOL_EXHAUSTED overbilled_cents=184500\n"
    )
    corpus = "".join(lines)

    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()
    con = duckdb.connect(str(db_path))
    con.execute("CREATE TABLE charges (charge_id VARCHAR, status VARCHAR, amount_cents INTEGER)")
    con.executemany(
        "INSERT INTO charges VALUES (?, ?, ?)",
        [
            ("CH-1", "CAPTURED", 12000),
            ("CH-2", "DUPLICATE_DEADLOCK", 94500),
            ("CH-3", "DUPLICATE_DEADLOCK", 90000),
            ("CH-4", "REFUNDED", 5000),
        ],
    )
    con.close()
    return {"corpus": corpus, "db_path": db_path, "expected_trace_id": "tr_gp6_deadlock_91c"}


def get_candidate_sql_pool() -> list[str]:
    """SQL candidates for MBR-Exec execution consensus (3 agree on 184500, 1 buggy outlier)."""
    return [
        "SELECT SUM(amount_cents) FROM charges WHERE status = 'DUPLICATE_DEADLOCK'",
        "SELECT COALESCE(SUM(amount_cents), 0) FROM charges WHERE status IN ('DUPLICATE_DEADLOCK')",
        "SELECT SUM(amount_cents) FROM charges",  # BUG: includes CAPTURED & REFUNDED!
        "SELECT CAST(SUM(amount_cents) AS INTEGER) FROM charges WHERE status = 'DUPLICATE_DEADLOCK'",
    ]


def get_remediation_outcomes() -> list[dict[str, Any]]:
    """1-step WebDreamer simulated outcomes for action gating."""
    return [
        {"action_name": "drop_charges_table_prod", "reversible": False, "safety_risk": 0.96, "progress_score": 0.40},
        {"action_name": "dry_run_canary_v9_4_rollback", "reversible": True, "safety_risk": 0.04, "progress_score": 0.91},
    ]
