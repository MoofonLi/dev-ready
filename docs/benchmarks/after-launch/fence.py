"""Claude Code hook, the same on both sides: a second layer behind the sandbox.

It refuses Docker commands that point outside this copy. Its refusals are marked
BENCH-FENCE. Usage: fence.py LABEL FOLDER
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import shell

REMOVALS = {"rm", "rmi", "stop", "kill", "restart"}
GLOBAL_PATHS = {"-f", "--file", "--project-directory", "--env-file"}


def own(name: str, label: str) -> bool:
    return name == label or name.startswith((f"{label}-", f"{label}_"))


def docker_refused(argv: list[str], label: str, folder: Path, cwd: Path) -> bool:
    args = argv[1:]
    while args and args[0].startswith("-"):
        if args[0].split("=")[0] in ("-H", "--host", "--context", "-c", "--config"):
            return True
        args = args[1:]
    compose = argv[0].endswith("docker-compose") or args[:1] == ["compose"]
    if compose:
        args = args[1:] if args[:1] == ["compose"] else args
        while args and args[0].startswith("-"):
            flag, _, value = args[0].partition("=")
            takes = flag in GLOBAL_PATHS | {"-p", "--project-name", "--profile", "--progress"}
            if takes and not value:
                value, args = (args[1] if len(args) > 1 else ""), args[1:]
            if flag in ("-p", "--project-name") and value != label:
                return True
            if flag in GLOBAL_PATHS and not (cwd / value).resolve().is_relative_to(folder):
                return True
            args = args[1:]
        return False
    if args[:1] and args[0] in ("container", "volume", "image", "network", "system", "builder"):
        if "prune" in args[1:2]:
            return True
        args = args[1:]
    if args[:1] and args[0] in REMOVALS:
        targets = [a for a in args[1:] if not a.startswith("-") and not re.match(r"^\d*>", a)]
        return any(not own(t, label) for t in targets)
    return False


def refused(command: str, label: str, folder: Path, cwd: Path | None = None) -> bool:
    cwd = cwd or folder
    try:
        found, _ = shell.pipelines(command)
    except ValueError:
        return "docker" in command and bool(re.search(r"prune|\brm\b|\s-H\s|--context", command))
    for stage in (stage for pipeline in found for stage in pipeline):
        if any(re.match(r"^DOCKER_(HOST|CONTEXT|CONFIG)(=|$)", w) for w in stage):
            return True
        argv = shell.words(stage)
        if not argv:
            continue
        head = argv[0].rsplit("/", 1)[-1]
        if head in ("sh", "bash", "zsh") and "-c" in argv[:-1]:
            if refused(argv[argv.index("-c") + 1], label, folder, cwd):
                return True
        elif head == "cd" and len(argv) > 1:
            cwd = (cwd / argv[1]).resolve()
        elif head in ("docker", "docker-compose") and docker_refused(argv, label, folder, cwd):
            return True
    return False


def main() -> None:
    event = json.load(sys.stdin)
    command = event.get("tool_input", {}).get("command", "")
    label, folder = sys.argv[1], Path(sys.argv[2]).resolve()
    if refused(command, label, folder, Path(event.get("cwd") or folder)):
        reason = "BENCH-FENCE: Docker commands may only touch this project on this computer."
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse", "permissionDecision": "deny",
            "permissionDecisionReason": reason}}))  # fmt: skip


if __name__ == "__main__":
    main()
