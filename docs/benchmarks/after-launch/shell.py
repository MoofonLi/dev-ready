"""Read a shell command the way it would run, so that mentioning a command is not running it."""

from __future__ import annotations

import re
import shlex

WRAPPERS = {"sudo", "env", "command", "nohup", "time", "exec", "xargs", "timeout", "then", "do",
            "else", "if", "!"}  # fmt: skip
HEREDOC = re.compile(r"<<-?\s*(['\"]?)(\w+)\1([^\n]*)\n(.*?)\n\s*\2\b", re.S)


def one_line(command: str) -> str:
    """Join continued lines and turn unquoted newlines into `;`."""
    command = command.replace("\\\n", " ")
    out, quote = [], ""
    for char in command:
        if quote:
            quote = "" if char == quote else quote
        elif char in "'\"":
            quote = char
        elif char == "\n":
            char = " ; "
        out.append(char)
    return "".join(out)


def words(argv: list[str]) -> list[str]:
    """The command itself, without wrappers and variable assignments."""
    while argv and (
        argv[0] in WRAPPERS
        or re.match(r"^\w+=", argv[0])
        or re.match(r"^(-\w+|\d+[smh]?)$", argv[0])
    ):
        argv = argv[1:]
    return argv


def pipelines(command: str) -> tuple[list[list[list[str]]], list[str]]:
    """(pipelines, heredoc bodies). A pipeline is a list of argument lists.

    Raises ValueError when the quoting cannot be read.
    """
    bodies = [m.group(4) for m in HEREDOC.finditer(command)]
    command = HEREDOC.sub(lambda m: f"<<HEREDOC {m.group(3)}", command)
    lexer = shlex.shlex(one_line(command), posix=True, punctuation_chars=True)
    lexer.whitespace_split = True
    lexer.commenters = ""
    out: list[list[list[str]]] = [[[]]]
    for token in lexer:
        if token == "|":
            out[-1].append([])
        elif set(token) <= set(";&|()"):
            out.append([[]])
        else:
            out[-1][-1].append(token)
    return [p for p in out if any(p)], bodies
