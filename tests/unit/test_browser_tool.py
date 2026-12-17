"""Black-box seam for the generated Browser Tool (FR-84, ADR-039).

Renders the overlay into ``tmp_path`` and runs
``.agents/browser/playwright_mcp.py`` as a subprocess with a stub ``docker`` on
``PATH`` that records every call.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

from dev_ready.intent import Answers, ProjectSelection
from dev_ready.manifest import load_default_manifest
from dev_ready.overlay import build_overlay_content

MANIFEST = load_default_manifest()
CATALOG = MANIFEST.components
IMAGE = MANIFEST.images["playwright-mcp"].reference
LAUNCHER = Path(".agents", "browser", "playwright_mcp.py")
LAUNCH_ARGS = [".agents/browser/playwright_mcp.py"]
POSIX_ONLY = pytest.mark.skipif(sys.platform == "win32", reason="stub tools need POSIX shebangs")


@pytest.fixture
def project(tmp_path: Path) -> Path:
    root = tmp_path / "app"
    answers = Answers("app", root, ProjectSelection.default_set(CATALOG))
    for relative, data in build_overlay_content(answers, CATALOG).items():
        target = root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    return root


def _docker_stub(tmp_path: Path, *, running: bool = True, image: bool = True) -> dict[str, str]:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir(exist_ok=True)
    log = tmp_path / "docker.log"
    script = (
        f"#!{sys.executable}\n"
        "import sys\n"
        "args = sys.argv[1:]\n"
        f"open({str(log)!r}, 'a').write(' '.join(args) + '\\n')\n"
        f"if args[:1] == ['info']:\n    sys.exit({0 if running else 1})\n"
        f"if args[:2] == ['image', 'inspect']:\n    sys.exit({0 if image else 1})\n"
        "sys.exit(0)\n"
    )
    stub = bin_dir / "docker"
    stub.write_text(script, encoding="utf-8")
    stub.chmod(0o755)
    env = {key: value for key, value in os.environ.items() if key != "PATH"}
    env["PATH"] = str(bin_dir)
    return env


def _calls(tmp_path: Path) -> list[str]:
    log = tmp_path / "docker.log"
    return log.read_text(encoding="utf-8").splitlines() if log.exists() else []


def _launch(
    project: Path, env: dict[str, str], *args: str, platform: str | None = None
) -> subprocess.CompletedProcess[str]:
    script = str(project / LAUNCHER)
    if platform is None:
        command = [sys.executable, script, *args]
    else:
        command = [
            sys.executable,
            "-c",
            "import runpy, sys; sys.platform = sys.argv[1]; sys.argv = sys.argv[2:]; "
            "runpy.run_path(sys.argv[0], run_name='__main__')",
            platform,
            script,
            *args,
        ]
    return subprocess.run(
        command, cwd=project, env=env, capture_output=True, text=True, timeout=60, check=False
    )


# --- Per-agent configuration ------------------------------------------------------


def test_every_agent_starts_the_same_launcher_from_its_project_file(project: Path) -> None:
    for relative in (".mcp.json", ".agents/mcp_config.json", ".bob/mcp.json"):
        server = json.loads((project / relative).read_text(encoding="utf-8"))["mcpServers"]
        assert server == {"playwright": {"command": "python3", "args": LAUNCH_ARGS}}, relative
    codex = tomllib.loads((project / ".codex" / "config.toml").read_text(encoding="utf-8"))
    playwright = codex["mcp_servers"]["playwright"]
    assert playwright["command"] == "python3"
    assert playwright["args"] == LAUNCH_ARGS
    assert playwright["startup_timeout_sec"] >= 30


def test_the_launcher_runs_the_pinned_image(project: Path) -> None:
    text = (project / LAUNCHER).read_text(encoding="utf-8")
    assert f'IMAGE = "{IMAGE}"' in text
    assert "{{" not in text
    assert "--pull=always" not in text
    assert "http://host.docker.internal:8000" in text


# --- Serving ------------------------------------------------------------------------


@POSIX_ONLY
def test_serving_runs_the_pinned_image_over_stdio_with_evidence_mounted(
    project: Path, tmp_path: Path
) -> None:
    result = _launch(project, _docker_stub(tmp_path), platform="darwin")

    assert result.returncode == 0, result.stderr
    run = next(call for call in _calls(tmp_path) if call.startswith("run "))
    evidence = project / ".scratch" / "evidence"
    assert run == (
        f"run -i --rm --init --pull=never --volume {evidence}:/evidence --workdir /evidence "
        f"{IMAGE} --isolated --ignore-roots --output-dir /evidence"
    )
    assert (evidence / ".gitignore").read_text(encoding="utf-8") == "*\n"
    assert not any(call.startswith("pull") for call in _calls(tmp_path))


@POSIX_ONLY
def test_on_linux_the_host_gateway_is_mapped_and_files_belong_to_the_user(
    project: Path, tmp_path: Path
) -> None:
    result = _launch(project, _docker_stub(tmp_path), platform="linux")

    assert result.returncode == 0, result.stderr
    run = next(call for call in _calls(tmp_path) if call.startswith("run "))
    assert "--add-host=host.docker.internal:host-gateway" in run
    assert f"--user {os.getuid()}:{os.getgid()}" in run
    assert run.endswith(f"{IMAGE} --isolated --ignore-roots --output-dir /evidence")


@POSIX_ONLY
def test_a_missing_image_is_never_downloaded_without_asking(project: Path, tmp_path: Path) -> None:
    result = _launch(project, _docker_stub(tmp_path, image=False))

    assert result.returncode == 1
    assert "Ask the user" in result.stderr
    assert "--pull" in result.stderr
    assert result.stdout == ""
    assert not any(call.startswith(("run", "pull")) for call in _calls(tmp_path))


@POSIX_ONLY
def test_docker_not_running_is_reported_on_stderr(project: Path, tmp_path: Path) -> None:
    result = _launch(project, _docker_stub(tmp_path, running=False))

    assert result.returncode == 1
    assert "Docker is not running" in result.stderr
    assert result.stdout == ""


@POSIX_ONLY
def test_missing_docker_is_reported(project: Path, tmp_path: Path) -> None:
    env = {key: value for key, value in os.environ.items() if key != "PATH"}
    empty = tmp_path / "empty-bin"
    empty.mkdir()
    env["PATH"] = str(empty)

    result = _launch(project, env, "--check")

    assert result.returncode == 1
    assert "Docker is not installed" in result.stdout


# --- --check and --pull ---------------------------------------------------------------


@POSIX_ONLY
def test_check_reports_ready_with_the_container_side_urls(project: Path, tmp_path: Path) -> None:
    result = _launch(project, _docker_stub(tmp_path), "--check")

    assert result.returncode == 0
    assert "PASS   image:" in result.stdout
    assert "http://host.docker.internal:8000" in result.stdout
    assert "http://host.docker.internal:8025" in result.stdout
    assert ".scratch/evidence/" in result.stdout


@POSIX_ONLY
def test_check_asks_before_the_image_download(project: Path, tmp_path: Path) -> None:
    result = _launch(project, _docker_stub(tmp_path, image=False), "--check")

    assert result.returncode == 1
    assert "ACTION image" in result.stdout
    assert "Ask the user" in result.stdout
    assert not any(call.startswith("pull") for call in _calls(tmp_path))


@POSIX_ONLY
def test_pull_downloads_exactly_the_pinned_image(project: Path, tmp_path: Path) -> None:
    result = _launch(project, _docker_stub(tmp_path, image=False), "--pull")

    assert result.returncode == 0
    assert f"pull {IMAGE}" in _calls(tmp_path)


def test_the_launcher_needs_only_the_standard_library(project: Path) -> None:
    text = (project / LAUNCHER).read_text(encoding="utf-8")
    imports = {
        line.split()[1].split(".")[0]
        for line in text.splitlines()
        if line.startswith(("import ", "from "))
    }
    assert imports <= {"__future__", "argparse", "os", "shutil", "subprocess", "sys", "pathlib"}
