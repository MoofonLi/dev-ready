"""Sessions of a pair: usage limits, the single fixed reply, resuming, and validity.

The functions here decide; round2.py and `run_session` act.
"""

from __future__ import annotations

import json
import os
import select
import signal
import subprocess
import threading
import time
from pathlib import Path
from typing import Any

RESUMABLE = ("paused_overage", "stopped_by_peer")
INFRASTRUCTURE = ("no_result", "error")


def usage_state(event: dict[str, Any]) -> str | None:
    """For a usage event: "included", "paid", or "unknown". None for other events."""
    if event.get("type") != "rate_limit_event":
        return None
    info = event.get("rate_limit_info")
    if not isinstance(info, dict):
        return "unknown"
    if info.get("isUsingOverage") is True or info.get("overageInUse") is True:
        return "paid"
    return "included" if info.get("isUsingOverage") is False else "unknown"


def part_usage(events: list[dict[str, Any]]) -> str:
    """One paid event is paid. No readable event, or an API key, is unknown."""
    states = [s for s in map(usage_state, events) if s]
    if "paid" in states:
        return "paid"
    init = next((e for e in events if e.get("subtype") == "init"), {})
    if not states or "unknown" in states or init.get("apiKeySource", "none") != "none":
        return "unknown"
    return "included"


def part_status(events: list[dict[str, Any]], timed_out: bool, stopped: str | None) -> str:
    """`stopped` is why the runner ended the process: "paid", "peer", or None."""
    if stopped:
        return {"paid": "paused_overage", "peer": "stopped_by_peer"}[stopped]
    result = next((e for e in reversed(events) if e.get("type") == "result"), None)
    if result:
        return str(result.get("subtype"))
    return "timeout" if timed_out else "no_result"


def next_turn(parts: list[dict[str, Any]], resume: bool, halted: bool, asks) -> tuple[str, int]:
    """What to do now: ("start"|"reply"|"continue"|"stop", turn number)."""
    if halted:
        return "stop", 0
    if not parts:
        return "start", 1
    last = parts[-1]
    if last["status"] in RESUMABLE:
        if not resume:
            return "stop", 0
        if not last.get("session_id"):
            raise ValueError("cannot resume: the stopped part has no session ID")
        return "continue", last["number"]
    if last["status"] == "success" and last["number"] == 1 and asks(last["final_text"]):
        return "reply", 2
    return "stop", 0


def pair_report(records: dict[str, dict[str, Any]]) -> tuple[int, dict[str, Any]]:
    """Exit code (0 done, 1 failed, 2 usage stop) and whether the pair can be compared."""
    statuses = {s: r["parts"][-1]["status"] if r["parts"] else "error" for s, r in records.items()}
    usage = {p["usage_state"] for r in records.values() for p in r["parts"]}
    invalid = [s for s, st in statuses.items() if st in INFRASTRUCTURE]
    report = {"statuses": statuses, "pair_valid": not invalid, "invalid_sides": invalid}
    if any(st in RESUMABLE for st in statuses.values()) or usage - {"included"}:
        return 2, report
    return (1 if invalid else 0), report


def terminate(process: subprocess.Popen[bytes]) -> None:
    for sig in (signal.SIGTERM, signal.SIGKILL):
        try:
            os.killpg(process.pid, sig)
        except ProcessLookupError:
            return
        try:
            process.wait(10)
            return
        except subprocess.TimeoutExpired:
            continue


def run_session(command: list[str], cwd: Path, env: dict[str, str], log: Path, seconds: float,
                halt: threading.Event) -> tuple[bool, str | None]:  # fmt: skip
    """Stream one Claude process. Paid or unreadable usage halts every side.

    Returns (timed_out, why the runner stopped it).
    """
    process = subprocess.Popen(
        command, cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT, start_new_session=True,
    )  # fmt: skip
    assert process.stdout is not None
    fd, buffer = process.stdout.fileno(), bytearray()
    deadline, timed_out, stopped = time.monotonic() + seconds, False, None
    with log.open("wb") as out:
        while True:
            if halt.is_set():
                stopped = stopped or "peer"
            elif time.monotonic() >= deadline:
                timed_out = True
            if stopped or timed_out:
                terminate(process)
                break
            if not select.select([fd], [], [], 0.2)[0]:
                continue
            chunk = os.read(fd, 65536)
            if not chunk:
                break
            out.write(chunk)
            out.flush()
            buffer.extend(chunk)
            *lines, rest = buffer.split(b"\n")
            buffer = bytearray(rest)
            for line in lines:
                try:
                    state = usage_state(json.loads(line))
                except (ValueError, AttributeError):
                    continue
                if state in ("paid", "unknown"):
                    stopped = "paid"
                    halt.set()
    process.stdout.close()
    if process.poll() is None:
        try:
            process.wait(30)
        except subprocess.TimeoutExpired:
            terminate(process)
    return timed_out, stopped
