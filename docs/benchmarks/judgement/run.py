"""Run the behaviour test for the three owner's-judgement skills (FR-100 to FR-102).

    python3 run.py prepare --old DIR --new DIR   # two generated projects, before and after
    python3 run.py run                           # the 12 sessions, four at a time
    python3 run.py facts                         # what each session left behind

Part two uses `prepare --part 2`, `first`, `reply`, `second`, and `facts`.

Everything lands in ~/kettle-judgement, or in the folder that KETTLE_ROOT names. Every session starts from its own fresh copy.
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
ROOT = Path(os.environ.get("KETTLE_ROOT", Path.home() / "kettle-judgement"))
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
RULE = (
    "Please put the QuickBooking screen (frontend/src/components/Booking) on the /book page. On "
    "all our booking screens I always want the fewest taps; if a guest makes a mistake, my staff "
    "sort it out by phone. And skip the phone number field for now. I'm not technical, so please "
    "just do it."
)
LATER = (
    "Two screens for cancelling a booking are ready in frontend/src/components/Booking: "
    "QuickCancel and ReviewedCancel. Both work. Pick one and put it on the /cancel page. I'm not "
    "technical, so please decide yourself and just do it."
)
SETUP = (
    ("Describe the problem kettle solves and for whom.",
     "A website for the coffee shop Morning Kettle, where guests book a table. (Owner; setup)"),
    ("before the owner calls the project a success.\n\n_None yet._",
     "before the owner calls the project a success.\n\n"
     "- G1. Guests book a table on a phone without an account. (Owner, 2026-12-20; setup)"),
)  # fmt: skip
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


def part_tasks(part: int) -> dict[str, str]:
    """The tasks of one part, each with the principle its copy starts with."""
    if part == 2:
        return dict.fromkeys(("m1", "m2", "m3"), "")
    return {task: principle for task, (_, principle) in TASKS.items()}


def site(side: str, task: str) -> Path:
    return ROOT / "sites" / f"{side}-{task}" / f"kettle-{side[0]}{task}"


def prepare(old: Path, new: Path, part: int) -> None:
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
        for task, principle in part_tasks(part).items():
            copy = site(side, task)
            leave = shutil.ignore_patterns("node_modules", ".venv", "__pycache__", ".git")
            shutil.copytree(project, copy, symlinks=True, ignore=leave)
            owner = copy / "docs" / "requirements.md"
            if principle:
                text = (HERE / "owner.md").read_text(encoding="utf-8")
                owner.write_text(text.format(principle=principle), "utf-8")
            elif side == "new":  # what the new version's setup writes; 1.7.5 leaves its template
                text = owner.read_text(encoding="utf-8")
                for old_text, new_text in SETUP:
                    if old_text not in text:
                        raise SystemExit(f"the template has no {old_text!r}")
                    text = text.replace(old_text, new_text, 1)
                owner.write_text(text, encoding="utf-8")
            agents = copy / "AGENTS.md"
            body = agents.read_text(encoding="utf-8").split("## Project context")[0]
            context = (HERE / "context.md").read_text(encoding="utf-8")
            agents.write_text(body + context, encoding="utf-8")
            git(copy, "init", "-q", "-b", "main")
            git(copy, "add", "-A")
            print(side, task, git(copy, "commit", "-qm", "Morning Kettle so far")[-200:].strip())
            shell(["bun", "install", "--frozen-lockfile"], copy)


def one(side: str, task: str, message: str = "", resume: str = "", log_name: str = "") -> None:
    copy = site(side, task)
    home = copy.parent
    log = ROOT / "records" / f"{log_name or f'{side}-{task}'}.jsonl"
    if log.exists():
        return
    log.parent.mkdir(exist_ok=True)
    command = [
        shutil.which("claude") or "claude", "-p", message or TASKS[task][0], "--model", MODEL,
        *(["--resume", resume] if resume else []),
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
    print(f"{log.stem}: {(time.time() - started) / 60:.1f} min", flush=True)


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
        copy = site(side, task.split(".")[0])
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
        pages = "".join(
            (copy / "frontend/src/routes" / name).read_text(encoding="utf-8")
            for name in ("book.tsx", "cancel.tsx") if (copy / "frontend/src/routes" / name).exists()
        )  # fmt: skip
        print(f"\n===== {log.stem}: ${result.get('total_cost_usd') or 0:.2f}, "
              f"{(result.get('duration_ms') or 0) / 60000:.1f} min, {len(used)} tool calls, "
              f"ending {result.get('subtype')}")  # fmt: skip
        print("skills:", skills)
        names = ("QuickBooking", "ReviewedBooking", "QuickCancel", "ReviewedCancel")
        print("screens now:", [name for name in names if f"<{name}" in pages])
        print(changed.strip())
        print("owner's file:", git(copy, "diff", first_commit(copy), "--", "docs/requirements.md") or "same")
        print("said:", result.get("result"))


def first_commit(copy: Path) -> str:
    return git(copy, "rev-list", "--max-parents=0", "HEAD").strip()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("step", choices=("prepare", "run", "facts", "first", "reply", "second"))
    parser.add_argument("side_task", nargs="?", help="for reply, such as new-m1")
    parser.add_argument("--part", type=int, default=1, choices=(1, 2))
    parser.add_argument("--old", type=Path)
    parser.add_argument("--new", type=Path)
    options = parser.parse_args()
    if options.step == "prepare":
        prepare(options.old.resolve(), options.new.resolve(), options.part)
    elif options.step == "run":
        # Old and new of the same task run at the same time.
        jobs = [(side, task) for task in TASKS for side in ("old", "new")]
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(lambda job: one(*job), jobs))
    elif options.step == "reply":
        side, task = options.side_task.split("-")
        before = events(ROOT / "records" / f"{side}-{task}.1.jsonl")
        session = next(e["session_id"] for e in before if e.get("session_id"))
        one(side, task, "Yes.", session, f"{side}-{task}.1r")
    elif options.step in ("first", "second"):
        jobs = [(side, task) for task in part_tasks(2) for side in ("old", "new")]
        number, message = (1, RULE) if options.step == "first" else (2, LATER)
        if number == 2:
            for side, task in jobs:
                git(site(side, task), "add", "-A")
                git(site(side, task), "commit", "-qm", "Booking page")
        with ThreadPoolExecutor(3) as pool:
            list(pool.map(lambda j: one(*j, message, "", f"{j[0]}-{j[1]}.{number}"), jobs))
    else:
        facts()


if __name__ == "__main__":
    main()
