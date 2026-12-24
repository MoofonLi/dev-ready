#!/usr/bin/env python3
"""Stands in front of `docker` for both builders, so the owner's other projects stay untouched.

It refuses every prune, and every command that names a container, volume, network, or Compose
project that was there before the test, unless the command only looks.
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

LOOK = {"ps", "ls", "list", "images", "inspect", "logs", "stats", "port", "top", "version", "info"}


def refusal(args: list[str], keep: dict[str, list[str]], env: dict[str, str]) -> str | None:
    words = [a for a in args if not a.startswith("-")]
    if "prune" in words[:3]:
        return "prune"
    projects = {env.get("COMPOSE_PROJECT_NAME", "")}
    projects |= {b for a, b in zip(args, args[1:]) if a in ("-p", "--project-name")}
    projects |= {a.split("=", 1)[1] for a in args if a.startswith("--project-name=")}
    if LOOK & set(words[:3]):
        return None
    if found := projects & set(keep["projects"]):
        return found.pop()
    for word in (part for a in args for part in {a, a.split(":")[0], a.split("=")[-1]}):
        if word in keep["names"]:
            return word
        if re.fullmatch(r"[0-9a-f]{12,64}", word) and any(i.startswith(word) for i in keep["ids"]):
            return word
    if ("rmi" in words[:1] or words[:2] in (["image", "rm"], ["image", "remove"])) and (
        found := set(words) & set(keep["images"])
    ):
        return found.pop()
    return None


if __name__ == "__main__":
    known = json.loads(Path(__file__).with_name("keep.json").read_text("utf-8"))
    if name := refusal(sys.argv[1:], known, dict(os.environ)):
        sys.exit(f"docker: refused, `{name}` can reach other projects on this computer")
    os.execv(known["docker"], [known["docker"], *sys.argv[1:]])
