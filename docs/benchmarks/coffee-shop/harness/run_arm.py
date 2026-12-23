"""Run one step of the coffee-shop benchmark in a clean, headless Claude session.

Both sides use the same model, limits, brief, and rules. Personal settings and
plugins are left out; the only difference is that the "with" side can use dev-ready.

    python3 run_arm.py --arm with --label site-x --port 18100 --runs ~/runs --step setup
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

from relocate_ports import problems, relocate

HERE = Path(__file__).resolve().parent
BENCHMARK = HERE.parent
PLUGIN = HERE.parents[3]
LIMIT_MINUTES = {"setup": 25, "build": 110, "check": 60}
LIMIT_USD = {"setup": 10, "build": 60, "check": 30}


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


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--arm", choices=["with", "without"], required=True)
    parser.add_argument("--label", required=True)
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--runs", type=Path, required=True)
    parser.add_argument("--step", choices=list(LIMIT_MINUTES), required=True)
    parser.add_argument("--model", default="claude-sonnet-5-6")
    args = parser.parse_args()

    root = args.runs.expanduser().resolve() / args.label
    project = root / args.label
    logs = args.runs.expanduser().resolve() / "logs" / args.label
    logs.mkdir(parents=True, exist_ok=True)
    start_in = root if args.step == "setup" and args.arm == "with" else project
    start_in.mkdir(parents=True, exist_ok=True)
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
    text = (prompts / name).read_text("utf-8") + "\n" + (prompts / "rules.md").read_text("utf-8")
    command = [
        "claude",
        "-p",
        text.format(**values),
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
        str(LIMIT_USD[args.step]),
    ]
    if (start_in / ".mcp.json").is_file():
        command += ["--mcp-config", str(start_in / ".mcp.json")]
    if args.arm == "with":
        command += ["--plugin-dir", str(PLUGIN)]

    before, started = neighbours(), time.time()
    timed_out = False
    # Session variables of a surrounding Claude session must not leak into the run.
    env = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE", "ORCA"))}
    with (logs / f"{args.step}.jsonl").open("w", encoding="utf-8") as log:
        process = subprocess.Popen(
            command,
            cwd=start_in,
            stdout=log,
            stderr=subprocess.STDOUT,
            stdin=subprocess.DEVNULL,
            start_new_session=True,
            env=env,
        )
        try:
            process.wait(LIMIT_MINUTES[args.step] * 60)
        except subprocess.TimeoutExpired:
            timed_out = True
            os.killpg(process.pid, signal.SIGTERM)
            process.wait(30)

    events = []
    for line in (logs / f"{args.step}.jsonl").read_text("utf-8").splitlines():
        try:
            events.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    init = next((e for e in events if e.get("subtype") == "init"), {})
    result = next((e for e in reversed(events) if e.get("type") == "result"), {})
    record = {
        "arm": args.arm,
        "label": args.label,
        "step": args.step,
        "model": init.get("model"),
        "claude_code": init.get("claude_code_version"),
        "skills": init.get("skills"),
        "mcp_servers": init.get("mcp_servers"),
        "minutes": round((time.time() - started) / 60, 1),
        "timed_out": timed_out,
        "ended": result.get("subtype"),
        "turns": result.get("num_turns"),
        "list_price_usd": result.get("total_cost_usd"),
        "usage": result.get("usage"),
        "other_projects_unchanged": before == neighbours(),
    }
    if args.step == "setup" and args.arm == "with":
        shutil.copy(BENCHMARK / "brief.md", project / "BRIEF.md")
        relocate(project, args.port, args.label)
        record["isolation_problems"] = problems(project, args.port, args.label)
        git(project, "add", "-A")
        git(project, "commit", "--no-verify", "-m", "chore: add the brief and move the host ports")
    (logs / f"{args.step}.json").write_text(json.dumps(record, indent=2) + "\n", "utf-8")
    print(json.dumps({k: v for k, v in record.items() if k not in ("usage", "skills")}, indent=2))
    return 0 if result and not timed_out and not record.get("isolation_problems") else 1


if __name__ == "__main__":
    sys.exit(main())
