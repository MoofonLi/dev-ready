"""The pstack Engineering Flow as a user receives it (FR-106, ADR-045)."""

from __future__ import annotations

import json
import re
import runpy
import stat
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

import dev_ready.cli as cli_module
import dev_ready.generate as generate_module
from catalog_helpers import FLOW_IDS
from dev_ready.intent import Answers, ProjectSelection
from dev_ready.manifest import INFRASTRUCTURE_SKILL_NAMES, load_default_manifest
from dev_ready.overlay import build_overlay_content
from test_generate import _fake_fetch_ok

REPO_ROOT = Path(__file__).resolve().parents[2]
TEMPLATES = REPO_ROOT / "src" / "dev_ready" / "templates"
CATALOG = load_default_manifest().components
COMMIT = "af458a9b16b38f5777f6961c27cd628910380dfa"

WORK_SKILLS = frozenset(
    """architect arena automate-me benchmark-checklist blast-radius bro correct
    create-formal-verification-skill create-verification-skill figure-it-out how
    in-your-own-words interrogate ketchup ketchup-video maintain-formal-verification-skill
    maintain-verification-skill make-bot-ui no-comments no-prose poteto-help poteto-mode recall
    reflect reframe setup-pstack sharpen show-me-your-work statechart swarm tdd teach
    technical-writing typescript-best-practices unslop why""".split()
)
PRINCIPLES = frozenset(
    f"principle-{name}"
    for name in """attack-the-premise boundary-discipline build-the-lever
    encode-lessons-in-structure exhaust-the-design-space experience-first explain-the-number
    fix-root-causes foundational-thinking guard-the-context-window laziness-protocol
    make-operations-idempotent migrate-callers-then-delete-legacy-apis minimize-reader-load
    model-the-domain never-block-on-the-human outcome-oriented-execution prove-it-works
    redesign-from-first-principles separate-before-serializing-shared-state
    sequence-verifiable-units subtract-before-you-add test-behavior-not-implementation
    type-system-discipline""".split()
)
PLAYBOOKS = frozenset(
    """authoring-a-skill autonomous-run autopilot-full autopilot-stack babysit bug-fix eval
    feature hillclimb investigation multi-phase-plan opening-a-pr pause-safely perf-issue
    prototype refactoring runtime-forensics session-pickup shipping trace-forensics
    visual-parity worktree-cleanup""".split()
)
EXECUTABLES = (
    ".agents/skills/poteto-mode/scripts/watch-pr/watch-pr",
    ".agents/skills/poteto-mode/scripts/worktree-audit.sh",
    ".agents/skills/show-me-your-work/scripts/log.sh",
    ".agents/skills/statechart/scripts/statechart",
    ".agents/skills/statechart/scripts/test/java.ts",
)
# Every file of the pinned `pstack/` folder; the 60 extra licence copies are dev-ready's.
UPSTREAM_FILE_COUNT = 643


def _overlay(tmp_path: Path, *skills: str, docs: tuple[str, ...] = ()) -> dict[str, bytes]:
    selection = ProjectSelection.from_items(
        CATALOG, skills=frozenset(skills), docs_items=frozenset(docs)
    )
    return build_overlay_content(Answers("my-app", tmp_path / "app", selection), CATALOG)


@pytest.fixture(scope="module")
def pstack_project(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A project generated through the real command, without the network."""
    target = tmp_path_factory.mktemp("pstack") / "my-app"
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(generate_module, "fetch_snapshot", _fake_fetch_ok)
        assert cli_module.main(["init", "my-app", "--dir", str(target), "--flow", "pstack"]) == 0
    return target


def test_the_command_ships_the_complete_pinned_inventory(pstack_project: Path) -> None:
    assert len(WORK_SKILLS | PRINCIPLES) == 60
    skills = {path.parent.name for path in pstack_project.glob(".agents/skills/*/SKILL.md")}
    assert skills == WORK_SKILLS | PRINCIPLES | set(INFRASTRUCTURE_SKILL_NAMES)
    playbooks = pstack_project / ".agents" / "skills" / "poteto-mode" / "playbooks"
    assert {path.stem for path in playbooks.glob("*.md")} == PLAYBOOKS

    stamp = json.loads((pstack_project / ".dev-ready.json").read_text(encoding="utf-8"))
    assert stamp["flow"] == "pstack"
    assert stamp["with"] == []


def test_the_snapshot_holds_every_upstream_file_at_one_commit() -> None:
    (pin,) = [entry for entry in load_default_manifest().vendored if entry.repo == "cursor/plugins"]
    assert pin.commit == COMMIT
    assert pin.license == "MIT"

    snapshot = TEMPLATES / "pstack"
    files = [path for path in snapshot.rglob("*") if path.is_file()]
    copies = [path for path in files if path.match("skills/*/LICENSE")]
    assert len(copies) == 60
    assert len(files) - len(copies) == UPSTREAM_FILE_COUNT
    licence = (snapshot / "LICENSE").read_bytes()
    assert b"MIT License" in licence
    assert all(path.read_bytes() == licence for path in copies)


def test_every_snapshot_file_reaches_the_project_unchanged(pstack_project: Path) -> None:
    snapshot = TEMPLATES / "pstack"
    for source in snapshot.rglob("*"):
        if not source.is_file():
            continue
        relative = source.relative_to(snapshot)
        if relative == Path("LICENSE"):
            relative = Path("pstack-LICENSE")
        shipped = pstack_project / ".agents" / relative
        assert shipped.read_bytes() == source.read_bytes(), relative


def test_only_the_upstream_programs_are_executable(pstack_project: Path) -> None:
    if sys.platform == "win32":
        pytest.skip("POSIX modes")
    snapshot = TEMPLATES / "pstack"
    shipped = [
        pstack_project
        / ".agents"
        / (Path("pstack-LICENSE") if rel == Path("LICENSE") else rel)
        for src in snapshot.rglob("*")
        if src.is_file()
        for rel in (src.relative_to(snapshot),)
    ]
    executable = sorted(
        path.relative_to(pstack_project).as_posix()
        for path in shipped
        if path.stat().st_mode & stat.S_IXUSR
    )
    assert executable == sorted(EXECUTABLES)


_LINK = re.compile(r"\]\((?!https?://|#|mailto:)([^)\s#]+)(?:#[^)\s]*)?\)")
_FENCE = re.compile(r"^[ \t]*```.*?^[ \t]*```", re.MULTILINE | re.DOTALL)


def test_every_relative_link_works_inside_the_project(pstack_project: Path) -> None:
    root = pstack_project / ".agents"
    pages = [
        root / "README.md",
        *(root / "agents").rglob("*.md"),
        *(root / "docs").rglob("*.md"),
        *(root / "automations").rglob("*.md"),
        *(
            page
            for name in WORK_SKILLS | PRINCIPLES
            for page in (root / "skills" / name).rglob("*.md")
        ),
    ]
    checked = 0
    broken = []
    for page in pages:
        prose = re.sub(r"`[^`\n]*`", "", _FENCE.sub("", page.read_text(encoding="utf-8")))
        for target in _LINK.findall(prose):
            checked += 1
            if not (page.parent / target).exists():
                broken.append(f"{page.relative_to(root)} -> {target}")
    assert checked > 100
    assert not broken


def test_nothing_host_specific_is_switched_on(pstack_project: Path) -> None:
    """Host agents and the automation pack ship beside the skills, unregistered."""
    assert (pstack_project / ".agents/agents/poteto-agent.md").is_file()
    assert (pstack_project / ".agents/agents/comment-sicko.md").is_file()
    assert (pstack_project / ".agents/automations/benny/FOR_AGENTS.md").is_file()
    assert not (pstack_project / ".cursor").exists()
    assert sorted(path.name for path in (pstack_project / ".claude").iterdir()) == [
        "settings.json",
        "skills",
    ]
    for config in (".claude/settings.json", ".mcp.json", ".codex/config.toml", ".agents/hooks.json"):
        text = (pstack_project / config).read_text(encoding="utf-8")
        assert "pstack" not in text and "benny" not in text, config


def test_agents_md_explains_the_router_and_grants_no_permission(tmp_path: Path) -> None:
    agents = _overlay(tmp_path, "pstack")["AGENTS.md"].decode("utf-8")
    flow = " ".join(agents.split("## Engineering Flow", 1)[1].split("\n## ", 1)[0].split())

    assert "The default Flow Chain is `poteto-mode`. Every step is user-invoked." in flow
    assert "router" in flow and "playbook" in flow
    assert "`/verify`" in flow and "Second Review" in flow
    assert "every delegation" in flow and "worker.md" in flow
    assert "return approval decisions" in flow
    assert "grants no permission" in flow
    assert "Ask each time before" in flow
    for action in ("push", "pull request", "merge", "deploy", "message", "automation"):
        assert action in flow, action
    for boundary in ("other model vendors", "paid", "outside this project"):
        assert boundary in flow, boundary
    assert ".agents/docs/harness/claude-code.md" in flow
    assert ".agents/agents/" in flow
    # The project's own rules stay in place beside the flow.
    for rule in ("Guardrail Ratchet", "**Agent Guard Hooks.**", "**Second Review.**"):
        assert rule in agents


def test_enhancements_reach_the_router_that_runs_every_task(tmp_path: Path) -> None:
    content = _overlay(
        tmp_path, "pstack", "security-audit", "react-doctor", "frontend-design", docs=("design-stripe",)
    )
    router = content[".agents/skills/poteto-mode/SKILL.md"].decode("utf-8")
    review = content[".agents/skills/interrogate/SKILL.md"].decode("utf-8")

    for item in ("security-audit", "react-doctor", "frontend-design"):
        assert f"- **{item}**" in router, item
    assert "**Design pairing**" in router
    for item in ("security-audit", "react-doctor"):
        assert f"- **{item}**" in review, item
    assert "frontend-design" not in review
    vendored = (TEMPLATES / "pstack/skills/poteto-mode/SKILL.md").read_text(encoding="utf-8")
    assert "Mounted enhancements" not in vendored
    assert router.startswith(vendored.rstrip())


def test_other_flows_carry_nothing_of_pstack(tmp_path: Path) -> None:
    for flow_id in FLOW_IDS:
        if flow_id == "pstack":
            continue
        content = _overlay(tmp_path, flow_id)
        assert not [
            path
            for path in content
            if path.startswith((".agents/docs/", ".agents/agents/", ".agents/automations/"))
            or "poteto" in path
            or "/principle-" in path
        ], flow_id
    default = cli_module.build_answers(cli_module.build_parser().parse_args(["init", "x"]), CATALOG)
    assert default.development_loop == "mattpocock"


def test_git_keeps_every_snapshot_file_byte_for_byte() -> None:
    """An ignored file would be missing from a clone and from the wheel."""
    snapshot = TEMPLATES / "pstack"
    files = [path.relative_to(REPO_ROOT).as_posix() for path in snapshot.rglob("*") if path.is_file()]
    names = "\n".join(files)

    ignored = subprocess.run(
        ["git", "check-ignore", "--no-index", "--stdin"],
        cwd=REPO_ROOT, input=names, capture_output=True, text=True, timeout=30,
    )
    assert ignored.stdout == ""
    assert ignored.returncode == 1

    attributes = subprocess.run(
        ["git", "check-attr", "--stdin", "text"],
        cwd=REPO_ROOT, input=names, capture_output=True, text=True, timeout=30, check=True,
    )
    unset = {
        line.split(": text: ")[0] for line in attributes.stdout.splitlines() if line.endswith(": unset")
    }
    binary = {name for name in files if b"\0" in (REPO_ROOT / name).read_bytes()}
    assert len(binary) == 7
    assert unset == binary


def test_guide_shows_one_entry_point_and_folds_the_principles(pstack_project: Path) -> None:
    script = pstack_project / ".agents/skills/guide/scripts/guide.py"
    with patch("urllib.request.urlopen", side_effect=OSError("offline")):
        guide = runpy.run_path(str(script))
        out = guide["render"](guide["load_map"]())

    assert "not configured for Cursor" in out
    assert "## Always on" not in out
    assert "Lauren Tan's pstack (`pstack`)" in out
    assert "You type this at the start of a task; it picks the steps:" in out
    assert "1. `/poteto-mode`" in out
    assert "- Plans: none yet" in out
    assert "`interrogate` (you type /interrogate)" in out
    assert "24 `principle-*` skills" in out
    assert "- `principle-prove-it-works`" not in out
