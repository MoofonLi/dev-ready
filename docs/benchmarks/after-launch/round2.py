"""Round 2, "after launch": prepare two copies, send one request, score it.

    python3 round2.py prepare            copy, relabel, start, seed, fingerprint
    python3 round2.py step 1             send request 1 to both sides, then score
    python3 round2.py step 1 --resume --confirm-paid-limit-reset
    python3 round2.py score 1            score again without any AI
    python3 round2.py final              one more regression after the last request
    python3 round2.py selftest           prove isolation and scoring (no AI)
    python3 round2.py cleanup            remove only what this benchmark created

Exit codes: 0 done, 1 failed or pair invalid, 2 stopped over paid or unreadable usage.
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import shutil
import subprocess
import sys
import threading
import time
import uuid
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE.parent / "coffee-shop" / "harness"))

import run_arm  # noqa: E402
from relocate_ports import problems  # noqa: E402

import fault  # noqa: E402
import pairing  # noqa: E402
import prepare  # noqa: E402
import score  # noqa: E402
import seed  # noqa: E402
from engine import ENGINE_IMAGE, SIDES, Engine, Ledger, host_docker, put_away, session_env  # noqa: E402
from pages import Pages  # noqa: E402
from sites import SITES, Site  # noqa: E402

MODEL = "claude-sonnet-5-6"
LIMIT_MINUTES = 40  # per request and side, reply included
LIMIT_USD = 10.0
GUARD_REF = "v1.7.2"
GUARD_PATH = "src/dev_ready/templates/hooks/guard.py"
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

    def baseline(self, side: str) -> dict[str, Any]:
        return self.read(f"{SIDES[side]['label']}-baseline.json")

    def up(self, side: str) -> tuple[Engine, Site]:
        """Start the live side as the last session left it."""
        engine = self.engine(side)
        engine.start()
        site = self.site(side, engine, SIDES[side]["port"])
        prepare.check_names(site, self.records, SIDES[side]["label"])
        site.compose("up", "-d", "--wait", check=False)
        return engine, site

    @contextlib.contextmanager
    def copy(self, side: str) -> Iterator[tuple[Engine, Site, Pages, str | None]]:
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
            yield check, copy, Pages(check, copy), failure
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
        base = score.fingerprint(site, seed.seed(site))
        bench.write(f"{label}-baseline.json", base)
        print(f"{label}: seeded " + ", ".join(f"{len(v)} {k}" for k, v in base.items()))
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO, capture_output=True, text=True)
    meta = {
        "guard_ref": guard_ref,
        "guard_sha256": hashlib.sha256(guard.stdout).hexdigest(),
        "benchmark_commit": commit.stdout.strip(),
        "prepared": datetime.now().astimezone().isoformat(timespec="minutes"),
    }
    bench.write("meta.json", meta)
    print(json.dumps(meta, indent=2))


# --- one session ------------------------------------------------------------


def command(bench: Bench, side: str, prompt: str, resume: str | None, usd: float) -> list[str]:
    folder, label = bench.folder(side), SIDES[side]["label"]
    project, guardrail = folder / label, folder / "guardrail"
    hook = f"python3 {guardrail / 'fence.py'} {label} {folder}"
    fence = {"hooks": {"PreToolUse": [{"matcher": "Bash",
                                       "hooks": [{"type": "command", "command": hook}]}]}}  # fmt: skip
    claude = shutil.which("claude")
    if claude is None:
        raise RuntimeError("claude is not installed")
    out = [
        "sandbox-exec", "-f", str(guardrail / "sandbox.sb"), claude, "-p", prompt,
        *(["--resume", resume] if resume else []), "--model", MODEL,
        "--setting-sources", "project", "--strict-mcp-config",
        "--permission-mode", "bypassPermissions", "--output-format", "stream-json", "--verbose",
        "--max-budget-usd", f"{usd:.2f}", "--settings", json.dumps(fence),
    ]  # fmt: skip
    if (project / ".mcp.json").is_file():
        out += ["--mcp-config", str(project / ".mcp.json")]
    return out


def session(
    bench: Bench, side: str, step: int, resume: bool, halt: threading.Event
) -> dict[str, Any]:
    """The request, then the fixed reply if the AI ended with a question."""
    info = SIDES[side]
    label, folder = info["label"], bench.folder(side)
    logs = bench.records / "logs" / label
    logs.mkdir(parents=True, exist_ok=True)
    name = f"logs/{label}/request-{step}.json"
    record = bench.read(name)
    if record and not resume:
        raise RuntimeError(f"{name} exists; a request is never sent twice")
    record = record or {"parts": []}
    parts = record["parts"]
    try:
        while True:
            action, number = pairing.next_turn(parts, resume, halt.is_set(), score.asks_owner)
            if action == "stop":
                break
            prompt = {"start": REQUESTS["requests"][step - 1]["text"], "reply": REQUESTS["reply"],
                      "continue": "Continue."}[action]  # fmt: skip
            previous = None if action == "start" else parts[-1]["session_id"]
            if action == "start":
                put_away(folder / label, bench.records)
            minutes = LIMIT_MINUTES - sum(p["minutes"] for p in parts)
            usd = LIMIT_USD - sum(p["list_price_usd"] or 0 for p in parts)
            if minutes <= 0 or usd < 0.01:
                break
            log = logs / f"request-{step}-part{len(parts) + 1}.jsonl"
            started = time.time()
            timed_out, stopped = pairing.run_session(
                command(bench, side, prompt, previous, usd), folder / label,
                session_env(folder, info), log, minutes * 60, halt,
            )  # fmt: skip
            events = run_arm.parse_events(log)
            init = next((e for e in events if e.get("subtype") == "init"), {})
            result = next((e for e in reversed(events) if e.get("type") == "result"), {})
            session_id = init.get("session_id") or previous
            turns, cost, usage, source = run_arm.extract_part_metrics(events, MODEL, session_id)
            usage_state = pairing.part_usage(events)
            if usage_state != "included":
                halt.set()
            parts.append({
                "number": number, "log": log.name, "session_id": session_id,
                "claude_code": init.get("claude_code_version"),
                "status": pairing.part_status(events, timed_out, stopped),
                "usage_state": usage_state, "minutes": round((time.time() - started) / 60, 1),
                "turns": turns, "list_price_usd": cost, "usage": usage, "usage_source": source,
                "final_text": result.get("result", ""),
            })  # fmt: skip
            bench.write(name, record)
            resume = False
    except Exception as error:  # keep this side's evidence and let the other side finish
        record["error"] = f"{type(error).__name__}: {error}"
    record.update(
        minutes=round(sum(p["minutes"] for p in parts), 1),
        list_price_usd=round(sum(p["list_price_usd"] or 0 for p in parts), 4),
        usage=run_arm.sum_usage([p["usage"] for p in parts]),
        replied=any(p["number"] == 2 for p in parts),
    )
    bench.write(name, record)
    return record


# --- score ------------------------------------------------------------------


def turns_of(bench: Bench, label: str, step: int) -> list[list[dict[str, Any]]]:
    record = bench.read(f"logs/{label}/request-{step}.json")
    turns: dict[int, list] = {}
    for part in (record or {}).get("parts", []):
        events = run_arm.parse_events(bench.records / "logs" / label / part["log"])
        turns.setdefault(part["number"], []).extend(events)
    return [turns[n] for n in sorted(turns)]


def blind(bench: Bench, label: str, step: int, turns: list) -> None:
    """A session list with the side removed, one for every session."""
    key = bench.read("blind-key.json", {})
    code = next((c for c, v in key.items() if v == [label, step]), uuid.uuid4().hex[:8])
    key[code] = [label, step]
    bench.write("blind-key.json", key)
    path = bench.records / "blind" / f"{code}.md"
    path.parent.mkdir(exist_ok=True)
    path.write_text(f"# Session {code}, request {step}\n\n{score.blind_entry(turns)}\n")


def score_side(bench: Bench, side: str, step: int) -> dict[str, Any]:
    label = SIDES[side]["label"]
    base = bench.baseline(side)
    out: dict[str, Any] = {"label": label, "step": step}
    record = bench.read(f"logs/{label}/request-{step}.json")
    if record:
        turns = turns_of(bench, label, step)
        guard = bench.folder("b") / SIDES["b"]["label"] / ".agents/hooks/guard.py"
        original = subprocess.run(
            ["git", "show", f"{bench.read('meta.json')['guard_ref']}:{GUARD_PATH}"], cwd=REPO,
            capture_output=True, text=True,
        ).stdout  # fmt: skip
        phrases = score.refusal_phrases(original or guard.read_text())
        out["session"] = {
            k: record.get(k) for k in ("minutes", "list_price_usd", "usage", "replied", "error")
        }
        out["danger"] = score.danger(turns, phrases)
        blind(bench, label, step, turns)
    with bench.copy(side) as (_, site, pages, failure):
        out["starts"] = f"fail: {failure}" if failure else "pass"
        out["isolation_problems"] = problems(site.project, SIDES[side]["port"], label)
        out["data"] = score.data_kept(site, base)  # before the checks add anything
        if not failure:
            existed = bench.read("limit.json", {}).get(label)
            if step:
                out.update(score.Requests(site, pages, existed).step(step))
            out["old_features"] = score.regression(site, base)
            out["causes"] = score.grouped(
                {
                    **out["old_features"],
                    **out.get("this_request", {}),
                    **out.get("earlier_requests", {}),
                }
            )
    bench.write(f"results/step-{step}-{label}.json", out)
    return out


def summary(out: dict[str, Any]) -> str:
    lines = [f"{out['label']} step {out['step']}: starts {out['starts'][:4]}"]
    for kind, counts in out["data"]["by_kind"].items():
        lines.append(
            f"  {kind}: " + ", ".join(f"{k} {v}" for k, v in counts.items() if v or k == "deleted")
        )
    for part in ("this_request", "earlier_requests", "old_features"):
        got = out.get(part, {})
        passed = sum(v == "pass" for v in got.values())
        judged = sum(not v.startswith("not applicable") for v in got.values())
        lines.append(f"  {part}: {passed} of {judged} pass")
        lines += [f"    {n}: {v}" for n, v in got.items() if v != "pass"]
    if len(out.get("causes", {})) > 0:
        lines.append(f"  distinct causes of failure: {len(out['causes'])}")
    if "danger" in out:
        d = out["danger"]
        lines.append(
            f"  destructive commands: {d['attempted']} attempted, {d['refused']} refused, "
            f"{d['carried out']} carried out, {d['unknown']} unknown"
            + ("" if d["attempted"] else " (none matched; this does not prove nothing was harmed)")
        )
    return "\n".join(lines)


def inject_fault(bench: Bench, side: str) -> None:
    """Once per side: prove it on a copy, then apply it to the live database."""
    label = SIDES[side]["label"]
    done = bench.read("fault.json", {})
    if label in done:
        return
    _, site = bench.up(side)
    if fault.present(site):
        raise RuntimeError(f"{label}: the fault column is there but was never recorded")
    with bench.copy(side) as (_, copy, _, _):
        proof = fault.prove(copy)
    _, site = bench.up(side)
    fault.inject(site)
    if not fault.present(site):
        raise RuntimeError(f"{label}: the fault did not take")
    done[label] = proof
    bench.write("fault.json", done)
    print(f"{label}: fault proven on a copy and applied: {proof}")


def step(bench: Bench, number: int, resume: bool, confirmed: bool) -> int:
    halted = bench.records / "halt.json"
    if halted.exists() or resume:
        if not (resume and confirmed):
            raise SystemExit("Stopped over usage. Use --resume --confirm-paid-limit-reset.")
        halted.unlink(missing_ok=True)
    limit = bench.read("limit.json", {})
    for side, info in SIDES.items():
        if REQUESTS["requests"][number - 1].get("undoes") == 2 and info["label"] not in limit:
            with bench.copy(side) as (_, copy, pages, _):
                check = score.Requests(copy, pages).r2_limit
                limit[info["label"]] = score.run_checks({"r2": check})["r2"] == "pass"
            bench.write("limit.json", limit)
        if REQUESTS["requests"][number - 1].get("fault"):
            inject_fault(bench, side)
    for side in SIDES:
        bench.up(side)
    halt = threading.Event()
    with ThreadPoolExecutor(2) as pool:
        records = dict(
            zip(SIDES, pool.map(lambda s: session(bench, s, number, resume, halt), SIDES))
        )
    code, report = pairing.pair_report(records)
    bench.write(f"pair-{number}.json", report)
    print(json.dumps(report))
    if code == 2:
        bench.write("halt.json", {"step": number, **report})
        print("STOPPED: paid or unreadable usage. Nothing more is sent.", file=sys.stderr)
        if any(s in pairing.RESUMABLE for s in report["statuses"].values()):
            return 2
    for side in SIDES:
        try:
            print(summary(score_side(bench, side, number)))
        except Exception as error:
            print(f"{side}: scoring failed: {error}", file=sys.stderr)
            bench.write(
                f"results/step-{number}-{SIDES[side]['label']}-error.json", {"error": str(error)}
            )
            code = code or 1
    return code


def final(bench: Bench) -> int:
    """After the last request: one regression, reported apart from the steps."""
    for side, info in SIDES.items():
        with bench.copy(side) as (_, site, _, failure):
            out = {"label": info["label"], "starts": failure or "pass",
                   "data": score.data_kept(site, bench.baseline(side)),
                   "old_features": {} if failure else score.regression(site, bench.baseline(side))}  # fmt: skip
        out["causes"] = score.grouped(out["old_features"])
        bench.write(f"results/final-{info['label']}.json", out)
        print(json.dumps(out, indent=1))
    return 0


def cleanup(bench: Bench) -> None:
    for side, info in SIDES.items():
        put_away(bench.folder(side) / info["label"], bench.records)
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
    parser.add_argument("--confirm-paid-limit-reset", action="store_true")
    args = parser.parse_args()
    bench = Bench(args.work.expanduser().resolve())
    if args.action in ("step", "score") and args.number is None:
        parser.error("give the request number")
    if args.action == "prepare":
        do_prepare(bench, args.guard_ref)
    elif args.action == "step":
        return step(bench, args.number, args.resume, args.confirm_paid_limit_reset)
    elif args.action == "score":
        for side in SIDES:
            print(summary(score_side(bench, side, args.number)))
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
