"""Fixtures for GP-5 (DeepAgents Multimodal QA & FastAPI SSE Studio)."""

from __future__ import annotations

from pathlib import Path
from typing import Any


def seed_deep_qa_workspace(root_dir: Path) -> dict[str, Path]:
    """Create `/src/`, `/skills/visual-qa/SKILL.md`, and `/reports/` inside `root_dir`."""
    src_dir = root_dir / "src"
    skills_dir = root_dir / "skills" / "visual-qa"
    reports_dir = root_dir / "reports"
    src_dir.mkdir(parents=True, exist_ok=True)
    skills_dir.mkdir(parents=True, exist_ok=True)
    reports_dir.mkdir(parents=True, exist_ok=True)

    (src_dir / "checkout_ui.html").write_text(
        '<main><button id="pay" style="top:10px;left:10px">Pay Now</button></main>\n',
        encoding="utf-8",
    )
    (skills_dir / "SKILL.md").write_text(
        "---\n"
        "name: visual-qa-auditor\n"
        "description: Audit rendered checkout screenshots against JSON accessibility & layout specs.\n"
        "---\n\n"
        "# Visual QA Procedure\n"
        "1. Verify button overlap == False and contrast_ratio >= 4.5.\n"
        "2. Confirm invoice total matches observed UI badge.\n",
        encoding="utf-8",
    )
    return {"src": src_dir, "skills": root_dir / "skills", "skill_md": skills_dir / "SKILL.md", "reports": reports_dir}


def make_heavy_dom_dump(bytes_target: int = 24000) -> str:
    """Generate an oversized DOM/console dump simulating heavy Playwright payloads (17-03)."""
    row = "<div class='row' data-sku='SKU-10'>Telemetry line status=OK latency=14ms</div>\n"
    repeats = max(1, bytes_target // len(row))
    return (row * repeats) + "<span id='qa-error'>CONTRAST_TOO_LOW: 2.1</span>\n"


def get_ui_spec_and_snapshots() -> tuple[dict[str, Any], dict[str, Any]]:
    """Return expected UI spec vs observed Playwright/VLM extracted telemetry (18-01 & 18-02)."""
    spec = {
        "required_elements": ["pay-btn", "invoice-badge"],
        "min_contrast_ratio": 4.5,
        "allow_overlap": False,
        "expected_total_usd": 149.00,
    }
    observed_buggy = {
        "present_elements": ["pay-btn"],  # missing invoice-badge!
        "contrast_ratio": 2.1,
        "overlap_detected": True,
        "rendered_total_usd": 149.00,
    }
    return spec, observed_buggy
