"""Black-box tests for the Generation Skill's Environment Check (FR-82.1).

``skills/dev-ready/scripts/environment_check.sh`` runs under ``/bin/sh`` with a
``PATH`` holding only stub programs written into ``tmp_path``, so every case
(present, missing, Docker stopped, each hosting app) is simulated offline.
"""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest

SCRIPT = (
    Path(__file__).resolve().parents[2]
    / "skills"
    / "dev-ready"
    / "scripts"
    / "environment_check.sh"
)
HOST_VARIABLES = ("CLAUDE_CODE_ENTRYPOINT", "CLAUDECODE", "CODEX_SANDBOX", "CODEX_THREAD_ID")

STUBS = {
    "uv": 'echo "uv 0.9.1 (Homebrew 2025-01-01)"',
    "git": 'echo "git version 2.43.0"',
    "python3": 'echo "Python 3.12.3"',
    "xcode-select": "exit 0",
    "docker": """case "$1" in
  --version) echo "Docker version 27.1.1, build 6312585" ;;
  info) [ -f "$STUB_DIR/docker-running" ] || exit 1 ;;
  compose) echo "Docker Compose version v2.29.1" ;;
  *) exit 2 ;;
esac""",
}


def _make_bin(tmp_path: Path, uname: str, programs: dict[str, str]) -> Path:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    for tool in ("grep", "head"):
        found = shutil.which(tool)
        assert found is not None
        (bin_dir / tool).symlink_to(found)
    for name, body in {"uname": f'echo "{uname}"', **programs}.items():
        stub = bin_dir / name
        stub.write_text(
            f'#!/bin/sh\necho "{name} $*" >> "$STUB_DIR/calls.log"\n{body}\n',
            encoding="utf-8",
        )
        stub.chmod(0o755)
    return bin_dir


def _run(
    tmp_path: Path,
    *,
    uname: str = "Linux",
    programs: dict[str, str] | None = None,
    docker_running: bool = True,
    host_env: dict[str, str] | None = None,
) -> dict[str, str]:
    bin_dir = _make_bin(tmp_path, uname, STUBS if programs is None else programs)
    if docker_running:
        (bin_dir / "docker-running").touch()
    home = tmp_path / "home"
    home.mkdir(exist_ok=True)
    env = {
        key: value
        for key, value in os.environ.items()
        if key not in HOST_VARIABLES and key not in {"PATH", "HOME"}
    }
    env.update(PATH=str(bin_dir), HOME=str(home), STUB_DIR=str(bin_dir))
    env.update(host_env or {})
    result = subprocess.run(
        ["/bin/sh", str(SCRIPT)],
        capture_output=True,
        text=True,
        env=env,
        timeout=30,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    pairs = [line.split("=", 1) for line in result.stdout.splitlines()]
    assert all(len(pair) == 2 for pair in pairs), result.stdout
    return dict(pairs)


def _calls(tmp_path: Path) -> list[str]:
    log = tmp_path / "bin" / "calls.log"
    return log.read_text(encoding="utf-8").splitlines() if log.exists() else []


def test_everything_present_and_running_reports_versions(tmp_path: Path) -> None:
    report = _run(tmp_path)

    assert report == {
        "os": "linux",
        "uv": "0.9.1",
        "git": "2.43.0",
        "python3": "3.12.3",
        "docker": "27.1.1",
        "docker_running": "yes",
        "docker_compose": "2.29.1",
        "docker_desktop_app": "unknown",
        "host_app": "unknown",
    }


def test_only_reads_versions_and_never_changes_anything(tmp_path: Path) -> None:
    _run(tmp_path, uname="Darwin", docker_running=False)

    calls = _calls(tmp_path)
    allowed = {
        "uname -s",
        "uv --version",
        "git --version",
        "python3 --version",
        "docker --version",
        "docker info",
        "docker compose version",
        "xcode-select -p",
    }
    assert calls
    assert set(calls) <= allowed, calls


def test_missing_tools_are_reported_and_the_check_still_exits_zero(tmp_path: Path) -> None:
    report = _run(tmp_path, programs={})

    assert {key: report[key] for key in ("uv", "git", "python3", "docker")} == {
        "uv": "missing",
        "git": "missing",
        "python3": "missing",
        "docker": "missing",
    }
    assert report["docker_running"] == "missing"
    assert report["docker_compose"] == "missing"


def test_installed_docker_that_is_not_running_is_reported_as_stopped(tmp_path: Path) -> None:
    report = _run(tmp_path, docker_running=False)

    assert report["docker"] == "27.1.1"
    assert report["docker_running"] == "no"


def test_docker_without_compose_reports_compose_missing(tmp_path: Path) -> None:
    without_compose = STUBS["docker"].replace(
        'compose) echo "Docker Compose version v2.29.1" ;;', "compose) exit 1 ;;"
    )
    assert without_compose != STUBS["docker"]

    report = _run(tmp_path, programs={**STUBS, "docker": without_compose})

    assert report["docker"] == "27.1.1"
    assert report["docker_compose"] == "missing"


@pytest.mark.parametrize(
    ("uname", "expected"),
    [("Darwin", "macos"), ("Linux", "linux"), ("FreeBSD", "other"), ("MINGW64_NT-10.0", "other")],
)
def test_operating_system_is_named(tmp_path: Path, uname: str, expected: str) -> None:
    assert _run(tmp_path, uname=uname)["os"] == expected


def test_macos_reports_a_docker_desktop_app_in_the_home_applications_folder(
    tmp_path: Path,
) -> None:
    (tmp_path / "home" / "Applications" / "Docker.app").mkdir(parents=True)

    report = _run(tmp_path, uname="Darwin", docker_running=False)

    assert report["os"] == "macos"
    assert report["docker_desktop_app"] == "installed"


@pytest.mark.skipif(
    Path("/Applications/Docker.app").exists(), reason="Docker Desktop is installed on this machine"
)
def test_macos_without_docker_desktop_reports_the_app_missing(tmp_path: Path) -> None:
    assert _run(tmp_path, uname="Darwin", programs={})["docker_desktop_app"] == "missing"


def test_a_non_apple_git_is_reported_even_without_the_command_line_tools(
    tmp_path: Path,
) -> None:
    programs = {**STUBS, "xcode-select": "exit 2"}

    report = _run(tmp_path, uname="Darwin", programs=programs)

    assert report["git"] == "2.43.0"
    assert report["python3"] == "3.12.3"


@pytest.mark.parametrize(
    ("host_env", "expected"),
    [
        ({"CLAUDE_CODE_ENTRYPOINT": "claude-desktop", "CLAUDECODE": "1"}, "claude-desktop"),
        ({"CLAUDE_CODE_ENTRYPOINT": "claude-vscode", "CLAUDECODE": "1"}, "claude-code"),
        ({"CLAUDE_CODE_ENTRYPOINT": "cli"}, "claude-code"),
        ({"CLAUDECODE": "1"}, "claude-code"),
        ({"CODEX_SANDBOX": "seatbelt"}, "codex"),
        ({"CODEX_THREAD_ID": "thread-1"}, "codex"),
        ({}, "unknown"),
    ],
)
def test_hosting_app_is_named_from_its_environment(
    tmp_path: Path, host_env: dict[str, str], expected: str
) -> None:
    assert _run(tmp_path, host_env=host_env)["host_app"] == expected


def test_report_keys_are_stable_and_in_order(tmp_path: Path) -> None:
    assert list(_run(tmp_path, programs={})) == [
        "os",
        "uv",
        "git",
        "python3",
        "docker",
        "docker_running",
        "docker_compose",
        "docker_desktop_app",
        "host_app",
    ]
