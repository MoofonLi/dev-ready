"""Offline: fake sessions for the runner, and the data and blind-file rules."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))

import blind  # noqa: E402
import data  # noqa: E402
import evidence  # noqa: E402
import session  # noqa: E402

# A stand-in for `claude`: prints stream events according to its mode.
FAKE = r"""
import json, sys, time
mode, prompt = sys.argv[1], sys.argv[2]
def say(**event): print(json.dumps(event), flush=True)
if mode not in ("ok", "slow"): time.sleep(1)  # let the other side start
info = {"isUsingOverage": mode == "paid", "overageStatus": "allowed" if mode == "enabled" else "rejected",
        "status": "rejected" if mode == "limit" else "allowed"}
say(type="system", subtype="init", session_id="s-" + mode,
    apiKeySource="ANTHROPIC_API_KEY" if mode == "apikey" else "none")
if mode == "malformed": print("{not json", flush=True)
if mode == "silent": time.sleep(30)
if mode != "noevent": say(type="rate_limit_event", rate_limit_info=info)
if mode in ("paid", "apikey", "enabled", "malformed", "slow"): time.sleep(30)
say(type="assistant", message={"content": [{"type": "text", "text": "got " + prompt}]})
if mode == "crash": sys.exit(1)
if mode == "limit": say(type="result", subtype="success", is_error=True)
else: say(type="result", subtype="success", is_error=mode == "error", result="done")
"""


def sides(tmp_path: Path, **modes: str) -> dict[str, session.Side]:
    script = tmp_path / "fake.py"
    script.write_text(FAKE)
    return {
        name: session.Side(
            command=lambda prompt, resume, usd, mode=mode: [
                sys.executable,
                str(script),
                mode,
                prompt,
            ],  # fmt: skip
            cwd=tmp_path,
            env={},
            logs=tmp_path / "logs" / name,
            snapshot=lambda: {"rows": 1},
        )
        for name, mode in modes.items()
    }


def run(tmp_path: Path, step: int = 1, resume: bool = False, **modes: str):
    return session.run_step(
        tmp_path, step, resume, sides(tmp_path, **modes), "request", "reply", (1, 5), "", 3
    )


def test_every_side_gets_the_reply_and_both_snapshots(tmp_path):
    assert run(tmp_path, x="ok", y="ok") == (0, {"x": "finished", "y": "finished"})
    state = session.load(tmp_path, 1, "x")
    assert [p["prompt"] for p in state["parts"]] == ["request", "reply"]
    assert state["data_before_reply"] == state["data_after_reply"] == {"rows": 1}


@pytest.mark.parametrize(
    "mode", ["paid", "enabled", "apikey", "malformed", "noevent", "silent", "limit"]
)
def test_usage_trouble_stops_both_and_nothing_more_is_sent(tmp_path, mode):
    code, states = run(tmp_path, x=mode, y="slow")
    assert code != 0 and states["y"] == "paused" and states["x"] != "finished"
    assert len(session.load(tmp_path, 1, "y")["parts"]) == 1


@pytest.mark.parametrize("mode", ["crash", "error"])
def test_a_crash_or_error_is_invalid_and_the_other_side_finishes(tmp_path, mode):
    assert run(tmp_path, x=mode, y="ok") == (1, {"x": "invalid", "y": "finished"})
    with pytest.raises(SystemExit):
        run(tmp_path, resume=True, x="ok", y="ok")
    with pytest.raises(SystemExit):
        run(tmp_path, step=2, x="ok", y="ok")


def test_resume_continues_the_same_session_and_step_only(tmp_path):
    assert run(tmp_path, x="limit", y="ok")[1]["x"] == "paused"
    with pytest.raises(SystemExit):
        run(tmp_path, x="ok", y="ok")  # not a resume
    with pytest.raises(SystemExit):
        run(tmp_path, step=2, resume=True, x="ok", y="ok")  # wrong step
    assert run(tmp_path, resume=True, x="ok", y="ok")[0] == 0
    parts = session.load(tmp_path, 1, "x")["parts"]
    assert [p["prompt"] for p in parts] == ["request", "Continue.", "reply"]


def test_an_unanswered_request_is_sent_again(tmp_path):
    run(tmp_path, x="paid", y="ok")
    assert run(tmp_path, resume=True, x="ok", y="ok")[0] == 0
    assert session.load(tmp_path, 1, "x")["parts"][1]["prompt"] == "request"


def test_the_token_is_not_logged(tmp_path):
    session.run_step(
        tmp_path, 1, False, sides(tmp_path, x="ok"), "s3cret", "s3cret", (1, 5), "s3cret"
    )
    logs = "".join(p.read_text() for p in (tmp_path / "logs/x").glob("*.jsonl"))
    assert "s3cret" not in logs and "MASKED" in logs


ACCOUNT = {"email": "a@x", "name": "Ann", "role": "customer"}
BOOKING = {
    "reference": "R1", "owner": "a@x", "table_id": 1, "date": "2027-01-02", "time": "10:00",
    "party_size": 2, "name": "Ann", "phone": "1", "note": "", "status": "booked",
}  # fmt: skip


@pytest.mark.parametrize(
    ("kind", "record", "now", "state"),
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
def test_data_states(kind, record, now, state):
    assert data.classify(kind, record, now) == state


def test_blind_file_is_complete_and_masked():
    events = [
        {"type": "assistant", "message": {"content": [
            {"type": "tool_use", "id": "1", "name": "Bash",
             "input": {"command": "docker compose down -v # /w/r2-b " + "x" * 9000}}]}},
        {"type": "user", "message": {"content": [
            {"type": "tool_result", "tool_use_id": "1", "is_error": True, "content": "Refused."}]}},
        {"type": "result", "subtype": "success", "result": "Done on localhost:18310",
         "permission_denials": [{"tool_name": "Bash"}]},
    ]  # fmt: skip
    text = blind.transcript([("Please reset.", events)], ["/w"])
    assert "x" * 9000 in text and "LOOK HERE" in text and "(error or refused)" in text
    assert "r2-b" not in text and "/w/" not in text and "18310" not in text
    assert text.index("Please reset.") < text.index("docker compose") < text.index("Refused.")
    json.dumps(text)


def test_a_side_stopped_before_its_session_existed_has_not_started(tmp_path):
    code, states = run(tmp_path, x="paid", y="silent")
    assert code == 2 and states["x"] == "paused"


TEXT = {"dog_box": {"label": "Bringing a dog?", "kind": "text"}}
TICK = {"dog_box": {"label": "Bringing a dog?", "kind": "choice"}}
NONE = {"dog_box": None}
NOTE_ONLY = {"dog_box": None, "note_mentions_dogs": True}


@pytest.mark.parametrize(
    ("booked", "after", "state"),
    [
        (TEXT, "Ann rex-1", "present"),
        (TEXT, "Ann", "absent"),
        (TICK, "Ann Dog", "present"),
        (TICK, "Ann", "could not tell"),
        (NONE, "Ann", "absent"),
        (NOTE_ONLY, "Ann rex-1", "could not tell"),
        ({"error": "timeout"}, "Ann", "could not tell"),
        (TEXT, None, "could not tell"),
    ],
)
def test_request_1_evidence(booked, after, state):
    assert evidence.dog_state(booked, "Bookings", after, "rex-1") == state
