"""Black-box seam for the generated Verify Skill runner (FR-74, ADR-037).

Renders the overlay into ``tmp_path`` and runs
``.agents/skills/verify/scripts/verify_app.py`` as a subprocess against
ephemeral ``127.0.0.1`` HTTP stubs and stub ``docker`` / ``bunx`` binaries on
``PATH``.
"""

from __future__ import annotations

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


ADDRESSES = ("/signup", "/login", "/recover-password", "/reset-password", "/settings", "/admin")
UPSTREAM = {
    "frontend/src/routes/__root.tsx": "export const Route = 1\n",
    "frontend/src/routeTree.gen.ts": (
        "import { Route as rootRouteImport } from './routes/__root'\n"
        "export interface FileRoutesByFullPath {\n"
        + "".join(f"  '{address}': typeof Route\n" for address in (*ADDRESSES, "/items"))
        + "}\n"
    ),
    "frontend/src/hooks/useAuth.ts": "",
    **{f"frontend/src/components/{n}/x.tsx": "" for n in ("Admin", "Items", "UserSettings")},
    **{f"backend/app/api/routes/{name}.py": "" for name in ("items", "login", "users")},
}


@pytest.fixture
def project(tmp_path: Path) -> Path:
    root = tmp_path / "app"
    answers = Answers("app", root, ProjectSelection.default_set(CATALOG))
    for relative, data in build_overlay_content(answers, CATALOG).items():
        target = root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    _write_upstream(root)
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    _commit_all(root)
    return root


def _write_upstream(root: Path) -> None:
    for relative, text in UPSTREAM.items():
        (root / relative).parent.mkdir(parents=True, exist_ok=True)
        (root / relative).write_text(text, encoding="utf-8")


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
            elif self.path.startswith("/broken"):
                code, body = 500, b""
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
    """A Python stub: the first response whose needle is in argv wins.

    ``IN <folder>`` as the output runs the given Python code for real in that folder, and
    ``HERE`` stands for the folder the stub was started in.
    """
    script = (
        f"#!{sys.executable}\n"
        "import os, sys\n"
        "args = ' '.join(sys.argv[1:])\n"
        f"open({str(log)!r}, 'a').write({name!r} + ' ' + args + '\\n')\n"
        f"for needle, out, code in {responses!r}:\n"
        "    if needle in args:\n"
        "        if out.startswith('IN '):\n"
        "            os.chdir(out[3:])\n"
        "            sys.exit(exec(sys.argv[-1]))\n"
        "        print(out.replace('HERE', os.getcwd()))\n"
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
            base_url,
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


def _started_from(folder: object) -> str:
    """What `docker inspect` says about a container that Compose started from this folder."""
    labels = {"com.docker.compose.project.working_dir": str(folder)}
    return json.dumps([{"Config": {"Labels": labels}}])


IMAGE = "sha256:" + "a1" * 32
HEALTHY_DOCKER = [
    ("info", "27.0", 0),
    ("hashlib", "IN backend", 0),  # the container runs the code on disk
    ("compose ps --status running -q", "3f2a", 0),
    ("inspect 3f2a", _started_from("HERE"), 0),
    ("alembic heads", "1a2b3c (head)", 0),
    ("alembic check", "No new upgrade operations detected.", 0),
    ("build -q", f"warning\n{IMAGE}", 0),
    ("biome check", "", 0),
    ("tsc", "", 0),
    ("image rm", "", 0),
]


def _docker(*overrides: tuple[str, str, int]) -> list[tuple[str, str, int]]:
    return [*overrides, *HEALTHY_DOCKER]


def _test_site(project: Path, tmp_path: Path, output: str, code: int = 0) -> None:
    """Stand in for `test_site.py`, which has its own tests."""
    _stub(tmp_path, "test_site", tmp_path / "calls.log", [("backend", output, code)])
    shutil.copy(tmp_path / "test_site", (project / RUNNER).with_name("test_site.py"))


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
        "scripts/test_site.py start",
        "--only live_health,alembic_migrations",
        ".scratch/evidence/",
        "Verification Evidence",
        "ask the user before downloading",
        "mid-task clarifying question",
        "project-rules.json",
        "verify_app.py",
    ):
        assert needle in text, needle


# --- Evidence directory and offline runs -----------------------------------------


@POSIX_ONLY
def test_offline_run_skips_honestly_and_ignores_evidence(project: Path, tmp_path: Path) -> None:
    (project / "notes.md").write_text("allowed\n", encoding="utf-8")
    _commit_all(project)  # something to compare with the first commit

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
    _write_upstream(root)
    upstream = root / "frontend" / "src" / "components" / "theme-provider.tsx"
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
    models.parent.mkdir(parents=True, exist_ok=True)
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
    assert "Mailpit answers" in layers["live_health"]["detail"]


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
    _project_code(project)
    _test_site(project, tmp_path, "======= 128 passed, 3 warnings in 9.1s =======")

    result, layers = _verify(project, _env(tmp_path, docker=_docker()))

    assert result.returncode == 0, result.stdout
    assert layers["alembic_migrations"]["status"] == "PASS"
    assert layers["backend_checks"]["status"] == "PASS"
    assert "128 passed" in layers["backend_checks"]["detail"]
    assert layers["frontend_checks"]["status"] == "PASS"
    calls = _calls(tmp_path)
    assert "docker compose exec -T backend alembic heads" in calls
    assert "docker compose exec -T backend alembic check" in calls
    assert "test_site backend\n" in calls
    # Nothing touches the app's own containers, database, or image.
    for forbidden in ("compose up", "compose run", "compose down", "compose build", "compose cp",
                      "createdb", " install"):
        assert forbidden not in calls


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
def test_stopped_backend_container_skips_docker_layers(project: Path, tmp_path: Path) -> None:
    stopped = _docker(("compose ps --status running -q backend", "", 0))

    result, layers = _verify(
        project, _env(tmp_path, docker=stopped), "--only", "alembic_migrations"
    )

    assert result.returncode == 0
    assert layers["alembic_migrations"]["status"] == "SKIP"
    assert "alembic" not in _calls(tmp_path)


@POSIX_ONLY
def test_skip_docker_build_is_reported_as_skip(project: Path, tmp_path: Path) -> None:
    _, layers = _verify(project, _env(tmp_path, docker=_docker()), "--skip-docker-build")

    assert layers["frontend_checks"]["status"] == "SKIP"
    assert "docker build" not in _calls(tmp_path)


@POSIX_ONLY
@pytest.mark.parametrize(
    ("answer", "status", "expected"),
    [
        (None, "PASS", "biome check"),
        (("build -q", "error TS2322: Type 'string' is not assignable", 1), "FAIL", "TS2322"),
        (("build -q", 'target stage "frontend-build" could not be found', 1), "SKIP", "NOT checked"),
        (("biome check", "organizeImports: the imports are not sorted", 1), "FAIL", "organizeImports"),
        (("tsc", "error TS1", 1), "FAIL", "TS1"),
    ],
)
def test_without_bun_the_linter_and_the_types_run_in_docker(
    project: Path, tmp_path: Path, answer: tuple[str, str, int] | None, status: str, expected: str
) -> None:
    (project / "frontend" / ".gitignore").parent.mkdir(exist_ok=True)
    (project / "frontend" / ".gitignore").write_text("/test-results/\n", encoding="utf-8")
    env = _env(tmp_path, docker=_docker(*([answer] if answer else [])))

    _, layers = _verify(project, env, "--only", "frontend_checks")

    assert layers["frontend_checks"]["status"] == status, layers
    assert expected in layers["frontend_checks"]["detail"]
    calls = _calls(tmp_path)
    assert "docker build -q --target frontend-build -f backend/Dockerfile ." in calls
    built = "build -q" not in (answer or ("",))[0]
    assert (f"--network none {IMAGE} bunx biome check ./ --vcs-enabled=true" in calls) == built
    assert (f"docker image rm {IMAGE}" in calls) == built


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


# --- One layer or one test (FR-97, FR-98) ---------------------------------------------------


def _project_code(project: Path) -> None:
    for relative, text in {
        "backend/app/main.py": "app = 1\n",
        "frontend/src/main.tsx": "export {}\n",
        "pyproject.toml": "[project]\n",
        "bun.lock": "{}\n",
        "compose.yml": "services: {}\n",
    }.items():
        (project / relative).parent.mkdir(parents=True, exist_ok=True)
        (project / relative).write_text(text, encoding="utf-8")
    _commit_all(project)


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


# --- Never old code, never the app's own database ------------------------------------------------


@POSIX_ONLY
@pytest.mark.parametrize(
    ("change", "current"),
    [
        (None, True),
        ("app/main.py", False),
        ("app/new.py", False),
        ("app/email-templates/x.html", False),
        ("app/alembic/versions/1.py", False),
        ("alembic.ini", False),
        ("-app/main.py", False),
        ("app/frontend/index.html", True),  # made while building the image
        ("app/__pycache__/main.pyc", True),
        ("tests/test_x.py", True),
    ],
)
def test_a_container_with_other_code_never_passes(
    project: Path, tmp_path: Path, change: str | None, current: bool
) -> None:
    _project_code(project)
    backend, inside = project / "backend", tmp_path / "inside"
    shutil.copytree(backend, inside)
    if change and change.startswith("-"):
        (backend / change[1:]).unlink()
    elif change:
        (backend / change).parent.mkdir(parents=True, exist_ok=True)
        (backend / change).write_text("changed\n", encoding="utf-8")
    env = _env(tmp_path, docker=_docker(("hashlib", f"IN {inside}", 0)))

    result, layers = _verify(project, env, "--only", "alembic_migrations")

    assert layers["alembic_migrations"]["status"] == ("PASS" if current else "FAIL"), layers
    if not current:
        assert "python3 .agents/start/start_app.py" in layers["alembic_migrations"]["detail"]


@POSIX_ONLY
def test_code_that_cannot_be_compared_never_passes(project: Path, tmp_path: Path) -> None:
    _project_code(project)
    env = _env(tmp_path, docker=_docker(("hashlib", "no such container", 1)))

    _, layers = _verify(project, env, "--only", "alembic_migrations")

    assert layers["alembic_migrations"]["status"] == "FAIL"


@POSIX_ONLY
def test_a_fault_in_the_database_is_still_reported_by_an_older_container(
    project: Path, tmp_path: Path
) -> None:
    drift = ("alembic check", "New upgrade operations detected: remove_column", 1)
    older = ("hashlib", "code 0", 0)

    _, layers = _verify(
        project, _env(tmp_path, docker=_docker(drift, older)), "--only", "alembic_migrations"
    )

    assert layers["alembic_migrations"]["status"] == "FAIL"
    assert "remove_column" in layers["alembic_migrations"]["detail"]


@POSIX_ONLY
@pytest.mark.parametrize(
    ("output", "code", "status", "expected"),
    [
        ("==== 2 failed, 126 passed in 9.0s ====", 1, "FAIL", "2 failed, 126 passed"),
        ("== 9 passed in 1s ==\nscripts/lint.sh failed:\nE501", 1, "FAIL", "E501"),
        ("ACTION test site: the app connects to another database", 3, "FAIL", "another database"),
        ("ACTION test site: Docker is not running", 4, "SKIP", "Docker is not running"),
    ],
)
def test_backend_checks_report_what_the_throwaway_run_said(
    project: Path, tmp_path: Path, output: str, code: int, status: str, expected: str
) -> None:
    _test_site(project, tmp_path, output, code)

    result, layers = _verify(project, _env(tmp_path), "--only", "backend_checks")

    assert result.returncode == (1 if status == "FAIL" else 0)
    assert layers["backend_checks"]["status"] == status
    assert expected in layers["backend_checks"]["detail"]


@POSIX_ONLY
def test_single_tests_are_no_full_pass(project: Path, tmp_path: Path) -> None:
    path = "tests/api/routes/test_items.py"
    _test_site(project, tmp_path, "=== 3 passed in 1s ===")

    result, layers = _verify(project, _env(tmp_path), "--test", path)

    assert result.returncode == 0, result.stdout
    assert list(layers) == ["backend_checks"]
    assert f"only {path}: 3 passed" in layers["backend_checks"]["detail"]
    assert _calls(tmp_path) == f"test_site backend {path}\n"


# --- Never another project's port ----------------------------------------------------------------


def _verify_as_is(
    project: Path, env: dict[str, str]
) -> tuple[subprocess.CompletedProcess[str], dict[str, dict[str, str]]]:
    done = subprocess.run(
        [sys.executable, str(project / RUNNER), "--json", "--only", "live_health,alembic_migrations"],
        cwd=project, env=env, capture_output=True, text=True, timeout=60, check=False,
    )
    return done, {layer["name"]: layer for layer in json.loads(done.stdout)["layers"]}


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
    assert f"Mailpit answers at http://127.0.0.1:{port}" in layer["detail"]


@POSIX_ONLY
@pytest.mark.parametrize("mailbox", ["stopped", "broken", "container"])
def test_a_known_mailbox_that_does_not_answer_fails(
    project: Path, tmp_path: Path, server: dict[str, object], mailbox: str
) -> None:
    args = ["--base-url", str(server["url"])]
    if mailbox != "container":
        url = CLOSED_URL if mailbox == "stopped" else f"{server['url']}/broken"
        args += ["--mailpit-url", url]
    docker = _docker(("compose port mailpit 8025", "0.0.0.0:9", 0))

    layer = _live(project, _env(tmp_path, docker=docker), *args)

    assert layer["status"] == "FAIL", layer
    assert "Mailpit" in layer["detail"]


@POSIX_ONLY
@pytest.mark.parametrize("other", ["backend", "mailpit"])
def test_a_second_copy_of_the_project_is_never_taken_for_this_one(
    project: Path, tmp_path: Path, server: dict[str, object], other: str
) -> None:
    """Compose finds containers by the project's name, which two folders can share."""
    port = str(server["url"]).rpartition(":")[2]
    elsewhere = tmp_path / "elsewhere" / "app"
    docker = _docker(
        (f"-q {other}", "beef", 0),
        ("inspect beef", _started_from(elsewhere), 0),
        ("compose port", f"0.0.0.0:{port}", 0),
    )

    result, layers = _verify_as_is(project, _env(tmp_path, docker=docker))

    assert layers["live_health"]["status"] == "SKIP", layers
    assert str(elsewhere) in layers["live_health"]["detail"]
    assert "COMPOSE_PROJECT_NAME" in layers["live_health"]["detail"]
    assert "start_app.py" not in layers["live_health"]["detail"]  # it would replace that copy
    if other == "backend":
        assert layers["alembic_migrations"]["status"] == "SKIP"
        assert str(elsewhere) in layers["alembic_migrations"]["detail"]
        assert "exec" not in _calls(tmp_path)


@POSIX_ONLY
@pytest.mark.parametrize("ids, status", [("", "SKIP"), ("\n3f2a", "PASS")])
def test_a_compose_warning_is_not_taken_for_a_container(
    project: Path, tmp_path: Path, server: dict[str, object], ids: str, status: str
) -> None:
    port = str(server["url"]).rpartition(":")[2]
    docker = _docker(
        ("-q", f'level=warning msg="a variable is not set"{ids}', 0),
        ("compose port", f"0.0.0.0:{port}", 0),
    )

    live = _live(project, _env(tmp_path, docker=docker))

    assert live["status"] == status, live
    assert "another folder" not in live["detail"]
    assert ("is not running" in live["detail"]) == (status == "SKIP")


@POSIX_ONLY
def test_a_project_opened_through_a_link_is_still_this_one(
    project: Path, tmp_path: Path, server: dict[str, object]
) -> None:
    port = str(server["url"]).rpartition(":")[2]
    link = tmp_path / "link"
    link.symlink_to(project)
    docker = _docker(
        ("inspect", _started_from(link), 0), ("compose port", f"0.0.0.0:{port}", 0)
    )

    assert _live(project, _env(tmp_path, docker=docker))["status"] == "PASS"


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


# --- The map of features ----------------------------------------------------------


@POSIX_ONLY
def test_the_feature_map_layer_passes_fails_and_skips(project: Path, tmp_path: Path) -> None:
    def layer() -> tuple[int, str, str]:
        result, layers = _verify(project, _env(tmp_path), "--only", "feature_map")
        assert list(layers) == ["feature_map"]
        return result.returncode, layers["feature_map"]["status"], layers["feature_map"]["detail"]

    assert layer()[:2] == (0, "PASS")

    (project / "backend/app/features/billing").mkdir()
    (project / "backend/app/features/billing/models.py").touch()
    code, status, detail = layer()
    assert (code, status) == (1, "FAIL") and "docs/features/billing.md" in detail

    (project / "frontend/src/routeTree.gen.ts").unlink()
    code, status, detail = layer()
    assert (code, status) == (1, "FAIL") and "could not be read" in detail

    rules = project / ".agents" / "hooks" / "project-rules.json"
    rules.write_text("{}", encoding="utf-8")
    code, status, detail = layer()
    assert (code, status) == (0, "SKIP") and "is off" in detail

    (project / RUNNER).with_name("feature_map.py").unlink()
    code, status, detail = layer()
    assert (code, status) == (0, "SKIP") and "missing" in detail


def test_the_skill_walks_by_the_pages_and_reports_each_pair(project: Path) -> None:
    text = " ".join((project / SKILL).read_text(encoding="utf-8").split())
    walk = text.split("## 2. ")[1].split("## 3. ")[0]
    for needle in ("docs/features/<name>.md", "feature_map.py", "only the affected pairs",
                   "Test Site", "correct the page in the same change"):  # fmt: skip
        assert needle in walk, needle
    assert "| `feature_map` |" in text
    assert "one line for each affected pair" in text.split("## 5. ")[1]
