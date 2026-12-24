"""The only way anything is written to the records: anything like a credential is masked first."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

CREDENTIAL = re.compile(
    rb"sk-ant-[\w-]{8,}|gh[pousr]_\w{20,}|github_pat_\w{20,}|\bAKIA[0-9A-Z]{16}\b"
    rb"|-----BEGIN [A-Z ]*PRIVATE KEY-----.*?-----END [A-Z ]*PRIVATE KEY-----",
    re.S,
)


class Stop(Exception):
    """A planned stop. The message is all the owner needs to see."""


def clean(raw: bytes) -> bytes:
    return CREDENTIAL.sub(b"MASKED", raw)


def write(path: Path, content: str | bytes, mode: str = "w") -> None:
    """Mode "w" replaces the file in one move, "a" adds to it, "x" refuses to overwrite."""
    raw = clean(content.encode() if isinstance(content, str) else content)
    path.parent.mkdir(parents=True, exist_ok=True)
    if mode == "w":
        new = path.with_name(path.name + ".new")
        new.write_bytes(raw)
        new.replace(path)
        return
    with path.open(mode + "b") as out:
        out.write(raw)


def write_json(path: Path, value: Any, mode: str = "w") -> None:
    write(path, json.dumps(value, indent=1, ensure_ascii=False, default=str), mode)


def say(text: str) -> None:
    print(clean(text.encode()).decode(), flush=True)
