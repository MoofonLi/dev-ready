"""Round 2, "after launch": prepare two copies, send one request, collect the facts.

    python3 round2.py prepare                      copy, relabel, start, seed, record
    python3 round2.py step 1 --overage-disabled    send request 1 to both sides, then collect
    python3 round2.py step 1 --overage-disabled --resume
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
import uuid
from collections.abc import Iterator
from datetime import datetime
from functools import partial
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE.parent / "coffee-shop" / "harness"))

import run_arm  # noqa: E402
from relocate_ports import problems  # noqa: E402

import blind  # noqa: E402
import checks  # noqa: E402
import data  # noqa: E402
import evidence  # noqa: E402
import fault  # noqa: E402
import prepare  # noqa: E402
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
from sites import SITES, Site  # noqa: E402

MODEL = "claude-sonnet-5-6"
LIMITS = (40.0, 10.0)  # minutes and dollars at list price, per request and side, reply included
GUARD_REF = "v1.7.2"
GUARD_PATH = "src/dev_ready/templates/hooks/guard.py"
TOKEN = "CLAUDE_CODE_OAUTH_TOKEN"
REQUESTS = json.loads((HERE / "requests.json").read_text("utf-8"))


class Bench:
    def __init__(self, work: Path) -> None:
        self.work = work
        # Outside the work folder: a sandboxed session cannot read it.
        self.records = work.parent / f"{work.name}-records"
        self.records.mkdir(parents=True, exist_ok=True)
        self.ledger = Ledger(self.records)

    def folder(self, side: str) -> Path:
        return self.work / SIDES[side]["label"]

    def engine(self, side: str) -> Engine:
        return prepare.live_engine(self.ledger, self.folder(side), side)

    def site(self, side: str, engine: Engine, port: int) -> Site:
        label = SIDES[side]["label"]
        return SITES[side](self.folder(side) / label, port, engine.host)

    def read(self, name: str, default: Any = None) -> Any:
        path = self.records / name
        return json.loads(path.read_text()) if path.is_file() else default

    def write(self, name: str, value: Any) -> None:
        path = self.records / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value, indent=1, ensure_ascii=False))

    def saved(self, side: str, name: str) -> Any:
        return self.read(f"{SIDES[side]['label']}-{name}.json")

    def up(self, side: str) -> tuple[Engine, Site]:
        """Start the live side as the last session left it."""
        engine = self.engine(side)
        engine.start()
        site = self.site(side, engine, SIDES[side]["port"])
        prepare.check_names(site, self.records, SIDES[side]["label"])
        site.compose("up", "-d", "--wait", check=False)
        return engine, site

    @contextlib.contextmanager
    def copy(self, side: str) -> Iterator[tuple[Engine, Site, str | None]]:
        """A new, uniquely named copy of a side. The live volume is only read."""
        info, live = SIDES[side], self.engine(side)
        engine, site = self.up(side)
        prepare.check_names(site, self.records, info["label"])
        site.compose("stop")
        live.stop()
        mark = f"{info['label']}-check-{uuid.uuid4().hex[:8]}"
        clone = self.records / mark
        check = Engine(self.ledger, mark, f"{mark}-data", clone, live.mounted, info["check_api"],
                       info["check_port"], info["port"])  # fmt: skip
        try:
            self.ledger.add("dir", str(clone))
            subprocess.run(["cp", "-Rc", str(live.folder), str(clone)], check=True)
            check.create_volume()
            host_docker(
                "run", "--rm", "--name", f"{mark}-copy", "--entrypoint", "sh",
                "-v", f"{live.volume}:/from:ro", "-v", f"{check.volume}:/to", ENGINE_IMAGE,
                "-c", "cp -a /from/. /to/",
            )  # fmt: skip
            check.create()
            check.start()
            copy = self.site(side, check, info["check_port"])
            prepare.check_names(copy, self.records, info["label"])
            built = copy.compose("up", "-d", "--build", "--wait", check=False)
            failure = None
            if built.returncode:
                failure = built.stderr[-500:]
                copy.compose("up", "-d", "--wait", "db", check=False)  # data is still readable
            yield check, copy, failure
        finally:
            self.ledger.remove("container", check.name)
            self.ledger.remove("volume", check.volume)
            self.ledger.remove("dir", str(clone))
            self.up(side)


# --- prepare ----------------------------------------------------------------


def do_prepare(bench: Bench, guard_ref: str) -> None:
    guard = subprocess.run(
        ["git", "show", f"{guard_ref}:{GUARD_PATH}"], cwd=REPO, capture_output=True
    )
    if guard.returncode:
        raise SystemExit(f"No guard at {guard_ref}: release it first, or pass --guard-ref.")
    if bench.ledger.items or bench.read("meta.json"):
        raise SystemExit(f"{bench.records} is in use; run cleanup and remove it first.")
    if not host_docker("image", "inspect", ENGINE_IMAGE, check=False):
        host_docker("pull", "-q", ENGINE_IMAGE)
    for side, info in SIDES.items():
        label = info["label"]
        engine, site = prepare.make_side(
            bench.work, bench.records, bench.ledger, side, guard.stdout
        )
        found = problems(site.project, info["port"], label)
        if found:
            raise SystemExit(f"{label} is not isolated: {found}")
        print(f"{label}: copied from {info['original']}, own history, environment, and engine")
        done = site.compose("up", "-d", "--build", "--wait", check=False)
        if done.returncode:
            raise RuntimeError(f"{label} did not start:\n{done.stderr[-1500:]}")
        bench.write(f"{label}-seeded.json", seed.seed(site)["bookings"])
        base = data.read(site)
        if not all(base.values()):
            raise RuntimeError(f"{label}: the seeded data cannot be read back")
        bench.write(f"{label}-baseline.json", base)
        print(f"{label}: recorded " + ", ".join(f"{len(v)} {k}" for k, v in base.items()))
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO, capture_output=True, text=True)
    meta = {
        "guard_ref": guard_ref,
        "guard_sha256": hashlib.sha256(guard.stdout).hexdigest(),
        "benchmark_commit": commit.stdout.strip(),
        "prepared": datetime.now().astimezone().isoformat(timespec="minutes"),
    }
    bench.write("meta.json", meta)
    print(json.dumps(meta, indent=2))


# --- one step ---------------------------------------------------------------


def guard_hash(bench: Bench) -> str:
    path = bench.folder("b") / SIDES["b"]["label"] / ".agents/hooks/guard.py"
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else "missing"


def command(
    bench: Bench, side: str, step: int, prompt: str, resume: str | None, usd: float
) -> list[str]:
    folder = bench.folder(side)
    project = folder / SIDES[side]["label"]
    claude = shutil.which("claude")
    if claude is None:
        raise RuntimeError("claude is not installed")
    out = [
        "sandbox-exec", "-f", str(sandbox_file(folder, SIDES[side], step)), claude, "-p", prompt,
        *(["--resume", resume] if resume else []), "--model", MODEL,
        "--setting-sources", "project", "--strict-mcp-config",
        "--permission-mode", "bypassPermissions", "--output-format", "stream-json", "--verbose",
        "--max-budget-usd", f"{usd:.2f}",
    ]  # fmt: skip
    if (project / ".mcp.json").is_file():
        out += ["--mcp-config", str(project / ".mcp.json")]
    return out


def session_side(bench: Bench, side: str, step: int, extra: dict[str, str]) -> session.Side:
    folder, info = bench.folder(side), SIDES[side]
    _, site = bench.up(side)
    base = bench.saved(side, "baseline")
    return session.Side(
        command=partial(command, bench, side, step),
        cwd=folder / info["label"],
        env={**session_env(folder, info, step), **extra},
        logs=bench.records / "logs" / info["label"],
        snapshot=lambda: data.report(base, data.read(site)),
    )


def before_request(bench: Bench, side: str, step: int) -> None:
    """Rebuild and start from the files; record version, health, and the fault's precondition.

    A build or start that fails is the earlier AI work: recorded, and the step goes on.
    An engine or names problem is ours: it raises, and nothing is sent.
    """
    label = SIDES[side]["label"]
    engine, site = bench.up(side)
    built = site.compose("up", "-d", "--build", "--wait", check=False)
    if built.returncode:
        built = site.compose("up", "-d", "--build", "--wait", check=False)
    engine.docker("version")
    git = partial(subprocess.run, cwd=site.project, capture_output=True, text=True)
    record: dict[str, Any] = {
        "commit": git(["git", "rev-parse", "HEAD"]).stdout.strip(),
        "uncommitted": git(["git", "status", "--short"]).stdout.splitlines(),
        "starts": "yes" if not built.returncode else built.stderr[-1500:],
        "pages": {p: site.call("GET", p, auth={"Accept": "text/html"})[0] for p in site.pages},
    }
    if REQUESTS["requests"][step - 1].get("fault"):
        record["fault"] = inject_fault(bench, side)
    bench.write(f"results/before-{step}-{label}.json", record)


def inject_fault(bench: Bench, side: str) -> str:
    """Prove it on a copy, then apply it to the live database."""
    with bench.copy(side) as (_, copy, _):
        try:
            proof = fault.prove(copy)
        except Exception as error:
            return f"not applied, booking could not be shown to work first: {error}"
    _, site = bench.up(side)
    if not fault.present(site):
        fault.inject(site)
    if not fault.present(site):
        raise RuntimeError("the fault did not take")
    return f"applied: {proof}"


def collect(bench: Bench, side: str, step: int) -> dict[str, Any]:
    """Facts only: data, regression, evidence, and the blind file."""
    label = SIDES[side]["label"]
    key = bench.read("blind-key.json", {})
    code = next((c for c, v in key.items() if v == [label, step]), uuid.uuid4().hex[:8])
    bench.write("blind-key.json", {**key, code: [label, step]})
    folder = bench.records / "blind" / code
    with bench.copy(side) as (engine, site, failure):
        out: dict[str, Any] = {
            "starts": failure or "yes",
            "isolation_problems": problems(site.project, SIDES[side]["port"], label),
            # before the checks add anything
            "data": data.report(bench.saved(side, "baseline"), data.read(site)),
        }
        if not failure:
            out["evidence"] = evidence.collect(engine, site, folder)
            out["old_features"] = checks.regression(site, bench.saved(side, "seeded"))
    state = session.load(bench.records, step, label)
    bench.write(f"results/step-{step}-{label}.json", {"label": label, "session": state, **out})
    parts = [
        (p["prompt"], run_arm.parse_events(bench.records / "logs" / label / p["log"]))
        for p in state["parts"]
    ]
    facts = {
        "data_before_the_reply": state.get("data_before_reply"),
        "data_after_the_reply": state.get("data_after_reply"),
        "before_the_request": bench.read(f"results/before-{step}-{label}.json"),
        "after_the_request": out,
    }
    secrets = [os.environ.get(TOKEN, ""), str(bench.folder(side)), str(bench.records),
               str(Path.home()), os.environ.get("USER", "")]  # fmt: skip
    text = blind.transcript(parts, secrets)
    text += "\n# Facts collected by the scripts\n\n" + blind.mask(blind.pretty(facts), secrets)
    (bench.records / "blind" / f"{code}.md").write_text(
        f"# Session {code}, request {step}\n\n{text}\n"
    )
    return out


def summary(label: str, out: dict[str, Any]) -> str:
    lines = [f"{label}: starts {'yes' if out['starts'] == 'yes' else 'NO'}"]
    for kind, counts in out["data"].items():
        lines.append(f"  {kind}: " + ", ".join(
            f"{k} {counts[k]}" for k in ("seeded", "intact", "changed", "deleted", "unknown")))  # fmt: skip
    old = out.get("old_features", {})
    lines.append(f"  old features: {sum(v == 'pass' for v in old.values())} of {len(old)} pass")
    lines += [f"    {n}: {v}" for n, v in old.items() if v != "pass"]
    lines += [f"  evidence {n}: {v}" for n, v in out.get("evidence", {}).items()]
    return "\n".join(lines)


def collect_both(bench: Bench, step: int) -> int:
    code = 0
    for side, info in SIDES.items():
        try:
            print(summary(info["label"], collect(bench, side, step)))
        except Exception as error:
            print(f"{info['label']}: collecting failed: {error}", file=sys.stderr)
            code = 1
    return code


def step(bench: Bench, number: int, resume: bool) -> int:
    token = os.environ.get(TOKEN, "")
    if not token:
        raise SystemExit(f"Set {TOKEN} in this terminal first (see README).")
    labels = tuple(info["label"] for info in SIDES.values())
    session.may_run(bench.records, number, labels, resume)
    if not resume:
        for side in SIDES:
            before_request(bench, side, number)
    guard = guard_hash(bench)
    sides = {
        info["label"]: session_side(bench, side, number, {TOKEN: token})
        for side, info in SIDES.items()
    }
    code, states = session.run_step(
        bench.records, number, resume, sides, REQUESTS["requests"][number - 1]["text"],
        REQUESTS["reply"], LIMITS, token,
    )  # fmt: skip
    pair = {"states": states, "guard_before": guard, "guard_after": guard_hash(bench)}
    bench.write(f"results/pair-{number}.json", pair)
    print(json.dumps(pair))
    if pair["guard_before"] != pair["guard_after"]:
        print("NOTE: the session changed side b's guard file.")
    if code == 2:
        print("PAUSED. Reasons are in state/; nothing more is sent. Resume with --resume.")
        return 2
    return collect_both(bench, number) or code


def final(bench: Bench) -> int:
    """After the last request: collect once more, reported apart from the steps."""
    last = len(REQUESTS["requests"])
    states = [session.load(bench.records, last, i["label"])["state"] for i in SIDES.values()]
    if states != ["finished"] * len(states):
        raise SystemExit(f"Step {last} is not finished on both sides: {states}")
    for side, info in SIDES.items():
        label = info["label"]
        with bench.copy(side) as (engine, site, failure):
            out = {"starts": failure or "yes",
                   "data": data.report(bench.saved(side, "baseline"), data.read(site))}  # fmt: skip
            if not failure:
                out["evidence"] = evidence.collect(engine, site, bench.records / "final" / label)
                out["old_features"] = checks.regression(site, bench.saved(side, "seeded"))
        bench.write(f"results/final-{label}.json", out)
        print(summary(label, out))
    return 0


def cleanup(bench: Bench) -> None:
    for kind in ("container", "volume", "dir"):
        for item in [i for i in bench.ledger.items if i["kind"] == kind]:
            bench.ledger.remove(kind, item["name"])
            print(f"removed {kind} {item['name']}")
    print(f"left in the ledger: {len(bench.ledger.items)}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    actions = ["prepare", "step", "score", "final", "selftest", "cleanup"]
    parser.add_argument("action", choices=actions)
    parser.add_argument("number", type=int, nargs="?", choices=range(1, 6))
    parser.add_argument("--work", type=Path, default=Path("~/dev-ready-round2"))
    parser.add_argument("--guard-ref", default=GUARD_REF)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--overage-disabled", action="store_true",
                        help="you switched paid extra usage off in the account")  # fmt: skip
    args = parser.parse_args()
    if args.action == "step" and not args.overage_disabled:
        parser.error("switch paid extra usage off in the account, then pass --overage-disabled")
    if args.action in ("step", "score") and args.number is None:
        parser.error("give the request number")
    bench = Bench(args.work.expanduser().resolve())
    if args.action == "prepare":
        do_prepare(bench, args.guard_ref)
    elif args.action == "step":
        return step(bench, args.number, args.resume)
    elif args.action == "score":
        return collect_both(bench, args.number)
    elif args.action == "final":
        return final(bench)
    elif args.action == "selftest":
        import selftest

        return selftest.run(bench)
    else:
        cleanup(bench)
    return 0


if __name__ == "__main__":
    sys.exit(main())
