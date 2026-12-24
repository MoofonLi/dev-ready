"""Run one request on both sides: two turns each, a usage stop, and a small state file.

A side's state for a step is: not started, running, finished, paused, or invalid.
Only two clean turns make it finished.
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

FIRST_USAGE_SECONDS = 120
LIMIT = "usage limit reached"


class Gate:
    """One lock for starting and stopping, so nothing starts after a stop."""

    def __init__(self) -> None:
        self.lock = threading.RLock()
        self.reason: str | None = None
        self.running: list[subprocess.Popen[bytes]] = []
        self.halted: set[int] = set()  # killed by us, not crashed

    def start(self, command: list[str], cwd: Path, env: dict[str, str], errors: Path):
        with self.lock:
            if self.reason:
                return None
            with errors.open("ab") as stderr:
                process = subprocess.Popen(
                    command, cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                    stderr=stderr, start_new_session=True,
                )  # fmt: skip
            self.running.append(process)
            return process

    def stop(self, reason: str) -> None:
        with self.lock:
            self.reason = self.reason or reason
            for process in self.running:
                if process.poll() is None:
                    self.halted.add(process.pid)
                    terminate(process)


def terminate(process: subprocess.Popen[bytes]) -> None:
    for sig in (signal.SIGTERM, signal.SIGKILL):
        if process.poll() is not None:
            return
        try:
            os.killpg(process.pid, sig)
            process.wait(10)
        except (ProcessLookupError, subprocess.TimeoutExpired):
            continue


def problem_with(event: dict[str, Any]) -> str | None:
    """Why this event means nothing more may be sent."""
    if event.get("subtype") == "init" and event.get("apiKeySource") != "none":
        return "not a subscription login"
    if event.get("type") == "rate_limit_event":
        info = event.get("rate_limit_info")
        if (
            not isinstance(info, dict)
            or info.get("isUsingOverage") is not False
            or info.get("overageInUse")
        ):
            return "paid or unreadable usage"
        if str(info.get("overageStatus")).startswith("allowed"):
            return "the account still allows paid usage"
        if info.get("status") == "rejected":
            return LIMIT
    return None


def run_turn(gate: Gate, command: list[str], cwd: Path, env: dict[str, str], log: Path,
             seconds: float, secret: str, first_usage: float = FIRST_USAGE_SECONDS) -> dict[str, Any]:  # fmt: skip
    """One Claude process. `ending` is "clean", "paused", "invalid", or "not sent"."""
    started = time.monotonic()
    process = gate.start(command, cwd, env, log.with_suffix(".stderr"))
    if process is None:
        return {"ending": "not sent", "reason": gate.reason}
    events: list[dict[str, Any]] = []
    buffer, used, timed_out, limited = b"", False, False, False
    assert process.stdout is not None
    fd = process.stdout.fileno()
    with log.open("wb") as out:
        while True:
            waited = time.monotonic() - started
            if waited > seconds:
                timed_out = True
                terminate(process)
            elif not used and waited > first_usage:
                gate.stop("no usage report in time")
            if not select.select([fd], [], [], 0.2)[0]:
                if process.poll() is None:
                    continue
                chunk = b""
            else:
                chunk = os.read(fd, 65536)
            *lines, buffer = (buffer + chunk).split(b"\n")
            if not chunk and buffer:
                lines, buffer = [buffer], b""
            for line in lines:
                if secret:
                    line = line.replace(secret.encode(), b"MASKED")
                out.write(line + b"\n")
                try:
                    event = json.loads(line)
                    assert isinstance(event, dict)
                except (ValueError, AssertionError):
                    gate.stop("a line that cannot be read")
                    continue
                events.append(event)
                used = used or event.get("type") == "rate_limit_event"
                if reason := problem_with(event):
                    limited = limited or reason == LIMIT
                    gate.stop(reason)
            out.flush()
            if not chunk:
                break
    process.wait()
    result = next((e for e in reversed(events) if e.get("type") == "result"), None)
    init = next((e for e in events if e.get("subtype") == "init"), {})
    if process.pid not in gate.halted and not (used and init) and not timed_out:
        gate.stop("no usage report")
    clean = bool(result) and result.get("subtype") == "success" and result.get("is_error") is False
    if clean and (process.returncode == 0 or process.pid in gate.halted):
        ending, reason = "clean", None
    elif limited or (process.pid in gate.halted and not result):
        ending, reason = "paused", gate.reason
    else:
        ending = "invalid"
        reason = (
            "time limit"
            if timed_out
            else f"ended {result.get('subtype') if result else 'without a result'}"
        )
    return {"ending": ending, "reason": reason, "session_id": init.get("session_id"),
            "answered": any(e.get("type") == "assistant" for e in events),
            "minutes": round((time.monotonic() - started) / 60, 1), "events": events,
            "claude_code": init.get("claude_code_version"),
            "list_price_usd": (result or {}).get("total_cost_usd"),
            "usage": (result or {}).get("usage"), "turns": (result or {}).get("num_turns")}  # fmt: skip


@dataclass
class Side:
    command: Callable[[str, str | None, float], list[str]]  # prompt, session to resume, dollars
    cwd: Path
    env: dict[str, str]
    logs: Path
    snapshot: Callable[[], Any]  # read-only look at the customer data


def load(records: Path, step: int, side: str) -> dict[str, Any]:
    path = records / "state" / f"step-{step}-{side}.json"
    if path.is_file():
        return json.loads(path.read_text())
    return {"state": "not started", "turns_done": 0, "session_id": None, "parts": []}


def save(records: Path, step: int, side: str, state: dict[str, Any]) -> None:
    path = records / "state" / f"step-{step}-{side}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state, indent=1, ensure_ascii=False))


def may_run(records: Path, step: int, sides: tuple[str, ...], resume: bool) -> None:
    """Refuse anything but the next step, or resuming the paused one."""
    now = [load(records, step, s) for s in sides]
    before = [load(records, step - 1, s)["state"] for s in sides] if step > 1 else []
    if any(state != "finished" for state in before):
        raise SystemExit(f"Step {step - 1} is not finished on both sides: {before}")
    states = [s["state"] for s in now]
    if resume:
        if "paused" not in states or {"running", "invalid"} & set(states):
            raise SystemExit(f"Step {step} is not paused: {states}")
        if any(s["state"] == "paused" and not s["session_id"] for s in now):
            raise SystemExit("A paused side has no session ID, so it cannot be resumed.")
    elif states != ["not started"] * len(sides):
        raise SystemExit(f"Step {step} was already started: {states}")


def run_side(gate: Gate, records: Path, step: int, name: str, side: Side, request: str,
             reply: str, limits: tuple[float, float], secret: str,
             first_usage: float = FIRST_USAGE_SECONDS) -> dict[str, Any]:  # fmt: skip
    """The request, then the fixed reply. Every session gets the reply."""
    state = load(records, step, name)
    if state["state"] == "finished":
        return state
    try:
        while state["turns_done"] < 2:
            turn = state["turns_done"] + 1
            in_flight = any(p["turn"] == turn and p["answered"] for p in state["parts"])
            prompt = "Continue." if in_flight else request if turn == 1 else reply
            minutes = limits[0] - sum(p["minutes"] for p in state["parts"])
            dollars = limits[1] - sum(p["list_price_usd"] or 0 for p in state["parts"])
            if minutes <= 0 or dollars < 0.01:
                state.update(state="invalid", reason="no limit left")
                break
            state["state"] = "running"
            save(records, step, name, state)
            log = side.logs / f"step-{step}-part{len(state['parts']) + 1}.jsonl"
            log.parent.mkdir(parents=True, exist_ok=True)
            got = run_turn(gate, side.command(prompt, state["session_id"], dollars), side.cwd,
                           side.env, log, minutes * 60, secret, first_usage)  # fmt: skip
            if got["ending"] == "not sent":
                state.update(
                    state="paused" if state["session_id"] else "not started", reason=got["reason"]
                )
                break
            got.pop("events")
            state["parts"].append({"turn": turn, "prompt": prompt, "log": log.name, **got})
            state["session_id"] = got["session_id"] or state["session_id"]
            if got["ending"] != "clean":
                after = "invalid"
                if got["ending"] == "paused" and state["session_id"]:
                    after = "paused"
                elif got["ending"] == "paused" and not got["answered"]:
                    after = "not started"  # stopped before the session existed; nothing was done
                state.update(state=after, reason=got["reason"])
                break
            state["turns_done"] = turn
            state["data_before_reply" if turn == 1 else "data_after_reply"] = side.snapshot()
        else:
            state.update(state="finished", reason=None)
    except Exception as error:
        state.update(state="invalid", reason=f"{type(error).__name__}: {error}")
    save(records, step, name, state)
    return state


def run_step(records: Path, step: int, resume: bool, sides: dict[str, Side], request: str,
             reply: str, limits: tuple[float, float], secret: str,
             first_usage: float = FIRST_USAGE_SECONDS) -> tuple[int, dict[str, str]]:  # fmt: skip
    """Exit code (0 both finished, 1 invalid, 2 paused) and each side's state."""
    may_run(records, step, tuple(sides), resume)
    gate = Gate()

    def one(name: str) -> dict[str, Any]:
        return run_side(gate, records, step, name, sides[name], request, reply, limits, secret,
                        first_usage)  # fmt: skip

    with ThreadPoolExecutor(len(sides)) as pool:
        try:
            states = dict(zip(sides, pool.map(one, sides)))
        except BaseException:
            gate.stop("the runner was interrupted")
            raise
    summary = {s: v["state"] for s, v in states.items()}
    values = set(summary.values())
    code = 1 if "invalid" in values else 0 if values == {"finished"} else 2
    return code, summary
