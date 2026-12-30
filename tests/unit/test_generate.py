"""Unit tests for dev_ready.generate (no network; filesystem confined to tmp_path)."""

import inspect
import os
import re
import tempfile
from pathlib import Path
import stat
import subprocess
import sys

import pytest

import dev_ready.generate as generate_module
from dev_ready.errors import FetchError, OverlayError, TargetDirectoryError, VerificationError
from dev_ready.generate import (
    CleanupWarningEvent,
    GenerationStage,
    ProgressEvent,
    ProgressStatus,
    generate as _generate,
    preflight_generation,
)
from dev_ready.manifest import STACK_SKILL_NAMES, UpstreamPin, load_default_manifest
from dev_ready.overlay import apply_overlay
from dev_ready.intent import Answers, ProjectSelection
from dev_ready.upstream_edits import UPSTREAM_EDITS
from dev_ready.verify import REQUIRED_UPSTREAM_PATHS
from project_factory import write_upstream_edit_targets

PIN = UpstreamPin(
    repo="fastapi/full-stack-fastapi-template",
    ref="master",
    commit="4cd0d9e51aebd1af6f82d91ad0df4c9e41f4dea2",
    license="MIT",
)
MANIFEST = load_default_manifest()
CATALOG = MANIFEST.components

_VERIFY_DIRECTORY_ENTRIES = {"backend", "frontend"}


def test_executable_metadata_is_mandatory_at_generation_seams() -> None:
    from dev_ready.verify import verify_project

    for seam in (_generate, apply_overlay, verify_project):
        assert (
            inspect.signature(seam).parameters["vendored"].default
            is inspect.Parameter.empty
        )


def generate(*args: object, **kwargs: object) -> list[Path]:
    """Call the production seam with the test manifest's required metadata."""
    if len(args) < 4:
        kwargs.setdefault("vendored", MANIFEST.vendored)
    return _generate(*args, **kwargs)  # type: ignore[arg-type]


def _answers(target_dir: Path, *, project_name: str = "my-app") -> Answers:
    return Answers(
        project_name=project_name,
        target_dir=target_dir,
        selection=ProjectSelection.from_items(
            CATALOG,
            skills=frozenset({"security-audit"}),
        ),
    )


@pytest.fixture(autouse=True)
def _isolated_tempdir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Force tempfile.mkdtemp() to land inside tmp_path so leak checks are deterministic."""
    temp_root = tmp_path / "_systmp"
    temp_root.mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(temp_root))
    return temp_root


_SAMPLE_UPSTREAM_ENV = """\
# Enable development behavior for commands that import the app directly
FASTAPI_ENV=development

PROJECT_NAME="Full Stack FastAPI Project"

SECRET_KEY=changethis
FIRST_SUPERUSER=admin@example.com
FIRST_SUPERUSER_PASSWORD=changethis

# Emails
SMTP_HOST=localhost
EMAILS_FROM_EMAIL=info@example.com
SMTP_TLS=False
SMTP_PORT=1025

# Postgres
POSTGRES_PASSWORD=changethis
DATABASE_URL=postgresql://postgres:${POSTGRES_PASSWORD}@localhost:5432/app
"""


_SAMPLE_UPSTREAM_COMPOSE_YML = """\
services:
  adminer:
    image: adminer
    labels:
      - traefik.enable=true
      - traefik.http.routers.adminer-http.rule=Host(`adminer.${DOMAIN:-localhost}`)
      - traefik.http.routers.adminer-http.entrypoints=http
      - traefik.http.services.adminer.loadbalancer.server.port=8080
  backend:
    image: backend:latest
    labels:
      - traefik.enable=true
      - traefik.http.services.backend.loadbalancer.server.port=8000
      - traefik.http.routers.backend-http.rule=Host(`${DOMAIN:-localhost}`)
      - traefik.http.routers.backend-http.entrypoints=http
"""

_SAMPLE_UPSTREAM_COMPOSE_DEPLOY_YML = """\
services:
  adminer:
    restart: always
    labels:
      - traefik.http.routers.adminer-https.rule=Host(`adminer.${DOMAIN:?Variable not set}`)
      - traefik.http.routers.adminer-https.entrypoints=https
      - traefik.http.routers.adminer-https.tls=true
      - traefik.http.routers.adminer-https.tls.certresolver=le
  backend:
    restart: always
    labels:
      - traefik.http.routers.backend-https.rule=Host(`${DOMAIN:?Variable not set}`)
      - traefik.http.routers.backend-https.entrypoints=https
      - traefik.http.routers.backend-https.tls=true
      - traefik.http.routers.backend-https.tls.certresolver=le
"""


def _fake_fetch_ok(pin: UpstreamPin, dest: Path) -> Path:
    dest.mkdir(parents=True)
    (dest / "backend").mkdir()
    (dest / "backend" / "main.py").write_text("print('hi')", encoding="utf-8")
    write_upstream_edit_targets(dest)
    # Every path verify_project checks for must be present, or the happy-path
    # tests below would fail verification rather than exercising the thing
    # they're actually testing.
    for rel_path in REQUIRED_UPSTREAM_PATHS:
        path = dest / rel_path
        if rel_path in _VERIFY_DIRECTORY_ENTRIES:
            path.mkdir(exist_ok=True)
        elif rel_path == ".env":
            path.write_text(_SAMPLE_UPSTREAM_ENV, encoding="utf-8")
        elif rel_path == "compose.yml":
            path.write_text(_SAMPLE_UPSTREAM_COMPOSE_YML, encoding="utf-8")
        elif not path.exists():
            path.write_text("stub", encoding="utf-8")
    (dest / "compose.deploy.yml").write_text(_SAMPLE_UPSTREAM_COMPOSE_DEPLOY_YML, encoding="utf-8")
    return dest


def test_generate_happy_path_merges_upstream_and_overlay(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(generate_module, "fetch_snapshot", _fake_fetch_ok)

    target_dir = tmp_path / "my-app"
    answers = _answers(target_dir)

    written = generate(answers, PIN, CATALOG)

    assert (target_dir / "README.md").exists()
    readme = (target_dir / "README.md").read_text(encoding="utf-8")
    assert "my-app" in readme
    assert "MoofonLi/dev-ready" in readme
    assert (target_dir / "backend" / "main.py").exists()
    assert (target_dir / "AGENTS.md").is_file()
    assert (target_dir / "CLAUDE.md").exists()
    canonical_skill = target_dir / ".agents" / "skills" / "security-audit" / "SKILL.md"
    claude_skills_link = target_dir / ".claude" / "skills"
    assert canonical_skill.is_file()
    assert claude_skills_link.is_symlink()
    assert os.readlink(claude_skills_link) == "../.agents/skills"
    assert claude_skills_link.resolve() == (target_dir / ".agents" / "skills").resolve()
    assert (claude_skills_link / "security-audit" / "SKILL.md").is_file()
    assert not (target_dir / ".claude" / "skills" / ".gitignore").exists()
    bob_skills_link = target_dir / ".bob" / "skills"
    assert bob_skills_link.is_symlink()
    assert os.readlink(bob_skills_link) == "../.agents/skills"
    assert (bob_skills_link / "security-audit" / "SKILL.md").is_file()
    for hook_file in (
        ".agents/hooks/guard.py",
        ".agents/hooks/project-rules.json",
        ".agents/hooks.json",
        ".claude/settings.json",
        ".codex/hooks.json",
        ".bob/settings.json",
        ".agents/browser/playwright_mcp.py",
        ".mcp.json",
        ".codex/config.toml",
        ".agents/mcp_config.json",
        ".bob/mcp.json",
    ):
        assert (target_dir / hook_file).is_file(), hook_file
    assert Path("AGENTS.md") in written
    assert Path("CLAUDE.md") in written


@pytest.mark.parametrize("flow_id", ["mattpocock", "superpowers", "addyosmani", "pstack"])
def test_generation_ships_every_stack_skill_regardless_of_selection(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, flow_id: str
) -> None:
    """ADR-038: the six official Stack Skills ship byte-identical in every project."""
    monkeypatch.setattr(generate_module, "fetch_snapshot", _fake_fetch_ok)
    target_dir = tmp_path / "stack-app"
    answers = Answers(
        project_name="stack-app",
        target_dir=target_dir,
        selection=ProjectSelection.from_items(
            CATALOG, skills=frozenset({flow_id}), docs_items=frozenset()
        ),
    )

    generate(answers, PIN, CATALOG)

    templates = Path(generate_module.__file__).parent / "templates" / "claude" / "skills"
    for name in STACK_SKILL_NAMES:
        source = templates / name
        shipped = target_dir / ".agents" / "skills" / name
        source_files = sorted(p.relative_to(source) for p in source.rglob("*") if p.is_file())
        assert source_files
        assert any(path.name.lower().startswith("license") for path in source_files)
        for relative in source_files:
            assert not (shipped / relative).is_symlink()
            assert (shipped / relative).read_bytes() == (source / relative).read_bytes()
        assert not any(path.is_symlink() for path in shipped.rglob("*"))


def test_design_reference_generation_installs_paired_frontend_design(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import json

    from dev_ready.cli import build_answers, build_parser

    monkeypatch.setattr(generate_module, "fetch_snapshot", _fake_fetch_ok)
    target_dir = tmp_path / "cafe"
    args = build_parser().parse_args(
        ["init", "cafe", "--dir", str(target_dir), "--with", "design-ibm"]
    )
    answers = build_answers(args, CATALOG)

    generate(answers, PIN, CATALOG)

    assert (target_dir / "docs" / "design-ibm.md").is_file()
    assert (target_dir / ".agents" / "skills" / "frontend-design" / "SKILL.md").is_file()
    stamp = json.loads((target_dir / ".dev-ready.json").read_text(encoding="utf-8"))
    assert stamp["with"] == ["design-ibm", "frontend-design"]
    implement = (target_dir / ".agents" / "skills" / "implement" / "SKILL.md").read_text(
        encoding="utf-8"
    )
    assert "**Design pairing**" in implement
    assert "`docs/design-ibm.md`" in implement


def test_superpowers_generation_preserves_declared_executable_modes_only(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(generate_module, "fetch_snapshot", _fake_fetch_ok)
    manifest = load_default_manifest()
    target_dir = tmp_path / "superpowers-app"
    answers = Answers(
        project_name="superpowers-app",
        target_dir=target_dir,
        selection=ProjectSelection.from_items(
            manifest.components,
            skills=frozenset({"superpowers"}),
        ),
    )

    generate(
        answers,
        PIN,
        manifest.components,
        vendored=manifest.vendored,
    )

    executable_paths = (
        ".agents/skills/brainstorming/scripts/start-server.sh",
        ".agents/skills/brainstorming/scripts/stop-server.sh",
        ".agents/skills/executing-plans/scripts/task-done",
        ".agents/skills/executing-plans/scripts/task-start",
        ".agents/skills/subagent-driven-development/scripts/review-package",
        ".agents/skills/subagent-driven-development/scripts/sdd-repo",
        ".agents/skills/subagent-driven-development/scripts/sdd-workspace",
        ".agents/skills/subagent-driven-development/scripts/task-brief",
        ".agents/skills/systematic-debugging/find-polluter.sh",
    )
    ordinary_program_paths = (
        ".agents/skills/brainstorming/scripts/frame-template.html",
        ".agents/skills/brainstorming/scripts/helper.js",
        ".agents/skills/brainstorming/scripts/server.cjs",
        ".agents/skills/systematic-debugging/condition-based-waiting-example.ts",
    )
    assert all((target_dir / path).is_file() for path in executable_paths)
    assert all((target_dir / path).is_file() for path in ordinary_program_paths)
    if sys.platform != "win32":
        assert all(
            (target_dir / path).stat().st_mode & stat.S_IXUSR
            for path in executable_paths
        )
        assert all(
            not ((target_dir / path).stat().st_mode & stat.S_IXUSR)
            for path in ordinary_program_paths
        )


def test_addyosmani_generation_keeps_idea_refine_script_executable(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(generate_module, "fetch_snapshot", _fake_fetch_ok)
    manifest = load_default_manifest()
    target_dir = tmp_path / "addyosmani-app"
    answers = Answers(
        project_name="addyosmani-app",
        target_dir=target_dir,
        selection=ProjectSelection.from_items(
            manifest.components,
            skills=frozenset({"addyosmani"}),
        ),
    )

    generate(answers, PIN, manifest.components, vendored=manifest.vendored)

    script = target_dir / ".agents/skills/idea-refine/scripts/idea-refine.sh"
    assert script.is_file()
    if sys.platform != "win32":
        assert script.stat().st_mode & stat.S_IXUSR


def _fetch_writing_env(env_body: str):
    """Return a fetch fake that writes a specific `.env` body."""

    def _fetch(pin: UpstreamPin, dest: Path) -> Path:
        _fake_fetch_ok(pin, dest)
        (dest / ".env").write_text(env_body, encoding="utf-8")
        return dest

    return _fetch


def test_generate_rewrites_project_name_preserving_all_other_env_lines_byte_for_byte(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        generate_module, "fetch_snapshot", _fetch_writing_env(_SAMPLE_UPSTREAM_ENV)
    )
    target_dir = tmp_path / "my-app"

    generate(_answers(target_dir, project_name="My_Cool-App"), PIN, CATALOG)

    generated = (target_dir / ".env").read_text(encoding="utf-8")
    expected = _SAMPLE_UPSTREAM_ENV.replace(
        'PROJECT_NAME="Full Stack FastAPI Project"',
        'PROJECT_NAME="My_Cool-App"',
    )
    assert generated == expected


def test_generate_fails_with_verification_error_when_project_name_line_is_missing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, _isolated_tempdir: Path
) -> None:
    env_without_project_name = "\n".join(
        line
        for line in _SAMPLE_UPSTREAM_ENV.splitlines(keepends=True)
        if not line.startswith("PROJECT_NAME=")
    )
    monkeypatch.setattr(
        generate_module,
        "fetch_snapshot",
        _fetch_writing_env(env_without_project_name),
    )
    target_dir = tmp_path / "my-app"

    with pytest.raises(VerificationError, match="PROJECT_NAME="):
        generate(_answers(target_dir), PIN, CATALOG)

    assert not target_dir.exists()
    assert list(_isolated_tempdir.iterdir()) == []


def test_generate_scopes_compose_image_and_traefik_labels_to_lowercase_project_name(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(generate_module, "fetch_snapshot", _fake_fetch_ok)
    target_dir = tmp_path / "my-shop"

    generate(_answers(target_dir, project_name="My_Shop"), PIN, CATALOG)

    compose = (target_dir / "compose.yml").read_text(encoding="utf-8")
    assert compose == (
        _SAMPLE_UPSTREAM_COMPOSE_YML.replace("image: backend:latest", "image: my_shop-backend:latest")
        .replace("traefik.http.routers.adminer-http.", "traefik.http.routers.my_shop-adminer-http.")
        .replace("traefik.http.services.adminer.", "traefik.http.services.my_shop-adminer.")
        .replace("traefik.http.routers.backend-http.", "traefik.http.routers.my_shop-backend-http.")
        .replace("traefik.http.services.backend.", "traefik.http.services.my_shop-backend.")
    )
    assert "\nname:" not in compose
    assert not compose.startswith("name:")
    deploy_compose = (target_dir / "compose.deploy.yml").read_text(encoding="utf-8")
    assert deploy_compose == (
        _SAMPLE_UPSTREAM_COMPOSE_DEPLOY_YML.replace(
            "traefik.http.routers.adminer-https.", "traefik.http.routers.my_shop-adminer-https."
        ).replace(
            "traefik.http.routers.backend-https.", "traefik.http.routers.my_shop-backend-https."
        )
    )
    assert "my_shop" not in (target_dir / "compose.override.yml").read_text(encoding="utf-8")


def test_generate_replaces_dots_in_compose_identity_prefix_for_traefik(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(generate_module, "fetch_snapshot", _fake_fetch_ok)
    target_dir = tmp_path / "my-dot-shop"

    generate(_answers(target_dir, project_name="My.Shop"), PIN, CATALOG)

    compose = (target_dir / "compose.yml").read_text(encoding="utf-8")
    assert "image: my-shop-backend:latest" in compose
    assert "traefik.http.routers.my-shop-backend-http." in compose
    assert "traefik.http.services.my-shop-adminer." in compose
    deploy_compose = (target_dir / "compose.deploy.yml").read_text(encoding="utf-8")
    assert "traefik.http.routers.my-shop-backend-https." in deploy_compose


@pytest.mark.parametrize("filename", ["compose.yml", "compose.deploy.yml"])
def test_generate_fails_with_verification_error_when_compose_file_is_unreadable(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    _isolated_tempdir: Path,
    filename: str,
) -> None:
    def _fetch_invalid_utf8_compose(pin: UpstreamPin, dest: Path) -> Path:
        _fake_fetch_ok(pin, dest)
        (dest / filename).write_bytes(b"\xff\xfe")
        return dest

    monkeypatch.setattr(generate_module, "fetch_snapshot", _fetch_invalid_utf8_compose)
    target_dir = tmp_path / "my-app"

    with pytest.raises(VerificationError, match=filename):
        generate(_answers(target_dir), PIN, CATALOG)

    assert not target_dir.exists()
    assert list(_isolated_tempdir.iterdir()) == []


@pytest.mark.parametrize(
    ("filename", "needle", "match"),
    [
        ("compose.yml", "image: backend:latest", "image: backend:latest"),
        (
            "compose.yml",
            "traefik.http.routers.backend-http.",
            "traefik.http.routers.backend-http.",
        ),
        (
            "compose.yml",
            "traefik.http.services.adminer.",
            "traefik.http.services.adminer.",
        ),
        (
            "compose.deploy.yml",
            "traefik.http.routers.backend-https.",
            "traefik.http.routers.backend-https.",
        ),
    ],
)
def test_generate_fails_with_verification_error_when_compose_identity_marker_is_missing(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    _isolated_tempdir: Path,
    filename: str,
    needle: str,
    match: str,
) -> None:
    def _fetch_drifted_compose(pin: UpstreamPin, dest: Path) -> Path:
        _fake_fetch_ok(pin, dest)
        path = dest / filename
        path.write_text(path.read_text(encoding="utf-8").replace(needle, "drifted:"), encoding="utf-8")
        return dest

    monkeypatch.setattr(generate_module, "fetch_snapshot", _fetch_drifted_compose)
    target_dir = tmp_path / "my-app"

    with pytest.raises(VerificationError, match=match):
        generate(_answers(target_dir), PIN, CATALOG)

    assert not target_dir.exists()
    assert list(_isolated_tempdir.iterdir()) == []


def test_git_never_sees_the_settings_file_but_tracks_its_defaults(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(generate_module, "fetch_snapshot", _fake_fetch_ok)
    target_dir = tmp_path / "my-app"

    generate(_answers(target_dir), PIN, CATALOG)

    assert (target_dir / ".env.example").read_bytes() == (target_dir / ".env").read_bytes()
    subprocess.run(["git", "init", "-q"], cwd=target_dir, check=True)
    subprocess.run(["git", "add", "-A"], cwd=target_dir, check=True, capture_output=True)
    listed = subprocess.run(
        ["git", "ls-files"], cwd=target_dir, check=True, capture_output=True, text=True
    ).stdout.splitlines()
    assert ".env" not in listed
    assert ".env.example" in listed


def test_the_open_account_route_is_off_except_for_tests(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(generate_module, "fetch_snapshot", _fake_fetch_ok)
    target_dir = tmp_path / "my-app"

    generate(_answers(target_dir), PIN, CATALOG)

    def text(relative: str) -> str:
        return (target_dir / relative).read_text(encoding="utf-8")

    assert "ENABLE_PRIVATE_ROUTES: bool = False" in text("backend/app/core/config.py")
    assert (
        'if settings.FASTAPI_ENV == "development" and settings.ENABLE_PRIVATE_ROUTES:\n'
        "    api_router.include_router(private.router)" in text("backend/app/api/main.py")
    )
    assert "${ENABLE_PRIVATE_ROUTES:-false}" in text("compose.override.yml")
    assert "ENABLE_PRIVATE_ROUTES" not in text(".env") + text(".env.example")
    for needs_it in (
        "backend/scripts/test.sh",
        "scripts/generate-client.sh",
        ".github/workflows/playwright.yml",
        ".agents/skills/verify/scripts/test_site.py",
    ):
        assert re.search(r"ENABLE_PRIVATE_ROUTES=\"?true", text(needs_it)), needs_it


def test_test_workflows_start_on_main_and_master_and_make_their_own_settings(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def _fetch_with_deployment(pin: UpstreamPin, dest: Path) -> Path:
        _fake_fetch_ok(pin, dest)
        (dest / ".github/workflows/deploy.yml").write_text(ON_MASTER, encoding="utf-8")
        return dest

    ON_MASTER = "on:\n  push:\n    branches:\n      - master\n"
    monkeypatch.setattr(generate_module, "fetch_snapshot", _fetch_with_deployment)
    target_dir = tmp_path / "my-app"

    generate(_answers(target_dir), PIN, CATALOG)

    workflows = target_dir / ".github" / "workflows"
    for name in ("test-backend.yml", "test-docker-compose.yml", "playwright.yml"):
        text = (workflows / name).read_text(encoding="utf-8")
        assert re.search(r"branches:\n +- main\n +- master\n", text), name
        assert "cp .env.example .env" in text, name
    # A first push to `main` must not deploy: /deploy changes this branch, with consent.
    assert (workflows / "deploy.yml").read_text(encoding="utf-8") == ON_MASTER


@pytest.mark.parametrize("chosen", [False, True])
def test_the_commit_checks_workflow_ships_only_with_the_commit_checks(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, chosen: bool
) -> None:
    """Without a hook configuration it fails on every pull request, and `/deploy` needs all green."""
    monkeypatch.setattr(generate_module, "fetch_snapshot", _fake_fetch_ok)
    target_dir = tmp_path / "my-app"
    skills = frozenset({"mattpocock", *(["prek"] if chosen else [])})
    selection = ProjectSelection.from_items(CATALOG, skills=skills, docs_items=frozenset())

    generate(Answers("my-app", target_dir, selection), PIN, CATALOG)

    assert (target_dir / "prek.toml").is_file() == chosen
    assert (target_dir / ".github" / "workflows" / "pre-commit.yml").is_file() == chosen


def test_the_browser_workflow_may_read_a_private_pull_request(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(generate_module, "fetch_snapshot", _fake_fetch_ok)
    target_dir = tmp_path / "my-app"

    generate(_answers(target_dir), PIN, CATALOG)

    text = (target_dir / ".github/workflows/playwright.yml").read_text(encoding="utf-8")
    assert "  changes:\n    permissions:\n      contents: read\n      pull-requests: read\n" in text


def test_no_guide_sends_tests_to_the_owners_database(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(generate_module, "fetch_snapshot", _fake_fetch_ok)
    target_dir = tmp_path / "my-app"

    generate(_answers(target_dir), PIN, CATALOG)

    for guide, command in (
        ("backend/README.md", "verify_app.py --only backend_checks"),
        ("frontend/README.md", "test_site.py test"),
    ):
        text = (target_dir / guide).read_text(encoding="utf-8")
        assert f"python3 .agents/skills/verify/scripts/{command}" in text
        assert "down -v" not in text
        assert not re.search(r"(?m)^(\$ )?(uv run|bunx|docker compose exec)\b.*test", text), text


@pytest.mark.parametrize(
    ("relative", "marker"),
    [(path, old) for path, edits in UPSTREAM_EDITS.items() for old, _ in edits],
)
def test_generate_fails_when_upstream_changed_a_line_that_a_fix_replaces(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    _isolated_tempdir: Path,
    relative: str,
    marker: str,
) -> None:
    def _fetch_drifted(pin: UpstreamPin, dest: Path) -> Path:
        _fake_fetch_ok(pin, dest)
        text = (dest / relative).read_text(encoding="utf-8")
        (dest / relative).write_text(text.replace(marker, "drifted\n"), encoding="utf-8")
        return dest

    monkeypatch.setattr(generate_module, "fetch_snapshot", _fetch_drifted)
    target_dir = tmp_path / "my-app"

    with pytest.raises(VerificationError, match="missing expected marker"):
        generate(_answers(target_dir), PIN, CATALOG)

    assert not target_dir.exists()
    assert list(_isolated_tempdir.iterdir()) == []


def test_generate_fails_with_verification_error_when_env_is_missing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, _isolated_tempdir: Path
) -> None:
    def _fetch_no_env(pin: UpstreamPin, dest: Path) -> Path:
        _fake_fetch_ok(pin, dest)
        (dest / ".env").unlink()
        return dest

    monkeypatch.setattr(generate_module, "fetch_snapshot", _fetch_no_env)
    target_dir = tmp_path / "my-app"

    with pytest.raises(VerificationError, match=r"\.env"):
        generate(_answers(target_dir), PIN, CATALOG)

    assert not target_dir.exists()
    assert list(_isolated_tempdir.iterdir()) == []


def test_project_name_rewrite_happens_inside_staging(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, _isolated_tempdir: Path
) -> None:
    """A later failure must still leave no partial target behind."""
    monkeypatch.setattr(generate_module, "fetch_snapshot", _fake_fetch_ok)

    def _failing_verify(*args: object, **kwargs: object) -> None:
        raise VerificationError("boom")

    monkeypatch.setattr(generate_module, "verify_project", _failing_verify)
    target_dir = tmp_path / "my-app"

    with pytest.raises(VerificationError, match="boom"):
        generate(_answers(target_dir), PIN, CATALOG)

    assert not target_dir.exists()
    assert list(_isolated_tempdir.iterdir()) == []


def test_generate_emits_typed_stage_events_in_pipeline_order(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(generate_module, "fetch_snapshot", _fake_fetch_ok)
    times = iter((10.0, 11.0, 20.0, 22.0, 30.0, 33.0, 40.0, 44.0))
    events: list[ProgressEvent] = []

    generate(
        _answers(tmp_path / "my-app"),
        PIN,
        CATALOG,
        progress=events.append,
        clock=lambda: next(times),
    )

    assert [(event.stage, event.status) for event in events] == [
        (GenerationStage.FETCH, ProgressStatus.STARTED),
        (GenerationStage.FETCH, ProgressStatus.COMPLETED),
        (GenerationStage.OVERLAY, ProgressStatus.STARTED),
        (GenerationStage.OVERLAY, ProgressStatus.COMPLETED),
        (GenerationStage.VERIFY, ProgressStatus.STARTED),
        (GenerationStage.VERIFY, ProgressStatus.COMPLETED),
        (GenerationStage.FINALIZE, ProgressStatus.STARTED),
        (GenerationStage.FINALIZE, ProgressStatus.COMPLETED),
    ]
    assert events[0].commit == PIN.commit
    assert [event.elapsed_seconds for event in events[1::2]] == [1.0, 2.0, 3.0, 4.0]


def test_generate_emits_one_failed_terminal_event_for_the_active_stage(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def _failing_fetch(
        pin: UpstreamPin, dest: Path
    ) -> Path:
        raise FetchError("simulated network failure")

    monkeypatch.setattr(generate_module, "fetch_snapshot", _failing_fetch)
    times = iter((5.0, 6.25))
    events: list[ProgressEvent] = []

    with pytest.raises(FetchError):
        generate(
            _answers(tmp_path / "my-app"),
            PIN,
            CATALOG,
            progress=events.append,
            clock=lambda: next(times),
        )

    assert events == [
        ProgressEvent(
            stage=GenerationStage.FETCH,
            status=ProgressStatus.STARTED,
            commit=PIN.commit,
        ),
        ProgressEvent(
            stage=GenerationStage.FETCH,
            status=ProgressStatus.FAILED,
            elapsed_seconds=1.25,
            commit=PIN.commit,
        ),
    ]


def test_progress_observer_failure_cannot_change_generation_success(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(generate_module, "fetch_snapshot", _fake_fetch_ok)

    def _broken_observer(event: ProgressEvent) -> None:
        raise RuntimeError(f"cannot render {event.stage.value}")

    target_dir = tmp_path / "my-app"
    written = generate(_answers(target_dir), PIN, CATALOG, progress=_broken_observer)

    assert target_dir.is_dir()
    assert Path("CLAUDE.md") in written


def test_progress_observer_failure_cannot_replace_generation_failure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def _failing_fetch(
        pin: UpstreamPin, dest: Path
    ) -> Path:
        raise FetchError("underlying failure")

    monkeypatch.setattr(generate_module, "fetch_snapshot", _failing_fetch)

    with pytest.raises(FetchError, match="underlying failure"):
        generate(
            _answers(tmp_path / "my-app"),
            PIN,
            CATALOG,
            progress=lambda event: (_ for _ in ()).throw(RuntimeError("observer failed")),
        )


@pytest.mark.parametrize(
    ("stage", "error"),
    [
        (GenerationStage.FETCH, FetchError("fetch failed")),
        (GenerationStage.OVERLAY, OverlayError("overlay failed")),
        (GenerationStage.VERIFY, VerificationError("verify failed")),
        (GenerationStage.FINALIZE, TargetDirectoryError("finalize failed")),
    ],
)
def test_generate_reports_failure_for_each_stage_and_leaves_target_untouched(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    stage: GenerationStage,
    error: Exception,
) -> None:
    monkeypatch.setattr(generate_module, "fetch_snapshot", _fake_fetch_ok)

    if stage is GenerationStage.FETCH:
        monkeypatch.setattr(
            generate_module,
            "fetch_snapshot",
            lambda *args, **kwargs: (_ for _ in ()).throw(error),
        )
    elif stage is GenerationStage.OVERLAY:
        monkeypatch.setattr(
            generate_module,
            "apply_overlay",
            lambda *args, **kwargs: (_ for _ in ()).throw(error),
        )
    elif stage is GenerationStage.VERIFY:
        monkeypatch.setattr(
            generate_module,
            "verify_project",
            lambda *args, **kwargs: (_ for _ in ()).throw(error),
        )
    else:
        monkeypatch.setattr(
            generate_module,
            "_finalize_project",
            lambda *args, **kwargs: (_ for _ in ()).throw(error),
        )

    target_dir = tmp_path / "my-app"
    events: list[ProgressEvent | CleanupWarningEvent] = []

    with pytest.raises(type(error), match=str(error)):
        generate(_answers(target_dir), PIN, CATALOG, progress=events.append)

    stage_events = [
        event
        for event in events
        if isinstance(event, ProgressEvent) and event.stage is stage
    ]
    assert [event.status for event in stage_events] == [
        ProgressStatus.STARTED,
        ProgressStatus.FAILED,
    ]
    assert not target_dir.exists()


def test_temp_cleanup_failure_emits_a_non_stage_warning_event(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(generate_module, "fetch_snapshot", _fake_fetch_ok)
    original_rmtree = generate_module.shutil.rmtree
    events: list[ProgressEvent | CleanupWarningEvent] = []

    def _leave_generation_staging(path, *args, **kwargs) -> None:
        candidate = Path(path)
        if candidate.parent == tmp_path and candidate.name.startswith(".my-app.dev-ready-"):
            return
        original_rmtree(path, *args, **kwargs)

    monkeypatch.setattr(generate_module.shutil, "rmtree", _leave_generation_staging)

    generate(_answers(tmp_path / "my-app"), PIN, CATALOG, progress=events.append)

    warnings = [event for event in events if isinstance(event, CleanupWarningEvent)]
    assert len(warnings) == 1
    assert warnings[0].path.parent == tmp_path
    original_rmtree(warnings[0].path)


@pytest.mark.parametrize("occupied", [False, True])
def test_generation_staging_is_adjacent_to_target(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, occupied: bool
) -> None:
    target_dir = tmp_path / "destination" / "my-app"
    target_dir.parent.mkdir()
    if occupied:
        (target_dir / "notes").mkdir(parents=True)
    staging_roots: list[Path] = []

    def _capture_fetch(
        pin: UpstreamPin, dest: Path
    ) -> Path:
        staging_roots.append(dest.parent)
        return _fake_fetch_ok(pin, dest)

    monkeypatch.setattr(generate_module, "fetch_snapshot", _capture_fetch)

    generate(_answers(target_dir), PIN, CATALOG)

    assert staging_roots[0].parent == target_dir.parent


@pytest.mark.parametrize("occupied", [False, True])
def test_finalize_uses_rename_without_copy_fallback(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, occupied: bool
) -> None:
    monkeypatch.setattr(generate_module, "fetch_snapshot", _fake_fetch_ok)

    def _forbidden_move(*args, **kwargs) -> None:
        raise AssertionError("shutil.move permits a cross-filesystem copy fallback")

    monkeypatch.setattr(generate_module.shutil, "move", _forbidden_move)
    target_dir = tmp_path / "my-app"
    if occupied:
        (target_dir / "notes").mkdir(parents=True)

    generate(_answers(target_dir), PIN, CATALOG)

    assert (target_dir / "backend" / "main.py").is_file()


def test_finalize_refuses_empty_target_created_during_generation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(generate_module, "fetch_snapshot", _fake_fetch_ok)
    target_dir = tmp_path / "my-app"

    def _create_racing_target(
        project_dir: Path, answers: Answers, catalog, **kwargs: object
    ) -> None:
        target_dir.mkdir()

    monkeypatch.setattr(generate_module, "verify_project", _create_racing_target)

    with pytest.raises(TargetDirectoryError, match="appeared during generation"):
        generate(_answers(target_dir), PIN, CATALOG)

    assert target_dir.is_dir()
    assert list(target_dir.iterdir()) == []


@pytest.mark.parametrize("initially_empty", [False, True])
def test_finalize_failure_exposes_no_partial_target_and_restores_empty_state(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, initially_empty: bool
) -> None:
    monkeypatch.setattr(generate_module, "fetch_snapshot", _fake_fetch_ok)
    target_dir = tmp_path / "my-app"
    if initially_empty:
        target_dir.mkdir()
    original_rename = Path.rename
    events: list[ProgressEvent | CleanupWarningEvent] = []

    def _failing_project_rename(path: Path, target: Path) -> Path:
        if path.name == "project":
            raise OSError("simulated atomic rename failure")
        return original_rename(path, target)

    monkeypatch.setattr(Path, "rename", _failing_project_rename)

    with pytest.raises(TargetDirectoryError, match="simulated atomic rename failure"):
        generate(_answers(target_dir), PIN, CATALOG, progress=events.append)

    assert target_dir.exists() is initially_empty
    if initially_empty:
        assert list(target_dir.iterdir()) == []
    assert not list(tmp_path.glob(".my-app.dev-ready-*"))
    assert [
        event.status
        for event in events
        if isinstance(event, ProgressEvent) and event.stage is GenerationStage.FINALIZE
    ] == [ProgressStatus.STARTED, ProgressStatus.FAILED]


@pytest.mark.parametrize("existing_name", [".git", "notes"])
def test_generate_preserves_non_colliding_occupied_target_entries(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    existing_name: str,
) -> None:
    monkeypatch.setattr(generate_module, "fetch_snapshot", _fake_fetch_ok)
    target_dir = tmp_path / "my-app"
    existing = target_dir / existing_name
    existing.mkdir(parents=True)
    marker = existing / "owned.txt"
    marker.write_text("keep me\n", encoding="utf-8")

    generate(_answers(target_dir), PIN, CATALOG)

    assert marker.read_text(encoding="utf-8") == "keep me\n"
    assert (target_dir / "README.md").is_file()
    assert (target_dir / "backend" / "main.py").is_file()


def test_preflight_rejects_a_known_overlay_collision_before_fetch(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    target_dir = tmp_path / "my-app"
    (target_dir / ".claude").mkdir(parents=True)
    fetch_called = False

    def _unexpected_fetch(*args: object, **kwargs: object) -> Path:
        nonlocal fetch_called
        fetch_called = True
        raise AssertionError("preflight must not fetch")

    monkeypatch.setattr(generate_module, "fetch_snapshot", _unexpected_fetch)

    with pytest.raises(TargetDirectoryError, match=r"\.claude"):
        preflight_generation(_answers(target_dir), CATALOG)

    assert fetch_called is False


@pytest.mark.parametrize("occupant", [".bob", ".codex", ".agents", ".claude"])
def test_preflight_rejects_every_agent_directory_collision(
    tmp_path: Path, occupant: str
) -> None:
    target_dir = tmp_path / "my-app"
    (target_dir / occupant).mkdir(parents=True)

    with pytest.raises(TargetDirectoryError, match=re.escape(occupant)):
        preflight_generation(_answers(target_dir), CATALOG)


def test_finalize_catches_an_upstream_collision_the_preflight_cannot_predict(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    target_dir = tmp_path / "my-app"
    (target_dir / ".github").mkdir(parents=True)

    def _fetch_with_unknown_top_level(
        pin: UpstreamPin, dest: Path
    ) -> Path:
        _fake_fetch_ok(pin, dest)
        (dest / ".github").mkdir(exist_ok=True)
        (dest / ".github" / "workflow.yml").write_text("name: CI\n", encoding="utf-8")
        return dest

    monkeypatch.setattr(generate_module, "fetch_snapshot", _fetch_with_unknown_top_level)

    state = preflight_generation(_answers(target_dir), CATALOG)
    assert state.existing_names == (".github",)

    with pytest.raises(TargetDirectoryError, match=r"\.github"):
        generate(_answers(target_dir), PIN, CATALOG)


def test_finalize_rejects_all_top_level_collisions_without_moving_anything(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[Path] = []

    def _spy_fetch(
        pin: UpstreamPin, dest: Path
    ) -> Path:
        calls.append(dest)
        return _fake_fetch_ok(pin, dest)

    monkeypatch.setattr(generate_module, "fetch_snapshot", _spy_fetch)

    target_dir = tmp_path / "my-app"
    target_dir.mkdir()
    readme = target_dir / "README.md"
    readme.write_text("my readme\n", encoding="utf-8")
    docs = target_dir / "docs"
    docs.mkdir()
    (docs / "unrelated.txt").write_text("mine\n", encoding="utf-8")

    with pytest.raises(TargetDirectoryError) as excinfo:
        generate(_answers(target_dir), PIN, CATALOG)

    message = str(excinfo.value)
    assert "README.md" in message
    assert "docs" in message
    assert message.index("README.md") < message.index("docs")
    assert "Move them aside and merge them back after generation" in message
    assert calls
    assert readme.read_text(encoding="utf-8") == "my readme\n"
    assert (docs / "unrelated.txt").read_text(encoding="utf-8") == "mine\n"
    assert not (target_dir / "backend").exists()


def test_finalize_detects_a_collision_that_appears_during_generation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(generate_module, "fetch_snapshot", _fake_fetch_ok)
    target_dir = tmp_path / "my-app"
    (target_dir / ".git").mkdir(parents=True)
    original_verify = generate_module.verify_project

    def _verify_then_create_collision(*args: object, **kwargs: object) -> None:
        original_verify(*args, **kwargs)  # type: ignore[arg-type]
        (target_dir / "README.md").write_text("arrived late\n", encoding="utf-8")

    monkeypatch.setattr(generate_module, "verify_project", _verify_then_create_collision)

    with pytest.raises(TargetDirectoryError, match="README.md"):
        generate(_answers(target_dir), PIN, CATALOG)

    assert (target_dir / "README.md").read_text(encoding="utf-8") == "arrived late\n"
    assert not (target_dir / "backend").exists()


def test_case_variant_collision_is_detected_when_the_filesystem_is_case_insensitive(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    probe = tmp_path / "case-probe"
    probe.write_text("probe\n", encoding="utf-8")
    if not (tmp_path / "CASE-PROBE").exists():
        pytest.skip("test filesystem is case-sensitive")
    probe.unlink()

    monkeypatch.setattr(generate_module, "fetch_snapshot", _fake_fetch_ok)
    target_dir = tmp_path / "my-app"
    target_dir.mkdir()
    (target_dir / "Readme.md").write_text("mine\n", encoding="utf-8")

    with pytest.raises(TargetDirectoryError, match="Readme.md"):
        generate(_answers(target_dir), PIN, CATALOG)

    assert (target_dir / "Readme.md").read_text(encoding="utf-8") == "mine\n"


def test_case_sensitivity_probe_failure_is_a_typed_target_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    target_dir = tmp_path / "my-app"
    target_dir.mkdir()
    (target_dir / "Readme.md").write_text("mine\n", encoding="utf-8")

    def _fail_probe(*args: object, **kwargs: object) -> None:
        raise OSError("probe denied")

    monkeypatch.setattr(tempfile, "NamedTemporaryFile", _fail_probe)

    with pytest.raises(TargetDirectoryError, match="probe denied"):
        preflight_generation(_answers(target_dir), CATALOG)


def test_occupied_finalize_failure_restores_every_moved_entry(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(generate_module, "fetch_snapshot", _fake_fetch_ok)
    target_dir = tmp_path / "my-app"
    notes = target_dir / "notes"
    notes.mkdir(parents=True)
    marker = notes / "owned.txt"
    marker.write_text("keep me\n", encoding="utf-8")
    original_rename = Path.rename
    staged_moves = 0

    def _fail_third_staged_move(path: Path, target: Path) -> Path:
        nonlocal staged_moves
        if path.parent.name == "project":
            staged_moves += 1
            if staged_moves == 3:
                raise OSError("simulated entry move failure")
        return original_rename(path, target)

    monkeypatch.setattr(Path, "rename", _fail_third_staged_move)

    with pytest.raises(TargetDirectoryError, match="simulated entry move failure"):
        generate(_answers(target_dir), PIN, CATALOG)

    assert marker.read_text(encoding="utf-8") == "keep me\n"
    assert {entry.name for entry in target_dir.iterdir()} == {"notes"}
    assert not list(tmp_path.glob(".my-app.dev-ready-*"))


def test_occupied_finalize_reports_every_entry_that_cannot_be_restored(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(generate_module, "fetch_snapshot", _fake_fetch_ok)
    target_dir = tmp_path / "my-app"
    (target_dir / "notes").mkdir(parents=True)
    original_rename = Path.rename
    staged_moves: list[str] = []
    restore_attempts: list[str] = []

    def _fail_move_and_every_restore(path: Path, target: Path) -> Path:
        if path.parent.name == "project":
            if len(staged_moves) == 3:
                raise OSError("simulated entry move failure")
            staged_moves.append(path.name)
        elif path.parent == target_dir:
            restore_attempts.append(path.name)
            raise OSError(f"cannot restore {path.name}")
        return original_rename(path, target)

    monkeypatch.setattr(Path, "rename", _fail_move_and_every_restore)

    with pytest.raises(TargetDirectoryError) as excinfo:
        generate(_answers(target_dir), PIN, CATALOG)

    assert restore_attempts == list(reversed(staged_moves))
    assert all(name in str(excinfo.value) for name in staged_moves)
    assert "Manual recovery may be required" in str(excinfo.value)
    assert "notes" not in restore_attempts


@pytest.mark.parametrize("occupied", [False, True])
def test_symlink_creation_failure_in_verify_leaves_target_untouched(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, occupied: bool
) -> None:
    monkeypatch.setattr(generate_module, "fetch_snapshot", _fake_fetch_ok)
    target_dir = tmp_path / "my-app"
    if occupied:
        notes = target_dir / "notes"
        notes.mkdir(parents=True)
        (notes / "owned.txt").write_text("keep me\n", encoding="utf-8")

    def _fail_symlink(*args: object, **kwargs: object) -> None:
        raise OSError(1, "Operation not permitted")

    monkeypatch.setattr(os, "symlink", _fail_symlink)

    with pytest.raises(VerificationError) as excinfo:
        generate(_answers(target_dir), PIN, CATALOG)

    message = str(excinfo.value)
    assert ".claude/skills" in message
    assert "WSL" in message
    assert "Windows Developer Mode" in message
    if occupied:
        assert (target_dir / "notes" / "owned.txt").read_text(encoding="utf-8") == "keep me\n"
        assert {entry.name for entry in target_dir.iterdir()} == {"notes"}
    else:
        assert not target_dir.exists()


def test_occupied_target_moves_claude_symlink_atomically_as_top_level_entry(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(generate_module, "fetch_snapshot", _fake_fetch_ok)
    target_dir = tmp_path / "my-app"
    notes = target_dir / "notes"
    notes.mkdir(parents=True)
    (notes / "owned.txt").write_text("keep me\n", encoding="utf-8")

    generate(_answers(target_dir), PIN, CATALOG)

    assert (notes / "owned.txt").read_text(encoding="utf-8") == "keep me\n"
    claude_skills = target_dir / ".claude" / "skills"
    assert claude_skills.is_symlink()
    assert os.readlink(claude_skills) == "../.agents/skills"
    assert (claude_skills / "security-audit" / "SKILL.md").is_file()


def test_preflight_rejects_target_dir_that_is_a_file(tmp_path: Path) -> None:
    target_dir = tmp_path / "my-app"
    target_dir.write_text("i am a file", encoding="utf-8")

    with pytest.raises(TargetDirectoryError):
        generate(_answers(target_dir), PIN, CATALOG)


def test_fetch_failure_leaves_target_untouched_and_no_leaked_temp_dirs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, _isolated_tempdir: Path
) -> None:
    def _failing_fetch(
        pin: UpstreamPin, dest: Path
    ) -> Path:
        raise FetchError("simulated network failure")

    monkeypatch.setattr(generate_module, "fetch_snapshot", _failing_fetch)

    target_dir = tmp_path / "my-app"
    with pytest.raises(FetchError):
        generate(_answers(target_dir), PIN, CATALOG)

    assert not target_dir.exists()
    assert list(_isolated_tempdir.iterdir()) == []


def test_overlay_failure_leaves_target_untouched_and_no_leaked_temp_dirs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, _isolated_tempdir: Path
) -> None:
    def _fetch_with_preexisting_claude_md(
        pin: UpstreamPin, dest: Path
    ) -> Path:
        _fake_fetch_ok(pin, dest)
        # upstream already ships a CLAUDE.md -> overlay must collide and fail
        (dest / "CLAUDE.md").write_text("not ours", encoding="utf-8")
        return dest

    monkeypatch.setattr(generate_module, "fetch_snapshot", _fetch_with_preexisting_claude_md)

    target_dir = tmp_path / "my-app"
    with pytest.raises(OverlayError):
        generate(_answers(target_dir), PIN, CATALOG)

    assert not target_dir.exists()
    assert list(_isolated_tempdir.iterdir()) == []


@pytest.mark.parametrize("occupied", [False, True])
def test_success_leaves_no_leaked_temp_dirs(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    _isolated_tempdir: Path,
    occupied: bool,
) -> None:
    monkeypatch.setattr(generate_module, "fetch_snapshot", _fake_fetch_ok)
    target_dir = tmp_path / "my-app"
    if occupied:
        (target_dir / "notes").mkdir(parents=True)

    generate(_answers(target_dir), PIN, CATALOG)

    assert list(_isolated_tempdir.iterdir()) == []


def test_verification_failure_leaves_target_untouched_and_no_leaked_temp_dirs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, _isolated_tempdir: Path
) -> None:
    def _fetch_missing_frontend(
        pin: UpstreamPin, dest: Path
    ) -> Path:
        # Upstream restructured and no longer ships a frontend/ directory ->
        # verify_project must catch it before anything reaches target_dir.
        dest.mkdir(parents=True)
        (dest / "backend").mkdir()
        return dest

    monkeypatch.setattr(generate_module, "fetch_snapshot", _fetch_missing_frontend)

    target_dir = tmp_path / "my-app"
    with pytest.raises(VerificationError):
        generate(_answers(target_dir), PIN, CATALOG)

    assert not target_dir.exists()
    assert list(_isolated_tempdir.iterdir()) == []


def test_verify_runs_after_overlay_and_before_move(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    call_order: list[str] = []
    target_dir = tmp_path / "my-app"
    answers = _answers(target_dir)

    def _spy_fetch(
        pin: UpstreamPin, dest: Path
    ) -> Path:
        call_order.append("fetch")
        return _fake_fetch_ok(pin, dest)

    def _spy_overlay(passed_answers: Answers, project_dir: Path, cat, pin, **kwargs) -> list[Path]:
        call_order.append("overlay")
        return []

    def _spy_verify(
        project_dir: Path, passed_answers: Answers, cat, **kwargs: object
    ) -> None:
        call_order.append("verify")
        # verify must run before the staging dir is moved into target_dir
        assert not target_dir.exists()

    monkeypatch.setattr(generate_module, "fetch_snapshot", _spy_fetch)
    monkeypatch.setattr(generate_module, "apply_overlay", _spy_overlay)
    monkeypatch.setattr(generate_module, "verify_project", _spy_verify)

    generate(answers, PIN, CATALOG)

    assert call_order == ["fetch", "overlay", "verify"]
    assert target_dir.exists()


def test_fetch_receives_pin_and_dest_only(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    received: list[tuple[UpstreamPin, Path]] = []

    def _spy_fetch(pin: UpstreamPin, dest: Path) -> Path:
        received.append((pin, dest))
        return _fake_fetch_ok(pin, dest)

    monkeypatch.setattr(generate_module, "fetch_snapshot", _spy_fetch)

    generate(_answers(tmp_path / "my-app", project_name="My_Cool-App"), PIN, CATALOG)

    assert len(received) == 1
    assert received[0][0] == PIN
