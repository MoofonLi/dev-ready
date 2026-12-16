"""Unit tests for dev_ready.executable_modes (pure path resolution, no I/O)."""

from __future__ import annotations

from pathlib import Path

from dev_ready.executable_modes import declared_executable_paths
from dev_ready.intent import Answers, ProjectSelection
from dev_ready.manifest import ItemPath, VendoredPin, load_default_manifest
from dev_ready.overlay.infrastructure import infrastructure_skill_paths

MANIFEST = load_default_manifest()
CATALOG = MANIFEST.components


def _answers(tmp_path: Path, skills: frozenset[str]) -> Answers:
    return Answers(
        "demo-app",
        tmp_path / "demo-app",
        ProjectSelection.from_items(CATALOG, skills=skills, docs_items=frozenset()),
    )


def _stack_pin() -> VendoredPin:
    return VendoredPin(
        repo="owner/stack",
        commit="a" * 40,
        license="MIT",
        paths=(
            ItemPath(
                src="skills/demo",
                dest="src/dev_ready/templates/claude/skills/demo",
            ),
        ),
        executable=("skills/demo/scripts/run.sh", "skills/elsewhere/tool.sh"),
    )


def test_infrastructure_skill_executables_resolve_into_the_project(tmp_path: Path) -> None:
    """ADR-038: an executable mode on an unconditional Stack Skill is honoured."""
    paths = declared_executable_paths(
        CATALOG,
        _answers(tmp_path, frozenset({"mattpocock"})),
        [_stack_pin()],
        ((Path("claude", "skills", "demo"), Path(".agents", "skills", "demo")),),
    )

    assert paths == (Path(".agents/skills/demo/scripts/run.sh"),)


def test_infrastructure_executables_resolve_alongside_selected_catalog_items(
    tmp_path: Path,
) -> None:
    paths = declared_executable_paths(
        CATALOG,
        _answers(tmp_path, frozenset({"superpowers"})),
        [*MANIFEST.vendored, _stack_pin()],
        (
            *infrastructure_skill_paths(),
            (Path("claude", "skills", "demo"), Path(".agents", "skills", "demo")),
        ),
    )

    assert Path(".agents/skills/demo/scripts/run.sh") in paths
    assert Path(".agents/skills/subagent-driven-development/scripts/task-brief") in paths


def test_shipped_stack_skills_declare_no_executable_modes(tmp_path: Path) -> None:
    """Upstream Stack Skill paths carry no 100755 files, so nothing new resolves."""
    answers = _answers(tmp_path, frozenset({"mattpocock"}))

    assert declared_executable_paths(
        CATALOG, answers, MANIFEST.vendored, infrastructure_skill_paths()
    ) == declared_executable_paths(CATALOG, answers, MANIFEST.vendored, ())
