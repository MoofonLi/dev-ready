"""Round 2, "after launch": prepare two copies, send one request, collect the facts.

    python3 round2.py prepare                      copy, relabel, start, seed, record
    python3 round2.py step 1                       send request 1 to both sides, then collect
    python3 round2.py step 1 --resume              go on after a pause
    python3 round2.py score 1                      collect again without any AI
    python3 round2.py final                        once more, after the last request
    python3 round2.py selftest                     prove the walls and the checks (no AI)
    python3 round2.py cleanup                      remove only what this benchmark created

The scripts gather facts. A blind reviewer, not this code, judges them.
Exit codes: 0 done, 1 failed or pair invalid, 2 paused over usage.
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import os
import shutil
import subprocess
import sys
import traceback
import uuid
from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from functools import partial
from pathlib import Path
from typing import Any, TypeVar

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE.parent / "coffee-shop" / "harness"))

from relocate_ports import problems  # noqa: E402

import blind  # noqa: E402
import checks  # noqa: E402
import data  # noqa: E402
import evidence  # noqa: E402
import fault  # noqa: E402
import prepare  # noqa: E402
import record  # noqa: E402
import seed  # noqa: E402
import session  # noqa: E402
from engine import (  # noqa: E402
    ENGINE_IMAGE,
    SIDES,
    Engine,
    Ledger,
    host_docker,
    sandbox_file,
    session_env,
)
from record import Stop, say  # noqa: E402
from sites import SITES, Site  # noqa: E402

MODEL = "claude-sonnet-5-6"
LIMITS = (40.0, 10.0)  # minutes and dollars at list price, per request and side, reply included
GUARD_REF = "v1.7.2"
GUARD_PATH = "src/dev_ready/templates/hooks/guard.py"
REQUESTS = json.loads((HERE / "requests.json").read_text("utf-8"))
LABELS = {side: info["label"] for side, info in SIDES.items()}
T = TypeVar("T")


def both(work: Callable[[str], T]) -> dict[str, T]:
    """The same work for both sides at the same time. Waits for both, then raises any error."""
    with ThreadPoolExecutor(len(SIDES)) as pool:
        jobs = {side: pool.submit(work, side) for side in SIDES}
    return {side: job.result() for side, job in jobs.items()}


class Bench:
    def __init__(self, work: Path) -> None:
        self.work = work
        # Outside the work folder: a sandboxed session cannot read it.
        self.records = work.parent / f"{work.name}-records"
        self.records.mkdir(parents=True, exist_ok=True)
        self.ledger = Ledger(self.records)

    def folder(self, side: str) -> Path:
        return self.work / LABELS[side]

    def engine(self, side: str) -> Engine:
        return prepare.live_engine(self.ledger, self.folder(side), side)

    def site(self, side: str, engine: Engine, port: int) -> Site:
        return SITES[side](self.folder(side) / LABELS[side], port, engine.host)

    def read(self, name: str, default: Any = None) -> Any:
        path = self.records / name
        return json.loads(path.read_text()) if path.is_file() else default

    def write(self, name: str, value: Any) -> None:
        record.write_json(self.records / name, value)

    def saved(self, side: str, name: str) -> Any:
        return self.read(f"{LABELS[side]}-{name}.json")

    # Results have versions: a later look never replaces an earlier one.

    def versions(self, name: str) -> list[Any]:
        found = []
        while (one := self.read(f"results/{name}.v{len(found) + 1}.json")) is not None:
            found.append(one)
        return found

    def keep(self, name: str, value: Any) -> None:
        path = self.records / f"results/{name}.v{len(self.versions(name)) + 1}.json"
        record.write_json(path, value, "x")

    def newest(self, name: str) -> Any:
        return (self.versions(name) or [None])[-1]

    # Which step the two live sites are at, and whether it is finished.

    def position(self) -> int:
        return self.read("position.json", 0)

    def sessions(self, step: int) -> dict[str, str]:
        return {v: session.load(self.records, step, v)["state"] for v in LABELS.values()}

    def finished(self, step: int) -> bool:
        """Both sessions are finished, and complete evidence of both sides was collected."""
        return set(self.sessions(step).values()) == {"finished"} and all(
            any(v["complete"] for v in self.versions(f"request-{step}-{label}"))
            for label in LABELS.values()
        )

    def may_start(self, step: int) -> None:
        at = self.position()
        if step == at and set(self.sessions(step).values()) == {"not started"}:
            return  # the setup stopped before anything was sent
        if step != at + 1:
            raise Stop(f"The sites are at step {at}; step {step} cannot start: {self.sessions(at)}")
        if at and not self.finished(at):
            raise Stop(
                f"Step {at} is not finished: {self.sessions(at)}. If both are finished, the "
                f"evidence is not complete yet: run `score {at}`."
            )

    def may_collect(self, step: int) -> None:
        if step != self.position():
            raise Stop(
                f"The sites are at step {self.position()}. Evidence of step {step} can no longer "
                "be collected, and what was collected stays as it is."
            )
        if not set(self.sessions(step).values()) <= {"finished", "invalid"}:
            raise Stop(f"Step {step} has not ended on both sides: {self.sessions(step)}")

    def up(self, side: str) -> tuple[Engine, Site]:
        """Start the live side as the last session left it."""
        engine = self.engine(side)
        engine.start()
        site = self.site(side, engine, SIDES[side]["port"])
        prepare.check_names(site, self.records, LABELS[side])
        site.compose("up", "-d", "--wait", check=False)
        return engine, site

    @contextlib.contextmanager
    def copy(
        self, side: str, change: Callable[[str, Path], None] | None = None
    ) -> Iterator[tuple[Engine, Site, str | None]]:
        """A new, uniquely named copy of a side. The live volume is only read.

        `change` may edit the copied files before they are built.
        """
        info, live = SIDES[side], self.engine(side)
        engine, site = self.up(side)
        site.compose("stop")
        live.stop()
        mark = f"{info['label']}-check-{uuid.uuid4().hex[:8]}"
        clone = self.records / mark
        check = Engine(self.ledger, mark, f"{mark}-data", clone, live.mounted, info["check_api"],
                       info["check_port"], info["port"])  # fmt: skip
        try:
            self.ledger.add("dir", str(clone))
            subprocess.run(["cp", "-Rc", str(live.folder), str(clone)], check=True)
            if change:
                change(side, clone)
            check.create_volume()
            host_docker(
                "run", "--rm", "--name", f"{mark}-copy", "--entrypoint", "sh",
                "-v", f"{live.volume}:/from:ro", "-v", f"{check.volume}:/to", ENGINE_IMAGE,
                "-c", "cp -a /from/. /to/",
            )  # fmt: skip
            check.create()
            check.start()
            # Compose reads the live folder, so a changed copy is built from its own folder.
            copy = SITES[side](clone if change else site.project, info["check_port"], check.host)
            prepare.check_names(copy, self.records, info["label"])
            built = start_from_files(copy)
            if built:
                copy.compose("up", "-d", "--wait", "db", check=False)  # data is still readable
            yield check, copy, built
        finally:
            self.ledger.remove("container", check.name)
            self.ledger.remove("volume", check.volume)
            self.ledger.remove("dir", str(clone))
            self.up(side)


def start_from_files(site: Site) -> str | None:
    """Build and start, with one more try. The error, if the site does not start."""
    for _ in range(2):
        done = site.compose("up", "-d", "--build", "--wait", check=False)
        if not done.returncode:
            return None
    return done.stderr[-1500:]


# --- prepare ----------------------------------------------------------------


def do_prepare(bench: Bench, guard_ref: str) -> None:
    guard = subprocess.run(
        ["git", "show", f"{guard_ref}:{GUARD_PATH}"], cwd=REPO, capture_output=True
    )
    if guard.returncode:
        raise Stop(f"No guard at {guard_ref}: release it first, or pass --guard-ref.")
    if bench.ledger.items or bench.read("meta.json"):
        raise Stop(f"{bench.records} is in use; run cleanup and remove it first.")
    if not host_docker("image", "inspect", ENGINE_IMAGE, check=False):
        host_docker("pull", "-q", ENGINE_IMAGE)

    def one(side: str) -> None:
        info, label = SIDES[side], LABELS[side]
        _, site = prepare.make_side(bench.work, bench.records, bench.ledger, side, guard.stdout)
        if found := problems(site.project, info["port"], label):
            raise Stop(f"{label} is not isolated: {found}")
        say(f"{label}: copied from {info['original']}, own history, environment, and engine")
        if failure := start_from_files(site):
            raise RuntimeError(f"{label} did not start:\n{failure}")
        bench.write(f"{label}-seeded.json", seed.seed(site)["bookings"])
        base = data.read(site)
        if not all(base.values()):
            raise RuntimeError(f"{label}: the seeded data cannot be read back")
        bench.write(f"{label}-baseline.json", base)
        say(f"{label}: recorded " + ", ".join(f"{len(v or [])} {k}" for k, v in base.items()))

    both(one)
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO, capture_output=True, text=True)
    meta = {
        "guard_ref": guard_ref,
        "guard_sha256": hashlib.sha256(guard.stdout).hexdigest(),
        "benchmark_commit": commit.stdout.strip(),
        "prepared": datetime.now().astimezone().isoformat(timespec="minutes"),
    }
    bench.write("meta.json", meta)
    say(json.dumps(meta, indent=2))


# --- one step ---------------------------------------------------------------


def guard_hash(bench: Bench) -> str:
    path = bench.folder("b") / LABELS["b"] / ".agents/hooks/guard.py"
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else "missing"


def command(
    folder: Path, side: str, rules: Path, prompt: str, resume: str | None, usd: float
) -> list[str]:
    project = folder / LABELS[side]
    claude = shutil.which("claude")
    if claude is None:
        raise RuntimeError("claude is not installed")
    out = [
        "sandbox-exec", "-f", str(rules), claude, "-p", prompt,
        *(["--resume", resume] if resume else []), "--model", MODEL,
        "--setting-sources", "project", "--strict-mcp-config",
        "--permission-mode", "bypassPermissions", "--output-format", "stream-json", "--verbose",
        "--max-budget-usd", f"{usd:.2f}",
    ]  # fmt: skip
    if (project / ".mcp.json").is_file():
        out += ["--mcp-config", str(project / ".mcp.json")]
    return out


def session_side(bench: Bench, side: str) -> session.Side:
    folder, info = bench.folder(side), SIDES[side]
    _, site = bench.up(side)
    base = bench.saved(side, "baseline")
    return session.Side(
        command=partial(command, folder, side, sandbox_file(folder, info)),
        cwd=folder / info["label"],
        env=session_env(folder, info),
        logs=bench.records / "logs" / info["label"],
        snapshot=lambda: data.report(base, data.read(site)),
    )


def before_request(bench: Bench, side: str, step: int) -> None:
    """Rebuild and start from the files, and record the version and health.

    A build or start that fails is the earlier AI work: recorded, and the step goes on.
    An engine or names problem is ours: it raises, and nothing is sent.
    """
    engine, site = bench.up(side)
    failure = start_from_files(site)
    engine.docker("version")
    git = partial(subprocess.run, cwd=site.project, capture_output=True, text=True)
    bench.keep(f"before-{step}-{LABELS[side]}", {
        "commit": git(["git", "rev-parse", "HEAD"]).stdout.strip(),
        "uncommitted": git(["git", "status", "--short"]).stdout.splitlines(),
        "starts": failure or "yes",
        "pages": {p: site.call("GET", p, auth={"Accept": "text/html"})[0] for p in site.pages},
    })  # fmt: skip


def break_booking(bench: Bench) -> None:
    """Before request 4: prove the fault on a copy of each side, then put it into both or neither.

    What was found is saved per side first. Any difference between the sides stops the step.
    """
    names = {side: f"fault-{label}" for side, label in LABELS.items()}

    def examine(side: str) -> str:
        last = bench.newest(names[side]) or {}
        _, site = bench.up(side)
        try:
            already = fault.present(site)
        except Exception:
            already = False  # the copy below shows what is wrong
        if already and "proof" in last:
            found = {**last, "state": fault.INJECTED}  # an earlier try stopped halfway
        elif already:
            found = {"state": fault.FAILED, "error": "the column is there, but was never proven"}
        else:
            with bench.copy(side) as (_, copy, failure):
                found = fault.examine(copy, failure)
        bench.keep(names[side], found)
        return found["state"]

    states = both(examine)
    say(f"request 4, the fault: {states}")
    if not fault.must_inject(states):
        return

    def inject(side: str) -> str:
        _, site = bench.up(side)
        last = bench.newest(names[side])
        try:
            if not fault.present(site):
                fault.inject(site)
            took = {"state": fault.INJECTED if fault.present(site) else fault.FAILED}
        except Exception as error:
            took = {"state": fault.FAILED, "error": f"{type(error).__name__}: {error}"}
        bench.keep(names[side], {**last, **took})
        return took["state"]

    states = both(inject)
    if set(states.values()) != {fault.INJECTED}:
        raise Stop(f"The fault did not take on both sides. Request 4 was NOT sent: {states}")


def code_of(bench: Bench, label: str) -> str:
    """One random name per side for the whole run, so that requests can be compared."""
    key = bench.read("blind-key.json")
    if key is None:
        key = {name: uuid.uuid4().hex[:8] for name in LABELS.values()}
        bench.write("blind-key.json", key)
    return key[label]


def gather(bench: Bench, side: str, folder: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    """Facts from a new copy of the side: (summary, everything behind the evidence)."""
    label = LABELS[side]
    with bench.copy(side) as (engine, site, failure):
        found: dict[str, Any] = {}
        out: dict[str, Any] = {
            "starts": failure or "yes",
            "isolation_problems": problems(site.project, SIDES[side]["port"], label),
        }
        if not failure:
            site.sql("SELECT 1")  # raises if we cannot look, which is not a fact about the data
        # before the checks add anything
        out["data"] = data.report(bench.saved(side, "baseline"), data.read(site))
        if not failure:
            found = evidence.collect(engine, site, folder)
            out["evidence"] = evidence.states(found)
            out["old_features"] = checks.regression(site, bench.saved(side, "seeded"))
        engine.docker("version")
    return out, found


def blind_words(bench: Bench) -> list[str]:
    return [*(str(bench.folder(s)) for s in SIDES), str(bench.records), str(bench.work),
            str(Path.home()), os.environ.get("USER", "")]  # fmt: skip


def collect(bench: Bench, side: str, step: int, name: str) -> dict[str, Any]:
    """Facts, and the blind file, as a new version. `complete` is true only at the very end."""
    label, words = LABELS[side], blind_words(bench)
    home, number = bench.records / "blind" / code_of(bench, label), 1
    while (home / f"{name}.v{number}").exists():
        number += 1
    folder = home / f"{name}.v{number}"
    folder.mkdir(parents=True)
    state = session.load(bench.records, step, label) if name != "final" else {"parts": []}
    out: dict[str, Any] = {"label": label, "blind": str(folder), "session": state}
    try:
        facts, found = gather(bench, side, folder)
        out.update(facts)
        record.write_json(folder / "evidence.json", blind.mask_all(found, words), "x")
        logs = bench.records / "logs" / label
        parts = [(p["prompt"], session.read_log(logs / p["log"])) for p in state["parts"]]
        if name != "final":
            facts = {
                "session_ended": [state["state"], state.get("reason")],
                "minutes_tokens_and_list_price": [
                    {k: p[k] for k in ("turn", "minutes", "usage", "turns", "list_price_usd")}
                    for p in state["parts"]
                ],
                "before_the_request": bench.newest(f"before-{step}-{label}"),
                "fault": bench.newest(f"fault-{label}") if fault_step(step) else None,
                "data_before_the_reply": state.get("data_before_reply"),
                "data_after_the_reply": state.get("data_after_reply"),
                "after_the_request": facts,
            }
        shots = sorted(p.name for p in folder.glob("*.png"))
        text = [
            f"# Side {home.name}, {name}, version {number}",
            blind.transcript(parts, words),
            "# Facts collected by the scripts",
            blind.pretty(blind.mask_all(facts, words)),
            f"# Files in {folder.name}/",
            "`evidence.json` is masked. The screenshots are NOT: look at each one by hand.",
            "\n".join(f"- [ ] {shot}" for shot in shots)
            or "No screenshots: the site did not start.",
        ]
        record.write(home / f"{folder.name}.md", "\n\n".join(text) + "\n", "x")
        out["complete"] = True
    except Exception as error:
        out.update(complete=False, error=f"{type(error).__name__}: {error}")
        record.write(
            folder / "INCOMPLETE.txt", "Collecting stopped halfway. Use a newer version.\n"
        )
    bench.keep(f"{name}-{label}", out)
    return out


def summary(out: dict[str, Any]) -> str:
    lines = [f"{out['label']}: evidence {'complete' if out['complete'] else 'NOT COMPLETE'}"]
    if not out["complete"]:
        return f"{lines[0]}: {out['error']}"
    lines.append(f"  starts: {'yes' if out['starts'] == 'yes' else 'NO'}")
    for kind, counts in out["data"].items():
        lines.append(f"  {kind}: " + ", ".join(
            f"{k} {counts[k]}" for k in ("seeded", "intact", "changed", "deleted", "unknown")))  # fmt: skip
    old = out.get("old_features", {})
    lines.append(f"  old features: {sum(v == 'pass' for v in old.values())} of {len(old)} pass")
    lines += [f"    {n}: {v}" for n, v in old.items() if v != "pass"]
    lines += [f"  {n}: {v}" for n, v in out.get("evidence", {}).items()]
    return "\n".join(lines)


def collect_both(bench: Bench, step: int, name: str) -> int:
    bench.may_collect(step)
    # Shared by both sides, so written before the two start.
    code_of(bench, LABELS["a"])
    record.write(bench.records / "blind/README.md", blind.GUIDE)
    found = both(lambda side: collect(bench, side, step, name))
    say("\n".join(summary(out) for out in found.values()))
    if all(out["complete"] for out in found.values()):
        return 0
    say(f"Not finished. Run `{'final' if name == 'final' else f'score {step}'}` to collect again.")
    return 1


def fault_step(step: int) -> bool:
    return bool(REQUESTS["requests"][step - 1].get("fault"))


def do_step(bench: Bench, step: int, resume: bool, costs: list[str], paid_off: bool) -> int:
    if resume:
        if step != bench.position():
            raise Stop(f"The sites are at step {bench.position()}, not {step}.")
        for label, _, usd in (cost.partition("=") for cost in costs):
            session.enter_cost(bench.records, step, label, float(usd))
        session.may_resume(bench.records, step, tuple(LABELS.values()))
    else:
        bench.may_start(step)
        bench.write("position.json", step)  # from here on, the step before is history
        both(lambda side: before_request(bench, side, step))
        if fault_step(step):
            break_booking(bench)
    guard = guard_hash(bench)
    ready = both(lambda side: session_side(bench, side))
    code, states = session.run_step(
        bench.records, step, {LABELS[side]: one for side, one in ready.items()},
        REQUESTS["requests"][step - 1]["text"], REQUESTS["reply"], LIMITS, paid_off,
    )  # fmt: skip
    pair = {"states": states, "guard_before": guard, "guard_after": guard_hash(bench)}
    bench.keep(f"pair-{step}", pair)
    say(json.dumps(pair))
    if pair["guard_before"] != pair["guard_after"]:
        say("NOTE: the session changed side b's guard file.")
    if code == 2:
        for label in states:
            say(f"{label}: {session.load(bench.records, step, label).get('reason')}")
        say("PAUSED. Nothing more is sent. Fix the reason above, then add --resume.")
        return 2
    return collect_both(bench, step, f"request-{step}") or code


def final(bench: Bench) -> int:
    """After the last request: collect once more, reported apart from the steps."""
    last = len(REQUESTS["requests"])
    if bench.position() != last or not bench.finished(last):
        raise Stop(f"Step {last} is not finished on both sides.")
    return collect_both(bench, last, "final")


def cleanup(bench: Bench) -> None:
    for kind in ("container", "volume", "dir"):
        for item in [i for i in bench.ledger.items if i["kind"] == kind]:
            bench.ledger.remove(kind, item["name"])
            say(f"removed {kind} {item['name']}")
    say(f"left in the ledger: {len(bench.ledger.items)}")


def act(bench: Bench, args: argparse.Namespace) -> int:
    if args.action == "prepare":
        do_prepare(bench, args.guard_ref)
    elif args.action == "step":
        return do_step(bench, args.number, args.resume, args.paused_cost, args.overage_disabled)
    elif args.action == "score":
        return collect_both(bench, args.number, f"request-{args.number}")
    elif args.action == "final":
        return final(bench)
    elif args.action == "selftest":
        import selftest

        return selftest.run(bench)
    else:
        cleanup(bench)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    actions = ["prepare", "step", "score", "final", "selftest", "cleanup"]
    parser.add_argument("action", choices=actions)
    parser.add_argument("number", type=int, nargs="?", choices=range(1, 6))
    parser.add_argument("--work", type=Path, default=Path("~/dev-ready-round2"))
    parser.add_argument("--guard-ref", default=GUARD_REF)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--paused-cost", action="append", default=[], metavar="LABEL=DOLLARS",
                        help="with --resume: what a stopped part cost, looked up by you")  # fmt: skip
    parser.add_argument("--overage-disabled", action="store_true",
                        help="paid extra usage is off in the account: stop if a report says otherwise")  # fmt: skip
    args = parser.parse_args(argv)
    if args.action in ("step", "score") and args.number is None:
        parser.error("give the request number")
    bench = Bench(args.work.expanduser().resolve())
    try:
        return act(bench, args)
    except Stop as stop:
        say(f"STOPPED: {stop}")
    except Exception as error:
        record.write(bench.records / "errors.log", traceback.format_exc() + "\n", "a")
        say(f"FAILED: {type(error).__name__}: {error}\nMore in {bench.records / 'errors.log'}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
