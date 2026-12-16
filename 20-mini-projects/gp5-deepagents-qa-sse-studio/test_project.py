"""Acceptance grading suite for GP-5 (DeepAgents Multimodal QA & FastAPI SSE Studio)."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

from fastapi.testclient import TestClient
from langgraph.store.memory import InMemoryStore

PROJECT_DIR = Path(__file__).resolve().parent
FIX_SPEC = importlib.util.spec_from_file_location("gp5_fixtures", PROJECT_DIR / "fixtures" / "studio_workspace.py")
assert FIX_SPEC and FIX_SPEC.loader
fixtures = importlib.util.module_from_spec(FIX_SPEC)
sys.modules[FIX_SPEC.name] = fixtures
FIX_SPEC.loader.exec_module(fixtures)

APP_SPEC = importlib.util.spec_from_file_location("gp5_app", PROJECT_DIR / "app.py")
assert APP_SPEC and APP_SPEC.loader
app = importlib.util.module_from_spec(APP_SPEC)
sys.modules[APP_SPEC.name] = app
APP_SPEC.loader.exec_module(app)


def test_00_fixtures_seed_workspace(tmp_path: Path):
    paths = fixtures.seed_deep_qa_workspace(tmp_path)
    assert paths["skill_md"].exists()
    dump = fixtures.make_heavy_dom_dump(24000)
    assert len(dump) > 20000 and "CONTRAST_TOO_LOW" in dump


def test_01_composite_backend_and_skill_frontmatter(tmp_path: Path):
    paths = fixtures.seed_deep_qa_workspace(tmp_path)
    backend = app.build_scoped_composite_backend(tmp_path, InMemoryStore())
    assert backend is not None

    meta = app.parse_skill_frontmatter(paths["skill_md"])
    assert meta["name"] == "visual-qa-auditor"
    assert "Visual QA Procedure" not in str(meta)  # body withheld until loaded!


def test_02_large_dom_context_eviction(tmp_path: Path):
    dump = fixtures.make_heavy_dom_dump(24000)
    evicted = app.evict_large_dom_output(dump, threshold_chars=4000, eviction_dir=tmp_path)
    assert evicted["evicted"] is True
    assert Path(evicted["path"]).exists()
    assert "CONTRAST_TOO_LOW" in evicted["tail_preview"]


def test_03_ui_spec_mismatch_detector():
    spec, bad_obs = fixtures.get_ui_spec_and_snapshots()
    defects = app.detect_ui_spec_mismatches(spec, bad_obs)
    assert len(defects) == 3  # missing badge, low contrast, overlap


def test_04_fastapi_sse_start_interrupt_and_resume():
    shared_state: dict = {}
    api = app.create_qa_sse_app(store=shared_state)
    client = TestClient(api)

    with client.stream("POST", "/runs/qa-thread-1/start") as resp:
        assert resp.status_code == 200
        body = "".join(resp.iter_text())
    assert "data:" in body
    assert "hitl_interrupt" in body

    res = client.post("/runs/qa-thread-1/resume", json={"approved": True, "reviewer": "lead@qa.test"})
    assert res.status_code == 200
    assert res.json()["status"] == "COMPLETED"
