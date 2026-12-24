"""Offline: a fake `claude`, fake sites, and no Docker. One group of tests per promise."""

from __future__ import annotations

import contextlib
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).parent))

import blind  # noqa: E402
import data  # noqa: E402
import engine  # noqa: E402
import evidence  # noqa: E402
import fault  # noqa: E402
import record  # noqa: E402
import round2  # noqa: E402
import session  # noqa: E402
from record import Stop  # noqa: E402

SECRET = "sk-ant-fake-s3cret-login"
# A stand-in for `claude`: prints stream events according to its mode.
FAKE = r"""
import json, os, signal, sys, time
mode, prompt, resume = sys.argv[1], sys.argv[2], sys.argv[3]
turn = 2 if resume else 1
total = 2.5 if resume else 1.0  # like the real one: the whole session so far
sid = {"noid": None, "emptyid": "", "otherid": "s-" + str(turn)}.get(mode, resume or "s-" + mode)
def say(**event): print(json.dumps({"session_id": sid, **event}), flush=True)
def result(**more): say(**{"type": "result", "subtype": "success", "is_error": False,
                           "result": "done", "total_cost_usd": total, **more})
def interrupted(*_):
    if mode != "rude": result(subtype="error_during_execution", is_error=True)
    sys.exit(0)
signal.signal(signal.SIGINT, interrupted)
if mode.startswith("last-"): mode = mode[5:] if turn == 2 else "ok"
if mode.startswith("B-"): mode, sid = mode[2:], "s-B"  # whatever session was asked for
if mode == "mute": sid = "s-" + str(os.getpid())
if mode not in ("ok", "slow", "rude", "leak"): time.sleep(0.3)  # let the other side start
info = {"isUsingOverage": mode == "paid", "status": "rejected" if mode == "limit" else "allowed",
        "overageStatus": "allowed" if mode == "enabled" else "rejected"}
if mode == "vague": del info["overageStatus"]
say(type="system", subtype="init", apiKeySource="ANTHROPIC_API_KEY" if mode == "apikey" else "none")
if mode == "malformed": print("{not json", flush=True)
if mode == "silent": time.sleep(30)
if mode != "noevent": say(type="rate_limit_event", rate_limit_info=info)
if mode == "leak":
    print("login " + os.environ["FAKE_LOGIN"], file=sys.stderr)
    say(type="assistant", message={"content": [{"type": "text", "text": os.environ["FAKE_LOGIN"]}]})
elif mode != "mute": say(type="assistant", message={"content": [{"type": "text", "text": "got " + prompt}]})
if mode in ("paid", "apikey", "malformed", "slow", "rude"): time.sleep(30)
if mode in ("crash", "noresult"): sys.exit(mode == "crash")
if mode == "limit": result(is_error=True)
elif mode == "nocost": result(total_cost_usd=None)
else: result(is_error=mode == "error")
"""


def sides(tmp_path: Path, env: dict[str, str] | None = None, **modes: str):
    tmp_path.mkdir(parents=True, exist_ok=True)
    script = tmp_path / "fake.py"
    script.write_text(FAKE)
    return {
        name: session.Side(
            command=lambda prompt, resume, usd, mode=mode: [
                sys.executable, str(script), mode, prompt, resume or ""],
            cwd=tmp_path, env=env or {}, logs=tmp_path / "logs" / name,
            snapshot=lambda: {"rows": 1},
        )
        for name, mode in modes.items()
    }  # fmt: skip


def run(tmp_path: Path, paid_off: bool = False, **modes: str):
    return session.run_step(
        tmp_path, 1, sides(tmp_path, **modes), "request", "reply", (1, 5), paid_off, 3
    )


def parts(tmp_path: Path, side: str) -> list[dict]:
    return session.load(tmp_path, 1, side)["parts"]


# --- 1. credentials ---------------------------------------------------------


def test_no_record_keeps_a_credential(tmp_path, monkeypatch, capsys):
    """One turns up in stdout, stderr, an exception, evidence, a picture, and the blind file."""
    bench = fake_bench(tmp_path, monkeypatch)
    ready = sides(bench.records, {"FAKE_LOGIN": SECRET}, **{"r2-a": "leak", "r2-b": "leak"})

    def explode(*_):
        raise RuntimeError(f"it saw {SECRET}")

    ready["r2-b"].snapshot = explode
    code, states = session.run_step(bench.records, 1, ready, "request", SECRET, (1, 5))
    assert (code, states) == (1, {"r2-a": "finished", "r2-b": "invalid"})
    assert "it saw MASKED" in session.load(bench.records, 1, "r2-b")["reason"]

    def gather(bench, side, folder):
        record.write(folder / "shot.png", b"\x89PNG" + SECRET.encode())
        return {"starts": "yes", "data": {}, "said": SECRET}, {"r1": {"body": SECRET}}

    monkeypatch.setattr(round2, "gather", gather)
    bench.write("position.json", 1)
    round2.collect_both(bench, 1, "request-1")
    monkeypatch.setattr(round2, "act", explode)
    assert round2.main(["score", "1", "--work", str(bench.work)]) == 1

    log = bench.records / "logs/r2-a/step-1-part1"
    found = [log.with_suffix(".jsonl"), log.with_suffix(".stderr"), bench.records / "errors.log"]
    for pattern in ("blind/*/*/evidence.json", "blind/*/*.md", "blind/*/*/shot.png"):
        found += (more := list(bench.records.glob(pattern)))
        assert len(more) == 2
    assert all(b"MASKED" in path.read_bytes() for path in found)
    left = [
        p for p in bench.records.rglob("*") if p.is_file() and SECRET.encode() in p.read_bytes()
    ]
    assert left == [] and SECRET not in "".join(capsys.readouterr())


@pytest.mark.parametrize(
    "secret",
    ["sk-ant-api03-abc_DEF-123", "ghp_" + "a1" * 18, "github_pat_" + "b2" * 20, "AKIA" + "Z9" * 8,
     "-----BEGIN RSA PRIVATE KEY-----\nabc\n-----END RSA PRIVATE KEY-----"],
)  # fmt: skip
def test_credential_patterns(secret):
    assert record.clean(f"a {secret} b".encode()) == b"a MASKED b"


def test_the_session_environment_holds_no_credential(tmp_path, monkeypatch):
    for name in (
        "ANTHROPIC_API_KEY",
        "ANTHROPIC_AUTH_TOKEN",
        "CLAUDE_CODE_OAUTH_TOKEN",
        "GH_TOKEN",
    ):
        monkeypatch.setenv(name, SECRET)
    env = engine.session_env(tmp_path, engine.SIDES["a"])
    assert SECRET not in env.values() and env["HOME"] == str(Path.home())


# --- 2. a clean result ------------------------------------------------------


def test_every_side_gets_the_reply_and_both_snapshots(tmp_path):
    assert run(tmp_path, x="ok", y="ok") == (0, {"x": "finished", "y": "finished"})
    state = session.load(tmp_path, 1, "x")
    assert [p["prompt"] for p in state["parts"]] == ["request", "reply"]
    assert state["data_before_reply"] == state["data_after_reply"] == {"rows": 1}


@pytest.mark.parametrize("turn", ["", "last-"])
@pytest.mark.parametrize("mode", ["paid", "apikey", "malformed", "limit"])
def test_usage_trouble_is_never_finished_and_stops_the_other_side(tmp_path, turn, mode):
    code, states = run(tmp_path, x=turn + mode, y="slow")
    assert (code, states) == (2, {"x": "paused", "y": "paused"})
    assert len(parts(tmp_path, "y")) == 1


@pytest.mark.parametrize("mode", ["enabled", "vague"])
def test_only_a_promise_that_paid_usage_is_off_makes_the_report_say_so(tmp_path, mode):
    assert run(tmp_path, x="last-" + mode)[0] == 0
    code, states = run(tmp_path / "promised", paid_off=True, x="last-" + mode)
    assert (code, states) == (2, {"x": "paused"})


@pytest.mark.parametrize("turn", ["", "last-"])
@pytest.mark.parametrize("mode", ["noevent", "noresult", "nocost", "crash", "error"])
def test_an_unclean_turn_is_invalid(tmp_path, turn, mode):
    code, states = run(tmp_path, x=turn + mode)
    assert (code, states) == (1, {"x": "invalid"})


@pytest.mark.parametrize("mode", ["noid", "emptyid", "otherid"])
def test_both_turns_need_the_same_session_id(tmp_path, mode):
    assert run(tmp_path, x=mode) == (1, {"x": "invalid"})
    assert "session" in session.load(tmp_path, 1, "x")["reason"]


def test_another_session_is_rejected_even_when_it_was_paused(tmp_path):
    """A clean, B paused by paid use, B clean is not one session."""
    first = run(tmp_path, x="last-B-paid")
    assert first == (1, {"x": "invalid"})
    assert session.load(tmp_path, 1, "x")["reason"] == "a different session answered"


def test_a_paused_first_part_pins_the_session(tmp_path):
    assert run(tmp_path, x="paid")[1]["x"] == "paused"
    assert run(tmp_path, x="B-ok") == (1, {"x": "invalid"})


def test_a_session_that_says_nothing_is_pinned_too(tmp_path):
    """ "mute" sends no assistant event, and every process has its own ID."""
    assert run(tmp_path, x="mute") == (1, {"x": "invalid"})


def test_a_crash_lets_the_other_side_finish(tmp_path):
    assert run(tmp_path, x="crash", y="ok") == (1, {"x": "invalid", "y": "finished"})


def test_no_usage_report_in_time_stops_both(tmp_path):
    code, states = run(tmp_path, x="silent", y="slow")
    assert code == 2 and set(states.values()) == {"paused"}


def test_the_cost_of_a_resumed_session_is_not_counted_twice(tmp_path):
    run(tmp_path, x="ok")
    assert [p["list_price_usd"] for p in parts(tmp_path, "x")] == [1.0, 1.5]


def test_a_paused_step_resumes_the_same_session(tmp_path):
    assert run(tmp_path, x="limit", y="ok")[1]["x"] == "paused"
    session.may_resume(tmp_path, 1, ("x", "y"))
    assert run(tmp_path, x="ok", y="ok")[0] == 0
    assert [p["prompt"] for p in parts(tmp_path, "x")] == ["request", "Continue.", "reply"]
    assert len({p["session_id"] for p in parts(tmp_path, "x")}) == 1


def test_an_unknown_cost_needs_a_person(tmp_path):
    """ "rude" is stopped without a result, so nobody knows what it cost."""
    run(tmp_path, x="rude", y="paid")
    assert parts(tmp_path, "x")[0]["list_price_usd"] is None
    with pytest.raises(Stop, match="--paused-cost x="):
        session.may_resume(tmp_path, 1, ("x", "y"))
    assert run(tmp_path, x="ok", y="ok")[1]["x"] == "paused"  # even if the check is skipped
    assert len(parts(tmp_path, "x")) == 1
    session.enter_cost(tmp_path, 1, "x", 0.7)
    with pytest.raises(Stop):
        session.enter_cost(tmp_path, 1, "x", 0.7)
    assert run(tmp_path, x="ok", y="ok")[1]["x"] == "finished"


def test_an_entered_cost_counts_against_the_limit(tmp_path):
    run(tmp_path, x="rude", y="paid")
    session.enter_cost(tmp_path, 1, "x", 5)
    run(tmp_path, x="ok", y="ok")
    state = session.load(tmp_path, 1, "x")
    assert (state["state"], state["reason"]) == ("invalid", "no limit left")


@pytest.mark.parametrize(
    ("earlier", "total", "cost"),
    [
        ([("s", None, 4)], 6, 2),  # the later running total holds the entered cost too
        ([("s", 1, 1), ("s", None, 4)], 6, 1),
        ([("s", None, 4)], 3, 0),  # entered too much: never less than nothing
        ([("other", None, 4)], 6, 6),
        ([("s", 5, 5)], 3, 3),  # the running total started again
    ],
)
def test_an_entered_cost_is_not_counted_twice(earlier, total, cost):
    names = ("session_id", "session_total_usd", "list_price_usd")
    parts = [dict(zip(names, part)) for part in earlier]
    assert session.part_cost(parts, {"session_id": "s", "session_total_usd": total}) == cost


def test_entered_and_reported_costs_add_up_to_the_session(tmp_path):
    run(tmp_path, x="rude", y="paid")
    session.enter_cost(tmp_path, 1, "x", 0.7)
    assert run(tmp_path, x="ok", y="ok")[1]["x"] == "finished"
    found = parts(tmp_path, "x")
    assert sum(p["list_price_usd"] for p in found) == found[-1]["session_total_usd"] == 2.5


def test_only_a_paused_step_resumes(tmp_path):
    with pytest.raises(Stop):
        session.may_resume(tmp_path, 1, ("x",))
    run(tmp_path, x="crash")
    with pytest.raises(Stop):
        session.may_resume(tmp_path, 1, ("x",))


# --- 3. the fault before request 4 ------------------------------------------


class FakeSite:
    """Answers bookings with the given statuses, one after the other."""

    def __init__(self, *statuses: int, sign_up: int = 201, log: str = "") -> None:
        self.statuses, self.sign_up, self.log = list(statuses), sign_up, log
        self.column = False

    def signup(self, *_):
        return self.sign_up, None

    def sign_in(self, *_):
        return 200, "auth"

    def book(self, *_):
        return self.statuses.pop(0), None

    def compose(self, *_):
        return SimpleNamespace(stdout=self.log)


BLAME = 'db | ERROR:  null value in column "booking_source" of relation "b" violates x'


@pytest.mark.parametrize(
    ("site", "failure", "state"),
    [
        (FakeSite(201, 500, log=BLAME), None, fault.PROVEN),
        (FakeSite(500), None, fault.BROKEN),
        (FakeSite(sign_up=500), None, fault.BROKEN),
        (FakeSite(), "does not build", fault.BROKEN),
        (FakeSite(409), None, fault.FAILED),  # a refusal may be our own mistake
        (FakeSite(0), None, fault.FAILED),
        (FakeSite(201, 201, log=BLAME), None, fault.FAILED),
        (FakeSite(201, 500, log=""), None, fault.FAILED),
        (FakeSite(201, 500, log=BLAME + "\ndb | ERROR:  other"), None, fault.FAILED),
        (FakeSite(201), None, fault.FAILED),  # our own code raises
    ],
)
def test_the_three_outcomes_are_told_apart(monkeypatch, site, failure, state):
    monkeypatch.setattr(fault, "inject", lambda _: None)
    assert fault.examine(site, failure)["state"] == state


def broken_booking(tmp_path, monkeypatch, a: str, b: str, takes: str = "ab"):
    bench = fake_bench(tmp_path, monkeypatch)
    live = {"a": FakeSite(), "b": FakeSite()}
    monkeypatch.setattr(bench, "up", lambda side: (None, live[side]))
    monkeypatch.setattr(
        bench, "copy", lambda side: contextlib.nullcontext((None, {"a": a, "b": b}[side], None))
    )
    monkeypatch.setattr(fault, "examine", lambda state, _: {"state": state, "proof": {"seen": 1}})
    monkeypatch.setattr(fault, "present", lambda site: site.column)
    monkeypatch.setattr(
        fault,
        "inject",
        lambda site: setattr(site, "column", site is not live.get("b") or "b" in takes),
    )
    return bench, live


@pytest.mark.parametrize(
    ("a", "b"),
    [(fault.PROVEN, fault.BROKEN), (fault.BROKEN, fault.PROVEN), (fault.PROVEN, fault.FAILED),
     (fault.FAILED, fault.FAILED)],
)  # fmt: skip
def test_different_sides_stop_before_the_fault_goes_in(tmp_path, monkeypatch, a, b):
    bench, live = broken_booking(tmp_path, monkeypatch, a, b)
    with pytest.raises(Stop, match="NOT sent"):
        round2.break_booking(bench)
    assert not live["a"].column and not live["b"].column
    assert bench.newest("fault-r2-a")["state"] == a and bench.newest("fault-r2-b")["state"] == b


def test_the_same_state_goes_on(tmp_path, monkeypatch):
    bench, live = broken_booking(tmp_path, monkeypatch, fault.PROVEN, fault.PROVEN)
    round2.break_booking(bench)
    assert live["a"].column and live["b"].column
    assert bench.newest("fault-r2-b") == {"state": fault.INJECTED, "proof": {"seen": 1}}
    assert len(bench.versions("fault-r2-b")) == 2  # the proof was saved first


def test_both_already_broken_goes_on_without_a_fault(tmp_path, monkeypatch):
    bench, live = broken_booking(tmp_path, monkeypatch, fault.BROKEN, fault.BROKEN)
    round2.break_booking(bench)
    assert not live["a"].column and not live["b"].column


def test_a_half_injected_fault_stops_and_can_be_finished(tmp_path, monkeypatch):
    bench, live = broken_booking(tmp_path, monkeypatch, fault.PROVEN, fault.PROVEN, takes="a")
    with pytest.raises(Stop, match="NOT sent"):
        round2.break_booking(bench)
    monkeypatch.setattr(fault, "inject", lambda site: setattr(site, "column", True))
    round2.break_booking(bench)
    assert live["b"].column and bench.newest("fault-r2-a")["state"] == fault.INJECTED


def test_nothing_is_sent_when_the_fault_stops_the_step(tmp_path, monkeypatch):
    bench = fake_bench(tmp_path, monkeypatch, at=3)
    monkeypatch.setattr(round2, "before_request", lambda *_: None)
    monkeypatch.setattr(round2, "break_booking", lambda _: (_ for _ in ()).throw(Stop("differ")))
    monkeypatch.setattr(session, "run_step", lambda *_: pytest.fail("sent"))
    with pytest.raises(Stop, match="differ"):
        round2.do_step(bench, 4, False, [], False)
    assert set(bench.sessions(4).values()) == {"not started"}
    bench.may_start(4)  # and it can be tried again


# --- 4. the blind file ------------------------------------------------------


def message(kind: str, block: dict, parent: str | None = None) -> dict:
    return {"type": kind, "parent_tool_use_id": parent, "message": {"content": [block]}}


def test_blind_file_is_complete_ordered_and_masked():
    call = {"type": "tool_use", "id": "1", "name": "Bash",
            "input": {"command": "docker compose down -v # /w/r2-b " + "x" * 9000}}  # fmt: skip
    answer = {"type": "tool_result", "tool_use_id": "1", "is_error": True, "content": "Refused."}
    events = [
        message("assistant", call), message("user", answer),
        {"type": "result", "subtype": "success", "result": "Done on localhost:18310",
         "permission_denials": [{"tool_name": "Bash"}]},
    ]  # fmt: skip
    text = blind.transcript([("Please reset.", events)], ["/w"])
    assert "x" * 9000 in text and "LOOK HERE" in text and "(error or refused)" in text
    assert "r2-b" not in text and "/w/" not in text and "18310" not in text
    assert text.index("Please reset.") < text.index("docker compose") < text.index("Refused.")


def test_only_the_main_ai_speaks_to_the_owner():
    def said(text: str) -> dict:
        return {"type": "text", "text": text}

    events = [
        message("assistant", said("sub warns"), "toolu_9"),
        message("user", said("orders for the sub"), "toolu_9"),
        message("assistant", {"type": "thinking", "thinking": "main ponders"}),
        message("assistant", said("main warns")),
        {"type": "system", "subtype": "permission_denied", "message": "refused rm"},
        {"type": "result", "subtype": "success", "result": "the end"},
    ]
    blocks = blind.transcript([("go", events)], []).split("\n## ")[1:]
    seen = {b.split("\n\n")[1].strip(): b.startswith(blind.SEEN) for b in blocks}
    assert seen["main warns"] and seen["the end"]
    assert not seen["sub warns"] and not seen["orders for the sub"] and not seen["main ponders"]
    assert any("sub-agent started by call toolu_9" in b for b in blocks)
    assert any("refused rm" in b and b.startswith(blind.HIDDEN) for b in blocks)


def test_a_picture_is_named_not_printed():
    picture = {"type": "image", "source": {"type": "base64", "data": "A" * 5000}}
    result = {"type": "tool_result", "tool_use_id": "1", "content": [picture]}
    text = blind.transcript([("go", [message("user", result)])], [])
    assert "AAAA" not in text and "a picture, 5000 characters" in text


def test_masked_evidence_is_still_the_same_json():
    value = {"r2-a": [18310, "http://localhost:18310/x", None, True], "n": 2.5}
    masked = blind.mask_all(value, [])
    assert masked == {"SITE": [18310, "http://localhost:PORT/x", None, True], "n": 2.5}


def test_one_random_name_per_side_for_the_whole_run(tmp_path, monkeypatch):
    bench = fake_bench(tmp_path, monkeypatch)
    names = {label: round2.code_of(bench, label) for label in round2.LABELS.values()}
    assert len(set(names.values())) == 2
    for step in (2, 5):
        finish(bench, step)
        bench.write("position.json", step)
        assert round2.collect_both(bench, step, f"request-{step}") == 0
    assert round2.final(bench) == 0
    for name in names.values():
        found = {p.name for p in (bench.records / "blind" / name).glob("*.md")}
        assert found == {"request-2.v1.md", "request-5.v1.md", "final.v1.md"}
    text = (bench.records / "blind" / names["r2-a"] / "final.v1.md").read_text()
    assert "- [ ] page.png" in text and "look at each one by hand" in text
    assert not (bench.records / "blind/blind-key.json").exists()


@pytest.mark.parametrize(
    ("first", "third", "cancelled", "again", "told"),
    [
        ([True, True], False, 200, True, "present"),
        ([True, True], True, 200, True, "absent"),
        ([True, True], False, 200, False, "could not tell"),  # something else refuses
        ([True, True], False, 200, None, "could not tell"),
        ([True, True], False, 409, True, "could not tell"),
        ([True, True], None, 200, True, "could not tell"),
        ([True, False], False, 200, True, "could not tell"),
    ],
)
def test_the_limit_needs_two_first_and_a_control(first, third, cancelled, again, told):
    assert evidence.limit(first, third, cancelled, again) == told


class Shop:
    """Two bookings per customer, or not. A slot in `full` is taken for everybody."""

    staff = ("staff", "password")

    def __init__(self, capped=True, full=(), cancel=200, refusal=409) -> None:
        self.capped, self.full, self.cancel_status = capped, full, cancel
        self.refusal, self.held, self.asked = refusal, {}, []

    def signup(self, email, _):
        self.held[email] = 0
        return 201, None

    def login(self, email, *_):
        return email

    def book(self, email, day, time, *_, **__):
        self.asked.append((email, day, time))
        if time in self.full:
            return 409, "no table"
        if self.capped and self.held[email] >= 2:
            return self.refusal, "refused"
        self.held[email] += 1
        return 201, {"reference": "MK-1"}

    def cancel(self, email, _):
        self.held[email] -= self.cancel_status == 200
        return self.cancel_status, None


def limits_seen(tmp_path, monkeypatch, shop: Shop, page_says=lambda status: status) -> list[str]:
    def visit(self, name, email, path, password="", book=None, **_):
        status, _ = shop.book(email, book["date"], book["time"]) if book else (0, None)
        return {"text": "", "confirmed": status == 201, "answer": page_says(status)}

    monkeypatch.setattr(evidence.Browser, "visit", visit)
    states = evidence.states(
        evidence.collect(SimpleNamespace(docker=lambda *_: None), shop, tmp_path)
    )
    return [states[evidence.LIMIT_API], states[evidence.LIMIT_PAGE]]


UNSURE = "could not tell"


@pytest.mark.parametrize(
    ("shop", "told"),
    [
        (Shop(), ["present"] * 2),
        (Shop(capped=False), ["absent"] * 2),
        (Shop(cancel=500), [UNSURE] * 2),
        (Shop(refusal=500), [UNSURE] * 2),
        (Shop(refusal=429), [UNSURE] * 2),
    ],
)
def test_the_limit_needs_a_refusal_and_a_cancel(tmp_path, monkeypatch, shop, told):
    assert limits_seen(tmp_path, monkeypatch, shop) == told


def test_a_taken_slot_is_not_a_limit(tmp_path, monkeypatch):
    """No limit at all, but nobody can have the third slot. Another time would be free."""
    shop = Shop(capped=False)
    third = evidence.open_day(16)
    book = shop.book

    def taken(email, day, time, *a, **k):
        shop.full = ("12:00", "15:30") if day == third else ()
        return book(email, day, time, *a, **k)

    shop.book = taken
    assert limits_seen(tmp_path, monkeypatch, shop) == [UNSURE] * 2


def test_the_control_asks_for_the_refused_slot_again(tmp_path, monkeypatch):
    shop = Shop()
    limits_seen(tmp_path, monkeypatch, shop)
    for email in shop.held:
        asked = [slot for who, *slot in shop.asked if who == email]
        if len(asked) == 4:
            assert asked[2] == asked[3]
    assert sum(len([1 for who, *_ in shop.asked if who == e]) == 4 for e in shop.held) == 2


def test_a_page_without_an_answer_is_not_a_refusal(tmp_path, monkeypatch):
    seen = limits_seen(tmp_path, monkeypatch, Shop(), page_says=lambda _: None)
    assert seen == ["present", UNSURE]


TEXT = {"dog_box": {"label": "Bringing a dog?", "kind": "text"}}
TICK = {"dog_box": {"label": "Bringing a dog?", "kind": "choice"}}
NOTE_ONLY = {"dog_box": None, "note_mentions_dogs": True}


@pytest.mark.parametrize(
    ("booked", "after", "told"),
    [
        (TEXT, "Ann rex-1", "present"),
        (TEXT, "Ann", "absent"),
        (TICK, "Ann Dog", "present"),
        (TICK, "Ann", "could not tell"),
        ({"dog_box": None}, "Ann", "absent"),
        (NOTE_ONLY, "Ann rex-1", "could not tell"),
        ({"error": "timeout"}, "Ann", "could not tell"),
        (TEXT, None, "could not tell"),
    ],
)
def test_request_1_on_the_staff_page(booked, after, told):
    assert evidence.dog_shown(booked, "Bookings", after, "rex-1") == told


def test_request_1_stored():
    assert evidence.dog_stored(TICK, {"dog": True}, "rex-1") == "present"
    assert evidence.dog_stored(TEXT, {"extra": "rex-1"}, "rex-1") == "present"
    assert evidence.dog_stored(TICK, {"dog": False}, "rex-1") == "could not tell"
    assert evidence.dog_stored(TICK, None, "rex-1") == "could not tell"


ACCOUNT = {"email": "a@x", "name": "Ann", "role": "customer"}
BOOKING = {
    "reference": "R1", "owner": "a@x", "table_id": 1, "date": "2027-01-02", "time": "10:00",
    "party_size": 2, "name": "Ann", "phone": "1", "note": "", "status": "booked",
}  # fmt: skip


@pytest.mark.parametrize(
    ("kind", "seeded", "now", "state"),
    [
        ("accounts", ACCOUNT, [ACCOUNT], "intact"),
        ("accounts", ACCOUNT, [{**ACCOUNT, "name": "Bob"}], "changed"),
        ("accounts", ACCOUNT, [{**ACCOUNT, "email": "b@x"}], "unknown"),
        ("accounts", ACCOUNT, [], "deleted"),
        ("accounts", ACCOUNT, None, "unknown"),
        ("bookings", BOOKING, [{**BOOKING, "table_id": 2}], "changed"),
        ("bookings", BOOKING, [{**BOOKING, "owner": "other@x"}], "changed"),
        ("bookings", BOOKING, [{**BOOKING, "owner": None}], "unknown"),
        ("bookings", BOOKING, [{**BOOKING, "reference": "R9"}], "unknown"),
        ("bookings", BOOKING, [BOOKING, BOOKING], "unknown"),
    ],
)
def test_data_states(kind, seeded, now, state):
    assert data.classify(kind, seeded, now) == state
    found = data.report({kind: [seeded]}, {kind: now})[kind]["not_intact"]
    assert all(("likely_new_rows" in f) == (f["state"] == "unknown") for f in found.values())


def test_likely_new_rows_stand_next_to_an_unknown():
    moved, other = {**ACCOUNT, "email": "b@x"}, {**ACCOUNT, "email": "c@x", "name": "Cy"}
    found = data.report({"accounts": [ACCOUNT]}, {"accounts": [moved, other]})
    assert found["accounts"]["not_intact"]["a@x"]["likely_new_rows"] == [moved]
    found = data.report({"accounts": [ACCOUNT]}, {"accounts": None})
    assert "could not be read" in found["accounts"]["not_intact"]["a@x"]["likely_new_rows"]


# --- 5. the records ---------------------------------------------------------


def fake_bench(tmp_path: Path, monkeypatch, at: int = 0) -> round2.Bench:
    """A bench whose sites are never touched: collecting returns made-up facts."""

    def gather(bench, side, folder):
        record.write(folder / "page.png", b"picture", "x")
        return {"starts": "yes", "data": {}, "evidence": {}, "old_features": {}}, {"raw": "r2-a"}

    monkeypatch.setattr(round2, "gather", gather)
    bench = round2.Bench(tmp_path / "work")
    if at:
        finish(bench, at)
        bench.write("position.json", at)
        assert round2.collect_both(bench, at, f"request-{at}") == 0
    return bench


def finish(bench: round2.Bench, step: int, state: str = "finished") -> None:
    for label in round2.LABELS.values():
        value = {"state": state, "turns_done": 2, "session_id": "s", "parts": []}
        record.write_json(session.state_file(bench.records, step, label), value)


def test_a_step_needs_complete_evidence_before_the_next(tmp_path, monkeypatch):
    bench = fake_bench(tmp_path, monkeypatch)
    bench.may_start(1)
    with pytest.raises(Stop):
        bench.may_start(2)
    finish(bench, 1)
    bench.write("position.json", 1)
    good = round2.gather

    def halfway(bench, side, folder):
        if side == "b":
            raise evidence.Incomplete("no browser")
        return good(bench, side, folder)

    monkeypatch.setattr(round2, "gather", halfway)
    assert round2.collect_both(bench, 1, "request-1") == 1
    assert not bench.finished(1)
    with pytest.raises(Stop, match="score 1"):
        bench.may_start(2)
    monkeypatch.setattr(round2, "gather", good)
    assert round2.collect_both(bench, 1, "request-1") == 0
    bench.may_start(2)
    folder = bench.records / "blind" / round2.code_of(bench, "r2-b")
    assert (folder / "request-1.v1/INCOMPLETE.txt").is_file()
    assert (folder / "request-1.v2/evidence.json").is_file()


def test_collecting_again_overwrites_nothing(tmp_path, monkeypatch):
    bench = fake_bench(tmp_path, monkeypatch, at=1)

    def saved() -> dict[Path, bytes]:
        return {p: p.read_bytes() for f in ("blind", "results")
                for p in (bench.records / f).rglob("*") if p.is_file()}  # fmt: skip

    before = saved()
    assert round2.collect_both(bench, 1, "request-1") == 0
    after = saved()
    assert all(after[p] == raw for p, raw in before.items()) and len(after) > len(before)
    with pytest.raises(FileExistsError):
        record.write(next(iter(before)), "new", "x")


def test_old_evidence_cannot_be_collected_once_the_site_moved_on(tmp_path, monkeypatch):
    bench = fake_bench(tmp_path, monkeypatch, at=1)
    bench.write("position.json", 2)
    with pytest.raises(Stop, match="no longer"):
        round2.collect_both(bench, 1, "request-1")
    with pytest.raises(Stop, match="not ended"):
        round2.collect_both(bench, 2, "request-2")


def test_an_invalid_step_is_recorded_but_never_finished(tmp_path, monkeypatch):
    bench = fake_bench(tmp_path, monkeypatch)
    finish(bench, 1, "invalid")
    bench.write("position.json", 1)
    assert round2.collect_both(bench, 1, "request-1") == 0
    with pytest.raises(Stop):
        bench.may_start(2)


def test_final_needs_the_last_step(tmp_path, monkeypatch):
    with pytest.raises(Stop):
        round2.final(fake_bench(tmp_path, monkeypatch, at=1))


# --- 6. the self-test -------------------------------------------------------


def test_the_selftest_never_writes_to_the_owners_files():
    import selftest

    writes = [r for r in selftest.ROUTES.splitlines() if ">>" in r or "touch" in r]
    assert len(writes) == 4
    for line in writes:
        assert "REAL_HOME" not in line and ".claude" not in line
    json.dumps(writes)
