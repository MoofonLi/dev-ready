"""Black-box seam for the generated start script (FR-81, ADR-039).

Renders the overlay into ``tmp_path`` and runs
``.agents/start/start_app.py`` as a subprocess with stub
``docker``, ``open``, ``xdg-open``, and ``lsof`` programs on ``PATH`` and a
local ``127.0.0.1`` HTTP stub standing in for the app and Mailpit.
"""

from __future__ import annotations

import json
import os
import socket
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
RUNNER = Path(".agents", "start", "start_app.py")
POSIX_ONLY = pytest.mark.skipif(sys.platform == "win32", reason="stub tools need POSIX shebangs")
CLOSED_URL = "http://127.0.0.1:9"  # discard port: nothing listens
Rule = tuple[str, str, int, int | None]  # needle, stdout, exit code, max uses


@pytest.fixture
def project(tmp_path: Path) -> Path:
    root = tmp_path / "app"
    answers = Answers("app", root, ProjectSelection.default_set(CATALOG))
    for relative, data in build_overlay_content(answers, CATALOG).items():
        target = root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    (root / ".env").write_text(
        "PROJECT_NAME=app\nFIRST_SUPERUSER=admin@example.com\n"
        "FIRST_SUPERUSER_PASSWORD=changethis\n",
        encoding="utf-8",
    )
    return root


@pytest.fixture
def server() -> Iterator[dict[str, object]]:
    """A local app stub; tests set the health body."""
    state: dict[str, object] = {"health": (200, b"true")}

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:  # noqa: N802 - http.server naming
            if self.path.startswith("/api/v1/utils/health-check/"):
                code, body = state["health"]  # type: ignore[misc]
            else:
                code, body = 200, b"<html></html>"
            self.send_response(code)
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args: object) -> None:
            return

    httpd = HTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    state["url"] = f"http://127.0.0.1:{httpd.server_address[1]}"
    yield state
    httpd.shutdown()


def _free_ports(count: int) -> list[int]:
    sockets = [socket.socket() for _ in range(count)]
    for probe in sockets:
        probe.bind(("127.0.0.1", 0))
    ports = [probe.getsockname()[1] for probe in sockets]
    for probe in sockets:
        probe.close()
    return ports


def _config(db: int, backend: int, mailpit: int) -> str:
    def published(*ports: int) -> list[dict[str, object]]:
        return [{"mode": "ingress", "target": port, "published": str(port)} for port in ports]

    return json.dumps(
        {
            "name": "app",
            "services": {
                "db": {"image": "postgres:18", "ports": published(db)},
                "backend": {
                    "build": {"context": ".", "dockerfile": "backend/Dockerfile"},
                    "ports": published(backend),
                },
                "mailpit": {"image": "axllent/mailpit", "ports": published(mailpit)},
                "playwright": {
                    "build": {"dockerfile": "frontend/Dockerfile.playwright"},
                    "ports": published(9323),
                },
                "tools": {"image": "busybox", "profiles": ["debug"]},
            },
        }
    )


def _stub(bin_dir: Path, name: str, log: Path, rules: list[Rule]) -> None:
    """A stub program: the first rule whose needle is in argv and has uses left wins."""
    counts = bin_dir / f".{name}.counts"
    script = (
        f"#!{sys.executable}\n"
        "import json, os, sys\n"
        "args = ' '.join(sys.argv[1:])\n"
        f"open({str(log)!r}, 'a').write({name!r} + ' ' + args + '\\n')\n"
        f"counts_path = {str(counts)!r}\n"
        "counts = json.load(open(counts_path)) if os.path.exists(counts_path) else {}\n"
        f"for index, (needle, out, code, limit) in enumerate({rules!r}):\n"
        "    used = counts.get(str(index), 0)\n"
        "    if needle in args and (limit is None or used < limit):\n"
        "        counts[str(index)] = used + 1\n"
        "        json.dump(counts, open(counts_path, 'w'))\n"
        "        print(out)\n"
        "        sys.exit(code)\n"
        "sys.exit(1)\n"
    )
    path = bin_dir / name
    path.write_text(script, encoding="utf-8")
    path.chmod(0o755)


def _env(tmp_path: Path, **stubs: list[Rule]) -> dict[str, str]:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir(exist_ok=True)
    for name, rules in stubs.items():
        _stub(bin_dir, name.replace("_", "-"), tmp_path / "calls.log", rules)
    env = {
        key: value
        for key, value in os.environ.items()
        if key not in ("PATH", "WSL_DISTRO_NAME", "COMPOSE_FILE", "COMPOSE_PROJECT_NAME")
    }
    env["PATH"] = str(bin_dir)
    return env


def _docker(config: str, *overrides: Rule) -> list[Rule]:
    return [
        *overrides,
        ("compose version", "Docker Compose version v2.40.0", 0, None),
        ("compose config --format json", config, 0, None),
        ("compose ps --format json", "", 0, None),
        ("ps --filter publish=", "", 0, None),
        ("compose build", "built", 0, None),
        ("compose run --rm backend bash scripts/prestart.sh", "migrated", 0, None),
        ("compose up -d --wait", "started", 0, None),
        ("info", "Server Version: 29", 0, None),
    ]


def _start(
    project: Path,
    env: dict[str, str],
    *args: str,
    base_url: str = CLOSED_URL,
    platform: str | None = None,
) -> subprocess.CompletedProcess[str]:
    runner = str(project / RUNNER)
    argv = [
        "--base-url",
        base_url,
        "--mailpit-url",
        base_url,
        "--poll-interval",
        "0.01",
        "--docker-timeout",
        "1",
        "--health-timeout",
        "1",
        *args,
    ]
    if platform is None:
        command = [sys.executable, runner, *argv]
    else:
        # Run the script as if on another operating system.
        command = [
            sys.executable,
            "-c",
            "import runpy, sys, urllib.request\n"
            f"sys.platform = {platform!r}\n"
            f"sys.argv = [{runner!r}, *{argv!r}]\n"
            f"runpy.run_path({runner!r}, run_name='__main__')\n",
        ]
    return subprocess.run(
        command,
        capture_output=True,
        text=True,
        cwd=project,
        env=env,
        timeout=120,
        check=False,
    )


def _calls(tmp_path: Path) -> str:
    log = tmp_path / "calls.log"
    return log.read_text(encoding="utf-8") if log.exists() else ""


def _line(output: str, status: str, step: str) -> str:
    matches = [line for line in output.splitlines() if line.startswith(status) and f" {step}:" in line]
    assert matches, f"no {status} {step} line in:\n{output}"
    return matches[0]


# --- Skill document --------------------------------------------------------------------


def test_the_start_script_is_a_plain_script_that_agents_md_points_to(project: Path) -> None:
    assert (project / RUNNER).is_file()
    assert not (project / ".agents" / "skills" / "start").exists()
    agents = (project / "AGENTS.md").read_text(encoding="utf-8")
    assert "`python3 .agents/start/start_app.py`" in agents
    source = (project / RUNNER).read_text(encoding="utf-8")
    assert "/start" not in source.replace(".agents/start/", "")
    for code in ("0 started", "1 failed", "3 port conflict", "4 Docker unavailable"):
        assert code in source


# --- A fresh clone ------------------------------------------------------------------------


def test_a_fresh_clone_gets_its_settings_from_the_example(project: Path, tmp_path: Path) -> None:
    example = "PROJECT_NAME=app\nFIRST_SUPERUSER_PASSWORD=changethis\n"
    (project / ".env").unlink()
    (project / ".env.example").write_text(example, encoding="utf-8")

    result = _start(project, _env(tmp_path))

    assert (project / ".env").read_text(encoding="utf-8") == example
    assert ".env.example" in _line(result.stdout, "PASS", "settings")


def test_an_unreadable_configuration_never_shows_a_password(project: Path, tmp_path: Path) -> None:
    quoted = 'failed to read .env: unterminated quoted value "trial_secret_not_real'
    env = _env(tmp_path, docker=_docker("{}", ("compose config", quoted, 1, None)))

    result = _start(project, env)

    assert result.returncode == 1
    assert "`.env`" in _line(result.stdout, "FAIL", "services")
    assert "trial_secret_not_real" not in result.stdout + result.stderr


def test_existing_settings_are_never_changed(project: Path, tmp_path: Path) -> None:
    before = (project / ".env").read_bytes()
    (project / ".env.example").write_text("PROJECT_NAME=other\n", encoding="utf-8")

    result = _start(project, _env(tmp_path))

    assert (project / ".env").read_bytes() == before
    assert "settings" not in result.stdout


# --- A clean start ------------------------------------------------------------------------


@POSIX_ONLY
def test_clean_start_runs_every_step_and_proves_the_app_answers(
    project: Path, tmp_path: Path, server: dict[str, object]
) -> None:
    db, backend, mailpit = _free_ports(3)
    env = _env(tmp_path, docker=_docker(_config(db, backend, mailpit)))

    result = _start(project, env, "--no-browser", base_url=str(server["url"]))

    assert result.returncode == 0, result.stdout + result.stderr
    for step in ("docker", "services", "ports", "build", "prestart", "up", "health"):
        _line(result.stdout, "PASS", step)
    services = _line(result.stdout, "PASS", "services")
    assert "backend, db, mailpit" in services
    assert f"host ports {', '.join(map(str, sorted((db, backend, mailpit))))}" in services
    assert "playwright" not in services and "tools" not in services
    assert f"App:      {server['url']}" in result.stdout
    assert f"Mailpit:  {server['url']}" in result.stdout
    assert "admin@example.com" in result.stdout
    assert "FIRST_SUPERUSER_PASSWORD in .env" in result.stdout
    assert "changethis" not in result.stdout
    calls = _calls(tmp_path)
    assert "docker compose build backend\n" in calls
    assert "docker compose run --rm backend bash scripts/prestart.sh" in calls
    assert "docker compose up -d --wait --wait-timeout 1 backend db mailpit" in calls
    assert calls.index("scripts/prestart.sh") < calls.index("compose up -d --wait")
    for forbidden in ("down", " -v", "playwright", "tools", " rm ", "stop", "open", "xdg-open"):
        assert forbidden not in calls, forbidden


@POSIX_ONLY
def test_ports_already_published_by_this_project_are_not_conflicts(
    project: Path, tmp_path: Path, server: dict[str, object]
) -> None:
    db, backend, mailpit = _free_ports(3)
    ours = ("ps --filter publish=", "app\t/projects/app\tapp-db-1", 0, None)
    env = _env(tmp_path, docker=_docker(_config(db, backend, mailpit), ours))

    result = _start(project, env, "--no-browser", base_url=str(server["url"]))

    assert result.returncode == 0, result.stdout
    _line(result.stdout, "PASS", "ports")


# --- Port conflicts -------------------------------------------------------------------------


@POSIX_ONLY
def test_another_compose_project_is_named_and_nothing_is_changed(
    project: Path, tmp_path: Path
) -> None:
    db, backend, mailpit = _free_ports(3)
    held = (f"ps --filter publish={db}", "bookstore\t/Users/me/Desktop/bookstore\tbookstore-db-1", 0, None)
    env = _env(tmp_path, docker=_docker(_config(db, backend, mailpit), held))

    result = _start(project, env)

    assert result.returncode == 3, result.stdout
    holder = _line(result.stdout, "ACTION", "ports")
    assert f"port {db}" in holder and "`bookstore`" in holder
    assert "/Users/me/Desktop/bookstore" in holder
    assert "--stop-conflicting bookstore" in result.stdout
    # Without a skill, the script itself tells the agent to ask first (ADR-039 amendment).
    assert "ask the user whether to stop `bookstore`" in result.stdout
    assert "only if they agree" in result.stdout
    assert "nothing was changed" in result.stdout
    calls = _calls(tmp_path)
    for forbidden in ("stop", "down", "build", "compose run", "compose up"):
        assert forbidden not in calls, forbidden


@POSIX_ONLY
def test_stop_conflicting_stops_only_the_named_project_and_continues(
    project: Path, tmp_path: Path, server: dict[str, object]
) -> None:
    db, backend, mailpit = _free_ports(3)
    rules = (
        ("compose -p bookstore stop", "stopped", 0, None),
        ("compose -p shop stop", "stopped", 0, None),
        (f"ps --filter publish={db}", "bookstore\t/Users/me/bookstore\tbookstore-db-1", 0, 1),
        (f"ps --filter publish={mailpit}", "shop\t/Users/me/shop\tshop-mailpit-1", 0, 1),
    )
    env = _env(tmp_path, docker=_docker(_config(db, backend, mailpit), *rules))

    result = _start(
        project,
        env,
        "--no-browser",
        "--stop-conflicting",
        "bookstore",
        "--stop-conflicting",
        "shop",
        base_url=str(server["url"]),
    )

    assert result.returncode == 0, result.stdout + result.stderr
    stopped = [line for line in _calls(tmp_path).splitlines() if " stop" in line]
    assert stopped == ["docker compose -p bookstore stop", "docker compose -p shop stop"]
    assert "its containers and data are kept" in result.stdout
    calls = _calls(tmp_path)
    for forbidden in ("down", " -v", " rm ", "kill"):
        assert forbidden not in calls, forbidden


@POSIX_ONLY
def test_stop_conflicting_never_stops_a_project_that_holds_no_port(
    project: Path, tmp_path: Path
) -> None:
    db, backend, mailpit = _free_ports(3)
    held = (f"ps --filter publish={db}", "bookstore\t/Users/me/bookstore\tbookstore-db-1", 0, None)
    env = _env(tmp_path, docker=_docker(_config(db, backend, mailpit), held))

    result = _start(project, env, "--stop-conflicting", "innocent", "--stop-conflicting", "app")

    assert result.returncode == 3
    assert "`innocent` holds none of this project's ports; left running" in result.stdout
    assert "`app` is this project" in result.stdout
    assert "stop" not in _calls(tmp_path)


@POSIX_ONLY
def test_a_program_outside_docker_is_named_and_never_signalled(
    project: Path, tmp_path: Path
) -> None:
    listener = socket.socket()
    listener.bind(("127.0.0.1", 0))
    listener.listen()
    held = listener.getsockname()[1]
    backend, mailpit = _free_ports(2)
    env = _env(
        tmp_path,
        docker=_docker(_config(held, backend, mailpit)),
        lsof=[(f"-iTCP:{held}", "p4242\ncpostgres", 0, None)],
    )
    try:
        result = _start(project, env)
    finally:
        listener.close()

    assert result.returncode == 3, result.stdout
    assert f"port {held} is held by `postgres` (PID 4242)" in result.stdout
    assert "never stop it for them" in result.stdout
    assert "--stop-conflicting" not in result.stdout
    for forbidden in ("kill", "stop", "compose up"):
        assert forbidden not in _calls(tmp_path), forbidden


# --- Half-broken containers ------------------------------------------------------------------


@POSIX_ONLY
def test_running_containers_without_their_published_ports_are_recreated(
    project: Path, tmp_path: Path, server: dict[str, object]
) -> None:
    db, backend, mailpit = _free_ports(3)
    rows = [
        {"Service": "db", "State": "running", "Publishers": [{"TargetPort": 5432, "PublishedPort": 0}]},
        {"Service": "mailpit", "State": "running", "Publishers": [{"PublishedPort": mailpit}]},
    ]
    listed = ("compose ps --format json", "\n".join(json.dumps(row) for row in rows), 0, None)
    recreate = ("compose up -d --no-deps --force-recreate", "recreated", 0, None)
    env = _env(tmp_path, docker=_docker(_config(db, backend, mailpit), listed, recreate))

    result = _start(project, env, "--no-browser", base_url=str(server["url"]))

    assert result.returncode == 0, result.stdout
    assert "recreated db" in _line(result.stdout, "PASS", "repair")
    calls = _calls(tmp_path)
    assert "docker compose up -d --no-deps --force-recreate db\n" in calls
    assert calls.index("--force-recreate") < calls.index("scripts/prestart.sh")


# --- Docker availability ---------------------------------------------------------------------


@POSIX_ONLY
def test_missing_docker_exits_four(project: Path, tmp_path: Path) -> None:
    result = _start(project, _env(tmp_path))

    assert result.returncode == 4
    assert "not installed" in _line(result.stdout, "FAIL", "docker")


@POSIX_ONLY
@pytest.mark.parametrize(
    ("platform", "extra_env", "hint"),
    [
        ("linux", {}, "sudo systemctl start docker"),
        ("linux", {"WSL_DISTRO_NAME": "Ubuntu"}, "WSL integration"),
    ],
)
def test_stopped_docker_outside_macos_fails_with_a_platform_hint(
    project: Path, tmp_path: Path, platform: str, extra_env: dict[str, str], hint: str
) -> None:
    db, backend, mailpit = _free_ports(3)
    env = _env(tmp_path, docker=_docker(_config(db, backend, mailpit), ("info", "", 1, None)))
    env.update(extra_env)

    result = _start(project, env, platform=platform)

    assert result.returncode == 4, result.stdout + result.stderr
    assert hint in _line(result.stdout, "FAIL", "docker")
    assert "open" not in _calls(tmp_path)


@POSIX_ONLY
def test_macos_opens_docker_desktop_and_waits_for_it(
    project: Path, tmp_path: Path, server: dict[str, object]
) -> None:
    db, backend, mailpit = _free_ports(3)
    env = _env(
        tmp_path,
        docker=_docker(_config(db, backend, mailpit), ("info", "", 1, 2)),
        open=[("-a Docker", "", 0, None)],
    )

    result = _start(project, env, "--no-browser", base_url=str(server["url"]), platform="darwin")

    assert result.returncode == 0, result.stdout + result.stderr
    assert "opening it" in _line(result.stdout, "ACTION", "docker")
    assert "Docker Desktop is running" in _line(result.stdout, "PASS", "docker")
    assert "open -a Docker" in _calls(tmp_path)


@POSIX_ONLY
def test_macos_gives_up_when_docker_desktop_never_becomes_ready(
    project: Path, tmp_path: Path
) -> None:
    db, backend, mailpit = _free_ports(3)
    env = _env(
        tmp_path,
        docker=_docker(_config(db, backend, mailpit), ("info", "", 1, None)),
        open=[("-a Docker", "", 0, None)],
    )

    result = _start(project, env, platform="darwin")

    assert result.returncode == 4
    assert "did not become ready" in _line(result.stdout, "FAIL", "docker")


# --- Failures after bring-up -------------------------------------------------------------------


@POSIX_ONLY
def test_a_failed_prestart_stops_before_bring_up(project: Path, tmp_path: Path) -> None:
    db, backend, mailpit = _free_ports(3)
    failing = ("scripts/prestart.sh", "alembic.util.exc.CommandError: Can't locate revision", 1, None)
    env = _env(tmp_path, docker=_docker(_config(db, backend, mailpit), failing))

    result = _start(project, env, "--no-browser")

    assert result.returncode == 1
    assert "Can't locate revision" in result.stdout
    assert "compose up" not in _calls(tmp_path)


@POSIX_ONLY
def test_an_unhealthy_app_fails(project: Path, tmp_path: Path, server: dict[str, object]) -> None:
    server["health"] = (200, b"false")
    db, backend, mailpit = _free_ports(3)
    env = _env(tmp_path, docker=_docker(_config(db, backend, mailpit)))

    result = _start(project, env, "--no-browser", base_url=str(server["url"]))

    assert result.returncode == 1
    assert "did not answer `true`" in _line(result.stdout, "FAIL", "health")


# --- Browser -----------------------------------------------------------------------------------


@POSIX_ONLY
@pytest.mark.parametrize(("code", "status"), [(0, "PASS"), (1, "ACTION")])
def test_the_browser_opens_the_app_and_a_failure_is_not_fatal(
    project: Path, tmp_path: Path, server: dict[str, object], code: int, status: str
) -> None:
    db, backend, mailpit = _free_ports(3)
    env = _env(
        tmp_path,
        docker=_docker(_config(db, backend, mailpit)),
        xdg_open=[(str(server["url"]), "", code, None)],
    )

    result = _start(project, env, base_url=str(server["url"]), platform="linux")

    assert result.returncode == 0, result.stdout + result.stderr
    assert str(server["url"]) in _line(result.stdout, status, "browser")
    assert f"xdg-open {server['url']}" in _calls(tmp_path)
