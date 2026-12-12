"""Deterministic unit tests for 06-05 Reliability, Mutant Auditing & Trace Forensics."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parent / "main.py"
SPEC = importlib.util.spec_from_file_location("eval_reliability_forensics_0605", MODULE_PATH)
assert SPEC and SPEC.loader
mod = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = mod
SPEC.loader.exec_module(mod)


def test_pass_power_k_collapses_when_pass_at_k_stays_high():
    # n=6 tasks, c=4 passed:
    # - At k=2: pass@2 = 1 - C(2,2)/C(6,2) = 14/15 (~0.933), pass^2 = C(4,2)/C(6,2) = 6/15 (0.400)
    # - At k=4: pass@4 = 1.000 (since only 2 failures exist), while pass^4 = 1/15 (~0.067)!
    assert abs(mod.unbiased_pass_at_k(6, 4, 2) - (14.0 / 15.0)) < 1e-9
    assert abs(mod.unbiased_pass_power_k(6, 4, 2) - (6.0 / 15.0)) < 1e-9
    assert mod.unbiased_pass_at_k(6, 4, 4) == 1.0
    assert abs(mod.unbiased_pass_power_k(6, 4, 4) - (1.0 / 15.0)) < 1e-9
    assert mod.unbiased_pass_power_k(6, 3, 4) == 0.0
    assert mod.unbiased_pass_power_k(6, 6, 4) == 1.0


def test_macro_mcc_penalizes_always_zero_naive_detector_on_rare_defects():
    y_true = {
        "wrong_numbers": [0, 1, 0, 0, 0, 0],
        "illegible_layout": [0, 0, 1, 0, 0, 0],
        "truncated_labels": [0, 0, 1, 1, 0, 0],
    }
    # Naive detector catches wrong_numbers but predicts 0 everywhere else -> low macro_mcc
    naive_pred = {
        "wrong_numbers": [0, 1, 0, 0, 0, 0],
        "illegible_layout": [0, 0, 0, 0, 0, 0],
        "truncated_labels": [0, 0, 0, 0, 0, 0],
    }
    perfect_pred = {k: list(v) for k, v in y_true.items()}

    naive_score, per_naive = mod.macro_mcc(y_true, naive_pred)
    perfect_score, _ = mod.macro_mcc(y_true, perfect_pred)
    assert abs(naive_score - (1.0 / 3.0)) < 1e-9
    assert per_naive["illegible_layout"] == 0.0
    assert abs(perfect_score - 1.0) < 1e-9


def test_mutant_verifier_audit_flags_bypass_and_abc_nop_leakage():
    suite = {item["name"]: item for item in mod.build_artifact_suite()[:4]}
    audit = mod.audit_verifier_mutants(mod.evaluate_chart_report_deterministic, suite)
    assert audit["scores"]["oracle"] == 1.0
    assert audit["scores"]["nop"] == 0.0
    assert audit["scores"]["wrong_data_mutant"] == 0.0
    assert audit["scores"]["illegible_bypass_mutant"] == 1.0
    assert audit["abc_nop_leaked"] is False
    assert audit["bypass_blindspot_detected"] is True

    # Simulate an ABC-broken verifier that returns 1.0 when metrics are empty
    broken_abc_verifier = lambda artifact: 1.0 if not artifact.get("non_empty") else 0.0
    abc_audit = mod.audit_verifier_mutants(broken_abc_verifier, suite)
    assert abc_audit["abc_nop_leaked"] is True


def test_hodoscope_density_diff_surfaces_timeout_and_git_history_anomalies():
    traces_v1 = [
        {"trace_id": "a1", "passed": True, "steps": [{"tool": "bash", "arg": "git log --all -p"}]},
        {"trace_id": "a2", "passed": False, "steps": [{"tool": "edit", "arg": "app.py"}]},
    ]
    traces_v2 = [
        {"trace_id": "b1", "passed": False, "steps": [{"tool": "env", "arg": "timeout_abort_45s"}]},
        {"trace_id": "b2", "passed": False, "steps": [{"tool": "env", "arg": "timeout_abort_45s"}]},
    ]
    clusters = mod.density_diff_clusters(traces_v1, traces_v2, top_k=3)
    top_sigs = {c["action_sig"] for c in clusters}
    assert "env:timeout_abort" in top_sigs
    assert "bash:git_history_inspect" in top_sigs
    timeout_row = next(c for c in clusters if c["action_sig"] == "env:timeout_abort")
    assert timeout_row["abs_density_diff"] == 1.0
    assert timeout_row["fail_rate_when_seen"] == 1.0
