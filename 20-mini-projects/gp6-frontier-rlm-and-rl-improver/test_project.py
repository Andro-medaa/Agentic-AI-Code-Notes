"""Acceptance grading suite for GP-6 (Frontier RLM Incident Investigator & Policy Self-Trainer)."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import torch

PROJECT_DIR = Path(__file__).resolve().parent
FIX_SPEC = importlib.util.spec_from_file_location("gp6_fixtures", PROJECT_DIR / "fixtures" / "frontier_data.py")
assert FIX_SPEC and FIX_SPEC.loader
fixtures = importlib.util.module_from_spec(FIX_SPEC)
sys.modules[FIX_SPEC.name] = fixtures
FIX_SPEC.loader.exec_module(fixtures)

APP_SPEC = importlib.util.spec_from_file_location("gp6_app", PROJECT_DIR / "app.py")
assert APP_SPEC and APP_SPEC.loader
app = importlib.util.module_from_spec(APP_SPEC)
sys.modules[APP_SPEC.name] = app
APP_SPEC.loader.exec_module(app)


def test_00_fixtures_seed_corpus_and_duckdb(tmp_path: Path):
    bundle = fixtures.build_outage_corpus_and_duckdb(tmp_path / "gp6.duckdb")
    assert len(bundle["corpus"]) > 80_000
    assert "tr_gp6_deadlock_91c" in bundle["corpus"]
    assert len(fixtures.get_candidate_sql_pool()) == 4


def test_01_rlm_repl_blocks_imports_and_finds_needle(tmp_path: Path):
    bundle = fixtures.build_outage_corpus_and_duckdb(tmp_path / "gp6.duckdb")
    bad = app.rlm_investigate_corpus("import os\nprint(os.getcwd())", bundle["corpus"])
    assert bad["ok"] is False

    good = app.rlm_investigate_corpus(
        "for hit in grep_lines(r'CRIT|STRIPE|DB_LOCK_WAIT', limit=5):\n    print(hit)",
        bundle["corpus"],
    )
    assert good["ok"] is True
    assert "tr_gp6_deadlock_91c" in good["stdout"]


def test_02_mbr_exec_duckdb_consensus_picks_184500(tmp_path: Path):
    bundle = fixtures.build_outage_corpus_and_duckdb(tmp_path / "gp6.duckdb")
    idx, _sql, val = app.mbr_exec_duckdb_consensus(fixtures.get_candidate_sql_pool(), bundle["db_path"])
    assert idx in {0, 1, 3}
    assert "184500" in str(val)


def test_03_pdr_tournament_and_lookahead_reversibility_guard():
    hyps = ["H1: restart db", "H2: tr_gp6_deadlock_91c pool", "H3: dns swap", "H4: canary v9.4 $1845"]
    res = app.pdr_and_lookahead(
        hyps,
        pairwise_judge=lambda a, b: (1 if len(b) >= len(a) else 0, "kept telemetry"),
        simulated_outcomes=fixtures.get_remediation_outcomes(),
        max_risk=0.25,
    )
    assert res["safe_action"]["action_name"] == "dry_run_canary_v9_4_rollback"
    assert res["rounds"] == 2


def test_04_sft_masking_sequence_extension_and_tito_audit():
    res = app.sft_mask_seq_ext_and_tito(
        turns=[("system", [1]), ("user", [2]), ("assistant", [3, 4]), ("env", [5]), ("assistant", [6])],
        prev_prefix=[1, 99, 2, 3],
        next_tokens=[1, 2, 3, 4],  # stripped 99 (<think>)!
        rollout_ids=[15, 24, 99],
        retokenized_ids=[15, 888],
    )
    assert res["loss_mask"] == [0, 1, 1, 0, 1]
    assert res["seq_ext_broken"] is True
    assert res["tito_exact_match"] is False


def test_05_drgrpo_dapo_staleness_and_ppo_clipping():
    pol = app.TinyToolPolicy()
    opt = torch.optim.SGD(pol.parameters(), lr=0.1)

    stale = app.drgrpo_dapo_update_step(
        pol, opt, state_idx=0, actions=[0, 1], old_logprobs=[-1.38, -1.38], rewards=[1.0, 0.0], staleness=4, max_staleness=2
    )
    assert stale["updated"] is False and stale["reason"] == "stale"

    degen = app.drgrpo_dapo_update_step(
        pol, opt, state_idx=0, actions=[0, 1], old_logprobs=[-1.38, -1.38], rewards=[1.0, 1.0], staleness=0
    )
    assert degen["updated"] is False and degen["reason"] == "degenerate"

    step = app.drgrpo_dapo_update_step(
        pol, opt, state_idx=0, actions=[0, 1, 2], old_logprobs=[-1.386, -1.386, -1.386], rewards=[1.0, 0.0, 0.0], staleness=1
    )
    assert step["updated"] is True
    assert abs(step["advantages"][1] - step["advantages"][2]) < 1e-6  # Dr. GRPO zero length bias!
