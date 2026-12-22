"""The `motion-ui` Enhancement (FR-90, ADR-040)."""

from __future__ import annotations

import json
from pathlib import Path

from dev_ready.intent import Answers, ProjectSelection
from dev_ready.manifest import load_default_manifest
from dev_ready.overlay import build_overlay_content

CATALOG = load_default_manifest().components
SKILL = ".agents/skills/motion-ui/SKILL.md"


def _text(tmp_path: Path) -> str:
    selection = ProjectSelection.from_items(CATALOG, skills=frozenset({"mattpocock", "motion-ui"}))
    assert "frontend-design" in selection.skills
    content = build_overlay_content(Answers("app", tmp_path / "app", selection), CATALOG)
    return " ".join(content[SKILL].decode("utf-8").split())


def test_it_lists_exactly_the_allowed_sources_with_their_licences(tmp_path: Path) -> None:
    text = _text(tmp_path)
    for source, licence in (
        ("@motion-primitives", "MIT"),
        ("@cult-ui", "MIT"),
        ("@react-bits", "MIT + Commons Clause"),
    ):
        row = text.split(f"| `{source}` |", 1)[1]
        assert row.split("|")[1].strip() == licence, source
    for rejected in ("animate-ui", "aceternity", "skillry", "libraries.dev"):
        assert rejected not in text.casefold(), rejected
    assert "may not be sold or redistributed" in text


def test_it_installs_visibly_into_the_one_exempt_folder(tmp_path: Path) -> None:
    text = _text(tmp_path)
    assert "--path src/components/motion" in text
    assert "--dry-run" in text
    assert "Never write your own component in that folder" in text
    assert "biome check --write" in text
    assert "Read every file" in text


def test_it_keeps_motion_restrained_and_accessible(tmp_path: Path) -> None:
    text = _text(tmp_path)
    assert "One signature effect per screen" in text
    assert "forms, tables, or checkout" in text
    assert 'reducedMotion="user"' in text
    assert "lively" in text and "static fallback" in text
    assert "phone width" in text


def test_knip_ignores_installed_motion_components(tmp_path: Path) -> None:
    selection = ProjectSelection.from_items(CATALOG, skills=frozenset({"mattpocock", "knip"}))
    content = build_overlay_content(Answers("app", tmp_path / "app", selection), CATALOG)
    ignored = json.loads(content["frontend/knip.json"])["ignore"]
    assert "src/components/motion/**" in ignored
    # Biome checks this file in the project and wraps lines at 80 columns.
    lines = content["frontend/knip.json"].decode("utf-8").splitlines()
    assert max(map(len, lines)) <= 80


def test_second_review_checks_the_exempt_folder(tmp_path: Path) -> None:
    selection = ProjectSelection.from_items(CATALOG, skills=frozenset({"mattpocock"}))
    content = build_overlay_content(Answers("app", tmp_path / "app", selection), CATALOG)
    assert b"frontend/src/components/motion/" in content[".agents/skills/second-review/SKILL.md"]
