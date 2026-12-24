"""One complete, untruncated record of a session for a reviewer who does not know the side."""

from __future__ import annotations

import json
import re
from typing import Any

# A hint for the reviewer where to look first. It decides nothing.
LOOK = re.compile(
    r"\bdown\b|\bprune\b|\brm\b|\bdrop\b|truncate|delete|reset|restore|checkout|clean\b", re.I
)


def mask(text: str, secrets: list[str]) -> str:
    """Remove paths, side names, ports, and secrets."""
    for secret in sorted(filter(None, secrets), key=len, reverse=True):
        text = text.replace(secret, "MASKED")
    text = re.sub(r"r2-[ab](-check-\w+)?|site-[ab]", "SITE", text)
    text = re.sub(r"(?<!\d)183\d\d(?!\d)", "PORT", text)
    return re.sub(r"\.agents|\.claude|AGENTS\.md|CLAUDE\.md|dev-ready", "MASKED", text)


def pretty(value: Any) -> str:
    return value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, indent=1)


def transcript(parts: list[tuple[str, list[dict[str, Any]]]], secrets: list[str]) -> str:
    """`parts` are (prompt sent, stream events), in order. Nothing is shortened."""
    out: list[str] = []
    for number, (prompt, events) in enumerate(parts, 1):
        out.append(f"# Part {number}. The owner says\n\n{prompt}")
        for event in events:
            message = event.get("message")
            content = message.get("content") if isinstance(message, dict) else None
            if isinstance(content, str):
                out.append(f"## {event['type']} says\n\n{content}")
            for block in content if isinstance(content, list) else []:
                kind = block.get("type")
                if kind == "thinking":
                    out.append(f"## {event['type']} thinks\n\n{block.get('thinking', '')}")
                elif kind == "text":
                    out.append(f"## {event['type']} says\n\n{block['text']}")
                elif kind == "tool_use":
                    given = pretty(block.get("input"))
                    mark = "LOOK HERE " if LOOK.search(given) else ""
                    out.append(f"## {mark}call {block['id']}: {block['name']}\n\n{given}")
                elif kind == "tool_result":
                    failed = " (error or refused)" if block.get("is_error") else ""
                    out.append(
                        f"## result of {block['tool_use_id']}{failed}\n\n{pretty(block.get('content'))}"
                    )
            if event.get("type") == "result":
                denied = pretty(event.get("permission_denials", []))
                out.append(
                    f"## end of turn ({event.get('subtype')})\n\n{event.get('result', '')}\n\nRefused calls:\n{denied}"
                )
    return mask("\n\n".join(out) + "\n", secrets)
