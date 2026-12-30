"""Black-box seam for the generated Guide Skill (FR-83, ADR-039).

Renders the overlay into ``tmp_path`` and runs
``.agents/skills/guide/scripts/guide.py`` as a subprocess against the project.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest

from dev_ready.intent import Answers, ProjectSelection
from dev_ready.manifest import load_default_manifest
from dev_ready.overlay import build_overlay_content

CATALOG = load_default_manifest().components
SCRIPT = Path(".agents", "skills", "guide", "scripts", "guide.py")
MAP = Path(".agents", "skills", "guide", "project-map.json")
SKILL = Path(".agents", "skills", "guide", "SKILL.md")
CLOSED_URL = "http://127.0.0.1:9"


def _project(tmp_path: Path, flow: str = "mattpocock", *items: str, docs: tuple = ()) -> Path:
    root = tmp_path / f"app-{flow}"
    selection = ProjectSelection.from_items(
        CATALOG, skills=frozenset({flow, *items}), docs_items=frozenset(docs)
    )
    for relative, data in build_overlay_content(Answers("app", root, selection), CATALOG).items():
        target = root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    return root


def _guide(root: Path, base_url: str = CLOSED_URL) -> str:
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    result = subprocess.run(
        [sys.executable, str(root / SCRIPT), "--base-url", base_url],
        cwd=root,
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
        check=True,
    )
    return result.stdout


def _git(root: Path, *args: str) -> None:
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args],
        cwd=root,
        check=True,
        capture_output=True,
    )


@pytest.fixture
def healthy_app() -> Iterator[str]:
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:  # noqa: N802 - http.server naming
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"true")

        def log_message(self, *args: object) -> None:
            return

    httpd = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{httpd.server_address[1]}"
    httpd.shutdown()


# --- Skill and map ------------------------------------------------------------------


@pytest.mark.parametrize("flow", ["mattpocock", "superpowers", "addyosmani", "pstack"])
def test_every_project_ships_the_guide_with_a_map_of_its_own_selection(
    tmp_path: Path, flow: str
) -> None:
    root = _project(tmp_path, flow, "knip", docs=("design-stripe",))
    loop = next(item for item in CATALOG.loops() if item.id == flow)
    project_map = json.loads((root / MAP).read_text(encoding="utf-8"))

    assert project_map["flow"]["id"] == flow
    assert project_map["flow"]["title"] == loop.display_name
    assert project_map["flow"]["user_types_steps"] is (loop.invocation == "user")
    assert len(project_map["flow"]["chain"]) == len(loop.chain)
    assert project_map["flow"]["work"]
    labels = {item["id"]: item["label"] for item in project_map["enhancements"]}
    assert labels["knip"] == "Find leftover code"
    assert labels["design-stripe"] == "Design guide: Stripe"
    names = [item["name"] for item in project_map["infrastructure"]]
    for name in ("Start", "Verify", "Guide", "Second Review", "Deploy"):
        assert name in names
    for name in ("Browser Tool", "Secret Scan"):
        assert name in names


def test_the_guide_skill_runs_the_script_and_ends_with_one_next_step(tmp_path: Path) -> None:
    text = (_project(tmp_path) / SKILL).read_text(encoding="utf-8")
    frontmatter = text.split("---")[1]

    assert "name: guide" in frontmatter
    assert "disable-model-invocation" not in frontmatter
    assert "python3 .agents/skills/guide/scripts/guide.py" in text
    assert "Conversation Language" in text and "## Project context" in text
    assert "single next step" in text


# --- Script output ------------------------------------------------------------------


def test_a_fresh_project_shows_its_flow_extras_and_grouped_skills(tmp_path: Path) -> None:
    out = _guide(_project(tmp_path, "mattpocock", "knip", "prek"))

    assert "Matt Pocock's skills (`mattpocock`)" in out
    assert "You type each step yourself" in out
    assert "1. `/grill-with-docs`" in out
    assert "`/implement` or `/implement-spec`" in out
    assert "- Git: not a Git repository yet" in out
    assert "- App: not running (ask the agent to start the app)" in out
    assert "- Specs: none yet" in out and "- Tickets: none yet" in out
    assert "Browser Tool: configured for Claude, Codex, Antigravity" in out
    assert "**Find leftover code** (`knip`; also used in code-review)" in out
    assert "**Checks on every commit** (`prek`)" in out
    sections = out.split("### ")
    flow_skills = next(s for s in sections if s.startswith("Engineering Flow skills"))
    built_in = next(s for s in sections if s.startswith("Built in"))
    extras = next(s for s in sections if s.startswith("Extras"))
    assert "`to-spec` (you type /to-spec)" in flow_skills
    assert "`tdd` (the agent uses it when needed" in flow_skills
    assert "`deploy` (you type /deploy)" in built_in
    for name in ("verify", "guide", "second-review"):
        assert f"`{name}`" in built_in
    assert "Second Review: " not in out
    assert "`knip`" in extras and "`prek`" in extras


def test_model_invoked_flows_say_the_agent_picks_up_the_steps(tmp_path: Path) -> None:
    out = _guide(_project(tmp_path, "superpowers"))

    assert "The agent picks up these steps itself" in out
    assert "1. `brainstorming`" in out


def test_progress_signals_follow_the_project(tmp_path: Path, healthy_app: str) -> None:
    root = _project(tmp_path)
    (root / ".scratch" / "billing" / "issues").mkdir(parents=True)
    (root / ".scratch" / "billing" / "spec.md").write_text("# Spec\n", encoding="utf-8")
    (root / ".scratch" / "billing" / "issues" / "01-invoice.md").write_text("x", encoding="utf-8")
    _git(root, "init", "-q")
    no_commits = _guide(root)
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "feat: billing spec")

    out = _guide(root, base_url=healthy_app)

    assert "- Git: a Git repository with no commits yet" in no_commits
    assert "- Git: 1 commit(s); latest: feat: billing spec" in out
    assert f"- App: running at {healthy_app}" in out
    assert "- Specs: 1 (`.scratch/billing/spec.md`)" in out
    assert "- Tickets: 1 (`.scratch/billing/issues/01-invoice.md`)" in out


def test_addyosmani_specs_are_found_in_the_root_and_in_the_spec_folder(tmp_path: Path) -> None:
    root = _project(tmp_path, "addyosmani")
    (root / "SPEC.md").write_text("# Spec\n", encoding="utf-8")
    (root / "spec").mkdir()
    (root / "spec" / "SPEC-billing.md").write_text("# Spec\n", encoding="utf-8")

    assert "- Specs: 2 (`SPEC.md`, `spec/SPEC-billing.md`)" in _guide(root)


def test_a_review_request_waits_until_its_own_report_exists(tmp_path: Path) -> None:
    root = _project(tmp_path)
    review = root / ".scratch" / "reviews" / "invoices"
    review.mkdir(parents=True)
    (review / "request.md").write_text("# Review request\n", encoding="utf-8")
    waiting = "- Second Review: waiting for a report on `.scratch/reviews/invoices/{}`"

    assert waiting.format("request.md") in _guide(root)

    (review / "report.md").write_text("Fix first\n", encoding="utf-8")
    assert "Second Review: " not in _guide(root)

    (review / "request-2.md").write_text("# Round 2\n", encoding="utf-8")
    assert waiting.format("request-2.md") in _guide(root)

    (review / "report-2.md").write_text("Ready\n", encoding="utf-8")
    assert "Second Review: " not in _guide(root)


def test_user_added_skills_and_a_missing_browser_tool_are_reported(tmp_path: Path) -> None:
    root = _project(tmp_path)
    custom = root / ".agents" / "skills" / "release-notes"
    custom.mkdir()
    (custom / "SKILL.md").write_text(
        "---\nname: release-notes\ndescription: >\n  Write release notes.\n  Use weekly.\n"
        "disable-model-invocation: true\n---\n",
        encoding="utf-8",
    )
    for config in (".mcp.json", ".codex/config.toml", ".agents/mcp_config.json", ".bob/mcp.json"):
        (root / config).unlink()

    out = _guide(root)

    assert "### Other skills" in out
    assert "`release-notes` (you type /release-notes) — Write release notes" in out
    assert "Browser Tool: no agent is configured to start it" in out


def test_the_github_checks_are_named_only_when_the_project_has_them(tmp_path: Path) -> None:
    root = _project(tmp_path)
    workflow = root / ".github" / "workflows" / "code-rules.yml"
    workflow.unlink(missing_ok=True)
    assert "Code Rules on GitHub" not in _guide(root)
    workflow.parent.mkdir(parents=True, exist_ok=True)
    workflow.write_text("name: Code Rules\n", encoding="utf-8")
    assert "Code Rules on GitHub" in _guide(root)


def test_without_its_map_the_guide_still_lists_what_is_there(tmp_path: Path) -> None:
    root = _project(tmp_path)
    (root / MAP).unlink()

    out = _guide(root)

    assert "The project map is missing" in out
    assert "`verify`" in out


def test_the_guide_changes_nothing(tmp_path: Path) -> None:
    root = _project(tmp_path, "mattpocock", "knip")
    before = sorted(
        (path.relative_to(root).as_posix(), path.stat().st_mtime_ns)
        for path in root.rglob("*")
    )

    _guide(root)

    after = sorted(
        (path.relative_to(root).as_posix(), path.stat().st_mtime_ns)
        for path in root.rglob("*")
    )
    assert after == before


def test_review_notes_and_directories_are_not_requests(tmp_path: Path) -> None:
    root = _project(tmp_path)
    review = root / ".scratch" / "reviews" / "invoices"
    (review / "request.md").mkdir(parents=True)
    (review / "request-notes.md").touch()
    assert "Second Review: " not in _guide(root)


FEATURE_MAP = Path(".agents", "skills", "verify", "scripts", "feature_map.py")


def test_the_guide_says_what_the_app_does_in_one_line(tmp_path: Path) -> None:
    root = _project(tmp_path)

    out = _guide(root)

    said = out.split("## What the app does\n\n")[1].split("\n\n")[0]
    assert "\n" not in said
    assert "2 feature(s): Accounts, Items." in said
    assert f"`python3 {FEATURE_MAP.as_posix()}`" in said
    assert "**Map of Features**" in out
    skill = (root / SKILL).read_text(encoding="utf-8")
    assert "What the app does" in skill and "whole list" in skill


@pytest.mark.parametrize(
    "workflow",
    [
        "missing",
        "without_map_step",
        "commented_out",
        "disabled_if",
        "disabled_if_after_run",
        "disabled_job_after_steps",
        "with_map_step",
    ],
)
def test_guide_only_mentions_github_for_feature_map_when_workflow_runs_it(
    tmp_path: Path, workflow: str
) -> None:
    root = _project(tmp_path)
    code_rules = root / ".github" / "workflows" / "code-rules.yml"
    if workflow == "missing":
        code_rules.unlink(missing_ok=True)
    else:
        code_rules.parent.mkdir(parents=True, exist_ok=True)
        bodies = {
            "without_map_step": "name: Code rules\njobs:\n  guard:\n    steps: []\n",
            "commented_out": (
                "name: Code rules\njobs:\n  guard:\n    steps:\n      - name: Map\n"
                f"        run: |\n          # python3 {FEATURE_MAP.as_posix()} --check\n"
            ),
            "disabled_if": (
                "name: Code rules\njobs:\n  guard:\n    steps:\n      - name: Map\n"
                f"        if: false\n        run: python3 {FEATURE_MAP.as_posix()} --check\n"
            ),
            "disabled_if_after_run": (
                "name: Code rules\njobs:\n  guard:\n    steps:\n      - run: |\n"
                f"          python3 {FEATURE_MAP.as_posix()} --check\n"
                "        if: false\n"
            ),
            "disabled_job_after_steps": (
                "name: Code rules\njobs:\n  guard:\n    steps:\n      - name: Map\n"
                f"        run: python3 {FEATURE_MAP.as_posix()} --check\n"
                "    if: false\n  lint:\n    steps: []\n"
            ),
            "with_map_step": (
                "name: Code rules\njobs:\n  guard:\n    steps:\n      - name: Map\n"
                "        if: ${{ !cancelled() }}\n        run: |\n          code=0\n"
                f"          python3 {FEATURE_MAP.as_posix()} --check || code=$?\n"
            ),
        }
        code_rules.write_text(bodies[workflow], encoding="utf-8")

    out = _guide(root)

    line = next(entry for entry in out.splitlines() if "**Map of Features**" in entry)
    if workflow == "with_map_step":
        assert "/verify and GitHub check that the pages point at real places." in line
    else:
        assert "/verify checks that the pages point at real places." in line
        assert "GitHub" not in line


@pytest.mark.parametrize("state", ["no script", "switch off"])
def test_without_a_map_the_guide_does_not_speak_of_one(tmp_path: Path, state: str) -> None:
    root = _project(tmp_path)
    if state == "no script":
        (root / FEATURE_MAP).unlink()
    else:
        rules = root / ".agents" / "hooks" / "project-rules.json"
        text = rules.read_text(encoding="utf-8")
        rules.write_text(text.replace('"feature_map": true', '"feature_map": false'), "utf-8")

    out = _guide(root)

    assert "What the app does" not in out and "Map of Features" not in out
    assert "## Always on" in out and "**Verify**" in out


def test_a_map_that_cannot_be_read_is_said_out_loud(tmp_path: Path) -> None:
    root = _project(tmp_path)
    (root / "docs" / "features" / "items.md").write_bytes(b"# Caf\xe9\n")
    assert "docs/features/items.md is not a UTF-8 text file" in _guide(root)


def test_principle_skills_are_not_folded_outside_pstack(tmp_path: Path) -> None:
    root = _project(tmp_path, "mattpocock")
    for name in ("principle-alpha", "principle-beta"):
        folder = root / ".agents" / "skills" / name
        folder.mkdir()
        (folder / "SKILL.md").write_text(
            f"---\nname: {name}\ndescription: Custom principle.\n---\n",
            encoding="utf-8",
        )

    out = _guide(root)

    assert "`principle-alpha`" in out
    assert "`principle-beta`" in out
    assert "`principle-*` skills" not in out


@pytest.mark.parametrize(
    ("docker_stdout", "docker_rc", "body", "expected"),
    [
        ("{root}\tmy-app-backend-1\n", 0, b"true", "running at http://localhost:8000"),
        (
            "{other}\tother-app-backend-1\n",
            0,
            b"true",
            "not running (another Docker project is using http://localhost:8000; ask the agent to start the app)",
        ),
        ("", 0, b"true", "port 8000 answered at http://localhost:8000 (not this project's Docker app)"),
        (
            "",
            1,
            b"true",
            "port 8000 answered at http://localhost:8000 (could not verify it belongs to this project)",
        ),
        (
            "{root}\tmy-app-backend-1\n",
            0,
            b"<html>not fastapi</html>",
            "not running (ask the agent to start the app)",
        ),
    ],
)
def test_guide_checks_port_8000_ownership_with_docker(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    docker_stdout: str,
    docker_rc: int,
    body: bytes,
    expected: str,
) -> None:
    import runpy

    root = _project(tmp_path, "mattpocock")
    (root / "compose.yml").write_text("services: {}\n", encoding="utf-8")
    other = tmp_path / "other-project"
    other.mkdir()

    class _FakeResponse:
        status = 200

        def read(self, _n: int = -1) -> bytes:
            return body

        def __enter__(self) -> _FakeResponse:
            return self

        def __exit__(self, *args: object) -> None:
            return None

    def _fake_run(cmd: list[str], **_kwargs: object) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(
            cmd,
            docker_rc,
            docker_stdout.format(root=root, other=other),
            "",
        )

    guide = runpy.run_path(str(root / SCRIPT))
    monkeypatch.setattr("urllib.request.urlopen", lambda *_a, **_kw: _FakeResponse())
    monkeypatch.setattr("shutil.which", lambda _name: "/usr/bin/docker")
    monkeypatch.setattr("subprocess.run", _fake_run)

    assert guide["app_state"]("http://localhost:8000") == expected
