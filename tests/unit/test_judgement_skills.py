"""The owner's judgement in generated projects (FR-100 to FR-102, ADR-043), as shipped."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from dev_ready.intent import Answers, ProjectSelection
from dev_ready.manifest import load_default_manifest
from dev_ready.overlay import build_overlay_content

CATALOG = load_default_manifest().components
FLOWS = ("mattpocock", "superpowers", "addyosmani")
NAMES = ("project-goals", "design-principles", "empirical-research")
OWNER_FILE = Path("docs", "requirements.md")
RUNNER = Path(".agents", "skills", "verify", "scripts", "verify_app.py")
OLD_TEMPLATE = "# Requirements\n\n## Functional Requirements\n\nFR-1. <requirement>\n"
FILLED = """# Requirements

## Project goals

- G1. Guests book a table on a phone without an account. (Owner, 2026-12-26)

## Design principles

- P1. For bookings, prefer one extra tap over an accidental reservation.
  Keep the final confirmation. (Owner, 2026-12-27; all booking changes)

## Functional Requirements

### Booking

- FR-1. Leave before confirming: staff see no booking. check: frontend/tests/booking.spec.ts
- FR-2. Two guests try for the last table: one booking. check: owner, book twice at once
"""


def _content(tmp_path: Path, flow: str = "mattpocock") -> dict[str, str]:
    selection = ProjectSelection.from_items(CATALOG, skills=frozenset({flow}))
    built = build_overlay_content(Answers("app", tmp_path / "app", selection), CATALOG)
    return {
        Path(path).as_posix(): data.decode("utf-8")
        for path, data in built.items()
        if Path(path).suffix in {".md", ".py", ".json"}
    }


def _flat(text: str) -> str:
    return " ".join(text.split())


def _git(root: Path, *args: str) -> None:
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args],
        cwd=root,
        check=True,
        capture_output=True,
    )


@pytest.fixture
def project(tmp_path: Path) -> Path:
    root = tmp_path / "app"
    for relative, text in _content(tmp_path).items():
        target = root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
    test = root / "frontend" / "tests" / "booking.spec.ts"
    test.parent.mkdir(parents=True)
    test.write_text("// test\n", encoding="utf-8")
    _git(root, "init", "-q", "-b", "main")
    return root


def _write(root: Path, text: str) -> None:
    (root / OWNER_FILE).write_text(text, encoding="utf-8")


def _commit(root: Path) -> None:
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "change")


def _promises(root: Path, *args: str) -> tuple[int, str]:
    done = subprocess.run(
        [sys.executable, str(root / RUNNER), "--json", "--only", "knip", *args],
        cwd=root,
        capture_output=True,
        text=True,
        timeout=60,
    )
    return done.returncode, "\n".join(json.loads(done.stdout)["promises"])


# --- The skills and the owner's file ---------------------------------------------


@pytest.mark.parametrize("flow", FLOWS)
def test_every_flow_ships_three_short_skills_both_can_start(tmp_path: Path, flow: str) -> None:
    content = _content(tmp_path, flow)
    for name in NAMES:
        text = content[f".agents/skills/{name}/SKILL.md"]
        frontmatter = text.split("---")[1]
        assert f"name: {name}\n" in frontmatter
        assert "disable-model-invocation" not in frontmatter
        assert " Not for " in frontmatter, "say when the skill stays out of the way"
        assert len(text.splitlines()) <= 45, name
        assert f"`{name}`" in content["AGENTS.md"]


def test_a_new_project_has_one_owner_file_and_no_invented_content(tmp_path: Path) -> None:
    text = _content(tmp_path)[OWNER_FILE.as_posix()]
    headings = [line[3:] for line in text.splitlines() if line.startswith("## ")]
    assert headings == [
        "Problem Statement",
        "Project goals",
        "Never acceptable",
        "Design principles",
        "Functional Requirements",
        "Non-functional Requirements",
        "Out of Scope",
        "Decision evidence",
    ]
    assert text.count("_None yet._") == 7
    assert "{{" not in text


def test_only_a_clear_yes_makes_a_principle(tmp_path: Path) -> None:
    text = _flat(_content(tmp_path)[".agents/skills/design-principles/SKILL.md"])
    for words in ("clear yes", "Silence", "one-off", "(Owner, YYYY-MM-DD"):
        assert words in text


def test_an_experiment_needs_all_three_reasons(tmp_path: Path) -> None:
    text = _flat(_content(tmp_path)[".agents/skills/empirical-research/SKILL.md"])
    assert "all three" in text
    assert "At most one" in text
    assert "Test Site" in text
    assert "unknown" in text


@pytest.mark.parametrize(
    ("flow", "steps"),
    [
        ("mattpocock", ("`grill-with-docs`", "`to-spec`")),
        ("superpowers", ("`brainstorming`", "`writing-plans`")),
        ("addyosmani", ("`spec-driven-development`", "`planning-and-task-breakdown`")),
    ],
)
def test_the_flow_rules_name_the_steps_that_use_the_owner_file(
    tmp_path: Path, flow: str, steps: tuple[str, str]
) -> None:
    (line,) = [
        line
        for line in _content(tmp_path, flow)["AGENTS.md"].splitlines()
        if "quote the ids from `docs/requirements.md`" in line
    ]
    for step in steps:
        assert step in line


def test_verify_review_and_guide_use_the_promises(tmp_path: Path) -> None:
    content = _content(tmp_path)
    verify = _flat(content[".agents/skills/verify/SKILL.md"])
    review = _flat(content[".agents/skills/second-review/SKILL.md"])
    guide = _flat(content[".agents/skills/guide/SKILL.md"])
    assert "not proven" in verify and "only the goals and requirements this change touches" in verify
    assert "weakened" in review and "principle the owner did not approve" in review
    assert "docs/requirements.md" in guide and "percentage" in guide


# --- What the verify script reports ------------------------------------------------


@pytest.mark.parametrize("text", [None, OLD_TEMPLATE, "# My own notes\n\nAnything.\n", ""])
def test_a_missing_old_or_free_form_file_is_no_problem(project: Path, text: str | None) -> None:
    if text is None:
        (project / OWNER_FILE).unlink()
    else:
        _write(project, text)
    _commit(project)
    assert _promises(project) == (0, "docs/requirements.md holds no goals or requirements yet")


def test_an_unchanged_file_with_working_references_is_quiet(project: Path) -> None:
    _write(project, FILLED)
    _commit(project)
    assert _promises(project) == (0, "no promise changed since the last commit")


def test_changes_since_the_branch_began_are_named_also_when_committed(project: Path) -> None:
    _write(project, FILLED)
    _commit(project)
    _git(project, "switch", "-qc", "feature")
    changed = FILLED.replace("staff see no booking", "staff may see a draft")
    changed = changed.replace(
        "- FR-2. Two guests try for the last table: one booking. check: owner, book twice at once\n",
        "- FR-3. Staff cancel a booking.\n",
    )
    _write(project, changed)
    _commit(project)

    code, report = _promises(project)

    assert code == 0
    assert "FR-1 changed: was \"Leave before confirming: staff see no booking." in report
    assert "now \"Leave before confirming: staff may see a draft." in report
    assert "FR-2 removed: \"Two guests try for the last table: one booking." in report
    assert "FR-3 added" in report
    assert "since this branch began" in report


def test_a_wrapped_principle_is_compared_whole(project: Path) -> None:
    _write(project, FILLED)
    _commit(project)
    _write(project, FILLED.replace("Keep the final confirmation.", "Confirmation is optional."))
    assert "P1 changed" in _promises(project)[1]


def test_deleting_the_file_removes_every_promise(project: Path) -> None:
    _write(project, FILLED)
    _commit(project)
    (project / OWNER_FILE).unlink()
    report = _promises(project)[1]
    for name in ("G1", "P1", "FR-1", "FR-2"):
        assert f"{name} removed" in report


def test_broken_references_are_named_but_never_fail_the_run(project: Path) -> None:
    text = FILLED.replace("booking.spec.ts", "gone.spec.ts").replace(
        "(Owner, 2026-12-27; all booking changes)", ""
    )
    _write(project, text)
    _commit(project)

    code, report = _promises(project)

    assert code == 0
    assert "FR-1 names a check that does not exist: frontend/tests/gone.spec.ts" in report
    assert "P1 does not say when the owner agreed to it" in report


def test_a_named_base_is_used_and_an_unknown_one_is_admitted(project: Path) -> None:
    _write(project, FILLED)
    _commit(project)
    _write(project, FILLED.replace("one booking", "two bookings"))
    _commit(project)
    assert "FR-2 changed" in _promises(project, "--base", "HEAD~1")[1]
    assert "could not be compared" in _promises(project, "--base", "nothing")[1]


def test_without_a_commit_the_report_says_it_cannot_compare(project: Path) -> None:
    _write(project, FILLED)
    code, report = _promises(project)
    assert code == 0
    assert "could not be compared" in report


def test_the_text_report_prints_the_promises(project: Path) -> None:
    _write(project, FILLED)
    _commit(project)
    _write(project, FILLED.replace("without an account", "with an account"))
    done = subprocess.run(
        [sys.executable, str(project / RUNNER), "--only", "knip"],
        cwd=project,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert "Promises (docs/requirements.md):" in done.stdout
    assert "G1 changed" in done.stdout
