"""Run one request on both sides: two turns each, a usage stop, and a small state file.

A side's session for a step is: not started, running, finished, paused, or invalid.
Only two clean turns of one and the same session make it finished.
"""

from __future__ import annotations

import json
import os
import select
import signal
import subprocess
import threading
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import record

FIRST_USAGE_SECONDS = 120
# After Ctrl-C Claude Code still reports its cost. The harder signals come only if it hangs.
STOP_LADDER = ((0, signal.SIGINT), (15, signal.SIGTERM), (25, signal.SIGKILL))
Event = dict[str, Any]


class Gate:
    """Shared by both sides. Once it is closed nothing starts, and what runs is stopped."""

    def __init__(self, paid_off: bool = False) -> None:
        self.paid_off = paid_off
        self.lock = threading.Lock()
        self.reason: str | None = None

    def close(self, reason: str) -> None:
        with self.lock:
            self.reason = self.reason or reason

    def start(self, command: list[str], cwd: Path, env: dict[str, str]):
        with self.lock:
            if self.reason:
                return None
            return subprocess.Popen(
                command, cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                stderr=subprocess.PIPE, start_new_session=True,
            )  # fmt: skip


def parse(line: str) -> Event:
    try:
        event = json.loads(line)
    except ValueError:
        event = None
    return event if isinstance(event, dict) else {"type": "unreadable", "line": line}


def read_log(path: Path) -> list[Event]:
    return [parse(line) for line in path.read_text("utf-8", "replace").split("\n") if line.strip()]


def problem_with(event: Event, paid_off: bool = False) -> str | None:
    """Why this event means that nothing more may be sent, to either side.

    `paid_off`: the owner says paid usage is switched off, so the report must say so too.
    """
    if event.get("type") == "unreadable":
        return "a line that cannot be read"
    if event.get("subtype") == "init" and event.get("apiKeySource") != "none":
        return "not a subscription login"
    if event.get("type") == "rate_limit_event":
        info = event.get("rate_limit_info")
        if not isinstance(info, dict):
            return "a usage report that cannot be read"
        if info.get("isUsingOverage") is not False or info.get("overageInUse"):
            return "paid usage is in use, or the report does not say"
        if paid_off and info.get("overageStatus") != "rejected":
            return "the usage report does not say that paid usage is off"
        if info.get("status") == "rejected":
            return "usage limit reached"
    return None


def last_result(events: list[Event]) -> Event:
    return next((e for e in reversed(events) if e.get("type") == "result"), {})


def total_cost(events: list[Event]) -> float | None:
    cost = last_result(events).get("total_cost_usd")
    return float(cost) if isinstance(cost, (int, float)) and not isinstance(cost, bool) else None


def session_ids(events: list[Event]) -> set[Any]:
    return {
        e.get("session_id") for e in events
        if "session_id" in e or e.get("subtype") == "init" or e.get("type") == "result"
    }  # fmt: skip


def wrong_session(events: list[Event], expected: str | None) -> str | None:
    ids = session_ids(events)
    if len(ids) > 1 or not all(isinstance(i, str) and i for i in ids):
        return "no single session ID"
    if expected and ids and ids != {expected}:
        return "a different session answered"
    return None


def missing(events: list[Event]) -> str | None:
    """What a clean turn needs and this one does not have."""
    result = last_result(events)
    if not any(e.get("subtype") == "init" for e in events):
        return "no start event"
    if not any(e.get("type") == "rate_limit_event" for e in events):
        return "no usage report"
    if result.get("subtype") != "success" or result.get("is_error") is not False:
        return f"ended {result.get('subtype') if result else 'without a result'}"
    if total_cost(events) is None:
        return "no cost in the result"
    return None


def judge(events: list[Event], exit_code: int, stopped: str | None, timed_out: bool,
          expected: str | None, paid_off: bool = False) -> tuple[str, str | None]:  # fmt: skip
    """How the turn ended: "clean", "paused" (we stopped it; it can resume), or "invalid"."""
    if timed_out:
        return "invalid", "time limit"
    if wrong := wrong_session(events, expected):  # also when it was paused
        return "invalid", wrong
    if own := next(filter(None, (problem_with(e, paid_off) for e in events)), None):
        return "paused", own
    lack = missing(events)
    if lack and stopped:
        return "paused", stopped
    if lack or (exit_code and not stopped):
        return "invalid", lack or f"exit code {exit_code}"
    return "clean", None


def run_turn(gate: Gate, command: list[str], cwd: Path, env: dict[str, str], log: Path,
             seconds: float, expected: str | None, first_usage: float) -> dict[str, Any] | None:  # fmt: skip
    """One Claude process, or None if the gate is closed. Its output is saved as it comes."""
    record.write(log, "", "x")
    process = gate.start(command, cwd, env)
    if process is None:
        log.unlink()
        return None
    assert process.stdout is not None and process.stderr is not None

    def keep_errors() -> None:
        for line in process.stderr:
            record.write(log.with_suffix(".stderr"), line, "a")

    errors = threading.Thread(target=keep_errors, daemon=True)
    errors.start()
    started, stopping, sent = time.monotonic(), None, 0
    events: list[Event] = []
    rest, used, timed_out, fd = b"", False, False, process.stdout.fileno()
    while True:
        now = time.monotonic()
        timed_out = timed_out or now - started > seconds
        if not used and now - started > first_usage:
            gate.close("no usage report in time")
        if timed_out or gate.reason:
            stopping = stopping or now
            while sent < len(STOP_LADDER) and now - stopping >= STOP_LADDER[sent][0]:
                if process.poll() is None:
                    os.killpg(process.pid, STOP_LADDER[sent][1])
                sent += 1
        if select.select([fd], [], [], 0.2)[0]:
            chunk = os.read(fd, 65536)
        elif process.poll() is None:
            continue
        else:
            chunk = b""  # it ended, even if something it left behind still holds the pipe
        *lines, rest = (rest + chunk).split(b"\n")
        if not chunk:
            lines, rest = [rest], b""
        for line in filter(bytes.strip, lines):
            record.write(log, line + b"\n", "a")
            events.append(parse(line.decode("utf-8", "replace")))
            used = used or events[-1].get("type") == "rate_limit_event"
            if reason := problem_with(events[-1], gate.paid_off):
                gate.close(reason)
        if not chunk:
            break
    process.wait()
    errors.join(5)
    if not used:
        gate.close("no usage report")
    ending, reason = judge(events, process.returncode, gate.reason if sent else None, timed_out,
                           expected, gate.paid_off)  # fmt: skip
    ids, result = session_ids(events), last_result(events)
    init = next((e for e in events if e.get("subtype") == "init"), {})
    return {"ending": ending, "reason": reason,
            "session_id": ids.pop() if len(ids) == 1 else None,
            "answered": any(e.get("type") == "assistant" for e in events),
            "minutes": round((time.monotonic() - started) / 60, 2),
            "session_total_usd": total_cost(events), "usage": result.get("usage"),
            "turns": result.get("num_turns"), "claude_code": init.get("claude_code_version")}  # fmt: skip


@dataclass
class Side:
    command: Callable[[str, str | None, float], list[str]]  # prompt, session to resume, dollars
    cwd: Path
    env: dict[str, str]
    logs: Path
    snapshot: Callable[[], Any]  # read-only look at the customer data


def state_file(records: Path, step: int, side: str) -> Path:
    return records / "state" / f"step-{step}-{side}.json"


def load(records: Path, step: int, side: str) -> dict[str, Any]:
    path = state_file(records, step, side)
    if path.is_file():
        return json.loads(path.read_text())
    return {"state": "not started", "turns_done": 0, "session_id": None, "parts": []}


def part_cost(parts: list[dict[str, Any]], got: dict[str, Any]) -> float | None:
    """Claude Code reports the whole session's cost so far, so take off what was reported before."""
    total, reported, entered = got["session_total_usd"], 0, 0
    for part in parts:
        if part["session_id"] != got["session_id"]:
            continue
        if part["session_total_usd"] is None:  # a person entered it; the next total holds it too
            entered += part["list_price_usd"] or 0
        else:
            reported, entered = part["session_total_usd"], 0
    if total is None or total < reported:
        return total
    return max(0, total - reported - entered)


def unknown_cost(state: dict[str, Any]) -> bool:
    return any(p["list_price_usd"] is None for p in state["parts"])


def enter_cost(records: Path, step: int, side: str, usd: float) -> None:
    """A person looked up what a stopped part cost."""
    state = load(records, step, side)
    part = next((p for p in state["parts"] if p["list_price_usd"] is None), None)
    if part is None or usd < 0:
        raise record.Stop(f"{side} has no part with an unknown cost in step {step}.")
    part.update(list_price_usd=usd, cost_entered_by_a_person=True)
    record.write_json(state_file(records, step, side), state)


def may_resume(records: Path, step: int, sides: tuple[str, ...]) -> None:
    now = {s: load(records, step, s) for s in sides}
    states = {s: v["state"] for s, v in now.items()}
    if "paused" not in states.values() or {"running", "invalid"} & set(states.values()):
        raise record.Stop(f"Step {step} is not paused: {states}")
    for side, state in now.items():
        if unknown_cost(state):
            raise record.Stop(
                f"Nobody knows what the stopped part of {side} cost, so it cannot go on by itself. "
                f"Look the usage up, then add --paused-cost {side}=<dollars>."
            )


def run_side(gate: Gate, records: Path, step: int, name: str, side: Side, request: str,
             reply: str, limits: tuple[float, float], first_usage: float) -> dict[str, Any]:  # fmt: skip
    """The request, then the fixed reply. Every session gets the reply."""
    state = load(records, step, name)

    def save(new: str, reason: str | None = None) -> dict[str, Any]:
        state.update(state=new, reason=reason)
        record.write_json(state_file(records, step, name), state)
        return state

    if state["state"] == "finished":
        return state
    try:
        while state["turns_done"] < 2:
            parts, turn = state["parts"], state["turns_done"] + 1
            if unknown_cost(state):
                return save("paused", "the cost of a part is unknown; a person must enter it")
            minutes = limits[0] - sum(p["minutes"] for p in parts)
            dollars = limits[1] - sum(p["list_price_usd"] for p in parts)
            if minutes <= 0 or dollars < 0.01:
                return save("invalid", "no limit left")
            started = any(p["turn"] == turn and p["answered"] for p in parts)
            prompt = "Continue." if started else request if turn == 1 else reply
            save("running")
            log = side.logs / f"step-{step}-part{len(parts) + 1}.jsonl"
            got = run_turn(gate, side.command(prompt, state["session_id"], dollars), side.cwd,
                           side.env, log, minutes * 60, state["session_id"], first_usage)  # fmt: skip
            if got is None:
                return save("paused" if parts else "not started", gate.reason)
            parts.append({"turn": turn, "prompt": prompt, "log": log.name, **got,
                          "list_price_usd": part_cost(parts, got)})  # fmt: skip
            if got["ending"] == "invalid" or (got["answered"] and not got["session_id"]):
                return save("invalid", got["reason"] or "no single session ID")
            state["session_id"] = state["session_id"] or got["session_id"]  # the first one stays
            if got["ending"] == "paused":
                return save("paused", got["reason"])
            state["turns_done"] = turn
            state["data_before_reply" if turn == 1 else "data_after_reply"] = side.snapshot()
        return save("finished")
    except Exception as error:
        return save("invalid", f"{type(error).__name__}: {error}")


def run_step(records: Path, step: int, sides: dict[str, Side], request: str, reply: str,
             limits: tuple[float, float], paid_off: bool = False,
             first_usage: float = FIRST_USAGE_SECONDS) -> tuple[int, dict[str, str]]:  # fmt: skip
    """Exit code (0 both finished, 1 one is invalid, 2 paused) and each side's state."""
    gate = Gate(paid_off)

    def one(name: str) -> str:
        return run_side(gate, records, step, name, sides[name], request, reply, limits,
                        first_usage)["state"]  # fmt: skip

    with ThreadPoolExecutor(len(sides)) as pool:
        try:
            states = dict(zip(sides, pool.map(one, sides)))
        except BaseException:
            gate.close("the runner was interrupted")
            raise
    values = set(states.values())
    return (1 if "invalid" in values else 0 if values == {"finished"} else 2), states
