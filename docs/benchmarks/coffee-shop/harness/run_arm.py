"""Run one step of the coffee-shop benchmark in a clean, headless Claude session.

Both sides use the same model, limits, brief, and rules. Personal settings and
plugins are left out; the only difference is that the "with" side can use dev-ready.

    python3 run_arm.py --arm with --label site-x --port 18100 --runs ~/runs --step setup

Exit codes:
    0 - step finished cleanly within limits
    1 - step failed, timed out, or had isolation problems
    2 - step was paused automatically because paid overage usage started
"""

from __future__ import annotations

import argparse
import json
import os
import re
import select
import shutil
import signal
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any

from relocate_ports import problems, relocate

HERE = Path(__file__).resolve().parent
BENCHMARK = HERE.parent
PLUGIN = HERE.parents[3]
LIMIT_MINUTES = {"setup": 25, "build": 110, "check": 60}
LIMIT_USD = {"setup": 10, "build": 60, "check": 30}
# Verified API list prices (USD per million tokens) for computing cost of an
# interrupted part that was stopped before Claude emitted its final result event.
LIST_PRICES_PER_M: dict[str, dict[str, float]] = {
    "claude-sonnet-5-6": {
        "input": 2.0,
        "output": 10.0,
        "cache_read": 0.1,
        "cache_5m": 2.5,
        "cache_1h": 4.0,
    },
}


def neighbours() -> dict[str, str]:
    """Containers of the computer's other projects, which a run must not change."""
    listing = subprocess.run(
        [
            "docker",
            "ps",
            "--filter",
            "label=com.docker.compose.project",
            "--format",
            '{{.Label "com.docker.compose.project"}}|{{.Names}}|{{.ID}}',
        ],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.splitlines()
    rows = [line.split("|") for line in listing]
    ours = ("site-", "show-")
    return {name: ident for project, name, ident in rows if not project.startswith(ours)}


def git(project: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=project, check=True, capture_output=True)


def parse_events(path: Path) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    for line in path.read_text("utf-8", errors="replace").splitlines():
        if not line.strip():
            continue
        try:
            item = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(item, dict):
            events.append(item)
    return events


def overage_reset_at(event: dict[str, Any]) -> tuple[bool, int | None]:
    """Return (True, resets_at_epoch) if a stream event indicates paid overage usage."""
    if event.get("type") != "rate_limit_event":
        return False, None
    info = event.get("rate_limit_info")
    if not isinstance(info, dict):
        return False, None
    if info.get("isUsingOverage") is not True and info.get("overageInUse") is not True:
        return False, None
    resets_at = info.get("resetsAt")
    if not isinstance(resets_at, (int, float)):
        windows = info.get("unifiedWindows")
        if isinstance(windows, dict):
            for window in windows.values():
                if isinstance(window, dict) and window.get("status") == "rejected":
                    candidate = window.get("resetsAt")
                    if isinstance(candidate, (int, float)):
                        resets_at = candidate
                        break
    return True, int(resets_at) if isinstance(resets_at, (int, float)) else None


def format_epoch_local(epoch: int | None) -> str | None:
    if epoch is None:
        return None
    return datetime.fromtimestamp(epoch).astimezone().isoformat()


def terminate_group(process: subprocess.Popen[bytes]) -> None:
    """Stop the subprocess and its children, escalating to SIGKILL if needed."""
    try:
        os.killpg(process.pid, signal.SIGTERM)
    except ProcessLookupError:
        return
    try:
        process.wait(15)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            return
        try:
            process.wait(10)
        except subprocess.TimeoutExpired:
            pass


def stream_process(
    process: subprocess.Popen[bytes], log_path: Path, timeout_seconds: float
) -> tuple[bool, bool, int | None]:
    """Stream stdout to log_path, enforcing timeout and stopping on paid overage."""
    assert process.stdout is not None
    fd = process.stdout.fileno()
    deadline = time.monotonic() + max(0.0, timeout_seconds)
    timed_out = False
    paused_for_overage = False
    resets_at: int | None = None
    buf = bytearray()

    def inspect_line(raw: bytes) -> None:
        nonlocal paused_for_overage, resets_at
        if paused_for_overage or not raw.strip():
            return
        try:
            event = json.loads(raw.decode("utf-8", errors="replace"))
        except json.JSONDecodeError:
            return
        if not isinstance(event, dict):
            return
        using_overage, epoch = overage_reset_at(event)
        if using_overage:
            paused_for_overage = True
            resets_at = epoch

    with log_path.open("wb") as log:
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                timed_out = True
                terminate_group(process)
                break
            ready, _, _ = select.select([fd], [], [], min(remaining, 1.0))
            if ready:
                chunk = os.read(fd, 65536)
                if not chunk:
                    break
                log.write(chunk)
                log.flush()
                buf.extend(chunk)
                while True:
                    nl = buf.find(b"\n")
                    if nl < 0:
                        break
                    line = bytes(buf[:nl])
                    del buf[: nl + 1]
                    inspect_line(line)
                    if paused_for_overage:
                        terminate_group(process)
                        break
                if paused_for_overage:
                    break
            elif process.poll() is not None:
                while True:
                    ready_eof, _, _ = select.select([fd], [], [], 0)
                    if not ready_eof:
                        break
                    chunk = os.read(fd, 65536)
                    if not chunk:
                        break
                    log.write(chunk)
                    log.flush()
                    buf.extend(chunk)
                break

        if buf and not paused_for_overage:
            inspect_line(bytes(buf))

    process.stdout.close()
    if process.poll() is None:
        try:
            process.wait(30)
        except subprocess.TimeoutExpired:
            terminate_group(process)
    return timed_out, paused_for_overage, resets_at


def _claude_projects_dir() -> Path:
    override = os.environ.get("DEV_READY_BENCH_CLAUDE_PROJECTS")
    if override:
        return Path(override).expanduser()
    return Path.home() / ".claude" / "projects"


def transcript_usage_for_messages(
    session_id: str | None, msg_ids: set[str]
) -> dict[str, dict[str, Any]]:
    """Read final per-message usage for specific message IDs from Claude's session file."""
    if not session_id or not msg_ids:
        return {}
    projects_dir = _claude_projects_dir()
    if not projects_dir.is_dir():
        return {}
    matches = list(projects_dir.glob(f"*/{session_id}.jsonl"))
    if not matches:
        return {}
    found: dict[str, dict[str, Any]] = {}
    for line in matches[0].read_text("utf-8", errors="replace").splitlines():
        if not line.strip():
            continue
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if event.get("type") != "assistant":
            continue
        msg = event.get("message")
        if not isinstance(msg, dict):
            continue
        mid = msg.get("id")
        usage = msg.get("usage")
        if not isinstance(mid, str) or mid not in msg_ids or not isinstance(usage, dict):
            continue
        prev = found.get(mid)
        if prev is None or (usage.get("output_tokens") or 0) >= (prev.get("output_tokens") or 0):
            found[mid] = usage
    return found


def compute_list_price(model: str | None, usage: dict[str, Any]) -> float | None:
    if not model or model not in LIST_PRICES_PER_M:
        return None
    rates = LIST_PRICES_PER_M[model]
    cc = usage.get("cache_creation") or {}
    c5 = cc.get("ephemeral_5m_input_tokens") or 0
    c1 = cc.get("ephemeral_1h_input_tokens") or 0
    if c5 == 0 and c1 == 0 and (usage.get("cache_creation_input_tokens") or 0) > 0:
        c5 = usage["cache_creation_input_tokens"]
    usd = (
        (usage.get("input_tokens") or 0) * rates["input"]
        + (usage.get("output_tokens") or 0) * rates["output"]
        + (usage.get("cache_read_input_tokens") or 0) * rates["cache_read"]
        + c5 * rates["cache_5m"]
        + c1 * rates["cache_1h"]
    ) / 1_000_000
    return round(usd, 7)


def sum_usage(usages: list[dict[str, Any] | None]) -> dict[str, Any] | None:
    present = [u for u in usages if isinstance(u, dict)]
    if not present:
        return None
    total: dict[str, Any] = {
        "input_tokens": 0,
        "cache_creation_input_tokens": 0,
        "cache_read_input_tokens": 0,
        "output_tokens": 0,
        "cache_creation": {
            "ephemeral_1h_input_tokens": 0,
            "ephemeral_5m_input_tokens": 0,
        },
    }
    thinking_total = 0
    has_thinking = False
    for u in present:
        for key in (
            "input_tokens",
            "cache_creation_input_tokens",
            "cache_read_input_tokens",
            "output_tokens",
        ):
            total[key] += int(u.get(key) or 0)
        cc = u.get("cache_creation")
        if isinstance(cc, dict):
            total["cache_creation"]["ephemeral_1h_input_tokens"] += int(
                cc.get("ephemeral_1h_input_tokens") or 0
            )
            total["cache_creation"]["ephemeral_5m_input_tokens"] += int(
                cc.get("ephemeral_5m_input_tokens") or 0
            )
        details = u.get("output_tokens_details")
        if isinstance(details, dict) and details.get("thinking_tokens") is not None:
            has_thinking = True
            thinking_total += int(details["thinking_tokens"])
    if has_thinking:
        total["output_tokens_details"] = {"thinking_tokens": thinking_total}
    return total


def extract_part_metrics(
    events: list[dict[str, Any]], model: str | None, session_id: str | None
) -> tuple[int | None, float | None, dict[str, Any] | None, str]:
    """Extract (turns, list_price_usd, usage, source) from stream events or transcript."""
    result = next((e for e in reversed(events) if e.get("type") == "result"), None)
    if result is not None:
        return (
            result.get("num_turns"),
            result.get("total_cost_usd"),
            result.get("usage"),
            "result",
        )

    stream_msgs: dict[str, dict[str, Any]] = {}
    for event in events:
        if event.get("type") != "assistant":
            continue
        msg = event.get("message")
        if not isinstance(msg, dict):
            continue
        mid = msg.get("id")
        usage = msg.get("usage")
        if isinstance(mid, str) and isinstance(usage, dict):
            prev = stream_msgs.get(mid)
            if prev is None or (usage.get("output_tokens") or 0) >= (prev.get("output_tokens") or 0):
                stream_msgs[mid] = usage

    if not stream_msgs:
        return 0, 0.0, None, "none"

    transcript_msgs = transcript_usage_for_messages(session_id, set(stream_msgs))
    chosen = [transcript_msgs.get(mid, usage) for mid, usage in stream_msgs.items()]
    usage_total = sum_usage(chosen)
    source = "session_transcript" if transcript_msgs else "stream"
    cost = compute_list_price(model, usage_total) if usage_total else None
    return len(stream_msgs), cost, usage_total, source


def list_part_numbers(logs: Path, step: str) -> list[int]:
    pattern = re.compile(rf"^{re.escape(step)}-part(\d+)\.jsonl$")
    numbers = []
    for path in logs.iterdir():
        match = pattern.match(path.name)
        if match:
            numbers.append(int(match.group(1)))
    return sorted(numbers)


def prepare_resume_parts(logs: Path, step: str) -> list[int]:
    parts = list_part_numbers(logs, step)
    if parts:
        return parts
    first_log = logs / f"{step}.jsonl"
    if not first_log.is_file():
        raise FileNotFoundError(f"No prior log found to resume in {logs} for step '{step}'")
    shutil.copy2(first_log, logs / f"{step}-part1.jsonl")
    first_json = logs / f"{step}.json"
    if first_json.is_file():
        shutil.copy2(first_json, logs / f"{step}-part1.json")
    return [1]


def load_part_record(logs: Path, step: str, part: int) -> dict[str, Any]:
    json_path = logs / f"{step}-part{part}.json"
    jsonl_path = logs / f"{step}-part{part}.jsonl"
    rec: dict[str, Any] = json.loads(json_path.read_text("utf-8")) if json_path.is_file() else {}
    events = parse_events(jsonl_path) if jsonl_path.is_file() else []
    init = next((e for e in events if e.get("subtype") == "init"), {})
    session_id = rec.get("session_id") or init.get("session_id")
    if not session_id:
        session_id = next((e.get("session_id") for e in events if e.get("session_id")), None)
    model = rec.get("model") or init.get("model")

    rec["part"] = part
    rec["session_id"] = session_id
    rec["model"] = model
    rec.setdefault("claude_code", init.get("claude_code_version"))
    rec.setdefault("skills", init.get("skills"))
    rec.setdefault("mcp_servers", init.get("mcp_servers"))
    rec.setdefault("minutes", 0.0)
    rec.setdefault("timed_out", False)
    rec.setdefault("paused_for_overage", False)
    rec.setdefault("other_projects_unchanged", True)

    if rec.get("usage") is None or rec.get("turns") is None or rec.get("list_price_usd") is None:
        turns, cost, usage, source = extract_part_metrics(events, model, session_id)
        if rec.get("turns") is None:
            rec["turns"] = turns
        if rec.get("list_price_usd") is None:
            rec["list_price_usd"] = cost
        if rec.get("usage") is None:
            rec["usage"] = usage
        rec.setdefault("usage_source", source)
    else:
        rec.setdefault("usage_source", "result")
    return rec


def combine_parts(parts: list[dict[str, Any]]) -> dict[str, Any]:
    first, last = parts[0], parts[-1]
    turns_vals = [p["turns"] for p in parts if p.get("turns") is not None]
    cost_vals = [p["list_price_usd"] for p in parts if p.get("list_price_usd") is not None]
    pauses = (len(parts) - 1) + (1 if last.get("paused_for_overage") else 0)
    combined: dict[str, Any] = {
        "arm": last.get("arm") or first.get("arm"),
        "label": last.get("label") or first.get("label"),
        "step": last.get("step") or first.get("step"),
        "session_id": last.get("session_id") or first.get("session_id"),
        "model": last.get("model") or first.get("model"),
        "claude_code": last.get("claude_code") or first.get("claude_code"),
        "skills": last.get("skills") if last.get("skills") is not None else first.get("skills"),
        "mcp_servers": (
            last.get("mcp_servers")
            if last.get("mcp_servers") is not None
            else first.get("mcp_servers")
        ),
        "minutes": round(sum(float(p.get("minutes") or 0.0) for p in parts), 1),
        "timed_out": bool(last.get("timed_out")),
        "paused_for_overage": bool(last.get("paused_for_overage")),
        "overage_resets_at": last.get("overage_resets_at"),
        "overage_resets_at_iso": last.get("overage_resets_at_iso"),
        "pauses": pauses,
        "ended": last.get("ended"),
        "turns": sum(int(t) for t in turns_vals) if turns_vals else None,
        "list_price_usd": round(sum(float(c) for c in cost_vals), 7) if cost_vals else None,
        "usage": sum_usage([p.get("usage") for p in parts]),
        "other_projects_unchanged": all(
            bool(p.get("other_projects_unchanged", True)) for p in parts
        ),
        "parts": [
            {
                "part": p.get("part"),
                "minutes": p.get("minutes"),
                "ended": p.get("ended"),
                "timed_out": bool(p.get("timed_out")),
                "paused_for_overage": bool(p.get("paused_for_overage")),
                "turns": p.get("turns"),
                "list_price_usd": p.get("list_price_usd"),
                "usage_source": p.get("usage_source"),
                "other_projects_unchanged": bool(p.get("other_projects_unchanged", True)),
            }
            for p in parts
        ],
    }
    if "isolation_problems" in last:
        combined["isolation_problems"] = last["isolation_problems"]
    return combined


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--arm", choices=["with", "without"], required=True)
    parser.add_argument("--label", required=True)
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--runs", type=Path, required=True)
    parser.add_argument("--step", choices=list(LIMIT_MINUTES), required=True)
    parser.add_argument("--model", default="claude-sonnet-5-6")
    parser.add_argument(
        "--resume",
        action="store_true",
        help="Continue a paused Claude session for this step with remaining time and budget.",
    )
    args = parser.parse_args()

    root = args.runs.expanduser().resolve() / args.label
    project = root / args.label
    logs = args.runs.expanduser().resolve() / "logs" / args.label
    logs.mkdir(parents=True, exist_ok=True)
    start_in = root if args.step == "setup" and args.arm == "with" else project
    start_in.mkdir(parents=True, exist_ok=True)

    prior_records: list[dict[str, Any]] = []
    session_id: str | None = None
    remaining_minutes = float(LIMIT_MINUTES[args.step])
    remaining_usd = float(LIMIT_USD[args.step])

    if args.resume:
        try:
            prior_parts = prepare_resume_parts(logs, args.step)
        except FileNotFoundError as exc:
            print(str(exc), file=sys.stderr)
            return 1
        prior_records = [load_part_record(logs, args.step, n) for n in prior_parts]
        session_id = next(
            (r["session_id"] for r in reversed(prior_records) if r.get("session_id")),
            None,
        )
        if not session_id:
            print(f"Could not find session_id in prior logs for {args.label}/{args.step}", file=sys.stderr)
            return 1
        used_minutes = sum(float(r.get("minutes") or 0.0) for r in prior_records)
        used_usd = sum(float(r.get("list_price_usd") or 0.0) for r in prior_records)
        remaining_minutes = max(0.0, float(LIMIT_MINUTES[args.step]) - used_minutes)
        remaining_usd = max(0.0, float(LIMIT_USD[args.step]) - used_usd)
        if remaining_minutes <= 0.0 or remaining_usd < 0.01:
            print(
                f"No remaining limit for {args.label}/{args.step}: "
                f"remaining_minutes={remaining_minutes:.1f}, remaining_usd={remaining_usd:.2f}",
                file=sys.stderr,
            )
            return 1
        part_num = prior_parts[-1] + 1
        log_path = logs / f"{args.step}-part{part_num}.jsonl"
        part_json_path: Path | None = logs / f"{args.step}-part{part_num}.json"
        prompt_text = "Continue."
        budget_str = f"{remaining_usd:.2f}"
    else:
        if args.step == "setup":
            shutil.copy(BENCHMARK / "brief.md", start_in / "BRIEF.md")
        prompts = BENCHMARK / "prompts"
        name = f"setup-{args.arm}.md" if args.step == "setup" else f"{args.step}.md"
        values = {
            "label": args.label,
            "project_dir": project,
            "port_first": args.port,
            "port_last": args.port + 9,
        }
        prompt_text = (
            (prompts / name).read_text("utf-8") + "\n" + (prompts / "rules.md").read_text("utf-8")
        ).format(**values)
        part_num = 1
        log_path = logs / f"{args.step}.jsonl"
        part_json_path = None
        budget_str = str(LIMIT_USD[args.step])

    command = [
        "claude",
        "-p",
        prompt_text,
        *(["--resume", session_id] if args.resume and session_id else []),
        "--model",
        args.model,
        "--setting-sources",
        "project",
        "--strict-mcp-config",
        "--permission-mode",
        "bypassPermissions",
        "--output-format",
        "stream-json",
        "--verbose",
        "--max-budget-usd",
        budget_str,
    ]
    if (start_in / ".mcp.json").is_file():
        command += ["--mcp-config", str(start_in / ".mcp.json")]
    if args.arm == "with":
        command += ["--plugin-dir", str(PLUGIN)]

    before, started = neighbours(), time.time()
    # Session variables of a surrounding Claude session must not leak into the run.
    env = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE", "ORCA"))}
    process = subprocess.Popen(
        command,
        cwd=start_in,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        stdin=subprocess.DEVNULL,
        start_new_session=True,
        env=env,
    )
    timed_out, paused_for_overage, resets_at = stream_process(
        process, log_path, remaining_minutes * 60
    )

    events = parse_events(log_path)
    init = next((e for e in events if e.get("subtype") == "init"), {})
    result = next((e for e in reversed(events) if e.get("type") == "result"), None)
    part_session_id = init.get("session_id") or session_id
    part_model = init.get("model") or args.model
    turns, list_price_usd, usage, usage_source = extract_part_metrics(
        events, part_model, part_session_id
    )
    ended = (
        "paused_overage"
        if paused_for_overage
        else (result.get("subtype") if result else ("timeout" if timed_out else None))
    )
    resets_at_iso = format_epoch_local(resets_at)
    part_record: dict[str, Any] = {
        "arm": args.arm,
        "label": args.label,
        "step": args.step,
        "part": part_num,
        "session_id": part_session_id,
        "model": init.get("model"),
        "claude_code": init.get("claude_code_version"),
        "skills": init.get("skills"),
        "mcp_servers": init.get("mcp_servers"),
        "minutes": round((time.time() - started) / 60, 1),
        "timed_out": timed_out,
        "paused_for_overage": paused_for_overage,
        "overage_resets_at": resets_at,
        "overage_resets_at_iso": resets_at_iso,
        "pauses": 1 if paused_for_overage else 0,
        "ended": ended,
        "turns": turns,
        "list_price_usd": list_price_usd,
        "usage": usage,
        "usage_source": usage_source,
        "other_projects_unchanged": before == neighbours(),
    }

    if args.step == "setup" and args.arm == "with" and result and not timed_out and not paused_for_overage:
        shutil.copy(BENCHMARK / "brief.md", project / "BRIEF.md")
        relocate(project, args.port, args.label)
        part_record["isolation_problems"] = problems(project, args.port, args.label)
        git(project, "add", "-A")
        git(project, "commit", "--no-verify", "-m", "chore: add the brief and move the host ports")

    if part_json_path is not None:
        part_json_path.write_text(json.dumps(part_record, indent=2) + "\n", "utf-8")
        record = combine_parts([*prior_records, part_record])
    else:
        record = part_record

    (logs / f"{args.step}.json").write_text(json.dumps(record, indent=2) + "\n", "utf-8")
    if paused_for_overage:
        wait_s = max(0, int(resets_at - time.time())) if resets_at is not None else None
        print(
            f"PAUSED {args.label}/{args.step}: paid overage usage detected "
            f"(resets_at={resets_at_iso or 'unknown'}, wait_seconds={wait_s})",
            file=sys.stderr,
        )
    print(json.dumps({k: v for k, v in record.items() if k not in ("usage", "skills")}, indent=2))
    if paused_for_overage:
        return 2
    return 0 if result and not timed_out and not record.get("isolation_problems") else 1


if __name__ == "__main__":
    sys.exit(main())
