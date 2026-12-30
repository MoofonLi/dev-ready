"""The generated Second Review Skill (FR-88, ADR-040), read as shipped."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from dev_ready.intent import Answers, ProjectSelection
from dev_ready.manifest import load_default_manifest
from dev_ready.overlay import build_overlay_content

CATALOG = load_default_manifest().components
FLOWS = ("mattpocock", "superpowers", "addyosmani", "pstack")
SKILL = Path(".agents", "skills", "second-review", "SKILL.md")


def _content(tmp_path: Path, flow: str = "mattpocock") -> dict[str, str]:
    selection = ProjectSelection.from_items(CATALOG, skills=frozenset({flow}))
    built = build_overlay_content(Answers("app", tmp_path / "app", selection), CATALOG)
    return {
        Path(path).as_posix(): data.decode("utf-8")
        for path, data in built.items()
        if Path(path).suffix in {".md", ".json"}
    }


def _skill(tmp_path: Path) -> str:
    return " ".join(_content(tmp_path)[SKILL.as_posix()].split())


@pytest.mark.parametrize("flow", FLOWS)
def test_every_flow_ships_it_and_agents_md_says_when(tmp_path: Path, flow: str) -> None:
    content = _content(tmp_path, flow)
    assert SKILL.as_posix() in content
    (paragraph,) = [
        line for line in content["AGENTS.md"].splitlines() if line.startswith("**Second Review.**")
    ]
    assert "`second-review` skill" in paragraph
    assert "**Review setup**" in paragraph
    assert "`/verify`" in paragraph


def test_user_and_agent_can_both_start_it(tmp_path: Path) -> None:
    frontmatter = _content(tmp_path)[SKILL.as_posix()].split("---")[1]
    assert "name: second-review" in frontmatter
    assert "disable-model-invocation" not in frontmatter


def test_the_request_and_report_have_fixed_places_outside_git(tmp_path: Path) -> None:
    text = _skill(tmp_path)
    for path in (
        ".scratch/reviews/<slug>/request.md",
        ".scratch/reviews/<slug>/report.md",
        ".scratch/reviews/.gitignore",
    ):
        assert f"`{path}`" in text, path
    assert "newest request that has no report" in text


def test_the_reviewer_reports_and_never_changes_the_project(tmp_path: Path) -> None:
    text = _skill(tmp_path)
    assert "Never edit, fix, stage, or commit" in text
    assert "**Ready**" in text and "**Fix first**" in text
    for importance in ("must fix", "should fix", "note"):
        assert f"**{importance}**" in text
    for risk in ("low", "medium", "high"):
        assert f"**{risk}**" in text
    assert "Passing tests alone never justify" in text
    assert "never invent" in text


def test_it_covers_one_tool_two_tools_and_a_two_round_limit(tmp_path: Path) -> None:
    text = _skill(tmp_path)
    assert "Two or more tools" in text and "One tool" in text
    assert "only the fixes" in text
    assert "two rounds" in text


def test_it_names_no_model(tmp_path: Path) -> None:
    text = _skill(tmp_path)
    assert not re.search(r"\b(opus|sonnet|haiku|fable|gpt|gemini)\b", text, re.IGNORECASE)


def test_reviewer_preserves_round_one_and_limits_rechecks(tmp_path: Path) -> None:
    text = _skill(tmp_path)
    reviewer = text.split("## Reviewing (the reviewer)")[1].split("## After the report")[0]
    assert "`request-2.md` → `report-2.md`" in reviewer
    assert "never overwrite" in reviewer
    assert "only the fixes" in reviewer
    assert "uncommitted" in text
    assert "read-only parts of `/verify`" in reviewer
    for source in ("@motion-primitives", "@cult-ui", "@react-bits"):
        assert source in reviewer


def test_reviewer_compares_the_evidence_with_the_map_of_features(tmp_path: Path) -> None:
    reviewer = _skill(tmp_path).split("## Reviewing (the reviewer)")[1]
    assert "`docs/features/`" in reviewer and "`Works when`" in reviewer
