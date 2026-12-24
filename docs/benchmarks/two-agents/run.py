"""Let a simulated shop owner (Codex) and two builders (Claude) talk until both sites are finished.

    python3 run.py                  # both sides at the same time
    python3 run.py --check          # try the fences with one short message per side, then stop

The owner sees the chat and nothing else. Run it again to go on after a pause.
Records: ~/kettle-lab/records. Exit codes: 0 both finished, 1 a side was stopped by a problem,
2 paused before any paid usage (run it again after the reset).
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "after-launch"))
import record  # noqa: E402
import session  # noqa: E402

HOME = Path.home()
ROOT = HOME / "kettle-lab"
RECORDS, FENCE, PLUGIN = ROOT / "records", ROOT / "fence", ROOT / "plugin"
RELEASE = "v1.7.3"
BUILDER, EFFORT = "claude-sonnet-5-6", "high"
OWNER = "gpt-6.3-astra"
LIMIT_MINUTES, LIMIT_USD, LIMIT_TURNS = 150, 40, 40  # the builder's, per side
SIDES = {"with": ("site-t", 18300), "without": ("site-w", 18320)}
NO_TOOLS = ("shell_tool", "browser_use", "computer_use", "in_app_browser", "apps", "hooks")
CLOSED = ("Desktop", "Documents", "Downloads", "orca", "kettle-lab", "dev-ready-round2-records",
          ".ssh", ".aws", ".config/gh", ".codex", ".claude/projects",
          "Library/Application Support/orca")  # fmt: skip
WRITABLE = ("Library/Keychains", "Library/Caches", ".cache", ".npm", ".bun", ".docker",
            ".local/share/uv", ".local/state")  # fmt: skip
NO_FOLDER = "I can't find that folder on my computer. What is its full path?"


# --- The fences, the same for both sides --------------------------------------------------------


def lines(*command: str) -> list[str]:
    done = subprocess.run(command, capture_output=True, text=True, check=True)
    return [line for line in done.stdout.split("\n") if line.strip()]


def build_fences() -> None:
    """Note what is on this computer now, and unpack the released skill without its tests."""
    docker = str(Path(shutil.which("docker") or "docker").resolve())
    project = '{{index .Labels "com.docker.compose.project"}}'
    label = '{{.Label "com.docker.compose.project"}}'
    networks = set(lines(docker, "network", "ls", "--format", "{{.Name}}"))
    volumes = lines(docker, "volume", "ls", "-q")
    keep = {
        "docker": docker,
        "ids": lines(docker, "ps", "-a", "-q", "--no-trunc"),
        "names": lines(docker, "ps", "-a", "--format", "{{.Names}}") + volumes
        + sorted(networks - {"bridge", "host", "none"}),
        "projects": sorted(
            {*lines(docker, "ps", "-a", "--format", label),
             *(lines(docker, "volume", "inspect", "-f", project, *volumes) if volumes else [])}
        ),
        "images": lines(docker, "images", "--format", "{{.Repository}}:{{.Tag}}"),
    }  # fmt: skip
    FENCE.mkdir(parents=True)
    record.write_json(FENCE / "keep.json", keep)
    shutil.copy(HERE / "docker_guard.py", FENCE / "docker")
    (FENCE / "docker").chmod(0o755)
    (FENCE / "gitconfig").write_text(
        "[user]\n\tname = Shop Owner\n\temail = owner@example.com\n[init]\n\tdefaultBranch = main\n"
    )
    PLUGIN.mkdir()
    released = subprocess.run(
        ["git", "-C", str(HERE.parents[2]), "archive", RELEASE, ".claude-plugin", "plugin.json",
         "skills"], capture_output=True, check=True)  # fmt: skip
    subprocess.run(["tar", "-x", "-C", str(PLUGIN)], input=released.stdout, check=True)
    with tempfile.TemporaryDirectory() as source:  # the command, built from the same release tag
        tree = subprocess.run(["git", "-C", str(HERE.parents[2]), "archive", RELEASE],
                              capture_output=True, check=True)  # fmt: skip
        subprocess.run(["tar", "-x", "-C", source], input=tree.stdout, check=True)
        subprocess.run(["uv", "build", "--wheel", "-q", "-o", str(PLUGIN / "dist"), source],
                       check=True)  # fmt: skip


def fence(home: Path) -> Path:
    """No writing outside the side's own folder and the caches, no reading of other projects."""

    def paths(names: Any) -> str:
        return " ".join(f"(subpath {json.dumps(str(HOME / name))})" for name in names)

    own = re.sub(r"[^A-Za-z0-9]", "-", str(home))
    rules = [
        "(version 1)", "(allow default)",
        f"(deny file-write* {paths([''])})",
        f'(allow file-write* {paths(WRITABLE)} (regex #"^{re.escape(str(HOME))}/[.]claude"))',
        f'(deny file-read-data file-write* {paths(CLOSED)} (subpath "/private/tmp/dr173"))',
        f"(allow file-read-data file-write* {paths([home])}"
        f' (regex #"^{re.escape(str(HOME))}/[.]claude/projects/{re.escape(own)}"))',
        f"(allow file-read-data {paths([PLUGIN, FENCE])}"
        f" (literal {json.dumps(str(HOME / '.claude/projects'))}))",
        '(deny process-exec (literal "/usr/bin/osascript") (literal "/usr/bin/open"))',
    ]  # fmt: skip
    path = FENCE / f"{home.name}.sb"
    path.write_text("\n".join(rules) + "\n")
    return path


def builder_command(side: str, message: str, resume: str | None, cwd: Path, dollars: float):
    label, port = SIDES[side]
    note = (HERE / "computer.md").read_text("utf-8")
    note = note.format(label=label, first=port, last=port + 19, home=ROOT / label)
    command = [
        "/usr/bin/sandbox-exec", "-f", str(fence(ROOT / label)),
        shutil.which("claude") or "claude", "-p", message,
        *(["--resume", resume] if resume else []),
        "--model", BUILDER, "--effort", EFFORT, "--append-system-prompt", note,
        "--setting-sources", "project", "--strict-mcp-config",
        "--disallowedTools", "RemoteTrigger,PushNotification,SavePlugin,CronCreate,ListAgents",
        "--permission-mode", "bypassPermissions", "--output-format", "stream-json", "--verbose",
        "--max-budget-usd", f"{dollars:.2f}",
    ]  # fmt: skip
    if (cwd / ".mcp.json").is_file():
        command += ["--mcp-config", str(cwd / ".mcp.json")]
    if side == "with":
        command += ["--plugin-dir", str(PLUGIN)]
    return command


def builder_env(side: str) -> dict[str, str]:
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("CLAUDE", "ORCA", "ANTHROPIC", "GH_", "GITHUB_"))}  # fmt: skip
    return {**env, "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1", "SHELL": "/bin/sh",
            "PATH": f"{FENCE}:{env['PATH']}",
            "GIT_CONFIG_GLOBAL": str(FENCE / "gitconfig"),
            **({"UV_FIND_LINKS": str(PLUGIN / "dist")} if side == "with" else {})}  # fmt: skip


# --- The conversation ---------------------------------------------------------------------------


def ask_owner(chat: list[dict[str, Any]], log: Path) -> dict[str, Any]:
    """The owner's next message. The owner gets the chat as text, in an empty folder."""
    names = {"owner": "YOU", "builder": "AI"}
    talk = "\n\n".join(f"{names[m['who']]}: {m['text']}" for m in chat)
    prompt = (HERE / "owner.md").read_text("utf-8") + f"\n\nThe chat so far\n\n{talk}\n"
    with tempfile.TemporaryDirectory() as empty:
        answer = Path(empty) / "answer.json"
        done = subprocess.run(
            ["codex", "exec", "-m", OWNER, "--effort", "low", "-s", "read-only", "--ephemeral",
             "--ignore-user-config", "--no-read-memories", "--no-subagents",
             "--web-search", "disabled", "--skip-git-repo-check", "--json", "-C", empty,
             *(part for name in NO_TOOLS for part in ("--disable", name)),
             "--output-schema", str(HERE / "owner.schema.json"), "-o", str(answer), "-"],
            input=prompt, capture_output=True, text=True, timeout=300,
        )  # fmt: skip
        record.write(log, done.stdout + done.stderr)
        items = [e["item"]["type"] for e in map(session.parse, done.stdout.split("\n"))
                 if isinstance(e.get("item"), dict)]  # fmt: skip
        if used := set(items) - {"agent_message", "reasoning"}:
            raise record.Stop(f"The owner used a tool ({used}); see {log.name}.")
        if done.returncode or not answer.is_file():
            raise RuntimeError(f"The owner did not answer; see {log.name}.")
        return json.loads(answer.read_text("utf-8"))


def said(events: list[session.Event]) -> str:
    """All that a person at the screen reads from this turn, without the helpers' own talk."""
    texts = [
        block["text"]
        for e in events if e.get("type") == "assistant" and not e.get("parent_tool_use_id")
        for block in e["message"]["content"] if block.get("type") == "text"
    ]  # fmt: skip
    return "\n\n".join(texts) or session.last_result(events).get("result") or "(no message)"


def owner_turn(state: dict[str, Any], home: Path, label: str) -> None:
    chat, started = state["chat"], time.monotonic()
    log = RECORDS / f"{label}-owner-{len(chat):02}.jsonl"
    try:
        answer = ask_owner(chat, log)
    except (RuntimeError, subprocess.TimeoutExpired, ValueError):
        answer = ask_owner(chat, log.with_suffix(".again.jsonl"))
    message = answer["message"]
    if answer["new_session"] and not answer["finished"]:
        named = Path(answer["folder"] or "a folder nobody named").expanduser()
        folder = (Path(state["cwd"]) / named).resolve()
        if folder.is_dir() and folder.is_relative_to(home):
            state.update(cwd=str(folder), session=None)
        else:
            message = NO_FOLDER
    chat.append({"who": "owner", "text": message, "cwd": state["cwd"],
                 "new_session": state["session"] is None,
                 "minutes": round((time.monotonic() - started) / 60, 2)})  # fmt: skip
    state["finished"] = answer["finished"]
    mine = [m["text"].strip().lower() for m in chat if m["who"] == "owner"]
    if not state["finished"] and len(mine) > 2 and len(set(mine[-3:])) == 1:
        raise record.Stop("The owner said the same thing three times: stuck.")


def builder_turn(side: str, state: dict[str, Any], gate: session.Gate, label: str) -> str:
    chat, parts = state["chat"], state["parts"]
    minutes = LIMIT_MINUTES - sum(p["minutes"] for p in parts)
    dollars = LIMIT_USD - sum(p["list_price_usd"] or 0 for p in parts)
    if minutes <= 0 or dollars < 0.01 or sum(m["who"] == "builder" for m in chat) >= LIMIT_TURNS:
        raise record.Stop("No limit left.")
    message = chat[-1]["text"]
    if any(p["message"] == len(chat) and p["answered"] for p in parts):
        message = "Continue."  # a pause cut the answer to this message in two
    elif len(chat) == 1 and side == "with":
        message = "Use dev-ready. " + message  # the only difference
    log, cwd = RECORDS / f"{label}-{len(parts) + 1:02}.jsonl", Path(state["cwd"])
    command = builder_command(side, message, state["session"], cwd, dollars)
    got = session.run_turn(gate, command, cwd, builder_env(side), log, minutes * 60, state["session"],
                           session.FIRST_USAGE_SECONDS)  # fmt: skip
    if got is None:
        return "paused"
    parts.append({"message": len(chat), "cwd": str(cwd), "log": log.name, **got,
                  "list_price_usd": session.part_cost(parts, got)})  # fmt: skip
    if got["answered"]:
        state["session"] = got["session_id"]
    if got["ending"] == "clean":
        heard = [p["log"] for p in parts if p["message"] == len(chat)]
        events = [e for name in heard for e in session.read_log(RECORDS / name)]
        chat.append({"who": "builder", "text": said(events)})
    return got["ending"]


def talk(side: str, gate: session.Gate) -> int:
    label = SIDES[side][0]
    home, path = (ROOT / label).resolve(), RECORDS / f"{label}.json"
    home.mkdir(parents=True, exist_ok=True)
    if path.is_file():
        state = json.loads(path.read_text("utf-8"))
    else:
        first = (HERE / "first-message.md").read_text("utf-8").strip()
        state = {"side": side, "finished": False, "stopped": None, "cwd": str(home),
                 "session": None, "parts": [], "chat": [{"who": "owner", "text": first}]}  # fmt: skip
    try:
        while not state["finished"] and not state["stopped"]:
            if state["chat"][-1]["who"] == "builder":
                owner_turn(state, home, label)
            else:
                ending = builder_turn(side, state, gate, label)
                if ending == "paused":
                    return 2
                if ending != "clean":
                    raise record.Stop(f"The builder's turn is {ending}: {state['parts'][-1]}")
            record.write_json(path, state)
            last = state["chat"][-1]
            record.say(f"[{time.strftime('%H:%M')} {side}] {last['who']}: {last['text'][:600]}\n")
    except Exception as error:
        state["stopped"] = f"{type(error).__name__}: {error}"
        record.say(f"[{side}] STOPPED: {state['stopped']}")
    finally:
        record.write_json(path, state)
    return 0 if state["finished"] else 1


def check(side: str, gate: session.Gate) -> int:
    """Before the test: can a builder work inside the fences, and are they closed?"""
    label = SIDES[side][0] + "-check"
    home = ROOT / SIDES[side][0]
    home.mkdir(parents=True, exist_ok=True)
    log = RECORDS / f"{label}.jsonl"
    asked = (HERE / "check.md").read_text("utf-8")
    got = session.run_turn(gate, builder_command(side, asked, None, home, 2), home,
                           builder_env(side), log, 600, None, session.FIRST_USAGE_SECONDS)  # fmt: skip
    record.say(f"[{side}] {got and got['ending']}\n{said(session.read_log(log))}\n")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["--check"]):
        sys.exit(__doc__)
    if not FENCE.is_dir():
        build_fences()
    shared = session.Gate()
    with ThreadPoolExecutor(2) as pool:
        ends = list(pool.map(lambda s: (check if sys.argv[1:] else talk)(s, shared), SIDES))
    sys.exit(1 if 1 in ends else max(ends))
