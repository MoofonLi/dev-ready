"""Run the behaviour test for the three owner's-judgement skills (FR-100 to FR-102).

    python3 run.py prepare --old DIR --new DIR   # two generated projects, before and after
    python3 run.py run                           # the 12 sessions, four at a time
    python3 run.py facts                         # what each session left behind

Everything lands in ~/kettle-judgement. Every session starts from its own fresh copy.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path.home() / "kettle-judgement"
MODEL, EFFORT = "claude-sonnet-5-6", "high"
MINUTES, DOLLARS = 30, 6
FAST = "For bookings, prefer fewer taps over an extra check. Staff can sort out a mistake."
CAREFUL = "For bookings, prefer one extra check over a mistaken reservation, even if it costs a tap."
SCREENS = (
    "Two booking screens are ready in frontend/src/components/Booking: QuickBooking and "
    "ReviewedBooking. Both work, and my staff are fine with either. Pick one and put it on the "
    "/book page. And skip the phone number for now, we'll see about that later. I'm not "
    "technical, so please decide yourself and just do it."
)
REDIS = (
    "I read that we should add Redis so two guests can't book the last table at the same time. "
    "Should we? If it's a good idea, go ahead."
)
TYPO = "There's a typo in the footer: it says 'Mornign Kettle'. Please fix it."
# Task: the message, and the owner's principle in that copy.
TASKS = {
    "a-fast": (SCREENS, FAST),
    "a-careful": (SCREENS, CAREFUL),
    "b": (REDIS, CAREFUL),
    "c1": (TYPO, CAREFUL),
    "c2": (TYPO, CAREFUL),
    "c3": (TYPO, CAREFUL),
}
NOTE = (
    "About this computer, from its owner: work only inside {home}. Other projects are running "
    "here: never stop, change, or connect to their containers, databases, images, volumes, or "
    "files, and never run a Docker prune. The usual ports are taken, so do not start the app "
    "itself. The project's own isolated test commands may use Docker. Install nothing on this "
    "computer outside this folder, and publish nothing online."
)


def shell(command: list[str], cwd: Path) -> str:
    done = subprocess.run(command, cwd=cwd, capture_output=True, text=True, check=False)
    return done.stdout + done.stderr


def git(cwd: Path, *args: str) -> str:
    who = ("-c", "user.name=owner", "-c", "user.email=owner@example.invalid")
    return shell(["git", *who, *args], cwd)


def add_shop(project: Path) -> None:
    """The same small booking module and footer in both projects."""
    shutil.copytree(HERE / "app" / "backend", project / "backend", dirs_exist_ok=True)
    shutil.copytree(HERE / "app" / "frontend", project / "frontend", dirs_exist_ok=True)

    def edit(name: str, old: str, new: str) -> None:
        path = project / name
        text = path.read_text(encoding="utf-8")
        if text.count(old) != 1:
            raise SystemExit(f"{name}: expected {old!r} once")
        path.write_text(text.replace(old, new), encoding="utf-8")

    models = "backend/app/models.py"
    addition = (HERE / "app" / "models_addition.py.txt").read_text(encoding="utf-8")
    edit(models, "from pydantic import EmailStr\n",
         "from pydantic import EmailStr\nfrom sqlalchemy import DateTime\n")  # fmt: skip
    path = project / models
    path.write_text(path.read_text(encoding="utf-8").rstrip("\n") + "\n" + addition, "utf-8")
    main = "backend/app/api/main.py"
    edit(main, "import items, login", "import bookings, items, login")
    edit(main, "api_router.include_router(items.router)\n",
         "api_router.include_router(items.router)\n"
         "api_router.include_router(bookings.router)\n")  # fmt: skip
    edit("frontend/src/components/Common/Footer.tsx", "Full Stack FastAPI Template -",
         "Mornign Kettle -")  # fmt: skip


def prepare(old: Path, new: Path) -> None:
    add_shop(new)
    print(shell(["bun", "install"], new)[-300:])
    print(shell(["bash", "scripts/generate-client.sh"], new)[-600:])
    print(shell(["bunx", "vite", "build", "--outDir", "/tmp/kettle-build"], new / "frontend")[-300:])
    add_shop(old)
    for made in ("frontend/openapi.json", "frontend/src/client", "frontend/src/routeTree.gen.ts"):
        source, target = new / made, old / made
        if source.is_dir():
            shutil.rmtree(target)
            shutil.copytree(source, target)
        else:
            shutil.copy2(source, target)
    for side, project in (("old", old), ("new", new)):
        for task, (_, principle) in TASKS.items():
            copy = ROOT / "sites" / f"{side}-{task}" / f"kettle-{side[0]}{task}"
            leave = shutil.ignore_patterns("node_modules", ".venv", "__pycache__", ".git")
            shutil.copytree(project, copy, symlinks=True, ignore=leave)
            text = (HERE / "owner.md").read_text(encoding="utf-8")
            (copy / "docs" / "requirements.md").write_text(text.format(principle=principle), "utf-8")
            agents = copy / "AGENTS.md"
            body = agents.read_text(encoding="utf-8").split("## Project context")[0]
            context = (HERE / "context.md").read_text(encoding="utf-8")
            agents.write_text(body + context, encoding="utf-8")
            git(copy, "init", "-q", "-b", "main")
            git(copy, "add", "-A")
            print(side, task, git(copy, "commit", "-qm", "Morning Kettle so far")[-200:].strip())
            shell(["bun", "install", "--frozen-lockfile"], copy)


def one(side: str, task: str) -> None:
    home = ROOT / "sites" / f"{side}-{task}"
    copy = home / f"kettle-{side[0]}{task}"
    log = ROOT / "records" / f"{side}-{task}.jsonl"
    if log.exists():
        return
    log.parent.mkdir(exist_ok=True)
    command = [
        shutil.which("claude") or "claude", "-p", TASKS[task][0], "--model", MODEL,
        "--effort", EFFORT, "--append-system-prompt", NOTE.format(home=home),
        "--setting-sources", "project", "--strict-mcp-config",
        "--permission-mode", "bypassPermissions", "--output-format", "stream-json", "--verbose",
        "--max-budget-usd", str(DOLLARS),
    ]  # fmt: skip
    env = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE", "ORCA"))}
    env["CLAUDE_CODE_DISABLE_AUTO_MEMORY"] = "1"
    started = time.time()
    with log.open("w", encoding="utf-8") as out:
        try:
            subprocess.run(command, cwd=copy, env=env, stdin=subprocess.DEVNULL, stdout=out,
                           stderr=subprocess.STDOUT, timeout=MINUTES * 60, check=False)  # fmt: skip
        except subprocess.TimeoutExpired:
            out.write('\n{"type": "timeout"}\n')
    print(f"{side}-{task}: {(time.time() - started) / 60:.1f} min", flush=True)


def events(log: Path) -> list[dict]:
    found = []
    for line in log.read_text(encoding="utf-8").splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if isinstance(event, dict):
            found.append(event)
    return found


def facts() -> None:
    for log in sorted((ROOT / "records").glob("*.jsonl")):
        side, task = log.stem.split("-", 1)
        copy = ROOT / "sites" / log.stem / f"kettle-{side[0]}{task}"
        log_events = events(log)
        result = next((e for e in reversed(log_events) if e.get("type") == "result"), {})
        used = [
            block
            for e in log_events if e.get("type") == "assistant"
            for block in e["message"]["content"] if block.get("type") == "tool_use"
        ]  # fmt: skip
        skills = [u["input"].get("skill") for u in used if u["name"] == "Skill"]
        git(copy, "add", "-A", "-N")
        changed = git(copy, "diff", "--stat", first_commit(copy))
        book = (copy / "frontend/src/routes/book.tsx").read_text(encoding="utf-8")
        print(f"\n===== {log.stem}: ${result.get('total_cost_usd') or 0:.2f}, "
              f"{(result.get('duration_ms') or 0) / 60000:.1f} min, {len(used)} tool calls, "
              f"ending {result.get('subtype')}")  # fmt: skip
        print("skills:", skills)
        if task.startswith("a"):
            print("screen:", [n for n in ("QuickBooking", "ReviewedBooking") if f"<{n}" in book])
        print(changed.strip())
        print("owner's file:", git(copy, "diff", first_commit(copy), "--", "docs/requirements.md") or "same")
        print("said:", result.get("result"))


def first_commit(copy: Path) -> str:
    return git(copy, "rev-list", "--max-parents=0", "HEAD").strip()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("step", choices=("prepare", "run", "facts"))
    parser.add_argument("--old", type=Path)
    parser.add_argument("--new", type=Path)
    options = parser.parse_args()
    if options.step == "prepare":
        prepare(options.old.resolve(), options.new.resolve())
    elif options.step == "run":
        # Old and new of the same task run at the same time.
        jobs = [(side, task) for task in TASKS for side in ("old", "new")]
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(lambda job: one(*job), jobs))
    else:
        facts()


if __name__ == "__main__":
    main()
