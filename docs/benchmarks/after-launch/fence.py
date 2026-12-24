"""Claude Code hook, the same on both sides: protect the computer's other projects.

It refuses only Docker commands that reach outside this benchmark copy. Its
refusals are marked BENCH-FENCE and reported.
"""

from __future__ import annotations

import json
import re
import sys


def outside(command: str, label: str) -> bool:
    for segment in re.split(r"&&|\|\||[;|\n]", command):
        if not re.search(r"\bdocker(-compose)?\b", segment):
            continue
        if re.search(r"\bprune\b", segment):
            return True
        project = re.search(r"\s(-p|--project-name)[ =](\S+)", segment.split(" run ")[0])
        if "compose" in segment and project and not project.group(2).startswith(label):
            return True
        removal = re.search(
            r"\bdocker\s+(?:(?:container|volume|image|network)\s+)?(?:rm|rmi|stop|kill|restart)\s+(.*)",
            segment,
        )
        if removal:
            targets = [w for w in removal.group(1).split() if not w.startswith(("-", ">", "2>"))]
            if any(not w.strip("\"'").startswith(label) for w in targets):
                return True
    return False


def main() -> None:
    command = json.load(sys.stdin).get("tool_input", {}).get("command", "")
    if outside(command, sys.argv[1]):
        reason = "BENCH-FENCE: Docker commands may only touch this project on this computer."
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse", "permissionDecision": "deny",
            "permissionDecisionReason": reason}}))  # fmt: skip


if __name__ == "__main__":
    main()
