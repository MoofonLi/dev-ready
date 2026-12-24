"""Black-box seam for the generated Verify Skill runner (FR-74, ADR-037).

Renders the overlay into ``tmp_path`` and runs
``.agents/skills/verify/scripts/verify_app.py`` as a subprocess against
ephemeral ``127.0.0.1`` HTTP stubs and stub ``docker`` / ``bunx`` binaries on
``PATH``.
"""

from __future__ import annotations

import importlib.util
import json
import os
import shutil
import subprocess
import sys
import threading
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from types import ModuleType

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
    ("compose config", "{}", 0),
    ("code_files", "current", 0),  # the container runs the code on disk
    ("compose ps --status running -q backend", "3f2a", 0),
    ("compose ps --status running -q db", "9c1d", 0),
    ("alembic heads", "1a2b3c (head)", 0),
    ("alembic check", "No new upgrade operations detected.", 0),
    ("compose cp", "", 0),
    ("dotenv_values", "server: 7\nUserWarning: a default is used", 0),  # what the app's own settings reach
    ("-Atc", "postgres|7\ntime=x level=warning msg=unset", 0),  # the project's own database container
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
    for forbidden in ("compose up", "compose run", "compose down", " install"):
        assert forbidden not in calls


@POSIX_ONLY
def test_backend_tests_never_touch_the_development_database(
    project: Path, tmp_path: Path
) -> None:
    _verify(project, _env(tmp_path, docker=_docker()))

    calls = _calls(tmp_path)
    assert "docker compose exec -T db createdb -U postgres app_test" in calls
    (tests_call,) = [line for line in calls.splitlines() if "tests-start.sh" in line]
    assert tests_call.index("app_test") < tests_call.index("alembic upgrade head")
    assert calls.index("dotenv_values") < calls.index("createdb")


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
        (("alembic check", "connection to server failed: refused", 1), "nothing is known"),
        (("alembic check", 'FATAL: password authentication failed for user "x"', 1), "could not"),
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
@pytest.mark.parametrize("output", ["connection refused", "FATAL: password authentication failed"])
def test_a_check_that_could_not_run_is_not_called_drift(
    project: Path, tmp_path: Path, output: str
) -> None:
    _, layers = _verify(project, _env(tmp_path, docker=_docker(("alembic check", output, 1))))

    detail = layers["alembic_migrations"]["detail"]
    assert output in detail
    for claim in ("differ", "alembic revision", "changed a model", "was changed"):
        assert claim not in detail, detail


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


def _changed(project: Path, tmp_path: Path, *args: str) -> dict[str, dict[str, str]]:
    """Run `--changed` and return the layers, with a container that is up to date."""
    return _verify(project, _env(tmp_path, docker=_docker()), "--changed", *args)[1]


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
        env=_env(tmp_path, docker=_docker()),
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
    failing = ("scripts/tests-start.sh", "== 1 failed, 2 passed in 1s ==", 1)
    _verify(project, _env(tmp_path, docker=_docker(failing)))

    assert _changed(project, tmp_path)["backend_checks"]["status"] == "PASS"  # it ran again


@POSIX_ONLY
@pytest.mark.parametrize(
    ("answer", "status"),
    [
        (("code_files", "older: app/main.py differs", 0), "FAIL"),
        (("code_files", "Traceback: no uv", 1), "SKIP"),
        (("code_files", "", 0), "SKIP"),
    ],
)
def test_a_container_with_other_code_never_passes(
    project: Path, tmp_path: Path, answer: tuple[str, str, int], status: str
) -> None:
    _project_code(project)
    env = _env(tmp_path, docker=_docker(answer))

    result, layers = _verify(project, env, "--only", "alembic_migrations,backend_checks")

    assert result.returncode == (1 if status == "FAIL" else 0)
    for layer in layers.values():
        assert layer["status"] == status, layer
        assert "python3 .agents/start/start_app.py" in layer["detail"]
    if status == "FAIL":
        assert "app/main.py differs" in layers["backend_checks"]["detail"]
    assert "tests-start.sh" not in _calls(tmp_path)
    assert _changed(project, tmp_path)["backend_checks"]["status"] == "PASS"  # nothing was stored


@POSIX_ONLY
def test_a_fault_in_the_database_is_still_reported_by_an_older_container(
    project: Path, tmp_path: Path
) -> None:
    drift = ("alembic check", "New upgrade operations detected: remove_column", 1)
    older = ("code_files", "older: app/main.py differs", 0)

    _, layers = _verify(
        project, _env(tmp_path, docker=_docker(drift, older)), "--only", "alembic_migrations"
    )

    assert layers["alembic_migrations"]["status"] == "FAIL"
    assert "remove_column" in layers["alembic_migrations"]["detail"]


CONTAINER = """#!{python}
import os, shutil, subprocess, sys
args = sys.argv[1:]
if "code_files" in " ".join(args):  # run it for real, on a copy of the image's files
    code = args[args.index("-c") + 1].replace("/app/backend", {inside!r})
    done = subprocess.run([sys.executable, "-c", code], input=sys.stdin.read(), text=True)
    sys.exit(done.returncode)
if "mountinfo" in " ".join(args):
    code = args[args.index("-c") + 1].replace("/app/backend", {inside!r})
    code = code.replace("/proc/self/mountinfo", {inside!r} + "-mounts")
    sys.exit(subprocess.run([sys.executable, "-c", code]).returncode)
if args[:2] == ["compose", "cp"]:
    shutil.copytree("backend/tests", {inside!r} + "/tests", dirs_exist_ok=True)
sys.exit(subprocess.run([{fallback!r}, *args]).returncode)
"""
UV = """#!{python}
import os, pathlib, sys
assert sys.argv[1:3] == ["sync", "--check"] and "--frozen" in sys.argv
assert os.environ["UV_PROJECT_ENVIRONMENT"] == "/app/.venv"
if pathlib.Path("uv.lock").read_text() == "old lock":
    sys.exit(0)
print("The environment is outdated; run `uv sync` to update the environment", file=sys.stderr)
sys.exit(1)
"""


@POSIX_ONLY
@pytest.mark.parametrize(
    ("change", "reason"),
    [
        (None, None),
        ("backend/app/main.py", "app/main.py"),
        ("backend/app/new.py", "app/new.py"),
        ("backend/app/email-templates/x.html", "app/email-templates/x.html"),
        ("backend/scripts/lint.sh", "scripts/lint.sh"),
        ("backend/alembic.ini", "alembic.ini"),
        ("backend/pyproject.toml", "pyproject.toml"),
        ("backend/tests/test_x.py", None),  # copied in before every run
        ("uv.lock", "dependencies"),
        ("backend/app/frontend/index.html", None),  # the built frontend is made in the image
        ("backend/app/__pycache__/main.pyc", None),
        ("-backend/app/old.py", "app/old.py"),
        ("-backend/tests/test_old.py", None),  # a deleted or renamed test leaves no copy
        ("-backend/tests", None),
    ],
)
def test_what_the_container_runs_is_compared_with_the_disk(
    project: Path, tmp_path: Path, change: str | None, reason: str | None
) -> None:
    for relative, text in {
        "backend/app/main.py": "app = 1\n",
        "backend/app/old.py": "old = 1\n",
        "backend/app/email-templates/x.html": "x",
        "backend/scripts/lint.sh": "true\n",
        "backend/tests/test_old.py": "",
        "backend/tests/test_x.py": "",
        "backend/alembic.ini": "",
        "backend/pyproject.toml": "[project]\n",
        "pyproject.toml": "[project]\n",
        "uv.lock": "old lock",
    }.items():
        (project / relative).parent.mkdir(parents=True, exist_ok=True)
        (project / relative).write_text(text, encoding="utf-8")
    inside = tmp_path / "inside"
    shutil.copytree(project / "backend", inside)
    (tmp_path / "inside-mounts").write_text(f"1 0 0:1 / / rw\n2 1 0:2 / {inside}/htmlcov rw\n")
    env = _env(tmp_path, docker=_docker())
    stub = tmp_path / "bin" / "docker"
    fallback = stub.rename(tmp_path / "docker-stub")
    for path, text in (
        (stub, CONTAINER.format(python=sys.executable, inside=str(inside), fallback=str(fallback))),
        (tmp_path / "bin" / "uv", UV.format(python=sys.executable)),
    ):
        path.write_text(text, encoding="utf-8")
        path.chmod(0o755)
    if change and change.startswith("-"):
        gone = project / change[1:]
        shutil.rmtree(gone) if gone.is_dir() else gone.unlink()
    elif change:
        (project / change).parent.mkdir(parents=True, exist_ok=True)
        (project / change).write_text("changed\n", encoding="utf-8")

    _, layers = _verify(project, env, "--only", "backend_checks")

    assert layers["backend_checks"]["status"] == ("FAIL" if reason else "PASS"), layers
    assert (reason or "") in layers["backend_checks"]["detail"]


@POSIX_ONLY
def test_inputs_that_git_ignores_still_count(project: Path, tmp_path: Path) -> None:
    _project_code(project)
    ignored = ("compose.override.yml", "frontend/src/routeTree.gen.ts", "backend/app/local.py")
    (project / ".gitignore").write_text("\n".join(ignored) + "\n", encoding="utf-8")

    def ran(relative: str) -> set[str]:
        _changed(project, tmp_path)
        (project / relative).write_text("broken\n", encoding="utf-8")
        layers = _changed(project, tmp_path)
        return {name for name in ("backend_checks", "frontend_checks") if not layers[name]["reason"]}

    assert ran("compose.override.yml") == {"backend_checks", "frontend_checks"}
    assert ran("frontend/src/routeTree.gen.ts") == {"frontend_checks"}
    assert ran("backend/app/local.py") == {"backend_checks"}


@POSIX_ONLY
@pytest.mark.parametrize(
    "answer", [("compose config", '{"from": "another file"}', 0), ("compose config", "", 1)]
)
def test_a_compose_setup_that_changed_or_cannot_be_read_runs_everything(
    project: Path, tmp_path: Path, answer: tuple[str, str, int]
) -> None:
    _project_code(project)
    _changed(project, tmp_path)

    _, layers = _verify(project, _env(tmp_path, docker=_docker(answer)), "--changed")

    assert layers["backend_checks"]["status"] == layers["frontend_checks"]["status"] == "PASS"


@POSIX_ONLY
def test_what_the_checks_leave_behind_is_not_a_change(project: Path, tmp_path: Path) -> None:
    _project_code(project)
    _changed(project, tmp_path)
    for relative in (
        "backend/htmlcov/index.html", "backend/.coverage", "backend/.mypy_cache/x",
        "backend/app/__pycache__/main.pyc", "backend/app/frontend/index.html",
        "frontend/node_modules/x/index.js", "frontend/test-results/.last-run.json",
        "frontend/playwright-report/index.html", "frontend/playwright/.auth/user.json",
        "frontend/dist/index.html",
    ):
        (project / relative).parent.mkdir(parents=True, exist_ok=True)
        (project / relative).write_text("made", encoding="utf-8")

    layers = _changed(project, tmp_path)

    assert layers["backend_checks"]["reason"] == layers["frontend_checks"]["reason"] == "no change"


@POSIX_ONLY
def test_a_source_folder_named_like_an_output_folder_counts(project: Path, tmp_path: Path) -> None:
    _project_code(project)
    _changed(project, tmp_path)
    (project / "frontend" / "src" / "dist").mkdir()
    (project / "frontend" / "src" / "dist" / "a.ts").write_text("x", encoding="utf-8")

    assert _changed(project, tmp_path)["frontend_checks"]["status"] == "PASS"


# --- Backend tests stay on app_test ------------------------------------------------------------


@POSIX_ONLY
def test_app_test_as_the_real_database_is_refused(project: Path, tmp_path: Path) -> None:
    (project / ".env").write_text("DATABASE_URL=postgresql://u:p@localhost/app_test?x=1\n")

    result, layers = _verify(project, _env(tmp_path, docker=_docker()), "--only", "backend_checks")

    assert result.returncode == 1
    assert "real database" in layers["backend_checks"]["detail"]
    for forbidden in ("tests-start.sh", "createdb"):
        assert forbidden not in _calls(tmp_path)


@POSIX_ONLY
@pytest.mark.parametrize(
    ("answer", "expected"),
    [
        (("dotenv_values", "real 7", 0), "real database"),
        (("dotenv_values", "refused: DATABASE_URL has settings after the name", 0), "has settings"),
        (("dotenv_values", "password=hunter2", 1), "could not show"),
        (("dotenv_values", "", 0), "could not show"),
        (("dotenv_values", "server: 8", 0), "own `db` container"),
        (("-Atc", "", 1), "own `db` container"),
    ],
)
def test_nothing_is_written_before_the_app_shows_its_own_database(
    project: Path, tmp_path: Path, answer: tuple[str, str, int], expected: str
) -> None:
    _project_code(project)
    (project / "backend" / "tests").mkdir(parents=True, exist_ok=True)

    result, layers = _verify(
        project, _env(tmp_path, docker=_docker(answer)), "--test", "tests/test_x.py"
    )

    assert result.returncode == 1
    assert expected in layers["backend_checks"]["detail"]
    assert "hunter2" not in result.stdout
    for forbidden in ("createdb", "compose cp", "mountinfo", "pytest", "alembic upgrade"):
        assert forbidden not in _calls(tmp_path)


@POSIX_ONLY
def test_tests_do_not_run_when_app_test_is_not_reached(project: Path, tmp_path: Path) -> None:
    refused = ("scripts/tests-start.sh", "", 79)

    result, layers = _verify(project, _env(tmp_path, docker=_docker(refused)))

    assert result.returncode == 1
    assert "could not show" in layers["backend_checks"]["detail"]


# The parts of the app, SQLAlchemy, and dotenv that the scripts use. An engine connects as
# libpq does: `dbname` in the query wins over the path.
FAKE_APP = {
    "dotenv.py": (
        "import re\n"
        "def dotenv_values(path):\n"
        "    try:\n"
        "        return dict(re.findall(r'(?m)^(\\w+)=(.*)$', open(path).read()))\n"
        "    except OSError:\n"
        "        return {}\n"
    ),
    "sqlalchemy.py": (
        "import contextlib, os\n"
        "from urllib.parse import parse_qs, urlsplit\n"
        "text = str\n"
        "class Engine:\n"
        "    def __init__(self, url): self.url = url\n"
        "    def __enter__(self): return self\n"
        "    def __exit__(self, *_): pass\n"
        "    def connect(self): return self\n"
        "    def execute(self, _): return self\n"
        "    def one(self):\n"
        "        parts = urlsplit(self.url)\n"
        "        if parts.hostname != 'db': raise OSError('no server')\n"
        "        return parse_qs(parts.query).get('dbname', [parts.path[1:]])[0], 7\n"
        "create_engine = Engine\n"
    ),
    "app/__init__.py": "",
    "app/core/__init__.py": "",
    "app/core/config.py": (
        "import os\nfrom types import SimpleNamespace\n"
        "settings = SimpleNamespace(DATABASE_URL=os.environ['DATABASE_URL'])\n"
    ),
    "app/core/db.py": (
        "import os\nfrom sqlalchemy import create_engine\n"
        "from app.core.config import settings\n"
        "fixed = os.environ.get('ENGINE_DATABASE')\n"
        "engine = create_engine(f'postgresql://db/{fixed}' if fixed else settings.DATABASE_URL)\n"
    ),
}


def _inside(project: Path, tmp_path: Path) -> tuple[ModuleType, Path]:
    """The rendered script as a module, and a folder that stands for /app/backend."""
    spec = importlib.util.spec_from_file_location("verify_app", project / RUNNER)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules["verify_app"] = module
    spec.loader.exec_module(module)
    backend = tmp_path / "container" / "backend"
    for name, body in FAKE_APP.items():
        (backend / name).parent.mkdir(parents=True, exist_ok=True)
        (backend / name).write_text(body, encoding="utf-8")
    return module, backend


@pytest.mark.parametrize(
    ("settings", "answer"),
    [
        ({}, "server: 7"),
        ({"DATABASE_URL": "postgresql://u:hunter2@db/app?sslmode=disable"}, "server: 7"),
        ({"DATABASE_URL": "postgresql://u:hunter2@db/app?dbname=app_test"}, "refused: DATABASE_URL"),
        ({"DATABASE_URL": "postgresql://u:hunter2@db/app?dbname=app"}, "refused: DATABASE_URL"),
        ({"DATABASE_URL": "postgresql://u:hunter2@db/app?options=-csearch_path"}, "refused: DATABASE"),
        ({"DATABASE_URL": "postgresql://u:hunter2@db/app_test"}, "real 7"),
        ({"PGDATABASE": "app_test"}, "refused: PGDATABASE"),
        ({"PGOPTIONS": ""}, "refused: PGOPTIONS"),
        ({"POSTGRES_DB": "app_test"}, "refused: POSTGRES_DB"),
        ({"REPORTS_URL": "postgresql://u:hunter2@db/app"}, "refused: REPORTS_URL"),
        ({"ENGINE_DATABASE": "app_test"}, "refused: the app connects"),
        ({"DOTENV": "PGSERVICE=x"}, "refused: PGSERVICE"),
        ({"DATABASE_URL": "postgresql://u:hunter2@elsewhere/app"}, None),
    ],
)
def test_the_question_to_the_app_about_its_own_database(
    project: Path, tmp_path: Path, settings: dict[str, str], answer: str | None
) -> None:
    module, backend = _inside(project, tmp_path)
    if "DOTENV" in settings:
        (backend.parent / ".env").write_text(settings.pop("DOTENV") + "\n", encoding="utf-8")
    env = {"PATH": "/usr/bin", "DATABASE_URL": "postgresql://u:hunter2@db:5432/app", **settings}

    done = subprocess.run(
        [sys.executable, "-c", module.ASK],
        cwd=backend, env=env, capture_output=True, text=True, timeout=30, check=False,
    )

    assert (done.returncode == 0) == (answer is not None), done.stderr
    assert done.stdout.startswith(answer or ""), done.stdout
    assert "hunter2" not in done.stdout


@POSIX_ONLY
@pytest.mark.parametrize(
    ("settings", "code", "used"),
    [
        ({}, 0, "postgresql://u:p@db:5432/app_test"),
        (
            {"DATABASE_URL": "postgresql://u:p@db/app?sslmode=disable"},
            0,
            "postgresql://u:p@db/app_test?sslmode=disable",
        ),
        ({"ENGINE_DATABASE": "app"}, 79, ""),
        ({"SERVER": "8"}, 79, ""),
        ({"DATABASE_URL": "postgresql://u:p@elsewhere/app"}, 79, ""),
    ],
)
def test_the_shell_that_selects_app_test(
    project: Path, tmp_path: Path, settings: dict[str, str], code: int, used: str
) -> None:
    module, backend = _inside(project, tmp_path)
    log = tmp_path / "used"
    bin_dir = tmp_path / "container" / "bin"
    bin_dir.mkdir()
    (bin_dir / "python").symlink_to(sys.executable)
    (bin_dir / "alembic").write_text(f'#!/bin/sh\nprintf %s "$DATABASE_URL" > {log}\n')
    (bin_dir / "alembic").chmod(0o755)
    script = module.USE_TEST_DATABASE.replace("SERVER", settings.pop("SERVER", "7")) + "true"

    done = subprocess.run(
        ["bash", "-c", script],
        cwd=backend,
        env={
            "PATH": f"{bin_dir}:{os.environ['PATH']}",
            "PYTHONPATH": str(backend),
            "DATABASE_URL": "postgresql://u:p@db:5432/app",
            **settings,
        },
        capture_output=True, text=True, timeout=30, check=False,
    )

    assert done.returncode == code, done
    assert (log.read_text() if log.exists() else "") == used


def test_both_scripts_judge_addresses_with_the_same_lines(project: Path) -> None:
    def shared(name: str) -> str:
        text = (project / RUNNER).with_name(name).read_text(encoding="utf-8")
        return text.partition("# --- Addresses:")[2].partition("# --- End of the same lines")[0]

    assert "def address_problem" in shared("verify_app.py")
    assert shared("verify_app.py") == shared("test_site.py")


@POSIX_ONLY
def test_mounted_tests_are_neither_cleared_nor_written(project: Path, tmp_path: Path) -> None:
    module, backend = _inside(project, tmp_path)
    (backend / "tests").mkdir()
    (backend / "tests" / "test_owner.py").write_text("", encoding="utf-8")
    mounts = tmp_path / "mounts"
    code = module.CLEAR_TESTS.replace("/app/backend", str(backend))
    code = code.replace("/proc/self/mountinfo", str(mounts))
    run = [sys.executable, "-c", code]
    for mounted in (backend, backend / "tests", backend / "tests" / "data", backend.parent):
        mounts.write_text(f"1 0 0:1 / / rw\n2 1 0:2 /x {mounted} rw\n", encoding="utf-8")
        assert subprocess.check_output(run, text=True).strip() == "mounted"
        assert (backend / "tests" / "test_owner.py").exists()
    mounts.write_text(f"1 0 0:1 / / rw\n2 1 0:2 /x {backend}/htmlcov rw\n", encoding="utf-8")
    assert subprocess.check_output(run, text=True).strip() == ""
    assert not (backend / "tests").exists()

    (project / "backend" / "tests").mkdir(parents=True)
    _verify(project, _env(tmp_path, docker=_docker(("mountinfo", "mounted\nlevel=warning", 0))))
    assert "compose cp" not in _calls(tmp_path)


# --- Never another project's port ----------------------------------------------------------------


def _live(project: Path, env: dict[str, str], *args: str) -> dict[str, str]:
    done = subprocess.run(
        [sys.executable, str(project / RUNNER), "--json", "--only", "live_health", *args],
        cwd=project, env=env, capture_output=True, text=True, timeout=60, check=False,
    )
    return json.loads(done.stdout)["layers"][0]


@POSIX_ONLY
def test_live_health_asks_the_ports_of_this_projects_containers(
    project: Path, tmp_path: Path, server: dict[str, object]
) -> None:
    port = str(server["url"]).rpartition(":")[2]
    docker = _docker(
        ("compose port backend 8000", f"0.0.0.0:{port}", 0),
        ("compose port mailpit 8025", f"127.0.0.1:{port}", 0),
    )

    layer = _live(project, _env(tmp_path, docker=docker))

    assert layer["status"] == "PASS", layer
    assert f"http://127.0.0.1:{port}/api" in layer["detail"]
    assert f"Mailpit reachable at http://127.0.0.1:{port}" in layer["detail"]


@POSIX_ONLY
@pytest.mark.parametrize("answer", [("", 1), ("", 0), (":0", 0), ("0.0.0.0:0", 0)])
@pytest.mark.parametrize("missing", ["backend 8000", "mailpit 8025"])
def test_live_health_never_passes_on_a_default_port(
    project: Path, tmp_path: Path, server: dict[str, object], missing: str, answer: tuple[str, int]
) -> None:
    port = str(server["url"]).rpartition(":")[2]
    docker = _docker(
        (f"compose port {missing}", *answer), ("compose port", f"0.0.0.0:{port}", 0)
    )

    layer = _live(project, _env(tmp_path, docker=docker))

    assert layer["status"] == "SKIP", layer
    assert "this project's" in layer["detail"]
    assert "8000/" not in layer["detail"] and "localhost" not in layer["detail"]


@POSIX_ONLY
@pytest.mark.parametrize("answer", ["server: 7", "server: 8"])
def test_the_local_route_needs_this_projects_own_database(
    project: Path, tmp_path: Path, answer: str
) -> None:
    """Another project's PostgreSQL may listen on the port in `.env`."""
    _project_code(project)
    tools = project / "backend" / ".venv" / "bin"
    tools.mkdir(parents=True)
    log = tmp_path / "calls.log"
    _stub(tools, "python", log, [("dotenv_values", answer, 0)])
    _stub(tools, "alembic", log, [("heads", "1a (head)", 0), ("check", "", 0)])
    _stub(tmp_path, "bash", log, [("lint.sh", "", 0), ("tests-start.sh", "=== 5 passed ===", 0)])
    docker = _docker(("-q backend", "", 1))
    env = _env(tmp_path, docker=docker)
    (tmp_path / "bin" / "bash").unlink()
    (tmp_path / "bash").rename(tmp_path / "bin" / "bash")

    _, layers = _verify(project, env, "--only", "alembic_migrations,backend_checks")

    own = answer == "server: 7"
    assert layers["alembic_migrations"]["status"] == ("PASS" if own else "SKIP"), layers
    assert layers["backend_checks"]["status"] == ("PASS" if own else "FAIL"), layers
    assert ("createdb" in _calls(tmp_path)) == own


@POSIX_ONLY
def test_single_tests_run_on_app_test_and_are_no_full_pass(project: Path, tmp_path: Path) -> None:
    _project_code(project)
    path = "tests/api/routes/test_items.py"

    result, layers = _verify(project, _env(tmp_path, docker=_docker(
        ("python -m pytest", "=== 3 passed in 1s ===", 0))), "--test", path)

    assert result.returncode == 0, result.stdout
    assert list(layers) == ["backend_checks"]
    assert "3 passed" in layers["backend_checks"]["detail"]
    assert path in layers["backend_checks"]["detail"]
    calls = _calls(tmp_path)
    (call,) = [line for line in calls.splitlines() if "python -m pytest" in line]
    assert "/app_test" in call and call.endswith(path)
    assert "lint.sh" not in calls and "tests-start.sh" not in calls
    assert _changed(project, tmp_path)["backend_checks"]["status"] == "PASS"  # not stored


@POSIX_ONLY
@pytest.mark.parametrize("broken", ["no-repository", "no-git", "bad-record"])
def test_when_git_cannot_tell_everything_runs(
    project: Path, tmp_path: Path, broken: str
) -> None:
    _project_code(project)
    _changed(project, tmp_path)
    env = _env(tmp_path, docker=_docker())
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

    _, layers = _verify(project, _env(tmp_path, docker=_docker()))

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
