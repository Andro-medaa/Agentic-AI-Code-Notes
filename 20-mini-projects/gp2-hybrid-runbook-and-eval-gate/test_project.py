"""Acceptance grading suite for GP-2 (Hybrid Runbook Triage & Eval Release Bench)."""

from __future__ import annotations

import asyncio
import importlib.util
import json
import sys
from pathlib import Path

import pytest

PROJECT_DIR = Path(__file__).resolve().parent
FIX_SPEC = importlib.util.spec_from_file_location("gp2_fixtures", PROJECT_DIR / "fixtures" / "runbooks_and_traces.py")
assert FIX_SPEC and FIX_SPEC.loader
fixtures = importlib.util.module_from_spec(FIX_SPEC)
sys.modules[FIX_SPEC.name] = fixtures
FIX_SPEC.loader.exec_module(fixtures)

APP_SPEC = importlib.util.spec_from_file_location("gp2_app", PROJECT_DIR / "app.py")
assert APP_SPEC and APP_SPEC.loader
app = importlib.util.module_from_spec(APP_SPEC)
sys.modules[APP_SPEC.name] = app
APP_SPEC.loader.exec_module(app)


def test_00_fixtures_load_cleanly():
    docs = fixtures.get_sre_runbook_docs()
    suite = fixtures.get_mutant_report_suite()
    v1, v2 = fixtures.get_cohort_traces()
    assert len(docs) == 4
    assert {item["name"] for item in suite} == {"oracle", "nop", "wrong_data_mutant", "illegible_bypass_mutant"}
    assert len(v1) == 4 and len(v2) == 4


def test_01_rrf_hybrid_search_recovers_exact_error_code():
    docs = fixtures.get_sre_runbook_docs()
    # Dense embeddings mistakenly rank generic Redis/DNS docs ahead of exact Stripe error code!
    bad_dense_ranks = ["rb-redis-evict", "rb-dns-fail", "rb-pg-lock", "rb-pool-429"]
    hits = app.rrf_hybrid_search(
        "Fix ERR_STRIPE_429_POOL in checkout-worker",
        docs,
        bad_dense_ranks,
        top_k=2,
    )
    assert hits[0]["doc_id"] == "rb-pool-429"
    assert hits[0]["rrf_score"] > 0.0


def test_02_async_stream_triage_emits_multi_mode_events():
    async def run():
        async def f_logs(inc: str) -> str:
            await asyncio.sleep(0.02)
            return f"{inc}: ERR_STRIPE_429_POOL"

        async def f_metrics(inc: str) -> str:
            await asyncio.sleep(0.02)
            return f"{inc}: wait_ms=980"

        events = []
        async for ev in app.stream_concurrent_triage("INC-77", f_logs, f_metrics):
            events.append(ev)
        return events

    events = asyncio.run(run())
    modes = {e.get("mode") for e in events}
    assert {"custom", "updates"}.issubset(modes)


def test_03_trajectory_verifier_enforces_ordered_tools():
    assert app.verify_triage_trajectory(["hybrid_search", "extra_grep", "verify_metrics", "cite_runbook"]) is True
    assert app.verify_triage_trajectory(["cite_runbook", "hybrid_search", "verify_metrics"]) is False


def test_04_reliability_pass_power_k_mutant_audit_and_macro_mcc():
    res = app.evaluate_reliability_and_mutants(
        [True, True, True, True, False, False],
        k_consistency=4,
        mutant_suite=fixtures.get_mutant_report_suite(),
    )
    assert abs(res["pass_at_k"] - 1.0) < 1e-6
    assert abs(res["pass_power_k"] - (1.0 / 15.0)) < 1e-6
    assert res["mutant_scores"]["oracle"] == 1.0
    assert res["mutant_scores"]["nop"] == 0.0
    assert res["bypass_blindspot"] is True
    assert res["hybrid_macro_mcc"] > res["det_macro_mcc"]


def test_05_hodoscope_density_diff_and_structured_jsonl_logging(tmp_path: Path):
    v1, v2 = fixtures.get_cohort_traces()
    top = app.hodoscope_density_diff(v1, v2, top_k=3)
    top_actions = {row["action"] for row in top}
    assert "env:timeout_abort_30s" in top_actions

    log_file = tmp_path / "gp2_eval.jsonl"
    app.log_structured_eval_run(log_file, run_id="r1", prompt_version="v2", metrics={"pass_power_4": 0.8}, latency_ms=142.5)
    lines = log_file.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 1
    parsed = json.loads(lines[0])
    assert parsed["run_id"] == "r1" and parsed["latency_ms"] == 142.5
