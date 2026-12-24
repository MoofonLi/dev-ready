"""Send one owner message to one side's Claude session, and save everything it does.

    python3 run.py with "Use dev-ready. <the prompt>"
    python3 run.py with "<reply>"                       # goes on in the same session
    python3 run.py with "<first message>" --new DIR     # a new session in the project folder

Everything lands in ~/kettle-lab/records. Exit codes: 0 the turn ended cleanly,
1 it failed, 2 it was stopped before any paid usage (send "Continue." after the reset).
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "after-launch"))
import record  # noqa: E402
import session  # noqa: E402

ROOT = Path.home() / "kettle-lab"
MODEL, EFFORT = "claude-sonnet-5-6", "high"
LIMIT_MINUTES, LIMIT_USD = 150, 40
# The first pair is the one-prompt test, the second the three-details test.
SIDES = {"with": ("site-m", 18200), "without": ("site-k", 18220),
         "with-2": ("site-p", 18240), "without-2": ("site-r", 18260)}  # fmt: skip


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("side", choices=SIDES)
    parser.add_argument("message")
    parser.add_argument("--new", type=Path, help="start a new session in this folder")
    args = parser.parse_args()
    label, port = SIDES[args.side]
    home = ROOT / label
    home.mkdir(parents=True, exist_ok=True)
    state_path = ROOT / "records" / f"{label}.json"
    state = {"side": args.side, "label": label, "parts": []}
    if state_path.is_file():
        state = json.loads(state_path.read_text())
    parts = state["parts"]
    fresh = bool(args.new) or not parts
    cwd = (args.new or (home if not parts else Path(parts[-1]["cwd"]))).resolve()
    if not cwd.is_relative_to(home.resolve()):
        parser.error(f"{cwd} is outside {home}")
    resume = None if fresh else parts[-1]["session_id"]
    minutes = LIMIT_MINUTES - sum(p["minutes"] for p in parts)
    dollars = LIMIT_USD - sum(p["list_price_usd"] or 0 for p in parts)
    if minutes <= 0 or dollars < 0.01:
        parser.error("no limit left")

    note = (HERE / "computer.md").read_text("utf-8")
    note = note.format(label=label, first=port, last=port + 19, home=home)
    command = [
        shutil.which("claude") or "claude", "-p", args.message,
        *(["--resume", resume] if resume else []),
        "--model", MODEL, "--effort", EFFORT, "--append-system-prompt", note,
        "--setting-sources", "project", "--strict-mcp-config",
        "--permission-mode", "bypassPermissions", "--output-format", "stream-json", "--verbose",
        "--max-budget-usd", f"{dollars:.2f}",
    ]  # fmt: skip
    if (cwd / ".mcp.json").is_file():
        command += ["--mcp-config", str(cwd / ".mcp.json")]
    env = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE", "ORCA"))}
    env["CLAUDE_CODE_DISABLE_AUTO_MEMORY"] = "1"
    if args.side.startswith("with-") or args.side == "with":
        command += ["--plugin-dir", str(HERE.parents[2])]
        env["UV_FIND_LINKS"] = str(ROOT / "wheel")  # 1.7.3 is not on PyPI yet

    log = ROOT / "records" / f"{label}-{len(parts) + 1:02}.jsonl"
    got = session.run_turn(session.Gate(), command, cwd, env, log, minutes * 60, resume,
                           session.FIRST_USAGE_SECONDS)  # fmt: skip
    assert got is not None
    parts.append({"message": args.message, "cwd": str(cwd), "log": log.name, **got,
                  "list_price_usd": session.part_cost(parts, got)})  # fmt: skip
    record.write_json(state_path, state)
    said = session.last_result(session.read_log(log)).get("result")
    print(json.dumps({k: v for k, v in parts[-1].items() if k not in ("usage", "message")}))
    print(f"\n{said}")
    return {"clean": 0, "paused": 2}.get(got["ending"], 1)


if __name__ == "__main__":
    sys.exit(main())
