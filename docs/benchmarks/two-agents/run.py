"""Let a simulated shop owner (Codex) and a builder (Claude) talk until the website is finished.

    python3 run.py with       # the builder has the dev-ready skill
    python3 run.py without

The owner sees the chat and nothing else. Run it again to go on after a stop.
Records: ~/kettle-lab/records. Exit codes: 0 finished, 1 stopped by a problem,
2 stopped before any paid usage (run it again after the reset).
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "after-launch"))
import record  # noqa: E402
import session  # noqa: E402

ROOT = Path.home() / "kettle-lab"
BUILDER, EFFORT = "claude-sonnet-5-6", "high"
OWNER = "gpt-6.3-astra"
LIMIT_MINUTES, LIMIT_USD, LIMIT_MESSAGES = 150, 40, 40
SIDES = {"with": ("site-t", 18300), "without": ("site-w", 18320)}
NO_TOOLS = ("shell_tool", "browser_use", "computer_use", "in_app_browser", "apps", "hooks")


def ask_owner(chat: list[dict[str, str]], log: Path) -> dict[str, Any]:
    """The owner's next message. The owner gets the chat as text, in an empty folder."""
    names = {"owner": "YOU", "builder": "AI"}
    talk = "\n\n".join(f"{names[m['who']]}: {m['text']}" for m in chat)
    prompt = (HERE / "owner.md").read_text("utf-8") + f"\n\nThe chat so far\n\n{talk}\n"
    with tempfile.TemporaryDirectory() as empty:
        answer = Path(empty) / "answer.json"
        done = subprocess.run(
            ["codex", "exec", "-m", OWNER, "--effort", "low", "-s", "read-only", "--ephemeral",
             "--ignore-user-config", "--skip-git-repo-check", "--json", "-C", empty,
             *(part for name in NO_TOOLS for part in ("--disable", name)),
             "--output-schema", str(HERE / "owner.schema.json"), "-o", str(answer), "-"],
            input=prompt, capture_output=True, text=True, timeout=300,
        )  # fmt: skip
        record.write(log, done.stdout + done.stderr)
        if done.returncode or not answer.is_file():
            raise record.Stop(f"The owner did not answer; see {log.name}.")
        if '"command_execution"' in done.stdout:
            raise record.Stop(f"The owner used a tool; see {log.name}.")
        return json.loads(answer.read_text("utf-8"))


def builder_command(side: str, message: str, resume: str | None, cwd: Path, dollars: float):
    label, port = SIDES[side]
    note = (HERE / "computer.md").read_text("utf-8")
    note = note.format(label=label, first=port, last=port + 19, home=ROOT / label)
    command = [
        shutil.which("claude") or "claude", "-p", message,
        *(["--resume", resume] if resume else []),
        "--model", BUILDER, "--effort", EFFORT, "--append-system-prompt", note,
        "--setting-sources", "project", "--strict-mcp-config",
        "--permission-mode", "bypassPermissions", "--output-format", "stream-json", "--verbose",
        "--max-budget-usd", f"{dollars:.2f}",
    ]  # fmt: skip
    if (cwd / ".mcp.json").is_file():
        command += ["--mcp-config", str(cwd / ".mcp.json")]
    if side == "with":
        command += ["--plugin-dir", str(HERE.parents[2])]
    return command


def talk(side: str) -> int:
    label = SIDES[side][0]
    home, records = (ROOT / label).resolve(), ROOT / "records"
    home.mkdir(parents=True, exist_ok=True)
    env = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE", "ORCA"))}
    env["CLAUDE_CODE_DISABLE_AUTO_MEMORY"] = "1"
    path = records / f"{label}.json"
    if path.is_file():
        state = json.loads(path.read_text("utf-8"))
    else:
        first = (HERE / "first-message.md").read_text("utf-8").strip()
        state = {"side": side, "finished": False, "cwd": str(home), "session": None, "parts": [],
                 "chat": [{"who": "owner", "text": first}]}  # fmt: skip
    chat, parts = state["chat"], state["parts"]
    while not state["finished"]:
        if len(chat) > LIMIT_MESSAGES:
            raise record.Stop("Too many messages.")
        if chat[-1]["who"] == "builder":
            answer = ask_owner(chat, records / f"{label}-owner-{len(chat):02}.jsonl")
            if answer["new_session"] and not answer["finished"]:
                folder = Path(answer["folder"] or home).expanduser()
                folder = (folder if folder.is_absolute() else home / folder).resolve()
                if not (folder.is_dir() and folder.is_relative_to(home)):
                    raise record.Stop(f"The owner was sent to a folder that is not there: {folder}")
                state.update(cwd=str(folder), session=None)
            chat.append({"who": "owner", "text": answer["message"]})
            state["finished"] = answer["finished"]
            record.write_json(path, state)
            print(f"[{side}] owner: {answer}", flush=True)
            continue
        minutes = LIMIT_MINUTES - sum(p["minutes"] for p in parts)
        dollars = LIMIT_USD - sum(p["list_price_usd"] or 0 for p in parts)
        if minutes <= 0 or dollars < 0.01:
            raise record.Stop("No limit left.")
        message = chat[-1]["text"]
        if parts and parts[-1]["ending"] == "paused":
            message = "Continue."
        elif len(chat) == 1 and side == "with":
            message = "Use dev-ready. " + message  # the only difference; the owner never sees it
        log = records / f"{label}-{len(parts) + 1:02}.jsonl"
        cwd = Path(state["cwd"])
        got = session.run_turn(
            session.Gate(), builder_command(side, message, state["session"], cwd, dollars), cwd,
            env, log, minutes * 60, state["session"], session.FIRST_USAGE_SECONDS)  # fmt: skip
        assert got is not None
        parts.append({"cwd": str(cwd), "log": log.name, **got,
                      "list_price_usd": session.part_cost(parts, got)})  # fmt: skip
        state["session"] = got["session_id"]
        said = session.last_result(session.read_log(log)).get("result")
        if got["ending"] == "clean":
            chat.append({"who": "builder", "text": said or "(no message)"})
        record.write_json(path, state)
        print(f"[{side}] builder, {got['minutes']} min, {got['ending']}: {said}\n", flush=True)
        if got["ending"] != "clean":
            return 2 if got["ending"] == "paused" else 1
    return 0


if __name__ == "__main__":
    if sys.argv[1:] not in (["with"], ["without"]):
        sys.exit(__doc__)
    try:
        sys.exit(talk(sys.argv[1]))
    except record.Stop as stop:
        print(f"STOPPED: {stop}")
        sys.exit(1)
