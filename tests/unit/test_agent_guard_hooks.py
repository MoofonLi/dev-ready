"""Black-box seam for the generated Agent Guard Hooks (FR-73, ADR-036).

Renders the overlay into ``tmp_path`` and drives ``.agents/hooks/guard.py``
through a subprocess exactly as each agent would: a JSON event on stdin, the
decision on stdout/stderr and the exit code.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from dev_ready.intent import Answers, ProjectSelection
from dev_ready.manifest import load_default_manifest
from dev_ready.overlay import build_overlay_content

CATALOG = load_default_manifest().components
GUARD = Path(".agents", "hooks", "guard.py")
AGENTS = ("antigravity", "claude", "codex", "bob")
STOP_AGENTS = ("antigravity", "claude", "codex")
POSIX_ONLY = pytest.mark.skipif(sys.platform == "win32", reason="stub tools are sh scripts")


@pytest.fixture
def project(tmp_path: Path) -> Path:
    root = tmp_path / "app"
    answers = Answers("app", root, ProjectSelection.default_set(CATALOG))
    for relative, data in build_overlay_content(answers, CATALOG).items():
        target = root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    return root


def _tool_path_env(tmp_path: Path, **tools: str) -> dict[str, str]:
    """A PATH holding git, grep (for the stubs), and the given stub tools only."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir(exist_ok=True)
    for real in ("git", "grep"):
        found = shutil.which(real)
        assert found is not None
        link = bin_dir / real
        if not link.exists():
            link.symlink_to(found)
    for name, script in tools.items():
        stub = bin_dir / name
        stub.write_text(script, encoding="utf-8")
        stub.chmod(0o755)
    env = {key: value for key, value in os.environ.items() if key != "PATH"}
    env["PATH"] = str(bin_dir)
    return env


def _run(
    project: Path,
    agent: str,
    event: str,
    payload: object,
    *,
    cwd: Path | None = None,
    env: dict[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    stdin = payload if isinstance(payload, str) else json.dumps(payload)
    return subprocess.run(
        [sys.executable, str(project / GUARD), "--agent", agent, "--event", event],
        input=stdin,
        capture_output=True,
        text=True,
        cwd=cwd or project,
        env=env,
        timeout=60,
        check=False,
    )


def _edit_payload(agent: str, project: Path, relative: str) -> dict[str, object]:
    if agent == "antigravity":
        return {
            "hookEventName": "PreToolUse",
            "cwd": str(project),
            "toolCall": {
                "id": "1",
                "name": "write_file",
                "args": {"Path": str(project / relative), "Content": "x"},
            },
        }
    if agent == "claude":
        return {
            "hook_event_name": "PreToolUse",
            "cwd": str(project),
            "tool_name": "Edit",
            "tool_input": {"file_path": str(project / relative), "old_string": "a"},
        }
    if agent == "codex":
        patch = f"*** Begin Patch\n*** Update File: {relative}\n@@\n-a\n+b\n*** End Patch\n"
        return {
            "hook_event_name": "PreToolUse",
            "cwd": str(project),
            "tool_name": "apply_patch",
            "tool_input": {"command": patch},
        }
    return {
        "hook_event_name": "PreToolUse",
        "cwd": str(project),
        "tool_name": "write_file",
        "tool_input": {"path": relative, "content": "x"},
    }


def _command_payload(agent: str, project: Path, command: str) -> dict[str, object]:
    if agent == "antigravity":
        return {
            "hookEventName": "PreToolUse",
            "cwd": str(project),
            "toolCall": {"id": "1", "name": "run_command", "args": {"CommandLine": command}},
        }
    tool = {"claude": "Bash", "codex": "Bash", "bob": "execute_command"}[agent]
    return {
        "hook_event_name": "PreToolUse",
        "cwd": str(project),
        "tool_name": tool,
        "tool_input": {"command": command},
    }


def _blocked_reason(agent: str, result: subprocess.CompletedProcess[str]) -> str:
    if agent == "antigravity":
        assert result.returncode == 0
        decision = json.loads(result.stdout)
        assert decision["decision"] == "deny"
        return decision["reason"]
    assert result.returncode == 2, result
    return result.stderr


def _is_pass_through(result: subprocess.CompletedProcess[str]) -> bool:
    return result.returncode == 0 and result.stdout.strip() == ""


# --- Hook configuration wiring ------------------------------------------------


def _commands(groups: list[dict[str, object]]) -> list[str]:
    commands: list[str] = []
    for group in groups:
        handlers = group.get("hooks", [group])
        assert isinstance(handlers, list)
        for handler in handlers:
            assert handler["type"] == "command"
            commands.append(handler["command"])
    return commands


def test_antigravity_hooks_json_runs_the_guard_from_the_agents_directory(
    project: Path,
) -> None:
    config = json.loads((project / ".agents" / "hooks.json").read_text(encoding="utf-8"))
    (events,) = config.values()
    pre = events["PreToolUse"]
    assert {group["matcher"] for group in pre} >= {"run_command", "write_file", "edit_file"}
    assert set(_commands(pre)) == {
        "python3 hooks/guard.py --agent antigravity --event PreToolUse"
    }
    assert all("matcher" not in handler for handler in events["Stop"])
    assert _commands(events["Stop"]) == [
        "python3 hooks/guard.py --agent antigravity --event Stop"
    ]
    assert (project / ".agents" / "hooks" / "guard.py").is_file()


def test_claude_settings_wire_pre_tool_use_and_stop(project: Path) -> None:
    hooks = json.loads((project / ".claude" / "settings.json").read_text(encoding="utf-8"))[
        "hooks"
    ]
    (pre,) = hooks["PreToolUse"]
    assert pre["matcher"] == "Write|Edit|MultiEdit|Bash"
    script = 'python3 "${CLAUDE_PROJECT_DIR:-.}/.agents/hooks/guard.py" --agent claude'
    assert _commands([pre]) == [f"{script} --event PreToolUse"]
    assert _commands(hooks["Stop"]) == [f"{script} --event Stop"]


def test_codex_hooks_wire_pre_tool_use_and_stop(project: Path) -> None:
    hooks = json.loads((project / ".codex" / "hooks.json").read_text(encoding="utf-8"))["hooks"]
    (pre,) = hooks["PreToolUse"]
    assert set(pre["matcher"].split("|")) >= {"Bash", "apply_patch"}
    script = "python3 .agents/hooks/guard.py --agent codex"
    assert _commands([pre]) == [f"{script} --event PreToolUse"]
    assert _commands(hooks["Stop"]) == [f"{script} --event Stop"]


def test_bob_settings_wire_only_pre_tool_use(project: Path) -> None:
    hooks = json.loads((project / ".bob" / "settings.json").read_text(encoding="utf-8"))["hooks"]
    assert set(hooks) == {"PreToolUse"}
    assert _commands(hooks["PreToolUse"]) == [
        "python3 .agents/hooks/guard.py --agent bob --event PreToolUse"
    ]


# --- Guard 1: generated files -------------------------------------------------


@pytest.mark.parametrize("agent", AGENTS)
@pytest.mark.parametrize(
    "relative", ["frontend/src/client/sdk.gen.ts", "frontend/src/routeTree.gen.ts"]
)
def test_edits_to_generated_frontend_files_are_blocked(
    project: Path, agent: str, relative: str
) -> None:
    result = _run(project, agent, "PreToolUse", _edit_payload(agent, project, relative))

    reason = _blocked_reason(agent, result)
    assert "scripts/generate-client.sh" in reason


@pytest.mark.parametrize("agent", AGENTS)
@pytest.mark.parametrize("relative", ["backend/app/main.py", "frontend/src/routes/index.tsx"])
def test_edits_to_ordinary_files_pass_through(project: Path, agent: str, relative: str) -> None:
    result = _run(project, agent, "PreToolUse", _edit_payload(agent, project, relative))

    assert _is_pass_through(result), result


def test_reading_a_generated_file_is_not_blocked(project: Path) -> None:
    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": "read_file",
        "tool_input": {"path": "frontend/src/client/sdk.gen.ts"},
    }

    assert _is_pass_through(_run(project, "bob", "PreToolUse", payload))


def test_relative_edit_path_resolves_against_the_payload_cwd(project: Path) -> None:
    payload = {
        "hook_event_name": "PreToolUse",
        "cwd": str(project / "frontend"),
        "tool_name": "Write",
        "tool_input": {"file_path": "src/client/types.gen.ts"},
    }

    result = _run(project, "claude", "PreToolUse", payload)

    assert result.returncode == 2


# --- Guard 2: database-wiping command -----------------------------------------


WIPE_COMMANDS = (
    "docker compose down -v",
    "docker compose down --volumes",
    "docker-compose down -rv",
    "cd backend && docker compose -f compose.yml down -v --remove-orphans",
)
SAFE_COMMANDS = ("docker compose down", "docker compose watch", "ls -v", "git log -v")


@pytest.mark.parametrize("command", WIPE_COMMANDS)
def test_volume_wipe_asks_the_user_in_antigravity(project: Path, command: str) -> None:
    result = _run(project, "antigravity", "PreToolUse", _command_payload("antigravity", project, command))

    assert result.returncode == 0
    decision = json.loads(result.stdout)
    assert decision["decision"] == "ask"
    assert "database" in decision["reason"]


@pytest.mark.parametrize("command", WIPE_COMMANDS)
def test_volume_wipe_asks_the_user_in_claude(project: Path, command: str) -> None:
    result = _run(project, "claude", "PreToolUse", _command_payload("claude", project, command))

    assert result.returncode == 0
    output = json.loads(result.stdout)["hookSpecificOutput"]
    assert output["hookEventName"] == "PreToolUse"
    assert output["permissionDecision"] == "ask"
    assert "database" in output["permissionDecisionReason"]


@pytest.mark.parametrize("agent", ["codex", "bob"])
@pytest.mark.parametrize("command", WIPE_COMMANDS)
def test_volume_wipe_is_blocked_where_ask_is_unsupported(
    project: Path, agent: str, command: str
) -> None:
    # Codex and Bob ignore an "ask" decision and run the tool, so block instead.
    result = _run(project, agent, "PreToolUse", _command_payload(agent, project, command))

    assert result.returncode == 2
    assert "database" in result.stderr
    assert "explicit" in result.stderr


@pytest.mark.parametrize("agent", AGENTS)
@pytest.mark.parametrize("command", SAFE_COMMANDS)
def test_ordinary_commands_pass_through(project: Path, agent: str, command: str) -> None:
    result = _run(project, agent, "PreToolUse", _command_payload(agent, project, command))

    assert _is_pass_through(result), result


@pytest.mark.parametrize("agent", AGENTS)
@pytest.mark.parametrize("stdin", ["", "not json", "[]"])
def test_unexpected_payloads_fail_open(project: Path, agent: str, stdin: str) -> None:
    assert _is_pass_through(_run(project, agent, "PreToolUse", stdin))


# --- Guard 3: fast turn-end lint self-check -----------------------------------


RUFF_STUB = """#!/bin/sh
# Stub ruff: fail when any named file contains BAD.
for arg in "$@"; do
  case "$arg" in
    *.py) if grep -q BAD "$arg"; then echo "$arg:1:1: F821 stub lint error"; exit 1; fi ;;
  esac
done
exit 0
"""


def _stop_payload(agent: str, project: Path, *, continuing: bool = False) -> dict[str, object]:
    if agent == "antigravity":
        return {
            "hookEventName": "Stop",
            "fullyIdle": True,
            "continuationActive": continuing,
            "cwd": str(project),
        }
    return {"hook_event_name": "Stop", "stop_hook_active": continuing, "cwd": str(project)}


def _stop_blocked_reason(agent: str, result: subprocess.CompletedProcess[str]) -> str:
    assert result.returncode == 0, result
    decision = json.loads(result.stdout)
    assert decision["decision"] == ("continue" if agent == "antigravity" else "block")
    return decision["reason"]


def _stop_allowed(result: subprocess.CompletedProcess[str]) -> bool:
    if result.returncode != 0:
        return False
    out = result.stdout.strip()
    return out == "" or json.loads(out).get("decision") not in {"continue", "block"}


def _git_project(project: Path) -> None:
    subprocess.run(["git", "init", "-q"], cwd=project, check=True)
    (project / "backend" / "app").mkdir(parents=True, exist_ok=True)


@pytest.mark.parametrize("agent", STOP_AGENTS)
def test_stop_honours_the_continuation_flag(project: Path, tmp_path: Path, agent: str) -> None:
    _git_project(project)
    (project / "backend" / "app" / "bad.py").write_text("BAD\n", encoding="utf-8")
    env = _tool_path_env(tmp_path, ruff=RUFF_STUB)

    result = _run(project, agent, "Stop", _stop_payload(agent, project, continuing=True), env=env)

    assert _stop_allowed(result), result


@pytest.mark.parametrize("agent", STOP_AGENTS)
def test_stop_allows_outside_a_git_repository(project: Path, tmp_path: Path, agent: str) -> None:
    (project / "backend" / "app").mkdir(parents=True)
    (project / "backend" / "app" / "bad.py").write_text("BAD\n", encoding="utf-8")
    env = _tool_path_env(tmp_path, ruff=RUFF_STUB)

    assert _stop_allowed(_run(project, agent, "Stop", _stop_payload(agent, project), env=env))


@POSIX_ONLY
@pytest.mark.parametrize("agent", STOP_AGENTS)
def test_stop_skips_cleanly_without_local_toolchains(
    project: Path, tmp_path: Path, agent: str
) -> None:
    _git_project(project)
    (project / "backend" / "app" / "bad.py").write_text("BAD\n", encoding="utf-8")
    (project / "frontend" / "src").mkdir(parents=True)
    (project / "frontend" / "src" / "bad.tsx").write_text("BAD\n", encoding="utf-8")
    env = _tool_path_env(tmp_path)

    assert _stop_allowed(_run(project, agent, "Stop", _stop_payload(agent, project), env=env))


@POSIX_ONLY
@pytest.mark.parametrize("agent", STOP_AGENTS)
def test_stop_blocks_on_backend_lint_errors_until_fixed(
    project: Path, tmp_path: Path, agent: str
) -> None:
    _git_project(project)
    bad = project / "backend" / "app" / "bad.py"
    bad.write_text("BAD\n", encoding="utf-8")
    env = _tool_path_env(tmp_path, ruff=RUFF_STUB)

    reason = _stop_blocked_reason(
        agent, _run(project, agent, "Stop", _stop_payload(agent, project), env=env)
    )
    assert "F821 stub lint error" in reason
    assert "bad.py" in reason

    bad.write_text("x = 1\n", encoding="utf-8")
    assert _stop_allowed(_run(project, agent, "Stop", _stop_payload(agent, project), env=env))


@POSIX_ONLY
def test_stop_prefers_the_backend_virtualenv_ruff(project: Path, tmp_path: Path) -> None:
    _git_project(project)
    (project / "backend" / "app" / "bad.py").write_text("BAD\n", encoding="utf-8")
    venv_ruff = project / "backend" / ".venv" / "bin" / "ruff"
    venv_ruff.parent.mkdir(parents=True)
    venv_ruff.write_text(RUFF_STUB, encoding="utf-8")
    venv_ruff.chmod(0o755)
    env = _tool_path_env(tmp_path)

    reason = _stop_blocked_reason(
        "claude", _run(project, "claude", "Stop", _stop_payload("claude", project), env=env)
    )
    assert "F821" in reason


@POSIX_ONLY
@pytest.mark.parametrize("agent", STOP_AGENTS)
def test_stop_blocks_on_frontend_biome_errors(project: Path, tmp_path: Path, agent: str) -> None:
    _git_project(project)
    source = project / "frontend" / "src" / "routes" / "index.tsx"
    source.parent.mkdir(parents=True)
    source.write_text("BAD\n", encoding="utf-8")
    generated = project / "frontend" / "src" / "client" / "sdk.gen.ts"
    generated.parent.mkdir(parents=True)
    generated.write_text("export {}\n", encoding="utf-8")
    biome = project / "frontend" / "node_modules" / ".bin" / "biome"
    biome.parent.mkdir(parents=True)
    log = tmp_path / "biome-args.txt"
    biome.write_text(
        "#!/bin/sh\n"
        f'echo "$@" >> "{log}"\n'
        'for arg in "$@"; do case "$arg" in *.tsx) '
        'if grep -q BAD "$arg"; then echo "$arg lint/stub"; exit 1; fi ;; esac; done\n',
        encoding="utf-8",
    )
    biome.chmod(0o755)
    env = _tool_path_env(tmp_path)

    reason = _stop_blocked_reason(
        agent, _run(project, agent, "Stop", _stop_payload(agent, project), env=env)
    )

    assert "lint/stub" in reason
    assert "sdk.gen.ts" not in log.read_text(encoding="utf-8")


# --- Generated documentation -------------------------------------------------


def test_generated_agents_md_documents_four_agents_and_the_guard_hooks(project: Path) -> None:
    text = (project / "AGENTS.md").read_text(encoding="utf-8")
    # A paragraph, not a section: AGENTS.md keeps its 75-line budget.
    (section,) = [line for line in text.splitlines() if line.startswith("**Agent Guard Hooks.**")]
    for agent in ("Claude", "Codex", "Antigravity", "IBM Bob"):
        assert agent in section
    for path in (
        ".claude/skills",
        ".bob/skills",
        ".agents/hooks/guard.py",
        ".agents/hooks.json",
        ".claude/settings.json",
        ".codex/hooks.json",
        ".bob/settings.json",
        "bash scripts/generate-client.sh",
        "docker compose down -v",
        "/hooks",
    ):
        assert path in section, path
    assert text.index("## Development guardrails") < text.index("**Agent Guard Hooks.**")


def test_generated_readme_mentions_four_agents_and_the_guard_hooks(project: Path) -> None:
    text = (project / "README.md").read_text(encoding="utf-8")
    for agent in ("Claude", "Codex", "Antigravity", "IBM Bob"):
        assert agent in text
    assert "Agent Guard Hooks" in text
    assert ".agents/hooks/guard.py" in text
