"""Black-box seam for the generated Verify Skill runner (FR-74, ADR-037).

Renders the overlay into ``tmp_path`` and runs
``.agents/skills/verify/scripts/verify_app.py`` as a subprocess against
ephemeral ``127.0.0.1`` HTTP stubs and stub ``docker`` / ``bunx`` binaries on
``PATH``.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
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
RUNNER = Path(".agents", "skills", "verify", "scripts", "verify_app.py")
SKILL = Path(".agents", "skills", "verify", "SKILL.md")
POSIX_ONLY = pytest.mark.skipif(sys.platform == "win32", reason="stub tools need POSIX shebangs")
PNG = b"\x89PNG\r\n\x1a\n" + b"\0" * 32
CLOSED_URL = "http://127.0.0.1:9"  # discard port: nothing listens


@pytest.fixture
def project(tmp_path: Path) -> Path:
    root = tmp_path / "app"
    answers = Answers("app", root, ProjectSelection.default_set(CATALOG))
    for relative, data in build_overlay_content(answers, CATALOG).items():
        target = root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    _commit_all(root)
    return root


def _commit_all(root: Path) -> None:
    subprocess.run(["git", "add", "-A"], cwd=root, check=True)
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-qm", "base"],
        cwd=root,
        check=True,
    )


@pytest.fixture
def server() -> Iterator[dict[str, object]]:
    """A local app stub; tests set the health body and status codes."""
    state: dict[str, object] = {"health": (200, b"true"), "root": 200}

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:  # noqa: N802 - http.server naming
            if self.path.startswith("/api/v1/utils/health-check/"):
                code, body = state["health"]  # type: ignore[misc]
            else:
                code, body = state["root"], b"<html></html>"
            self.send_response(code)  # type: ignore[arg-type]
            self.end_headers()
            self.wfile.write(body)  # type: ignore[arg-type]

        def log_message(self, *args: object) -> None:
            return

    httpd = HTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    state["url"] = f"http://127.0.0.1:{httpd.server_address[1]}"
    yield state
    httpd.shutdown()


def _stub(bin_dir: Path, name: str, log: Path, responses: list[tuple[str, str, int]]) -> None:
    """A Python stub: the first response whose needle is in argv wins."""
    script = (
        f"#!{sys.executable}\n"
        "import sys\n"
        "args = ' '.join(sys.argv[1:])\n"
        f"open({str(log)!r}, 'a').write({name!r} + ' ' + args + '\\n')\n"
        f"for needle, out, code in {responses!r}:\n"
        "    if needle in args:\n"
        "        print(out)\n"
        "        sys.exit(code)\n"
        "sys.exit(1)\n"
    )
    path = bin_dir / name
    path.write_text(script, encoding="utf-8")
    path.chmod(0o755)


def _env(tmp_path: Path, **stubs: list[tuple[str, str, int]]) -> dict[str, str]:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir(exist_ok=True)
    for real in ("git", "bash"):
        found = shutil.which(real)
        assert found is not None
        link = bin_dir / real
        if not link.exists():
            link.symlink_to(found)
    for name, responses in stubs.items():
        _stub(bin_dir, name, tmp_path / "calls.log", responses)
    env = {key: value for key, value in os.environ.items() if key != "PATH"}
    env["PATH"] = str(bin_dir)
    return env


def _verify(
    project: Path, env: dict[str, str], *args: str, base_url: str = CLOSED_URL
) -> tuple[subprocess.CompletedProcess[str], dict[str, dict[str, str]]]:
    result = subprocess.run(
        [
            sys.executable,
            str(project / RUNNER),
            "--json",
            "--base-url",
            base_url,
            "--mailpit-url",
            CLOSED_URL,
            *args,
        ],
        capture_output=True,
        text=True,
        cwd=project,
        env=env,
        timeout=120,
        check=False,
    )
    report = json.loads(result.stdout)
    return result, {layer["name"]: layer for layer in report["layers"]}


def _calls(tmp_path: Path) -> str:
    log = tmp_path / "calls.log"
    return log.read_text(encoding="utf-8") if log.exists() else ""


HEALTHY_DOCKER = [
    ("info", "27.0", 0),
    ("compose ps --status running -q backend", "3f2a", 0),
    ("compose ps --status running -q db", "9c1d", 0),
    ("alembic heads", "1a2b3c (head)", 0),
    ("alembic check", "No new upgrade operations detected.", 0),
    ("compose cp", "", 0),
    ("scripts/lint.sh", "Success: no issues found", 0),
    ("createdb", "", 0),
    ("scripts/tests-start.sh", "======= 128 passed, 3 warnings in 9.1s =======", 0),
    ("compose build backend", "built", 0),
]


def _docker(*overrides: tuple[str, str, int]) -> list[tuple[str, str, int]]:
    return [*overrides, *HEALTHY_DOCKER]


# --- Skill document -------------------------------------------------------------


def test_verify_skill_ships_model_and_user_invocable(project: Path) -> None:
    text = (project / SKILL).read_text(encoding="utf-8")
    frontmatter = text.split("---")[1]
    assert "name: verify" in frontmatter
    assert "description:" in frontmatter
    assert "disable-model-invocation" not in frontmatter
    for needle in (
        "http://localhost:8000",
        "http://localhost:8025",
        "5173",
        "docker compose watch",
        "python3 .agents/start/start_app.py",
        "--stop-conflicting",
        "scripts/test_site.py test",
        "scripts/test_site.py start --copy-data",
        "--only live_health,alembic_migrations",
        "--changed",
        ".scratch/evidence/",
        "Verification Evidence",
        "ask the user before downloading",
        "mid-task clarifying question",
        "project-rules.json",
        "app_test",
        "verify_app.py",
    ):
        assert needle in text, needle


# --- Evidence directory and offline runs -----------------------------------------


@POSIX_ONLY
def test_offline_run_skips_honestly_and_ignores_evidence(project: Path, tmp_path: Path) -> None:
    result, layers = _verify(project, _env(tmp_path))

    assert result.returncode == 0, result
    assert (project / ".scratch" / "evidence" / ".gitignore").read_text(encoding="utf-8") == "*\n"
    assert layers["guard_rules"]["status"] == "PASS"
    for name in ("live_health", "alembic_migrations", "backend_checks", "frontend_checks"):
        assert layers[name]["status"] == "SKIP", layers[name]
    assert "python3 .agents/start/start_app.py" in layers["live_health"]["detail"]
    assert "no --screenshot" in layers["screenshots"]["detail"]
    status = subprocess.run(
        ["git", "status", "--porcelain", "--untracked-files=all", ".scratch"],
        cwd=project,
        capture_output=True,
        text=True,
        check=True,
    )
    assert status.stdout == ""


@POSIX_ONLY
def test_text_report_lists_every_layer_and_the_summary(project: Path, tmp_path: Path) -> None:
    result = subprocess.run(
        [sys.executable, str(project / RUNNER), "--base-url", CLOSED_URL],
        capture_output=True,
        text=True,
        cwd=project,
        env=_env(tmp_path),
        timeout=120,
        check=False,
    )

    assert result.returncode == 0
    for name in ("guard_rules", "live_health", "alembic_migrations", "backend_checks",
                 "frontend_checks", "screenshots"):
        assert name in result.stdout
    assert "SKIP" in result.stdout
    assert "Never present a SKIP as a pass" in result.stdout


@POSIX_ONLY
def test_guard_findings_fail_the_run(project: Path, tmp_path: Path) -> None:
    route = project / "frontend" / "src" / "routes" / "items.tsx"
    route.parent.mkdir(parents=True)
    route.write_text("useEffect(() => {}, [])\n", encoding="utf-8")

    result, layers = _verify(project, _env(tmp_path))

    assert result.returncode == 1
    assert layers["guard_rules"]["status"] == "FAIL"
    assert "useEffect" in layers["guard_rules"]["detail"]


@POSIX_ONLY
def test_guard_rules_skip_before_the_first_commit(tmp_path: Path) -> None:
    root = tmp_path / "fresh"
    answers = Answers("fresh", root, ProjectSelection.default_set(CATALOG))
    for relative, data in build_overlay_content(answers, CATALOG).items():
        (root / relative).parent.mkdir(parents=True, exist_ok=True)
        (root / relative).write_bytes(data)
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    upstream = root / "frontend" / "src" / "components" / "theme-provider.tsx"
    upstream.parent.mkdir(parents=True)
    upstream.write_text("useEffect(() => {}, [])\n", encoding="utf-8")

    result, layers = _verify(root, _env(tmp_path))

    assert result.returncode == 0
    assert layers["guard_rules"]["status"] == "SKIP"
    assert "initial commit" in layers["guard_rules"]["detail"]


@POSIX_ONLY
def test_an_old_guard_without_check_mode_is_a_skip_not_a_pass(
    project: Path, tmp_path: Path
) -> None:
    # A v1.3 guard.py ignores unknown arguments and exits 0 without checking anything.
    (project / ".agents" / "hooks" / "guard.py").write_text(
        "import sys\nsys.exit(0)\n", encoding="utf-8"
    )

    _, layers = _verify(project, _env(tmp_path))

    assert layers["guard_rules"]["status"] == "SKIP"
    assert "Update Mode" in layers["guard_rules"]["detail"]


@POSIX_ONLY
def test_uncommitted_table_changes_are_called_out_when_migrations_cannot_run(
    project: Path, tmp_path: Path
) -> None:
    models = project / "backend" / "app" / "models.py"
    models.parent.mkdir(parents=True)
    models.write_text("x = 1\n", encoding="utf-8")
    _commit_all(project)
    models.write_text("x = 1\nclass Invoice(SQLModel, table=True):\n    id: int\n", encoding="utf-8")

    _, layers = _verify(project, _env(tmp_path))

    assert layers["alembic_migrations"]["status"] == "SKIP"
    assert "table=True" in layers["alembic_migrations"]["detail"]
    assert "NOT verified" in layers["alembic_migrations"]["detail"]


# --- Live app ---------------------------------------------------------------------


@POSIX_ONLY
def test_live_health_passes_against_a_healthy_app(
    project: Path, tmp_path: Path, server: dict[str, object]
) -> None:
    _, layers = _verify(project, _env(tmp_path), base_url=str(server["url"]))

    assert layers["live_health"]["status"] == "PASS"
    assert "Mailpit not reachable" in layers["live_health"]["detail"]


@POSIX_ONLY
@pytest.mark.parametrize(
    ("health", "root"),
    [((200, b"false"), 200), ((500, b"error"), 200), ((200, b"true"), 404)],
)
def test_live_health_fails_on_errors_or_unexpected_payloads(
    project: Path,
    tmp_path: Path,
    server: dict[str, object],
    health: tuple[int, bytes],
    root: int,
) -> None:
    server["health"], server["root"] = health, root

    result, layers = _verify(project, _env(tmp_path), base_url=str(server["url"]))

    assert result.returncode == 1
    assert layers["live_health"]["status"] == "FAIL"


# --- Docker-backed checks ---------------------------------------------------------


@POSIX_ONLY
def test_running_stack_passes_every_docker_layer(project: Path, tmp_path: Path) -> None:
    result, layers = _verify(project, _env(tmp_path, docker=_docker()))

    assert result.returncode == 0, result.stdout
    assert layers["alembic_migrations"]["status"] == "PASS"
    assert layers["backend_checks"]["status"] == "PASS"
    assert "128 passed" in layers["backend_checks"]["detail"]
    assert layers["frontend_checks"]["status"] == "PASS"
    calls = _calls(tmp_path)
    assert "docker compose exec -T backend alembic heads" in calls
    assert "docker compose exec -T backend alembic check" in calls
    assert "docker compose exec -T backend bash scripts/lint.sh" in calls
    assert "docker compose build backend" in calls
    for forbidden in ("compose up", "compose run", "compose down", "install"):
        assert forbidden not in calls


@POSIX_ONLY
def test_backend_tests_never_touch_the_development_database(
    project: Path, tmp_path: Path
) -> None:
    _verify(project, _env(tmp_path, docker=_docker()))

    calls = _calls(tmp_path)
    assert "docker compose exec -T db createdb -U postgres app_test" in calls
    (tests_call,) = [line for line in calls.splitlines() if "tests-start.sh" in line]
    assert '"${DATABASE_URL%/*}/app_test"' in tests_call
    assert tests_call.index("app_test") < tests_call.index("alembic upgrade head")


@POSIX_ONLY
def test_backend_tests_are_synced_into_the_container_when_present(
    project: Path, tmp_path: Path
) -> None:
    (project / "backend" / "tests").mkdir(parents=True)
    env = _env(tmp_path, docker=_docker())

    _, layers = _verify(project, env)

    assert "docker compose cp backend/tests/. backend:/app/backend/tests" in _calls(tmp_path)
    assert layers["backend_checks"]["status"] == "PASS"


@POSIX_ONLY
@pytest.mark.parametrize(
    ("override", "expected"),
    [
        (("alembic heads", "1a2b (head)\n3c4d (head)", 0), "found 2"),
        (("alembic check", "New upgrade operations detected: add_column", 1), "alembic revision"),
        (("alembic check", "ERROR Target database is not up to date.", 1), "scripts/prestart.sh"),
    ],
)
def test_alembic_drift_fails(
    project: Path, tmp_path: Path, override: tuple[str, str, int], expected: str
) -> None:
    result, layers = _verify(project, _env(tmp_path, docker=_docker(override)))

    assert result.returncode == 1
    assert layers["alembic_migrations"]["status"] == "FAIL"
    assert expected in layers["alembic_migrations"]["detail"]


@POSIX_ONLY
def test_failing_backend_tests_fail_with_counts(project: Path, tmp_path: Path) -> None:
    failing = ("scripts/tests-start.sh", "==== 2 failed, 126 passed in 9.0s ====", 1)

    result, layers = _verify(project, _env(tmp_path, docker=_docker(failing)))

    assert result.returncode == 1
    assert layers["backend_checks"]["status"] == "FAIL"
    assert "2 failed, 126 passed" in layers["backend_checks"]["detail"]


@POSIX_ONLY
def test_stopped_backend_container_skips_docker_layers(project: Path, tmp_path: Path) -> None:
    stopped = _docker(
        ("compose ps --status running -q backend", "", 0),
        ("compose ps --status running -q db", "", 0),
    )

    result, layers = _verify(project, _env(tmp_path, docker=stopped))

    assert result.returncode == 0
    assert layers["alembic_migrations"]["status"] == "SKIP"
    assert layers["backend_checks"]["status"] == "SKIP"
    assert "alembic" not in _calls(tmp_path)


@POSIX_ONLY
def test_frontend_build_failure_in_docker_fails(project: Path, tmp_path: Path) -> None:
    broken = ("compose build backend", "error TS2322: Type 'string' is not assignable", 1)

    result, layers = _verify(project, _env(tmp_path, docker=_docker(broken)))

    assert result.returncode == 1
    assert layers["frontend_checks"]["status"] == "FAIL"
    assert "TS2322" in layers["frontend_checks"]["detail"]


@POSIX_ONLY
def test_skip_docker_build_is_reported_as_skip(project: Path, tmp_path: Path) -> None:
    _, layers = _verify(project, _env(tmp_path, docker=_docker()), "--skip-docker-build")

    assert layers["frontend_checks"]["status"] == "SKIP"
    assert "compose build" not in _calls(tmp_path)


@POSIX_ONLY
def test_stopped_docker_daemon_skips_the_frontend_build(project: Path, tmp_path: Path) -> None:
    _, layers = _verify(project, _env(tmp_path, docker=_docker(("info", "", 1))))

    assert layers["frontend_checks"]["status"] == "SKIP"
    assert "daemon" in layers["frontend_checks"]["detail"]


# --- Local Bun ----------------------------------------------------------------------


@POSIX_ONLY
@pytest.mark.parametrize(("code", "status"), [(0, "PASS"), (1, "FAIL")])
def test_local_bun_runs_biome_and_strict_tsc(
    project: Path, tmp_path: Path, code: int, status: str
) -> None:
    (project / "frontend" / "node_modules").mkdir(parents=True)
    env = _env(tmp_path, bunx=[("tsc -p tsconfig.build.json", "tsc output", code), ("biome", "", 0)])

    _, layers = _verify(project, env)

    assert layers["frontend_checks"]["status"] == status
    calls = _calls(tmp_path)
    assert "bunx biome check ./" in calls
    assert "bunx tsc -p tsconfig.build.json" in calls


@POSIX_ONLY
def test_biome_ignores_what_a_browser_run_leaves_behind(project: Path, tmp_path: Path) -> None:
    (project / "frontend" / "node_modules").mkdir(parents=True)
    (project / "frontend" / ".gitignore").write_text("/test-results/\n", encoding="utf-8")

    _verify(project, _env(tmp_path, bunx=[("", "", 0)]), "--only", "frontend_checks")

    assert "biome check ./ --vcs-enabled=true" in _calls(tmp_path)


# --- Screenshot evidence ------------------------------------------------------------


@POSIX_ONLY
def test_valid_screenshots_pass(project: Path, tmp_path: Path) -> None:
    evidence = project / ".scratch" / "evidence"
    evidence.mkdir(parents=True)
    (evidence / "login.png").write_bytes(PNG)
    (evidence / "items.jpg").write_bytes(b"\xff\xd8\xff\xe0" + b"\0" * 16)
    (evidence / "mail.webp").write_bytes(b"RIFF\0\0\0\0WEBPVP8 ")

    result, layers = _verify(
        project,
        _env(tmp_path),
        "--screenshot", ".scratch/evidence/login.png",
        "--screenshot", ".scratch/evidence/items.jpg",
        "--screenshot", str(evidence / "mail.webp"),
    )

    assert result.returncode == 0
    assert layers["screenshots"]["status"] == "PASS"
    assert "3 screenshot(s)" in layers["screenshots"]["detail"]


@POSIX_ONLY
@pytest.mark.parametrize(
    ("relative", "data", "problem"),
    [
        (".scratch/evidence/missing.png", None, "missing"),
        (".scratch/evidence/empty.png", b"", "empty"),
        (".scratch/evidence/notes.png", b"not an image", "not a PNG"),
        ("frontend/shot.png", PNG, "not inside .scratch/evidence/"),
        (".scratch/evidence/../escape.png", PNG, "not inside .scratch/evidence/"),
    ],
)
def test_invalid_screenshots_fail(
    project: Path, tmp_path: Path, relative: str, data: bytes | None, problem: str
) -> None:
    (project / ".scratch" / "evidence").mkdir(parents=True)
    if data is not None:
        target = project / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)

    result, layers = _verify(project, _env(tmp_path), "--screenshot", relative)

    assert result.returncode == 1
    assert layers["screenshots"]["status"] == "FAIL"
    assert problem in layers["screenshots"]["detail"]


@POSIX_ONLY
def test_an_existing_evidence_gitignore_gains_the_wildcard(project: Path, tmp_path: Path) -> None:
    evidence = project / ".scratch" / "evidence"
    evidence.mkdir(parents=True)
    (evidence / ".gitignore").write_text("*.tmp\n", encoding="utf-8")

    _verify(project, _env(tmp_path))

    assert (evidence / ".gitignore").read_text(encoding="utf-8") == "*.tmp\n*\n"


# --- One layer, or only what changed (FR-97, FR-98) ------------------------------------------


def _project_code(project: Path) -> None:
    for relative, text in {
        "backend/app/main.py": "app = 1\n",
        "frontend/src/main.tsx": "export {}\n",
        "pyproject.toml": "[project]\n",
        "bun.lock": "{}\n",
        "compose.yml": "services: {}\n",
        "docs/notes.md": "x\n",
    }.items():
        (project / relative).parent.mkdir(parents=True, exist_ok=True)
        (project / relative).write_text(text, encoding="utf-8")
    _commit_all(project)


def _current_container(project: Path) -> tuple[str, str, int]:
    """What `sha256sum` prints in a container that runs exactly the code on disk."""
    lines = [
        f"{hashlib.sha256(path.read_bytes()).hexdigest()}  "
        f"{path.relative_to(project / 'backend').as_posix()}"
        for path in sorted((project / "backend" / "app").rglob("*.py"))
    ]
    return ("sha256sum", "\n".join(lines), 0)


def _changed(project: Path, tmp_path: Path, *args: str) -> dict[str, dict[str, str]]:
    """Run `--changed` and return the layers, with a container that is up to date."""
    env = _env(tmp_path, docker=_docker(_current_container(project)))
    return _verify(project, env, "--changed", *args)[1]


@POSIX_ONLY
def test_only_runs_the_named_layers_against_the_real_stack(project: Path, tmp_path: Path) -> None:
    drift = ("alembic check", "New upgrade operations detected: remove_column booking_source", 1)

    result, layers = _verify(
        project, _env(tmp_path, docker=_docker(drift)), "--only", "live_health,alembic_migrations"
    )

    assert result.returncode == 1
    assert list(layers) == ["live_health", "alembic_migrations"]
    assert layers["alembic_migrations"]["status"] == "FAIL"
    assert "booking_source" in layers["alembic_migrations"]["detail"]
    # Nobody changed a model: making a migration would write the fault into the code.
    assert "did not change a model" in layers["alembic_migrations"]["detail"]
    for forbidden in ("tests-start.sh", "createdb", "compose build", " run "):
        assert forbidden not in _calls(tmp_path)


@POSIX_ONLY
@pytest.mark.parametrize("value", ["alembic", "", "live_health,,x"])
def test_only_rejects_an_unknown_layer(project: Path, tmp_path: Path, value: str) -> None:
    result = subprocess.run(
        [sys.executable, str(project / RUNNER), "--only", value],
        capture_output=True,
        text=True,
        cwd=project,
        env=_env(tmp_path),
        timeout=60,
        check=False,
    )

    assert result.returncode == 2
    assert "alembic_migrations" in result.stderr


@POSIX_ONLY
def test_only_names_a_tool_the_project_does_not_have(project: Path, tmp_path: Path) -> None:
    (project / "frontend" / "knip.json").unlink(missing_ok=True)

    result, layers = _verify(project, _env(tmp_path), "--only", "knip")

    assert result.returncode == 0
    assert layers["knip"]["status"] == "SKIP"


@POSIX_ONLY
def test_the_first_changed_run_runs_everything(project: Path, tmp_path: Path) -> None:
    _project_code(project)

    layers = _changed(project, tmp_path)

    assert layers["backend_checks"]["status"] == "PASS"
    assert layers["frontend_checks"]["status"] == "PASS"


@POSIX_ONLY
@pytest.mark.parametrize(
    ("relative", "backend", "frontend"),
    [
        (None, False, False),
        ("docs/notes.md", False, False),
        ("backend/app/main.py", True, False),
        ("backend/app/new.py", True, False),
        ("frontend/src/main.tsx", False, True),
        ("frontend/tests/new.spec.ts", False, True),
        ("pyproject.toml", True, True),
        ("bun.lock", True, True),
        ("compose.yml", True, True),
        ("compose.override.yml", True, True),
        (".env", True, True),
    ],
)
@pytest.mark.parametrize("committed", [False, True])
def test_changed_runs_only_the_side_that_changed_since_it_last_passed(
    project: Path,
    tmp_path: Path,
    relative: str | None,
    backend: bool,
    frontend: bool,
    committed: bool,
) -> None:
    _project_code(project)
    _changed(project, tmp_path)
    if relative is not None:
        (project / relative).parent.mkdir(parents=True, exist_ok=True)
        (project / relative).write_text("changed\n", encoding="utf-8")
        if committed:  # a commit is still unchecked work
            _commit_all(project)

    layers = _changed(project, tmp_path)

    for name, ran in (("backend_checks", backend), ("frontend_checks", frontend)):
        assert layers[name]["status"] == ("PASS" if ran else "SKIP"), layers[name]
        assert layers[name]["reason"] == ("" if ran else "no change")
    assert layers["alembic_migrations"]["status"] == "PASS"  # the cheap layers always run
    assert layers["guard_rules"]["status"] == "PASS"


@POSIX_ONLY
def test_the_text_report_says_no_change(project: Path, tmp_path: Path) -> None:
    _project_code(project)
    _changed(project, tmp_path)
    result = subprocess.run(
        [sys.executable, str(project / RUNNER), "--changed", "--base-url", CLOSED_URL],
        capture_output=True,
        text=True,
        cwd=project,
        env=_env(tmp_path, docker=_docker(_current_container(project))),
        timeout=60,
        check=False,
    )

    assert "SKIP (no change)  backend_checks" in result.stdout
    assert "SKIP (no change)  frontend_checks" in result.stdout


@POSIX_ONLY
def test_a_deleted_file_is_a_change(project: Path, tmp_path: Path) -> None:
    _project_code(project)
    (project / "backend" / "app" / "old.py").write_text("x = 1\n", encoding="utf-8")
    _changed(project, tmp_path)
    (project / "backend" / "app" / "old.py").unlink()

    assert _changed(project, tmp_path)["backend_checks"]["status"] == "PASS"


@POSIX_ONLY
def test_a_failed_check_is_never_skipped_next_time(project: Path, tmp_path: Path) -> None:
    _project_code(project)
    _changed(project, tmp_path)
    current = _current_container(project)
    failing = ("scripts/tests-start.sh", "== 1 failed, 2 passed in 1s ==", 1)
    _verify(project, _env(tmp_path, docker=_docker(failing, current)))

    assert _changed(project, tmp_path)["backend_checks"]["status"] == "PASS"  # it ran again


@POSIX_ONLY
def test_a_pass_on_older_code_in_the_container_does_not_count(
    project: Path, tmp_path: Path
) -> None:
    _project_code(project)
    stale = _current_container(project)
    (project / "backend" / "app" / "main.py").write_text("app = 2\n", encoding="utf-8")
    env = _env(tmp_path, docker=_docker(stale))

    _, layers = _verify(project, env)
    assert "older code" in layers["backend_checks"]["detail"]

    assert _changed(project, tmp_path)["backend_checks"]["status"] == "PASS"


@POSIX_ONLY
@pytest.mark.parametrize("broken", ["no-repository", "no-git", "bad-record"])
def test_when_git_cannot_tell_everything_runs(
    project: Path, tmp_path: Path, broken: str
) -> None:
    _project_code(project)
    _changed(project, tmp_path)
    env = _env(tmp_path, docker=_docker(_current_container(project)))
    if broken == "no-repository":
        shutil.rmtree(project / ".git")
    elif broken == "no-git":
        (tmp_path / "bin" / "git").unlink()
    else:
        (project / ".git" / "dev-ready-verify.json").write_text("[1", encoding="utf-8")

    _, layers = _verify(project, env, "--changed")

    assert layers["backend_checks"]["status"] == "PASS"
    assert layers["frontend_checks"]["status"] == "PASS"


@POSIX_ONLY
def test_without_changed_everything_runs_even_when_nothing_changed(
    project: Path, tmp_path: Path
) -> None:
    _project_code(project)
    _changed(project, tmp_path)

    _, layers = _verify(project, _env(tmp_path, docker=_docker(_current_container(project))))

    assert layers["backend_checks"]["status"] == "PASS"
    assert layers["frontend_checks"]["status"] == "PASS"


# --- Secret Scan (FR-85) --------------------------------------------------------------

GITLEAKS = load_default_manifest().images["gitleaks"].reference
FAKE_KEY = "AKIA" + "Z7Q3XK2M9PLV4RWN"


def _gitleaks_docker(bin_dir: Path, log: Path, *, scan_exit: int | None = None) -> None:
    """A `docker` stub whose `run` acts like gitleaks over the read-only mount.

    It records the files it was shown, reports every line holding an AWS-style
    key as a finding (redacted), and honours fingerprints in `.gitleaksignore`.
    """
    script = f"""#!{sys.executable}
import json, os, sys
args = sys.argv[1:]
with open({str(log)!r}, "a") as handle:
    handle.write("docker " + " ".join(args) + "\\n")
if args[:1] == ["info"]:
    sys.exit(0)
if args[:1] != ["run"]:
    sys.exit(1)
if {scan_exit!r} is not None:
    print("Unable to find image")
    sys.exit({scan_exit!r})
mount = args[args.index("-v") + 1]
assert mount.endswith(":/scan:ro"), mount
root = mount[: -len(":/scan:ro")]
seen, findings = [], []
ignored = set()
if os.path.exists(os.path.join(root, ".gitleaksignore")):
    ignored = set(open(os.path.join(root, ".gitleaksignore")).read().split())
for directory, _, files in os.walk(root):
    for name in files:
        path = os.path.join(directory, name)
        relative = os.path.relpath(path, root)
        seen.append(relative)
        for number, line in enumerate(open(path, errors="replace"), start=1):
            if "AKIA" in line:
                fingerprint = f"{{relative}}:aws-access-token:{{number}}"
                if fingerprint not in ignored:
                    findings.append({{"RuleID": "aws-access-token", "File": relative,
                                     "StartLine": number, "Secret": "REDACTED",
                                     "Match": "REDACTED", "Fingerprint": fingerprint}})
with open({str(log)!r} + ".seen", "w") as handle:
    handle.write("\\n".join(sorted(seen)))
print(json.dumps(findings))
print("WRN leaks found: %d" % len(findings), file=sys.stderr)
sys.exit(1 if findings else 0)
"""
    path = bin_dir / "docker"
    path.write_text(script, encoding="utf-8")
    path.chmod(0o755)


def _scan_env(tmp_path: Path, *, scan_exit: int | None = None) -> dict[str, str]:
    env = _env(tmp_path)
    _gitleaks_docker(tmp_path / "bin", tmp_path / "calls.log", scan_exit=scan_exit)
    return env


def _seen(tmp_path: Path) -> list[str]:
    return (tmp_path / "calls.log.seen").read_text(encoding="utf-8").splitlines()


@POSIX_ONLY
def test_secret_scan_reads_tracked_and_untracked_files_but_not_ignored_ones(
    project: Path, tmp_path: Path
) -> None:
    (project / ".gitignore").write_text("ignored.txt\n", encoding="utf-8")
    (project / ".env").write_text("SECRET_KEY=changethis\n", encoding="utf-8")
    _commit_all(project)
    (project / "notes.txt").write_text("untracked\n", encoding="utf-8")
    (project / "ignored.txt").write_text(FAKE_KEY + "\n", encoding="utf-8")
    (project / "link.txt").symlink_to(project / "ignored.txt")

    result, layers = _verify(project, _scan_env(tmp_path))

    assert layers["secret_scan"]["status"] == "PASS", layers["secret_scan"]
    seen = _seen(tmp_path)
    assert {".env", "notes.txt", ".gitignore", "AGENTS.md"} <= set(seen)
    assert "ignored.txt" not in seen
    assert "link.txt" not in seen
    assert not any(name.startswith((".git/", ".scratch/")) for name in seen)
    run_call = next(line for line in _calls(tmp_path).splitlines() if " run " in line)
    assert f" {GITLEAKS} dir . --redact" in run_call
    assert "--rm" in run_call and ":/scan:ro" in run_call
    assert not [p for p in (project / ".scratch" / "evidence").iterdir() if p.name != ".gitignore"]


@POSIX_ONLY
def test_secret_scan_fails_on_a_leak_and_never_prints_the_value(
    project: Path, tmp_path: Path
) -> None:
    (project / "backend").mkdir(exist_ok=True)
    (project / "backend" / "settings.py").write_text(
        f'STRIPE = "x"\nAWS_KEY = "{FAKE_KEY}"\n', encoding="utf-8"
    )

    result, layers = _verify(project, _scan_env(tmp_path))

    assert result.returncode == 1
    layer = layers["secret_scan"]
    assert layer["status"] == "FAIL"
    assert "backend/settings.py:2 aws-access-token" in layer["detail"]
    assert "backend/settings.py:aws-access-token:2" in layer["detail"]
    assert "rotate" in layer["detail"]
    assert ".gitleaksignore" in layer["detail"]
    assert FAKE_KEY not in result.stdout


@POSIX_ONLY
def test_secret_scan_honours_the_user_owned_gitleaksignore(
    project: Path, tmp_path: Path
) -> None:
    (project / "fixture.txt").write_text(f"example {FAKE_KEY}\n", encoding="utf-8")
    (project / ".gitleaksignore").write_text(
        "fixture.txt:aws-access-token:1\n", encoding="utf-8"
    )

    _, layers = _verify(project, _scan_env(tmp_path))

    assert layers["secret_scan"]["status"] == "PASS", layers["secret_scan"]


@POSIX_ONLY
def test_secret_scan_skips_and_says_so_without_docker(project: Path, tmp_path: Path) -> None:
    _, offline = _verify(project, _env(tmp_path))
    _, stopped = _verify(project, _env(tmp_path, docker=_docker(("info", "", 1))))

    for layers in (offline, stopped):
        assert layers["secret_scan"]["status"] == "SKIP"
        assert "NOT scanned" in layers["secret_scan"]["detail"]
    assert "not running" in stopped["secret_scan"]["detail"]


@POSIX_ONLY
def test_secret_scan_that_cannot_run_is_a_skip_not_a_pass(
    project: Path, tmp_path: Path
) -> None:
    _, layers = _verify(project, _scan_env(tmp_path, scan_exit=125))

    assert layers["secret_scan"]["status"] == "SKIP"
    assert "could not run the pinned gitleaks image" in layers["secret_scan"]["detail"]


# --- knip and ast-grep layers (FR-86) ---------------------------------------------------

AST_GREP = next(
    item for item in CATALOG["skills"] if item.id == "ast-grep"
).install_requirement


def _project_with(tmp_path: Path, *items: str) -> Path:
    root = tmp_path / "tooled"
    selection = ProjectSelection.from_items(CATALOG, skills=frozenset({"mattpocock", *items}))
    for relative, data in build_overlay_content(Answers("tooled", root, selection), CATALOG).items():
        target = root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    _commit_all(root)
    return root


def test_optional_tool_layers_appear_only_when_the_tool_was_chosen(
    project: Path, tmp_path: Path
) -> None:
    _, layers = _verify(project, _env(tmp_path))

    assert "knip" not in layers
    assert "ast_grep" not in layers


@POSIX_ONLY
@pytest.mark.parametrize(("code", "status"), [(0, "PASS"), (1, "FAIL")])
def test_knip_runs_the_pinned_script_with_local_bun(
    tmp_path: Path, code: int, status: str
) -> None:
    root = _project_with(tmp_path, "knip")
    knip_bin = root / "node_modules" / ".bin" / "knip"
    knip_bin.parent.mkdir(parents=True)
    knip_bin.write_text("", encoding="utf-8")

    _, layers = _verify(
        root, _env(tmp_path, bun=[("run knip", "Unused files (1)\nsrc/leftover.ts", code)])
    )

    assert layers["knip"]["status"] == status
    assert "bun run knip --no-progress" in _calls(tmp_path)
    if status == "FAIL":
        assert "src/leftover.ts" in layers["knip"]["detail"]


@POSIX_ONLY
def test_knip_skips_with_a_reason_without_bun_or_its_packages(tmp_path: Path) -> None:
    root = _project_with(tmp_path, "knip")

    _, without_bun = _verify(root, _env(tmp_path))
    _, without_packages = _verify(root, _env(tmp_path, bun=[("run knip", "", 0)]))

    assert without_bun["knip"]["status"] == "SKIP"
    assert "Bun is not installed" in without_bun["knip"]["detail"]
    assert without_packages["knip"]["status"] == "SKIP"
    assert "bun install" in without_packages["knip"]["detail"]
    assert "run knip" not in _calls(tmp_path)


@POSIX_ONLY
def test_ast_grep_skips_until_the_project_has_rules(tmp_path: Path) -> None:
    root = _project_with(tmp_path, "ast-grep")

    _, layers = _verify(root, _env(tmp_path, uvx=[("ast-grep scan", "", 0)]))

    assert layers["ast_grep"]["status"] == "SKIP"
    assert "no rules" in layers["ast_grep"]["detail"]
    assert "ast-grep" not in _calls(tmp_path)


@POSIX_ONLY
@pytest.mark.parametrize(("code", "status"), [(0, "PASS"), (1, "FAIL")])
def test_ast_grep_runs_the_pinned_cli_through_uvx(tmp_path: Path, code: int, status: str) -> None:
    root = _project_with(tmp_path, "ast-grep")
    (root / ".ast-grep" / "rules" / "no-print.yml").write_text(
        "id: no-print\nlanguage: python\nseverity: error\nrule:\n  pattern: print($$$A)\n",
        encoding="utf-8",
    )

    _, layers = _verify(
        root,
        _env(tmp_path, uvx=[("ast-grep scan", "backend/app/x.py:2:5: error[no-print]", code)]),
    )

    assert layers["ast_grep"]["status"] == status
    expected = f"uvx --from {AST_GREP.package}=={AST_GREP.version} ast-grep scan"
    assert expected in _calls(tmp_path)
