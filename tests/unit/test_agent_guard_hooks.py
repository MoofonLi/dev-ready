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


def _antigravity_events(project: Path) -> dict[str, list[dict[str, object]]]:
    config = json.loads((project / ".agents" / "hooks.json").read_text(encoding="utf-8"))
    (events,) = config.values()
    return events


def test_antigravity_hooks_json_wires_pre_tool_use_and_stop(project: Path) -> None:
    events = _antigravity_events(project)
    pre = events["PreToolUse"]
    assert {group["matcher"] for group in pre} >= {"run_command", "write_file", "edit_file"}
    (pre_command,) = set(_commands(pre))
    assert "--agent antigravity --event PreToolUse" in pre_command
    assert all("matcher" not in handler for handler in events["Stop"])
    (stop_command,) = _commands(events["Stop"])
    assert "--agent antigravity --event Stop" in stop_command
    assert (project / ".agents" / "hooks" / "guard.py").is_file()


@POSIX_ONLY
@pytest.mark.parametrize("hook_cwd", [".", ".agents"])
def test_antigravity_command_finds_the_guard_from_either_working_directory(
    project: Path, hook_cwd: str
) -> None:
    # Antigravity does not document the hook process's working directory.
    (command,) = set(_commands(_antigravity_events(project)["PreToolUse"]))
    payload = _edit_payload("antigravity", project, "frontend/src/client/sdk.gen.ts")

    result = subprocess.run(
        ["sh", "-c", command],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        cwd=project / hook_cwd,
        timeout=60,
        check=False,
    )

    assert result.returncode == 0, result
    assert json.loads(result.stdout)["decision"] == "deny"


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


@pytest.mark.parametrize(
    "command",
    [
        "echo x > frontend/src/client/sdk.gen.ts",
        "echo x >> frontend/src/client/sdk.gen.ts",
        "echo x &> frontend/src/client/sdk.gen.ts",
        "echo x >| frontend/src/routeTree.gen.ts",
        "echo x | tee -a frontend/src/client/sdk.gen.ts",
        "cat <<'EOF' > frontend/src/client/sdk.gen.ts\nexport {}\nEOF",
        "bash -c 'echo x > frontend/src/client/sdk.gen.ts'",
    ],
)
def test_shell_writes_to_generated_files_are_blocked(project: Path, command: str) -> None:
    result = _run(project, "claude", "PreToolUse", _command_payload("claude", project, command))

    assert "scripts/generate-client.sh" in _blocked_reason("claude", result)


@pytest.mark.parametrize(
    "command",
    [
        "cat > docs/notes.md <<'EOF'\nclient -> frontend/src/client/sdk.gen.ts\nEOF",
        "cat frontend/src/client/sdk.gen.ts 2>&1 | head",
        "grep -n x frontend/src/client/sdk.gen.ts >&2",
    ],
)
def test_shell_reads_and_mentions_of_generated_files_pass_through(
    project: Path, command: str
) -> None:
    result = _run(project, "claude", "PreToolUse", _command_payload("claude", project, command))

    assert _is_pass_through(result), result


def test_codex_patch_bodies_are_not_parsed_as_shell(project: Path) -> None:
    patch = (
        "*** Begin Patch\n*** Update File: docs/notes.md\n@@\n"
        "-old\n+client -> frontend/src/client/sdk.gen.ts\n+a > frontend/src/routeTree.gen.ts\n"
        "*** End Patch\n"
    )
    payload = {
        "hook_event_name": "PreToolUse",
        "cwd": str(project),
        "tool_name": "apply_patch",
        "tool_input": {"command": patch},
    }

    assert _is_pass_through(_run(project, "codex", "PreToolUse", payload))


def test_reading_tools_with_diff_in_their_name_are_not_blocked(project: Path) -> None:
    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": "git_diff",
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
    "docker compose down --volumes=true",
    "bash -c 'docker compose down -v'",
    "sh -lc \"cd backend && docker compose down -v\"",
)
SAFE_COMMANDS = (
    "docker compose down",
    "docker compose watch",
    "ls -v",
    "git log -v",
    "docker compose down --volumes=false",
    "bash -c 'docker compose down'",
)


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
def test_a_missing_event_argument_fails_open(project: Path, agent: str) -> None:
    payload = _edit_payload(agent, project, "frontend/src/client/sdk.gen.ts")

    result = subprocess.run(
        [sys.executable, str(project / GUARD), "--agent", agent],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        cwd=project,
        timeout=60,
        check=False,
    )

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


def _start_turn(project: Path, agent: str, env: dict[str, str]) -> None:
    """The turn's first edit or command records what was already changed."""
    result = _run(project, agent, "PreToolUse", _command_payload(agent, project, "ls"), env=env)
    assert _is_pass_through(result), result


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
    env = _tool_path_env(tmp_path, ruff=RUFF_STUB)
    _start_turn(project, agent, env)
    bad = project / "backend" / "app" / "bad.py"
    bad.write_text("BAD\n", encoding="utf-8")

    reason = _stop_blocked_reason(
        agent, _run(project, agent, "Stop", _stop_payload(agent, project), env=env)
    )
    assert "F821 stub lint error" in reason
    assert "bad.py" in reason

    _start_turn(project, agent, env)
    bad.write_text("x = 1\n", encoding="utf-8")
    assert _stop_allowed(_run(project, agent, "Stop", _stop_payload(agent, project), env=env))


@POSIX_ONLY
@pytest.mark.parametrize("agent", STOP_AGENTS)
def test_stop_ignores_a_turn_that_edited_and_ran_nothing(
    project: Path, tmp_path: Path, agent: str
) -> None:
    _git_project(project)
    (project / "backend" / "app" / "bad.py").write_text("BAD\n", encoding="utf-8")
    env = _tool_path_env(tmp_path, ruff=RUFF_STUB)

    assert _stop_allowed(_run(project, agent, "Stop", _stop_payload(agent, project), env=env))


@POSIX_ONLY
@pytest.mark.parametrize("agent", STOP_AGENTS)
def test_stop_ignores_files_already_changed_before_the_turn(
    project: Path, tmp_path: Path, agent: str
) -> None:
    _git_project(project)
    (project / "backend" / "app" / "users_draft.py").write_text("BAD\n", encoding="utf-8")
    env = _tool_path_env(tmp_path, ruff=RUFF_STUB)
    _start_turn(project, agent, env)
    (project / "backend" / "app" / "agent_edit.py").write_text("x = 1\n", encoding="utf-8")

    assert _stop_allowed(_run(project, agent, "Stop", _stop_payload(agent, project), env=env))


@POSIX_ONLY
def test_stop_checks_a_previously_changed_file_the_turn_edits_again(
    project: Path, tmp_path: Path
) -> None:
    _git_project(project)
    draft = project / "backend" / "app" / "draft.py"
    draft.write_text("x = 1\n", encoding="utf-8")
    env = _tool_path_env(tmp_path, ruff=RUFF_STUB)
    _start_turn(project, "claude", env)
    draft.write_text("x = 1\nBAD\n", encoding="utf-8")

    reason = _stop_blocked_reason(
        "claude", _run(project, "claude", "Stop", _stop_payload("claude", project), env=env)
    )
    assert "draft.py" in reason


@POSIX_ONLY
def test_stop_prefers_the_backend_virtualenv_ruff(project: Path, tmp_path: Path) -> None:
    _git_project(project)
    venv_ruff = project / "backend" / ".venv" / "bin" / "ruff"
    venv_ruff.parent.mkdir(parents=True)
    venv_ruff.write_text(RUFF_STUB, encoding="utf-8")
    venv_ruff.chmod(0o755)
    env = _tool_path_env(tmp_path)
    _start_turn(project, "claude", env)
    (project / "backend" / "app" / "bad.py").write_text("BAD\n", encoding="utf-8")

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
    generated = project / "frontend" / "src" / "client" / "sdk.gen.ts"
    generated.parent.mkdir(parents=True)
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
    _start_turn(project, agent, env)
    source.write_text("BAD\n", encoding="utf-8")
    generated.write_text("export const x = 1\n", encoding="utf-8")

    reason = _stop_blocked_reason(
        agent, _run(project, agent, "Stop", _stop_payload(agent, project), env=env)
    )

    assert "lint/stub" in reason
    assert "sdk.gen.ts" not in log.read_text(encoding="utf-8")


# --- Guard 3: destructive Git commands ----------------------------------------


DESTRUCTIVE_GIT = (
    "git push --force",
    "git push -f origin main",
    "git push --force-with-lease",
    "git push --force-with-lease=main origin main",
    "git push -uf origin main",
    "git push origin +main",
    "git reset --hard",
    "git reset --hard HEAD~1",
    "git clean -f",
    "git clean -fd",
    "git clean -fdx",
    "git clean --force -d",
    "git checkout .",
    "git checkout -- .",
    "git checkout HEAD -- .",
    "git restore .",
    "git restore --worktree .",
    "git restore -SW .",
    "git -C backend reset --hard",
    "git -c core.pager=cat push --force",
    "cd frontend && git clean -fx",
    "bash -c 'git push --force'",
)
SAFE_GIT = (
    "git push",
    "git push -u origin main",
    "git push --force-if-includes",
    "git checkout main",
    "git checkout -b feat",
    "git checkout -- README.md",
    "git restore --staged .",
    "git restore backend/app/main.py",
    "git clean -n",
    "git clean -fn",
    "git clean --dry-run",
    "git reset HEAD~1",
    "git reset --soft HEAD~1",
    "git status",
    "echo git push --force",
)


@pytest.mark.parametrize("command", DESTRUCTIVE_GIT)
def test_destructive_git_asks_the_user_in_antigravity(project: Path, command: str) -> None:
    result = _run(
        project, "antigravity", "PreToolUse", _command_payload("antigravity", project, command)
    )

    assert result.returncode == 0
    decision = json.loads(result.stdout)
    assert decision["decision"] == "ask"
    assert "discard uncommitted work" in decision["reason"]


@pytest.mark.parametrize("command", DESTRUCTIVE_GIT)
def test_destructive_git_asks_the_user_in_claude(project: Path, command: str) -> None:
    result = _run(project, "claude", "PreToolUse", _command_payload("claude", project, command))

    assert result.returncode == 0
    output = json.loads(result.stdout)["hookSpecificOutput"]
    assert output["permissionDecision"] == "ask"
    assert "discard uncommitted work" in output["permissionDecisionReason"]


@pytest.mark.parametrize("agent", ["codex", "bob"])
@pytest.mark.parametrize("command", DESTRUCTIVE_GIT)
def test_destructive_git_is_blocked_where_ask_is_unsupported(
    project: Path, agent: str, command: str
) -> None:
    result = _run(project, agent, "PreToolUse", _command_payload(agent, project, command))

    assert result.returncode == 2
    assert "explicit confirmation" in result.stderr
    assert "git stash" in result.stderr


@pytest.mark.parametrize("agent", AGENTS)
@pytest.mark.parametrize("command", SAFE_GIT)
def test_safe_git_commands_pass_through(project: Path, agent: str, command: str) -> None:
    result = _run(project, agent, "PreToolUse", _command_payload(agent, project, command))

    assert _is_pass_through(result), result


# --- Guard 4: anti-slop patterns on written content ---------------------------


def _write_payload(agent: str, project: Path, relative: str, content: str) -> dict[str, object]:
    if agent == "antigravity":
        return {
            "hookEventName": "PreToolUse",
            "cwd": str(project),
            "toolCall": {
                "id": "1",
                "name": "write_file",
                "args": {"Path": str(project / relative), "Content": content},
            },
        }
    if agent == "claude":
        return {
            "hook_event_name": "PreToolUse",
            "cwd": str(project),
            "tool_name": "Write",
            "tool_input": {"file_path": str(project / relative), "content": content},
        }
    if agent == "codex":
        added = "".join(f"+{line}\n" for line in content.splitlines())
        patch = f"*** Begin Patch\n*** Add File: {relative}\n{added}*** End Patch\n"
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
        "tool_input": {"path": relative, "content": content},
    }


def _replace_payload(
    agent: str, project: Path, relative: str, old: str, new: str
) -> dict[str, object]:
    if agent == "antigravity":
        return {
            "hookEventName": "PreToolUse",
            "cwd": str(project),
            "toolCall": {
                "id": "1",
                "name": "edit_file",
                "args": {
                    "Path": str(project / relative),
                    "Edits": [{"Target": old, "Replacement": new}],
                },
            },
        }
    if agent == "codex":
        removed = "".join(f"-{line}\n" for line in old.splitlines())
        added = "".join(f"+{line}\n" for line in new.splitlines())
        patch = f"*** Begin Patch\n*** Update File: {relative}\n@@\n{removed}{added}*** End Patch\n"
        return {
            "hook_event_name": "PreToolUse",
            "cwd": str(project),
            "tool_name": "apply_patch",
            "tool_input": {"command": patch},
        }
    return {
        "hook_event_name": "PreToolUse",
        "cwd": str(project),
        "tool_name": "Edit" if agent == "claude" else "replace_in_file",
        "tool_input": {
            "file_path": str(project / relative),
            "old_string": old,
            "new_string": new,
        },
    }


EFFECT = "import { useEffect } from 'react'\nuseEffect(() => {}, [])\n"


@pytest.mark.parametrize("agent", AGENTS)
@pytest.mark.parametrize(
    "relative", ["frontend/src/routes/_layout/items.tsx", "frontend/src/components/Card.tsx"]
)
def test_use_effect_in_routes_and_components_is_blocked(
    project: Path, agent: str, relative: str
) -> None:
    result = _run(project, agent, "PreToolUse", _write_payload(agent, project, relative, EFFECT))

    reason = _blocked_reason(agent, result)
    assert "useEffect" in reason
    assert "TanStack Query" in reason
    assert relative in reason


@pytest.mark.parametrize("agent", AGENTS)
def test_installed_motion_components_may_use_effects_but_not_silence_checkers(
    project: Path, agent: str
) -> None:
    """ADR-040: one folder is exempt from the `useEffect` rule, and only from that rule."""
    motion = "frontend/src/components/motion/BlurText.tsx"
    allowed = _write_payload(agent, project, motion, EFFECT)
    silenced = _write_payload(agent, project, motion, EFFECT + "// @ts-ignore\n")
    lookalike = "frontend/src/components/motion-cards/Card.tsx"

    assert _is_pass_through(_run(project, agent, "PreToolUse", allowed))
    reason = _blocked_reason(agent, _run(project, agent, "PreToolUse", silenced))
    assert "@ts-ignore" in reason and "useEffect" not in reason
    outside = _run(
        project, agent, "PreToolUse", _write_payload(agent, project, lookalike, EFFECT)
    )
    assert "useEffect" in _blocked_reason(agent, outside)


@pytest.mark.parametrize("agent", AGENTS)
def test_use_effect_in_an_edit_is_blocked(project: Path, agent: str) -> None:
    payload = _replace_payload(
        agent, project, "frontend/src/components/Card.tsx", "const a = 1", "useEffect(load, [])"
    )

    assert "useEffect" in _blocked_reason(agent, _run(project, agent, "PreToolUse", payload))


@pytest.mark.parametrize("agent", AGENTS)
def test_use_effect_in_a_hook_needs_an_external_sync_marker(project: Path, agent: str) -> None:
    relative = "frontend/src/hooks/useOnline.ts"

    blocked = _run(project, agent, "PreToolUse", _write_payload(agent, project, relative, EFFECT))
    marked = "// external-sync: navigator.onLine events\n" + EFFECT
    empty_marker = "// external-sync:   \n" + EFFECT
    allowed = _run(project, agent, "PreToolUse", _write_payload(agent, project, relative, marked))
    rejected_empty = _run(
        project, agent, "PreToolUse", _write_payload(agent, project, relative, empty_marker)
    )

    assert "external-sync" in _blocked_reason(agent, blocked)
    assert "external-sync" in _blocked_reason(agent, rejected_empty)
    assert _is_pass_through(allowed), allowed


def test_a_hook_edit_may_rely_on_the_marker_already_in_the_file(project: Path) -> None:
    hook = project / "frontend" / "src" / "hooks" / "useOnline.ts"
    hook.parent.mkdir(parents=True)
    hook.write_text("// external-sync: navigator.onLine events\nexport {}\n", encoding="utf-8")
    payload = _replace_payload("claude", project, str(hook), "export {}", "useEffect(sub, [])")

    assert _is_pass_through(_run(project, "claude", "PreToolUse", payload))


@pytest.mark.parametrize("agent", AGENTS)
def test_use_effect_mentioned_only_in_comments_passes(project: Path, agent: str) -> None:
    content = (
        "// No useEffect here: data comes from TanStack Query.\n"
        "/* useEffect would refetch on every render */\n"
        "export const note = 'useEffect is banned'\n"
    )
    payload = _write_payload(agent, project, "frontend/src/components/Note.tsx", content)

    assert _is_pass_through(_run(project, agent, "PreToolUse", payload))


def test_existing_upstream_use_effect_is_not_judged_on_rewrite(project: Path) -> None:
    # ADR-022: untouched upstream lines (e.g. useMobile.ts) are never flagged.
    hook = project / "frontend" / "src" / "hooks" / "useMobile.ts"
    hook.parent.mkdir(parents=True)
    original = "import * as React from 'react'\nReact.useEffect(() => {}, [])\n"
    hook.write_text(original, encoding="utf-8")
    payload = _write_payload("claude", project, "frontend/src/hooks/useMobile.ts",
                             original + "export const BREAKPOINT = 768\n")

    assert _is_pass_through(_run(project, "claude", "PreToolUse", payload))


def test_context_lines_an_edit_carries_along_are_not_judged(project: Path) -> None:
    old = "    sa_type=DateTime(timezone=True),  # type: ignore\n"
    new = old + "    nullable=False,\n"
    payload = _replace_payload("claude", project, "backend/app/models.py", old, new)

    assert _is_pass_through(_run(project, "claude", "PreToolUse", payload))


TAPE = (
    ("frontend/src/routes/index.tsx", "// @ts-ignore\nconst x: number = 'a'\n"),
    ("frontend/src/components/A.tsx", "// @ts-nocheck\nexport {}\n"),
    ("frontend/src/lib/a.ts", "// biome-ignore lint/style: stub\nexport {}\n"),
    ("backend/app/a.py", "# mypy: ignore-errors\nx = 1\n"),
    ("backend/app/a.py", "x: int = 'a'  # type: ignore\n"),
    ("backend/app/a.py", "# ruff: noqa\nimport os\n"),
)
ALLOWED_SUPPRESSIONS = (
    ("backend/app/a.py", "x: int = 'a'  # type: ignore[assignment]\n"),
    ("backend/app/a.py", "# ruff: noqa: E501\nx = 1\n"),
    ("frontend/src/lib/a.ts", "// @ts-expect-error -- upstream typing gap\nexport {}\n"),
)


@pytest.mark.parametrize("agent", AGENTS)
@pytest.mark.parametrize(("relative", "content"), TAPE)
def test_diagnostic_suppression_tape_is_blocked(
    project: Path, agent: str, relative: str, content: str
) -> None:
    result = _run(project, agent, "PreToolUse", _write_payload(agent, project, relative, content))

    reason = _blocked_reason(agent, result)
    assert "Fix the underlying type or lint error" in reason
    assert relative in reason


@pytest.mark.parametrize("agent", AGENTS)
@pytest.mark.parametrize(("relative", "content"), ALLOWED_SUPPRESSIONS)
def test_targeted_suppressions_pass(
    project: Path, agent: str, relative: str, content: str
) -> None:
    result = _run(project, agent, "PreToolUse", _write_payload(agent, project, relative, content))

    assert _is_pass_through(result), result


# --- Project Guard Rules -----------------------------------------------------


MONEY_RULES = {
    "schema_version": 1,
    "rules": [
        {
            "id": "no-float-money",
            "paths": ["backend/app/**/*.py"],
            "exclude_paths": ["backend/app/tests/**"],
            "forbid_regex": "\\bfloat\\b",
            "scope": "added_lines",
            "message": "Use Decimal for currency values instead of float.",
        }
    ],
}


def _write_rules(project: Path, rules: object) -> None:
    text = rules if isinstance(rules, str) else json.dumps(rules)
    (project / ".agents" / "hooks" / "project-rules.json").write_text(text, encoding="utf-8")


def test_project_rules_file_ships_valid_and_user_owned(project: Path) -> None:
    data = json.loads(
        (project / ".agents" / "hooks" / "project-rules.json").read_text(encoding="utf-8")
    )
    assert data["schema_version"] == 1
    assert "Guardrail Ratchet" in data["description"]
    assert "never overwrites" in data["description"]
    for rule in data["rules"]:
        assert {"id", "paths", "forbid_regex", "scope", "message"} <= set(rule)


@pytest.mark.parametrize("agent", AGENTS)
def test_starter_project_rules_block_console_log(project: Path, agent: str) -> None:
    payload = _write_payload(
        agent, project, "frontend/src/components/A.tsx", "console.log('debug')\n"
    )

    reason = _blocked_reason(agent, _run(project, agent, "PreToolUse", payload))
    assert "[project-rule:no-console-log]" in reason


@pytest.mark.parametrize("agent", AGENTS)
def test_project_rules_apply_to_written_content(project: Path, agent: str) -> None:
    _write_rules(project, MONEY_RULES)
    payload = _write_payload(agent, project, "backend/app/billing.py", "price: float = 0.0\n")

    reason = _blocked_reason(agent, _run(project, agent, "PreToolUse", payload))
    assert "[project-rule:no-float-money]" in reason
    assert "Use Decimal" in reason


def test_project_rules_honour_exclude_paths(project: Path) -> None:
    _write_rules(project, MONEY_RULES)
    payload = _write_payload("claude", project, "backend/app/tests/test_x.py", "x: float = 1\n")

    assert _is_pass_through(_run(project, "claude", "PreToolUse", payload))


@pytest.mark.parametrize(
    "rules",
    [
        "{not json",
        "[]",
        {"schema_version": 1, "rules": "nope"},
        {"schema_version": 1, "rules": [{"id": "x", "paths": ["**"], "forbid_regex": "("}]},
    ],
)
def test_malformed_project_rules_fail_open(project: Path, rules: object) -> None:
    _write_rules(project, rules)
    payload = _write_payload("claude", project, "backend/app/a.py", "x = 1\n")

    assert _is_pass_through(_run(project, "claude", "PreToolUse", payload))


def test_an_invalid_rule_does_not_disable_the_others(project: Path) -> None:
    rules = json.loads(json.dumps(MONEY_RULES))
    rules["rules"].insert(0, {"id": "broken", "paths": ["**"], "forbid_regex": "("})
    _write_rules(project, rules)
    payload = _write_payload("claude", project, "backend/app/billing.py", "x: float = 1\n")

    assert "no-float-money" in _blocked_reason(
        "claude", _run(project, "claude", "PreToolUse", payload)
    )


def test_file_scoped_project_rule_evaluates_full_file_on_pre_tool_edit(project: Path) -> None:
    _write_rules(
        project,
        {
            "schema_version": 1,
            "rules": [
                {
                    "id": "no-todo",
                    "paths": ["backend/**/*.py"],
                    "forbid_regex": "TODO",
                    "scope": "file",
                    "message": "Resolve TODOs before finishing.",
                }
            ],
        },
    )
    target = project / "backend" / "app" / "a.py"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("# TODO: later\nx = 1\n", encoding="utf-8")

    # Editing an unrelated line keeps the existing TODO in the file -> blocked.
    keep_todo = _replace_payload("claude", project, str(target), "x = 1", "x = 2")
    assert "[project-rule:no-todo]" in _blocked_reason(
        "claude", _run(project, "claude", "PreToolUse", keep_todo)
    )

    # Removing the TODO clears the file-scoped rule -> allowed.
    fix_todo = _replace_payload("claude", project, str(target), "# TODO: later\n", "")
    assert _is_pass_through(_run(project, "claude", "PreToolUse", fix_todo))


# --- Stop and --check: anti-slop and Project Guard Rules on changed files ------


def _commit_all(project: Path) -> None:
    subprocess.run(["git", "add", "-A"], cwd=project, check=True)
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-qm", "base"],
        cwd=project,
        check=True,
    )


def _check(project: Path, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(project / GUARD), "--check"],
        capture_output=True,
        text=True,
        cwd=project,
        env=env,
        timeout=60,
        check=False,
    )


@POSIX_ONLY
@pytest.mark.parametrize("agent", STOP_AGENTS)
def test_stop_blocks_use_effect_written_during_the_turn(
    project: Path, tmp_path: Path, agent: str
) -> None:
    _git_project(project)
    _commit_all(project)
    env = _tool_path_env(tmp_path)
    _start_turn(project, agent, env)
    route = project / "frontend" / "src" / "routes" / "items.tsx"
    route.parent.mkdir(parents=True)
    route.write_text(EFFECT, encoding="utf-8")

    reason = _stop_blocked_reason(
        agent, _run(project, agent, "Stop", _stop_payload(agent, project), env=env)
    )
    assert "useEffect" in reason
    assert "frontend/src/routes/items.tsx" in reason


@POSIX_ONLY
def test_stop_judges_only_the_lines_a_turn_adds_to_upstream_files(
    project: Path, tmp_path: Path
) -> None:
    _git_project(project)
    hook = project / "frontend" / "src" / "hooks" / "useMobile.ts"
    hook.parent.mkdir(parents=True)
    hook.write_text("React.useEffect(() => {}, [])\n", encoding="utf-8")
    models = project / "backend" / "app" / "models.py"
    models.write_text("x = 1  # type: ignore\n", encoding="utf-8")
    _commit_all(project)
    env = _tool_path_env(tmp_path)
    _start_turn(project, "claude", env)
    hook.write_text("React.useEffect(() => {}, [])\nexport const B = 768\n", encoding="utf-8")
    models.write_text("x = 1  # type: ignore\ny = 2\n", encoding="utf-8")

    assert _stop_allowed(_run(project, "claude", "Stop", _stop_payload("claude", project), env=env))


@POSIX_ONLY
def test_mode_only_change_on_upstream_file_is_not_flagged(project: Path, tmp_path: Path) -> None:
    _git_project(project)
    hook = project / "frontend" / "src" / "hooks" / "useMobile.ts"
    hook.parent.mkdir(parents=True)
    hook.write_text("React.useEffect(() => {}, [])\n", encoding="utf-8")
    _commit_all(project)
    env = _tool_path_env(tmp_path)
    _start_turn(project, "claude", env)
    hook.chmod(0o755)

    assert _stop_allowed(_run(project, "claude", "Stop", _stop_payload("claude", project), env=env))
    result = _check(project, env)
    assert result.returncode == 0, result
    assert "0 finding(s)" in result.stdout


@POSIX_ONLY
def test_stop_enforces_file_scoped_project_rules(project: Path, tmp_path: Path) -> None:
    _git_project(project)
    _write_rules(
        project,
        {
            "schema_version": 1,
            "rules": [
                {
                    "id": "no-todo",
                    "paths": ["backend/**/*.py"],
                    "forbid_regex": "TODO",
                    "scope": "file",
                    "message": "Resolve TODOs before finishing.",
                }
            ],
        },
    )
    target = project / "backend" / "app" / "a.py"
    target.write_text("# TODO: later\n", encoding="utf-8")
    _commit_all(project)
    env = _tool_path_env(tmp_path)
    _start_turn(project, "claude", env)
    target.write_text("# TODO: later\nx = 1\n", encoding="utf-8")

    reason = _stop_blocked_reason(
        "claude", _run(project, "claude", "Stop", _stop_payload("claude", project), env=env)
    )
    assert "[project-rule:no-todo]" in reason


@POSIX_ONLY
def test_check_reports_findings_across_the_working_tree(project: Path, tmp_path: Path) -> None:
    _git_project(project)
    _write_rules(project, MONEY_RULES)
    _commit_all(project)
    (project / "frontend" / "src" / "lib").mkdir(parents=True)
    (project / "frontend" / "src" / "lib" / "a.ts").write_text(
        "// @ts-ignore\nexport {}\n", encoding="utf-8"
    )
    (project / "backend" / "app" / "billing.py").write_text("p: float = 1\n", encoding="utf-8")
    generated = project / "frontend" / "src" / "client" / "sdk.gen.ts"
    generated.parent.mkdir(parents=True)
    generated.write_text("// @ts-nocheck\n", encoding="utf-8")

    result = _check(project, _tool_path_env(tmp_path))

    assert result.returncode == 1, result
    assert "frontend/src/lib/a.ts" in result.stdout
    assert "[project-rule:no-float-money]" in result.stdout
    assert "sdk.gen.ts" not in result.stdout


@POSIX_ONLY
def test_anti_slop_waits_for_the_first_commit(project: Path, tmp_path: Path) -> None:
    # Before any commit, upstream files look new: Stop and --check must not flag them.
    _git_project(project)
    upstream = project / "frontend" / "src" / "components" / "theme-provider.tsx"
    upstream.parent.mkdir(parents=True)
    env = _tool_path_env(tmp_path)
    _start_turn(project, "claude", env)
    upstream.write_text("useEffect(() => {}, [])\n", encoding="utf-8")

    assert _stop_allowed(_run(project, "claude", "Stop", _stop_payload("claude", project), env=env))
    result = _check(project, env)
    assert result.returncode == 3
    assert "initial commit" in result.stdout


@POSIX_ONLY
def test_check_passes_a_clean_working_tree(project: Path, tmp_path: Path) -> None:
    _git_project(project)
    (project / "backend" / "app" / "models.py").write_text(
        "x = 1  # type: ignore\n", encoding="utf-8"
    )
    _commit_all(project)
    (project / "backend" / "app" / "models.py").write_text(
        "x = 1  # type: ignore\ny = 2\n", encoding="utf-8"
    )

    result = _check(project, _tool_path_env(tmp_path))

    assert result.returncode == 0, result
    assert "0 finding(s)" in result.stdout


@POSIX_ONLY
def test_check_warns_and_fails_open_on_malformed_project_rules(
    project: Path, tmp_path: Path
) -> None:
    _git_project(project)
    _commit_all(project)
    _write_rules(project, "{not json")

    result = _check(project, _tool_path_env(tmp_path))

    assert result.returncode == 0, result
    assert "not valid JSON" in result.stdout


# --- Docker-aware backend lint fallback ---------------------------------------


def _docker_stub(log: Path, *, running: bool) -> str:
    container = "echo 3f2a1b" if running else "true"
    return (
        "#!/bin/sh\n"
        f'echo "$@" >> "{log}"\n'
        'case "$1 $2" in\n'
        f'  "compose ps") {container}; exit 0 ;;\n'
        '  "compose exec") if grep -q BAD; then case "$*" in *format*) exit 1 ;; esac; '
        'echo "stdin:1:1: F821 docker stub lint error"; exit 1; fi; exit 0 ;;\n'
        "esac\n"
        "exit 1\n"
    )


@POSIX_ONLY
@pytest.mark.parametrize("agent", STOP_AGENTS)
def test_stop_lints_backend_files_inside_the_running_container(
    project: Path, tmp_path: Path, agent: str
) -> None:
    _git_project(project)
    log = tmp_path / "docker.log"
    env = _tool_path_env(tmp_path, docker=_docker_stub(log, running=True))
    _start_turn(project, agent, env)
    (project / "backend" / "app" / "bad.py").write_text("BAD\n", encoding="utf-8")

    reason = _stop_blocked_reason(
        agent, _run(project, agent, "Stop", _stop_payload(agent, project), env=env)
    )

    assert "F821 docker stub lint error" in reason
    assert "would be reformatted" in reason
    assert "app/bad.py" in reason
    calls = log.read_text(encoding="utf-8")
    assert "compose exec -T backend ruff check --stdin-filename app/bad.py -" in calls
    assert "compose exec -T backend ruff format --check --stdin-filename app/bad.py -" in calls


@POSIX_ONLY
def test_stop_passes_clean_backend_files_checked_in_the_container(
    project: Path, tmp_path: Path
) -> None:
    _git_project(project)
    env = _tool_path_env(tmp_path, docker=_docker_stub(tmp_path / "docker.log", running=True))
    _start_turn(project, "claude", env)
    (project / "backend" / "app" / "ok.py").write_text("x = 1\n", encoding="utf-8")

    assert _stop_allowed(_run(project, "claude", "Stop", _stop_payload("claude", project), env=env))


@POSIX_ONLY
def test_stop_fails_open_when_the_backend_container_is_not_running(
    project: Path, tmp_path: Path
) -> None:
    _git_project(project)
    log = tmp_path / "docker.log"
    env = _tool_path_env(tmp_path, docker=_docker_stub(log, running=False))
    _start_turn(project, "claude", env)
    (project / "backend" / "app" / "bad.py").write_text("BAD\n", encoding="utf-8")

    assert _stop_allowed(_run(project, "claude", "Stop", _stop_payload("claude", project), env=env))
    calls = log.read_text(encoding="utf-8").splitlines()
    assert calls == ["compose ps --status running -q backend"]


@POSIX_ONLY
def test_stop_prefers_host_ruff_over_docker(project: Path, tmp_path: Path) -> None:
    _git_project(project)
    log = tmp_path / "docker.log"
    env = _tool_path_env(tmp_path, ruff=RUFF_STUB, docker=_docker_stub(log, running=True))
    _start_turn(project, "claude", env)
    (project / "backend" / "app" / "bad.py").write_text("BAD\n", encoding="utf-8")

    reason = _stop_blocked_reason(
        "claude", _run(project, "claude", "Stop", _stop_payload("claude", project), env=env)
    )
    assert "F821 stub lint error" in reason
    assert not log.exists()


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
        "git push --force",
        "git reset --hard",
        "git clean -f",
        "useEffect",
        "// external-sync: <reason>",
        "@ts-ignore",
        "# mypy: ignore-errors",
        ".agents/hooks/project-rules.json",
        "running `backend` container",
    ):
        assert path in section, path
    assert text.index("## Development guardrails") < text.index("**Agent Guard Hooks.**")


def test_generated_readme_mentions_the_agents_and_the_guard_hooks(project: Path) -> None:
    text = (project / "README.md").read_text(encoding="utf-8")
    for agent in ("Claude", "Codex", "Antigravity"):
        assert agent in text
    assert "Agent Guard Hooks" in text
    assert ".agents/hooks/guard.py" in text
    assert "git push --force" in text
    assert "useEffect" in text
    assert "running `backend` container" in text
    assert "Project Guard Rules" in text
    assert ".agents/hooks/project-rules.json" in text
    assert "never overwrite" in text
    assert "`/verify`" in text
    assert "`/second-review`" in text
    assert "Verification Evidence" in text
    assert ".scratch/evidence/" in text


# --- FR-92: quote-aware shell parsing and expanded guard coverage -------------


def _assert_gated(
    agent: str,
    result: subprocess.CompletedProcess[str],
    *,
    expect_database: bool = False,
) -> None:
    if agent in {"claude", "antigravity"}:
        assert result.returncode == 0, result
        payload = json.loads(result.stdout)
        if agent == "antigravity":
            assert payload["decision"] == "ask", result.stdout
            reason = payload["reason"]
        else:
            output = payload["hookSpecificOutput"]
            assert output["permissionDecision"] == "ask", result.stdout
            reason = output["permissionDecisionReason"]
        if expect_database:
            assert "database" in reason.lower()
    else:
        assert result.returncode == 2, result
        assert "explicit" in result.stderr.lower()
        if expect_database:
            assert "database" in result.stderr.lower()


FALSE_ALARM_COMMANDS = (
    'git commit -m "docs: add a warning; docker compose down -v wipes data"',
    "git commit -m 'fix: handle && docker compose down -v safely'",
    'git commit -m "avoid writing > frontend/src/client/sdk.gen.ts"',
    'echo "DROP DATABASE app"',
)


@pytest.mark.parametrize("agent", AGENTS)
@pytest.mark.parametrize("command", FALSE_ALARM_COMMANDS)
def test_quoted_text_with_separators_or_dangerous_words_passes(
    project: Path, agent: str, command: str
) -> None:
    result = _run(project, agent, "PreToolUse", _command_payload(agent, project, command))

    assert _is_pass_through(result), result


COMPOUND_GIT_DESTRUCTIVE = (
    "(git reset --hard)",
    "if true; then git reset --hard; fi",
    "for i in 1; do git reset --hard; done",
    "{ git reset --hard; }",
    "echo $(git reset --hard)",
    "echo `git reset --hard`",
    "echo $(echo `echo \\)` && git reset --hard)",
    "env -i git reset --hard",
    "sudo -u root git reset --hard",
    "git checkout -f",
    "git checkout --force main",
    "git switch --discard-changes main",
    "git switch -f main",
    "git checkout -- backend",
    "git restore backend frontend",
    "git stash clear",
    "git stash drop",
    "git branch -D my-feature",
    "git push origin --delete main",
    "git push -d origin main",
    "git push origin :main",
    "git push origin -f -- -n",
    "sh -c 'cat <<EOF\nhello\nEOF\n' && git reset --hard",
    "echo '<<g++'\ngit reset --hard\ng++",
    "cat <<EOF > notes.md\ndon't\nEOF\ngit reset --hard",
    'git commit -m "$(cat <<\'EOF\'\ndon\'t (really\nEOF\n)" && git reset --hard',
    "echo $((1 << 2))\ngit reset --hard",
)


@pytest.mark.parametrize("agent", AGENTS)
@pytest.mark.parametrize("command", COMPOUND_GIT_DESTRUCTIVE)
def test_compound_and_expanded_destructive_git_commands_are_gated(
    project: Path, agent: str, command: str
) -> None:
    (project / "backend").mkdir(exist_ok=True)
    (project / "frontend").mkdir(exist_ok=True)
    result = _run(project, agent, "PreToolUse", _command_payload(agent, project, command))

    _assert_gated(agent, result)


SAFE_EXPANDED_GIT = (
    "git switch main",
    "git switch -c feat",
    "git stash",
    "git stash apply",
    "git stash pop",
    "git stash list",
    "git branch -d my-feature",
    "git branch -d -- -D",
    "git checkout -- -f",
    "git push --dry-run --delete origin main",
    "git push -n -d origin main",
)


@pytest.mark.parametrize("agent", AGENTS)
@pytest.mark.parametrize("command", SAFE_EXPANDED_GIT)
def test_safe_expanded_git_commands_pass_through(
    project: Path, agent: str, command: str
) -> None:
    result = _run(project, agent, "PreToolUse", _command_payload(agent, project, command))

    assert _is_pass_through(result), result


DATABASE_WIPE_COMMANDS = (
    "docker compose down \\\n  -v",
    "docker compose rm -v",
    "docker compose rm --volumes",
    "docker volume rm app-db-data",
    "docker volume remove app-db-data",
    "docker volume prune --all --force",
    "docker system prune --volumes --force",
    "docker --context remote system prune --volumes=true",
    'docker compose exec db psql -U postgres -c "DROP DATABASE app"',
    'docker-compose exec db psql -U postgres -c "DROP DATABASE app"',
    'docker exec db psql -U postgres -c "DROP DATABASE app"',
    'psql -c "drop schema public cascade"',
    "dropdb app",
)


@pytest.mark.parametrize("agent", AGENTS)
@pytest.mark.parametrize("command", DATABASE_WIPE_COMMANDS)
def test_expanded_database_and_volume_wipes_are_gated(
    project: Path, agent: str, command: str
) -> None:
    result = _run(project, agent, "PreToolUse", _command_payload(agent, project, command))

    _assert_gated(agent, result, expect_database=True)


SAFE_DOCKER_AND_DB_COMMANDS = (
    "docker compose rm",
    "docker system prune -f",
    "docker system prune --volumes=false",
    "docker volume ls",
    'docker compose exec db psql -U postgres -c "SELECT 1"',
    'grep "DROP DATABASE" docs/notes.md',
)


@pytest.mark.parametrize("agent", AGENTS)
@pytest.mark.parametrize("command", SAFE_DOCKER_AND_DB_COMMANDS)
def test_safe_docker_and_db_commands_pass_through(
    project: Path, agent: str, command: str
) -> None:
    result = _run(project, agent, "PreToolUse", _command_payload(agent, project, command))

    assert _is_pass_through(result), result


CATASTROPHIC_RM_COMMANDS = (
    "rm -rf .git",
    "rm -rf backend",
    "rm -rf frontend",
    "rm -rf .",
    "rm -R --force backend",
)


@pytest.mark.parametrize("agent", AGENTS)
@pytest.mark.parametrize("command", CATASTROPHIC_RM_COMMANDS)
def test_catastrophic_recursive_rm_is_gated(
    project: Path, agent: str, command: str
) -> None:
    result = _run(project, agent, "PreToolUse", _command_payload(agent, project, command))

    _assert_gated(agent, result)


SAFE_RM_COMMANDS = (
    "rm -rf frontend/dist",
    "rm -rf node_modules",
    "rm -rf /tmp/foo",
    "rm README.md",
)


@pytest.mark.parametrize("agent", AGENTS)
@pytest.mark.parametrize("command", SAFE_RM_COMMANDS)
def test_safe_rm_commands_pass_through(project: Path, agent: str, command: str) -> None:
    result = _run(project, agent, "PreToolUse", _command_payload(agent, project, command))

    assert _is_pass_through(result), result


GENERATED_FILE_SHELL_WRITES = (
    "sed -i 's/string/number/' frontend/src/client/types.gen.ts",
    "sed -i '' 's/a/b/' frontend/src/client/types.gen.ts",
    "sed --in-place 's/a/b/' frontend/src/routeTree.gen.ts",
    "cp /tmp/new.ts frontend/src/client/types.gen.ts",
    "cp /tmp/new.ts frontend/src/client",
    "cp -t frontend/src/client /tmp/new.ts",
    "cp -rt frontend/src/client /tmp/new.ts",
    "cp -tfrontend/src/client /tmp/new.ts",
    "mv /tmp/new.ts frontend/src/client/sdk.gen.ts",
    "install /tmp/new.ts frontend/src/client/sdk.gen.ts",
    "perl -pi -e 's/a/b/' frontend/src/client/types.gen.ts",
    "rm frontend/src/routeTree.gen.ts",
    "truncate -s 0 frontend/src/client/types.gen.ts",
)


@pytest.mark.parametrize("agent", AGENTS)
@pytest.mark.parametrize("command", GENERATED_FILE_SHELL_WRITES)
def test_shell_file_commands_writing_generated_files_are_blocked(
    project: Path, agent: str, command: str
) -> None:
    result = _run(project, agent, "PreToolUse", _command_payload(agent, project, command))

    assert "scripts/generate-client.sh" in _blocked_reason(agent, result)


SAFE_GENERATED_FILE_COMMANDS = (
    "sed 's/a/b/' frontend/src/client/types.gen.ts",
    "sed -e '-i' frontend/src/client/types.gen.ts",
    "cp frontend/src/client/types.gen.ts /tmp/backup.ts",
    "bash scripts/generate-client.sh",
)


@pytest.mark.parametrize("agent", AGENTS)
@pytest.mark.parametrize("command", SAFE_GENERATED_FILE_COMMANDS)
def test_read_only_shell_commands_touching_generated_files_pass(
    project: Path, agent: str, command: str
) -> None:
    result = _run(project, agent, "PreToolUse", _command_payload(agent, project, command))

    assert _is_pass_through(result), result


@pytest.mark.parametrize("agent", AGENTS)
@pytest.mark.parametrize(
    "relative",
    [
        "frontend/src/routes/login.tsx",
        "frontend/src/components/Card.tsx",
        "frontend/src/components/motion/Blur.tsx",
    ],
)
@pytest.mark.parametrize(
    ("content", "expected"),
    [
        ("// @ts-expect-error\nconst x = 1\n", "@ts-expect-error"),
        ("// @ts-expect-error --\nconst x = 1\n", "@ts-expect-error"),
        ("/* @ts-expect-error */\nconst x = 1\n", "@ts-expect-error"),
        ("const user = data as any\n", "as any"),
    ],
)
def test_bare_ts_expect_error_and_as_any_are_blocked(
    project: Path, agent: str, relative: str, content: str, expected: str
) -> None:
    result = _run(project, agent, "PreToolUse", _write_payload(agent, project, relative, content))

    reason = _blocked_reason(agent, result)
    assert expected in reason
    assert relative in reason


@pytest.mark.parametrize("agent", AGENTS)
@pytest.mark.parametrize(
    ("relative", "content"),
    [
        ("frontend/src/components/Card.tsx", "// treat this as any other button\n"),
        ("frontend/src/components/Card.tsx", 'const label = "works as any user"\n'),
        ("frontend/src/components/Card.tsx", 'const msg = "see @ts-expect-error"\n'),
        ("frontend/src/components/Card.tsx", "// @ts-expect-error (upstream bug)\n"),
        ("frontend/src/components/Card.tsx", "const x = data as anything\n"),
        ("frontend/tests/example.spec.ts", "// @ts-expect-error\nconst x = data as any\n"),
    ],
)
def test_as_any_in_comments_strings_or_tests_passes(
    project: Path, agent: str, relative: str, content: str
) -> None:
    result = _run(project, agent, "PreToolUse", _write_payload(agent, project, relative, content))

    assert _is_pass_through(result), result


# --- FR-95: pipelines, SQL wipes, recovery data, and source deletes -----------


def _pre_tool_use(
    project: Path, agent: str, command: str
) -> subprocess.CompletedProcess[str]:
    return _run(project, agent, "PreToolUse", _command_payload(agent, project, command))


@pytest.fixture
def source_tree(project: Path) -> Path:
    for folder in ("backend/app/alembic/versions", "backend/tests", "frontend/src/routes"):
        (project / folder).mkdir(parents=True, exist_ok=True)
    return project


SQL_WIPE_COMMANDS = (
    # Inner commands: xargs, containers, nested shells.
    "docker volume ls -q | xargs docker volume rm",
    "docker volume ls -q | xargs -r -n 1 docker volume rm",
    "docker volume ls -q | xargs -I {} docker volume rm {}",
    "docker compose exec db sh -c 'psql -U $POSTGRES_USER -c \"DROP DATABASE app\"'",
    'docker container exec db psql -U postgres -c "DROP TABLE item"',
    "docker compose run --rm -e PGPASSWORD=x db dropdb -h db -U postgres app",
    'docker compose -f compose.yml -p app exec -u postgres db psql -c "TRUNCATE item"',
    "docker compose --profile dev down -v",
    # SQL on standard input.
    'echo "DROP DATABASE app;" | docker compose exec -T db psql -U postgres',
    "echo -e 'BEGIN;\\nDROP TABLE item;' | psql app",
    "printf '%s\\n' 'DROP TABLE item;' | psql app",
    "printf 'DROP TABLE item;\\n' | docker exec -i db psql -U postgres",
    "psql app <<'EOF'\nTRUNCATE item;\nEOF",
    "docker compose exec -T db psql -U postgres <<SQL\n\\c postgres\nDROP DATABASE app;\nSQL",
    "cat <<'EOF' | docker compose exec -T db psql -U postgres\nDELETE FROM item;\nEOF",
    'psql app <<< "DROP TABLE item"',
    'echo "DROP TABLE item" | psql app -f -',
    "echo 'DROP DATABASE app' | docker compose exec -T db sh -c 'psql -U postgres'",
    'echo "DROP TABLE item" 2>/dev/null | psql app',
    # Destructive statements.
    "docker compose exec db psql -U postgres -d app -c 'TRUNCATE TABLE \"user\" CASCADE'",
    'psql -tAc "DROP TABLE item"',
    'psql --command="DROP OWNED BY app"',
    'psql -c "SELECT 1" -c "DELETE FROM item"',
    'psql -c "DELETE FROM item; SELECT 1 WHERE true"',
    'psql -c "DELETE FROM item USING (SELECT id FROM t WHERE x) s"',
    'psql -c "WITH d AS (DELETE FROM item RETURNING *) SELECT * FROM d WHERE id = 1"',
    'psql -c "/* clean */ DROP TABLE item"',
    # Alembic.
    "docker compose exec backend alembic downgrade base",
    "docker compose exec backend bash -c 'cd /app && alembic downgrade base'",
    "docker compose run --rm backend alembic downgrade base",
    "cd backend && uv run alembic downgrade base",
    "uv run --directory backend python -m alembic -c alembic.ini downgrade base",
    "alembic downgrade head:base --sql | docker compose exec -T db psql -U postgres",
    "sh -c 'alembic downgrade head:base --sql' | psql app",
    "docker compose exec backend alembic downgrade head:base --sql | psql app",
    "uv run --resolution lowest alembic downgrade base",
    "uv run -m alembic downgrade base",
    # Comments nest in PostgreSQL, and psql skips its own backslash lines.
    "psql -c '/* outer /* inner */ -- */ DROP DATABASE app;'",
    # A short id: pytest puts it in the environment, which Linux limits to 128 KB a value.
    pytest.param(
        "psql <<SQL\n\\echo " + "/* " * 60000 + "\nDROP DATABASE app;\nSQL", id="long-meta-line"
    ),
    # Heredoc delimiters, several heredocs, and other descriptors.
    "psql <<'END-SQL'\nDROP TABLE item;\nEND-SQL",
    "psql <<A <<B\nSELECT 1;\nA\nTRUNCATE item;\nB",
    "psql <<'SQL'\nSELECT 1;\n SQL\nDROP TABLE t;\nSQL",
    "echo 'DROP DATABASE app;' | docker exec --interactive=true db psql",
    "echo 'DROP DATABASE app;' | psql 3<notes",
    "sh -c 'psql <<EOF\nDROP DATABASE app;\nEOF\n'",
    "psql -c 'SELECT 1 AS a$b$c; DROP SCHEMA public CASCADE;'",
    "echo 'DROP TABLE t;' 2>&1 1>&2 | psql",
    "echo 'DROP TABLE t;' 1>& 1 | psql",
)


@pytest.mark.parametrize("agent", AGENTS)
@pytest.mark.parametrize("command", SQL_WIPE_COMMANDS)
def test_database_wipes_through_pipes_and_containers_are_gated(
    source_tree: Path, agent: str, command: str
) -> None:
    _assert_gated(agent, _pre_tool_use(source_tree, agent, command), expect_database=True)


SAFE_SQL_COMMANDS = (
    'echo "DROP TABLE t" | psql -c "SELECT 1"',
    "psql -c 'SELECT 1 AS \"TRUNCATE\"'",
    "psql -c \"SELECT 'DROP TABLE item'\"",
    'psql -c "SELECT 1 -- DROP TABLE item"',
    'psql -c "SELECT \\$\\$DROP TABLE item\\$\\$"',
    'psql -c "DELETE FROM item WHERE id = 1"',
    'psql -c "GRANT SELECT, TRUNCATE ON item TO app"',
    'psql -c "ALTER TABLE item DROP COLUMN note"',
    'echo "DROP TABLE item" | docker exec db psql -U postgres',
    'echo "DROP TABLE item" > notes.sql | psql app',
    'echo "DROP TABLE item" | tee notes.txt',
    "cat <<'EOF' > notes.md\nDROP DATABASE app;\nEOF",
    "git commit -F - <<'EOF'\nfix: never DROP TABLE; don't run psql by hand\nEOF",
    "git commit -m \"$(cat <<'EOF'\nfix: don't let agents run alembic downgrade base\nEOF\n)\"",
    'docker compose exec backend grep -rn "DROP TABLE" app',
    "docker compose exec backend rm -v /tmp/report.txt",
    "docker compose exec backend alembic downgrade -1",
    "docker compose exec backend alembic downgrade 1a31ce608336",
    "alembic downgrade head:base --sql",
    "alembic downgrade head:base --sql > undo.sql",
    "alembic downgrade head:base --sql | psql -c 'SELECT 1'",
    "alembic downgrade head:base --sql | docker exec db psql",
    "psql -c '/* outer /* inner */ DROP TABLE item; */ SELECT 1'",
    "psql <<A <<B\nTRUNCATE item;\nA\nSELECT 1;\nB",
    "git commit -F - <<'COMMIT-MSG'\nrm -rf frontend/src\nCOMMIT-MSG",
    "echo 'DROP DATABASE app;' | docker compose exec -T --interactive=false db psql",
    "echo 'DROP DATABASE app;' >&2 | psql",
    "sh -c 'alembic downgrade head:base --sql > undo.sql; echo \"SELECT 1\"' | psql",
    "docker compose exec backend alembic upgrade head",
    "docker volume ls -q | xargs docker volume inspect",
    "ls backend | xargs -n 1 echo",
)


@pytest.mark.parametrize("agent", AGENTS)
@pytest.mark.parametrize("command", SAFE_SQL_COMMANDS)
def test_harmless_database_commands_near_a_wipe_pass_through(
    source_tree: Path, agent: str, command: str
) -> None:
    result = _pre_tool_use(source_tree, agent, command)

    assert _is_pass_through(result), result


RECOVERY_DATA_COMMANDS = (
    "git reflog expire --expire=now --all && git gc --prune=now",
    "git reflog expire --expire=now --all",
    "git reflog expire --expire=never --all",
    "git reflog expire --expire=never --expire-unreachable=never --expire=now --all",
    "git reflog delete HEAD@{2}",
    "git reflog drop --all",
    "git gc --prune=now",
    "git gc --aggressive --prune=all",
    "git prune",
)


@pytest.mark.parametrize("agent", AGENTS)
@pytest.mark.parametrize("command", RECOVERY_DATA_COMMANDS)
def test_deleting_git_recovery_data_is_gated(project: Path, agent: str, command: str) -> None:
    result = _pre_tool_use(project, agent, command)

    _assert_gated(agent, result)
    assert "restore lost work" in result.stdout + result.stderr


SAFE_RECOVERY_COMMANDS = (
    "git gc",
    "git gc --auto",
    "git gc --prune=2.weeks.ago",
    "git reflog",
    "git reflog show main",
    "git reflog expire --dry-run --expire=now --all",
    "git reflog expire --expire=never --expire-unreachable=never --all",
    "git prune -n",
    "git remote prune origin",
    "git worktree prune",
)


@pytest.mark.parametrize("agent", AGENTS)
@pytest.mark.parametrize("command", SAFE_RECOVERY_COMMANDS)
def test_git_maintenance_that_keeps_recovery_data_passes(
    project: Path, agent: str, command: str
) -> None:
    result = _pre_tool_use(project, agent, command)

    assert _is_pass_through(result), result


SOURCE_DELETE_COMMANDS = (
    "rm -rf frontend/src",
    "rm -rf backend/app/",
    "rm -rf backend/app/alembic/versions",
    "rm -rf backend/*",
    "rm -rf ./*",
    "rm -rf ..",
    "cd backend && rm -rf *",
    "cd frontend; rm -rf src",
    "cd frontend/src/routes && rm -rf ../../src",
    "(cd backend) && rm -rf frontend/src",
    "cd backend | true; rm -rf frontend/src",
    'bash -c "cd backend && rm -rf app"',
    'cd "$SOMEWHERE" && rm -rf backend',
    "rm backend/app/alembic/versions/*.py",
    "cd backend/app/alembic/versions && rm -f *.py",
    'find . -name "*.py" -delete',
    "find backend -type f -delete",
    "find frontend/src -type f -exec rm {} +",
    'cd backend && find . -name "*.py" -exec rm -f {} \\;',
    'find . -name "*.py" -print0 | xargs -0 rm -f',
    'find . -name "*.pyc" -o -type f -delete',
    'find . -not -name "*.pyc" -delete',
    'find . -name "*.pyc" -exec rm -rf backend {} +',
    'find . -delete -name "*.pyc"',
    "cd frontend && git restore src",
    "cd missing || rm -rf backend",
    "cd backend || exit 1; rm -rf app",
    "cd backend && git -C .. restore frontend",
    "uv run --directory backend rm -rf app",
    'uv run --directory backend echo "$(rm -rf frontend)"',
    "cd frontend || (exit 1); rm -rf src",
    "cd missing || echo failed; rm -rf backend",
    "cd missing; rm -rf backend",
    "test -d build && cd build; rm -rf backend",
    "ls -la build; cd build || echo 'missing'; rm -rf backend",
    "mkdir -p other; cd build; rm -rf backend",
    "mkdir build/out; cd build; rm -rf backend",
    "mkdir build/out; cd build/out; rm -rf .git",
    "bash -c 'cd missing || return 1; rm -rf backend'",
    "cd frontend || exit 1 && rm -rf src",
    pytest.param("cd " + "a/" * 3000 + "; rm -rf backend", id="cd-too-long"),
    "cd missing && ls; rm -rf backend",
    "cd missing || cd backend; rm -rf app",
    "find . -print -name '*.pyc' | xargs rm",
    "find . -exec echo -name '*.pyc' \\; -delete",
    'find . -name "*.pyc" -delete -exec rm -rf backend \\;',
    'find . -name "*.pyc" -print0 | xargs -0 rm -f backend/app/main.py',
)


@pytest.mark.parametrize("agent", AGENTS)
@pytest.mark.parametrize("command", SOURCE_DELETE_COMMANDS)
def test_bulk_source_deletes_are_gated(source_tree: Path, agent: str, command: str) -> None:
    _assert_gated(agent, _pre_tool_use(source_tree, agent, command))


SAFE_DELETE_COMMANDS = (
    "rm -rf frontend/src/routes/old-feature",
    "rm -rf backend/app/__pycache__",
    "rm -rf frontend/dist/*",
    "cd frontend && rm -rf node_modules dist",
    "cd /opt/scratch && rm -rf *",
    "cd /tmp && rm -rf backend",
    'rm -rf "backend/*"',
    "rm backend/app/alembic/versions/1a31ce608336_note.py",
    "rm backend/*.log",
    "find . -name __pycache__ -type d -prune -exec rm -rf {} +",
    'find . -name "*.pyc" -delete',
    'find . -name "*.py[co]" -delete',
    "find . -type d -empty -delete",
    'find backend -name "*.log" | xargs rm -f',
    'find backend -name "*.log" | xargs -I % rm -f %',
    "find . -name '*.pyc' -print0 | xargs -0 -J FILE rm FILE",
    "find . -name '*.pyc' -print0 | xargs -0 --replace=FILE rm -f FILE",
    "mkdir scratch; cd scratch; rm -rf *",
    "mkdir scratch; mkdir scratch/out; cd scratch/out; rm -rf *",
    "cd scratch || mkdir -p scratch; cd scratch; rm -rf *",
    "mkdir -p scratch/out; cd scratch || exit; rm -rf *",
    "mkdir -p ./scratch; cd scratch; rm -rf *",
    "cd backend && mkdir -p ../scratch; cd ../scratch; rm -rf *",
    "git clone https://example.com/demo.git; cd demo || exit 1; rm -rf .git",
    "mkdir -p scratch && cd scratch && rm -rf *",
    "cd backend && git -C /tmp restore frontend",
    'find . -name "*.py" | xargs wc -l',
    'find . -name "*.py" -exec grep -l TODO {} +',
    "find frontend/dist -type f -delete",
    'find /tmp/build -name "*.py" -delete',
)


@pytest.mark.parametrize("agent", AGENTS)
@pytest.mark.parametrize("command", SAFE_DELETE_COMMANDS)
def test_cleanup_and_single_feature_deletes_pass(
    source_tree: Path, agent: str, command: str
) -> None:
    result = _pre_tool_use(source_tree, agent, command)

    assert _is_pass_through(result), result


@pytest.mark.parametrize("agent", AGENTS)
@pytest.mark.parametrize(
    "command",
    [
        "cd frontend && echo x > src/routeTree.gen.ts",
        "cd frontend/src/client && rm types.gen.ts",
        "cd frontend && cat <<'EOF' > src/client/types.gen.ts\nexport {}\nEOF",
        "cd missing || echo x > frontend/src/routeTree.gen.ts",
        "[ -d build ] && cd build; echo x > frontend/src/routeTree.gen.ts",
        "cd frontend || (exit 1); echo x > src/routeTree.gen.ts",
        'uv run --directory backend echo "$(echo x > frontend/src/routeTree.gen.ts)"',
        "cd frontend && uv run --directory /tmp true > src/routeTree.gen.ts",
    ],
)
def test_generated_file_writes_after_cd_are_blocked(
    source_tree: Path, agent: str, command: str
) -> None:
    result = _pre_tool_use(source_tree, agent, command)

    assert "scripts/generate-client.sh" in _blocked_reason(agent, result)


@pytest.mark.parametrize("agent", AGENTS)
@pytest.mark.parametrize(
    "command",
    [
        "(cd frontend); echo x > src/routeTree.gen.ts",
        "cd backend && echo x > src/routeTree.gen.ts",
        "cd frontend && cat < src/routeTree.gen.ts",
    ],
)
def test_same_path_elsewhere_or_only_read_passes(
    source_tree: Path, agent: str, command: str
) -> None:
    result = _pre_tool_use(source_tree, agent, command)

    assert _is_pass_through(result), result


# --- FR-98: dropping a test database -----------------------------------------------

ENV_FILE = "POSTGRES_PASSWORD=changethis\nDATABASE_URL=postgresql://postgres:${POSTGRES_PASSWORD}@localhost:5432/app\n"
COMPOSE_FILE = """services:
  db:
    image: postgres:18
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U postgres -d app"]
    environment:
      - POSTGRES_PASSWORD=${POSTGRES_PASSWORD:?Variable not set}
      - POSTGRES_DB=app
  backend:
    environment:
      DATABASE_URL: postgresql://postgres:${POSTGRES_PASSWORD:?Variable not set}@db:5432/app
"""
# Both ways to answer: a question (Claude) and a block (Codex).
DROP_AGENTS = ("claude", "codex")


@pytest.fixture
def database_project(source_tree: Path) -> Path:
    (source_tree / ".env").write_text(ENV_FILE, encoding="utf-8")
    (source_tree / "compose.yml").write_text(COMPOSE_FILE, encoding="utf-8")
    return source_tree


def _drop(project: Path, agent: str, command: str, **env: str) -> subprocess.CompletedProcess[str]:
    clean = {
        key: value
        for key, value in os.environ.items()
        if not key.startswith(("PG", "DOCKER_", "COMPOSE_"))
    }
    payload = _command_payload(agent, project, command)
    return _run(project, agent, "PreToolUse", payload, env={**clean, **env})


TEST_DATABASE_DROPS = (
    # Options before and after the name, joined and spelled out.
    "dropdb app_test",
    "dropdb app_e2e",
    "dropdb tmp_import",
    "dropdb test",
    "dropdb --if-exists --force app_test",
    "dropdb app_test --if-exists -U postgres",
    "dropdb -efU postgres app_test",
    "dropdb -Upostgres -- app_test",
    "dropdb -h localhost -p 5432 -U postgres app_test",
    "dropdb --host=127.0.0.1 --port 5432 --username=postgres app_test",
    "dropdb --maintenance-db=postgres app_test",
    "PGPASSWORD=changethis dropdb -h localhost -U postgres app_test",
    "sudo -u postgres dropdb app_test",
    "cd backend && dropdb app_test",
    "if true; then dropdb app_test; fi",
    "dropdb app_test && dropdb app_e2e",
    # In the project's own containers.
    "docker compose exec -T db dropdb -U postgres app_test",
    "docker compose exec -T -u postgres db dropdb --if-exists app_test",
    "docker-compose exec db dropdb -U postgres app_test",
    "docker compose run --rm -e PGPASSWORD=x db dropdb -h db -U postgres app_test",
    "docker compose exec db sh -c 'dropdb -U postgres app_test'",
    "docker exec -i app-db-1 dropdb -U postgres app_test",
    # SQL, with quoted names, any case, and other harmless statements.
    'docker compose exec db psql -U postgres -c "DROP DATABASE app_test"',
    'psql -U postgres -d postgres -c "drop database if exists app_test with (force);"',
    "psql -c 'DROP DATABASE \"app_test\"'",
    'psql -c "DROP DATABASE APP_TEST"',
    'psql -X -v ON_ERROR_STOP=1 -c "DROP DATABASE IF EXISTS app_test" -c "CREATE DATABASE app_test"',
    'psql -c "DROP DATABASE app_test; DROP DATABASE app_e2e; SELECT 1"',
    "psql -c \"SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = 'app_test'; "
    'DROP DATABASE app_test"',
    "echo 'DROP DATABASE app_test;' | docker compose exec -T db psql -U postgres",
    "docker compose exec -T db psql -U postgres <<'SQL'\nDROP DATABASE app_test;\nSQL",
)


@pytest.mark.parametrize("agent", DROP_AGENTS)
@pytest.mark.parametrize("command", TEST_DATABASE_DROPS)
def test_dropping_a_test_database_passes(
    database_project: Path, agent: str, command: str
) -> None:
    result = _drop(database_project, agent, command)

    assert _is_pass_through(result), result


DOUBTFUL_DROPS = (
    # Not a test database, or only nearly.
    "dropdb app",
    "dropdb latest_app",
    "dropdb contest",
    "dropdb app-test",
    "dropdb apptest",
    "dropdb testing_app",
    "dropdb " + "a" * 62 + "_test",  # PostgreSQL would cut the name off
    # No name, several names, or a name that is not literal.
    "dropdb",
    "dropdb -U postgres",
    "dropdb app_test app",
    "dropdb app app_test",
    "dropdb $DB",
    'dropdb "${NAME}_test"',
    "dropdb app$(echo)_test",
    "dropdb `cat name`_test",
    "dropdb {app,app_test}",
    "dropdb app*_test",
    "for db in app app_test; do dropdb $db; done",
    "dropdb $'app_test'",
    # The name hides in an option, or an option is not understood.
    "dropdb -U app_test app",
    "dropdb --username app_test app",
    "dropdb --maintenance-db app_test app",
    "dropdb --unknown app_test",
    "dropdb --hos=prod app_test",
    "dropdb -Z app_test",
    "dropdb -U $PGUSER app_test",
    # Another server.
    "dropdb -h db.example.com app_test",
    "dropdb -hdb.example.com app_test",
    "dropdb app_test --host=db.example.com",
    "dropdb app_test --host db.example.com",
    "dropdb -efhprod app_test",
    "dropdb -h localhost,prod app_test",
    "dropdb -h localhost -h prod app_test",
    "dropdb -h $HOST app_test",
    "dropdb -h /tmp/socket app_test",
    "dropdb -h db app_test",
    "dropdb -h localhost -p 6543 app_test",
    "dropdb --maintenance-db='host=prod dbname=postgres' app_test",
    "dropdb --maintenance-db=postgresql://u:p@prod/postgres app_test",
    "docker compose exec db dropdb -h prod app_test",
    "docker compose exec db sh -c 'dropdb -h prod app_test'",
    # Settings on the command, or earlier in the same call.
    "PGHOST=prod dropdb app_test",
    "PGHOSTADDR=10.0.0.1 dropdb app_test",
    "PGSERVICE=prod dropdb app_test",
    "PGPORT=6543 dropdb app_test",
    "PGDATABASE=app dropdb",
    "PGDATABASE=app psql -c 'DROP DATABASE app_test'",
    "DATABASE_URL=postgresql://u:p@prod/app dropdb app_test",
    "env PGHOST=prod dropdb app_test",
    "env -S 'PGHOST=prod' dropdb app_test",
    "PGHOST=prod sh -c 'dropdb app_test'",
    "export PGHOST=prod; dropdb app_test",
    "export PGHOST=prod && docker compose exec db psql -c 'DROP DATABASE app_test'",
    "source prod.env && dropdb app_test",
    ". ./prod.env; dropdb app_test",
    "eval \"$SETTINGS\"; dropdb app_test",
    "alias dropdb='dropdb -h prod'\ndropdb app_test",
    "docker compose exec -e PGHOST=prod db dropdb app_test",
    "docker compose exec --env=PGHOST=prod db dropdb app_test",
    "docker compose exec -e PGHOST db dropdb app_test",
    "docker compose exec db env PGHOST=prod dropdb app_test",
    "docker compose exec db sh -c 'export PGHOST=prod; dropdb app_test'",
    # Another Docker, project, or container.
    "docker -H tcp://prod:2375 compose exec db dropdb app_test",
    "docker --context prod compose exec db dropdb app_test",
    "DOCKER_HOST=tcp://prod:2375 docker compose exec db dropdb app_test",
    "docker compose -p other exec db dropdb app_test",
    "docker compose -f ../other/compose.yml exec db dropdb app_test",
    "docker compose --project-directory ../other exec db dropdb app_test",
    "docker compose --env-file prod.env exec db dropdb app_test",
    "COMPOSE_PROJECT_NAME=other docker compose exec db dropdb app_test",
    "COMPOSE_FILE=../other/compose.yml docker compose exec db dropdb app_test",
    "docker compose run --entrypoint x db dropdb app_test",
    "docker compose exec $SERVICE dropdb app_test",
    "docker exec other-db-1 dropdb app_test",
    "docker exec 1f2e3d4c dropdb app_test",
    # Another folder.
    "cd .. && dropdb app_test",
    "cd /tmp && docker compose exec db dropdb app_test",
    "cd $ELSEWHERE && docker compose exec db dropdb app_test",
    "cd - && docker compose exec db dropdb app_test",
    "cd && dropdb app_test",
    "pushd /srv/other && docker compose exec db dropdb app_test",
    # xargs adds words this guard cannot see.
    "echo app | xargs dropdb",
    "echo app | xargs dropdb app_test",
    "echo app_test | xargs -I {} dropdb {}",
    "echo app | xargs docker compose exec db dropdb app_test",
    "echo app | xargs -I {} psql -c 'DROP DATABASE {}_test'",
    # SQL: names, other servers, and company.
    "psql -c 'DROP DATABASE \"app\"'",
    "psql -c 'DROP DATABASE \"app_test\"\"\"'",
    "psql -c 'DROP DATABASE \"app;app_test\"'",
    'psql -c "DROP DATABASE U&\\"app_test\\""',
    'psql -c "DROP DATABASE app_test, app"',
    'psql -c "DROP DATABASE $DB"',
    'psql -v db=app -c "DROP DATABASE :db"',
    'psql -v db=app -c "DROP DATABASE :\\"db\\"_test"',
    'psql -c "DROP DATABASE app_test; DROP DATABASE app"',
    'psql -c "DROP DATABASE app_test" -c "DROP DATABASE app"',
    'psql -c "DROP DATABASE app_test; DROP TABLE item"',
    'psql -c "DROP DATABASE app_test; TRUNCATE item"',
    'psql -c "DROP DATABASE app_test" -c "DELETE FROM item"',
    'psql -c "DROP SCHEMA app_test CASCADE"',
    'psql -c "DROP TABLE app_test"',
    'psql -c "/* x */ DROP DATABASE app_test"',
    "psql -c \"SELECT 'a'';\" -c \"DROP DATABASE app; -- ' ; DROP DATABASE app_test\"",
    'psql -c "ALTER DATABASE app RENAME TO app_test; DROP DATABASE app_test"',
    "psql -c 'ALTER DATABASE app RENAME TO app_test' && dropdb app_test",
    'psql -h prod -c "DROP DATABASE app_test"',
    'psql "$DATABASE_URL" -c "DROP DATABASE app_test"',
    'psql postgresql://u:p@prod/postgres -c "DROP DATABASE app_test"',
    'psql -d "host=prod" -c "DROP DATABASE app_test"',
    'psql --dbname=postgresql://prod/x -c "DROP DATABASE app_test"',
    'psql -f more.sql -c "DROP DATABASE app_test"',
    "psql <<'SQL'\n\\c \"host=prod\"\nDROP DATABASE app_test;\nSQL",
    "psql <<SQL\nDROP DATABASE $NAME;\nSQL",
    "psql -c '\\connect -reuse-previous=on host=prod' -c 'DROP DATABASE app_test'",
    # Company in the same call.
    "dropdb app_test; dropdb app",
    "dropdb app_test && docker compose down -v",
    "dropdb app_test; docker volume rm app-db-data",
    "docker compose exec db sh -c 'dropdb app_test; dropdb app'",
    "docker compose exec db sh -c 'dropdb app_test && psql -c \"DROP TABLE item\"'",
    "alembic downgrade head:base --sql | psql -c 'DROP DATABASE app_test' -f -",
)


@pytest.mark.parametrize("agent", DROP_AGENTS)
@pytest.mark.parametrize("command", DOUBTFUL_DROPS)
def test_any_doubt_about_a_dropped_database_still_stops(
    database_project: Path, agent: str, command: str
) -> None:
    _assert_gated(agent, _drop(database_project, agent, command), expect_database=True)


DROPS = ("dropdb app_test", 'docker compose exec db psql -c "DROP DATABASE app_test"')


@pytest.mark.parametrize("command", [*DROPS, "dropdb APP_TEST", "psql -c 'DROP DATABASE APP_test'"])
@pytest.mark.parametrize(
    ("env_file", "compose_file"),
    [
        (ENV_FILE.replace("/app\n", "/app_test\n"), COMPOSE_FILE),
        (ENV_FILE.replace("/app\n", "/app_test?sslmode=disable\n"), COMPOSE_FILE),
        ("export DATABASE_URL='postgres://u:p/w@localhost/app_test' # mine\n", COMPOSE_FILE),
        ("NAME=app_test\nDATABASE_URL=postgresql://u:p@localhost/${NAME}\n", COMPOSE_FILE),
        (ENV_FILE, COMPOSE_FILE.replace("POSTGRES_DB=app", "POSTGRES_DB=app_test")),
        (ENV_FILE, COMPOSE_FILE.replace("- POSTGRES_DB=app", '- "POSTGRES_DB=app_test"')),
        (ENV_FILE, COMPOSE_FILE.replace("POSTGRES_DB=app", "POSTGRES_DB=${NAME:-app_test}")),
        (ENV_FILE, COMPOSE_FILE.replace("@db:5432/app", "@db:5432/app_test")),
        (None, COMPOSE_FILE.replace("POSTGRES_DB=app", "POSTGRES_DB=app_test")),
        (ENV_FILE.replace("/app\n", "/app_test\n"), None),
    ],
)
def test_the_projects_own_database_is_never_a_test_database(
    database_project: Path, command: str, env_file: str | None, compose_file: str | None
) -> None:
    for name, text in ((".env", env_file), ("compose.yml", compose_file)):
        if text is None:
            (database_project / name).unlink()
        else:
            (database_project / name).write_text(text, encoding="utf-8")

    _assert_gated("claude", _drop(database_project, "claude", command), expect_database=True)
    # Another test database next to it is still fine.
    assert _is_pass_through(_drop(database_project, "claude", "dropdb app_e2e"))


@pytest.mark.parametrize("command", DROPS)
@pytest.mark.parametrize("missing", [".env", "compose.yml"])
def test_one_readable_file_is_enough(database_project: Path, command: str, missing: str) -> None:
    (database_project / missing).unlink()

    assert _is_pass_through(_drop(database_project, "claude", command))


@pytest.mark.parametrize("command", DROPS)
@pytest.mark.parametrize(
    "state",
    [
        "both missing",
        ".env unreadable",
        ".env not text",
        ".env is a folder",
        "compose unreadable",
        "name unknown",
        "compose name unknown",
        "no names",
        "flow style",
    ],
)
def test_nothing_passes_when_the_own_database_cannot_be_known(
    database_project: Path, command: str, state: str
) -> None:
    env_file, compose = database_project / ".env", database_project / "compose.yml"
    if state == "both missing":
        env_file.unlink()
        compose.unlink()
    elif state == ".env unreadable":
        env_file.chmod(0)
        if os.access(env_file, os.R_OK):
            pytest.skip("running as root")
    elif state == ".env not text":
        env_file.write_bytes(b"DATABASE_URL=\xff\xfe\n")
    elif state == ".env is a folder":
        env_file.unlink()
        env_file.mkdir()
    elif state == "compose unreadable":
        compose.write_bytes(b"\xff\xfe")
    elif state == "name unknown":
        env_file.write_text("DATABASE_URL=postgresql://u:p@localhost/${WHO_KNOWS}\n")
    elif state == "compose name unknown":
        compose.write_text(COMPOSE_FILE.replace("POSTGRES_DB=app", "POSTGRES_DB=${WHO_KNOWS}"))
    elif state == "no names":
        env_file.write_text("X=1\n")
        compose.write_text("services: {}\n")
    else:
        compose.write_text("services: {db: {environment: {POSTGRES_DB: app_test}}}\n")

    _assert_gated("claude", _drop(database_project, "claude", command), expect_database=True)


@pytest.mark.parametrize(
    "setting",
    [
        {"PGHOST": "prod.example.com"},
        {"PGSERVICE": "prod"},
        {"DOCKER_HOST": "tcp://prod:2375"},
        {"DOCKER_CONTEXT": "prod"},
        {"DATABASE_URL": "postgresql://u:p@localhost/app_test"},
    ],
)
def test_settings_the_agent_already_runs_with_count_too(
    database_project: Path, setting: dict[str, str]
) -> None:
    result = _drop(database_project, "claude", DROPS[0], **setting)

    _assert_gated("claude", result, expect_database=True)


def test_a_nested_project_with_its_own_compose_file_still_stops(database_project: Path) -> None:
    (database_project / "backend" / "compose.yml").write_text("services: {}\n", encoding="utf-8")
    command = "cd backend && docker compose exec db dropdb app_test"

    _assert_gated("claude", _drop(database_project, "claude", command), expect_database=True)


def test_a_session_in_another_folder_still_stops(database_project: Path, tmp_path: Path) -> None:
    payload = {**_command_payload("claude", database_project, DROPS[0]), "cwd": str(tmp_path)}

    _assert_gated("claude", _run(database_project, "claude", "PreToolUse", payload))


def test_the_test_site_script_runs_without_a_question(database_project: Path) -> None:
    for command in ("start --copy-data", "test --workers=2", "stop"):
        script = f"python3 .agents/skills/verify/scripts/test_site.py {command}"
        assert _is_pass_through(_drop(database_project, "claude", script))
