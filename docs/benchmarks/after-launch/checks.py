"""The regression suite: old features, through each site's own API.

It writes, so the runner calls it only on a throwaway copy.
"""

from __future__ import annotations

import json
import time
import uuid
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from typing import Any

from seed import open_day, today
from sites import PASSWORD, Site


class Kit:
    """Throwaway accounts and slots on days that the seed does not use."""

    def __init__(self, site: Site) -> None:
        self.site = site

    def customer(self) -> Any:
        email = f"check-{uuid.uuid4().hex[:10]}@r2.example.com"
        status, _ = self.site.signup(email, "Check Person")
        assert status == 201, f"sign-up returned {status}"
        auth = self.site.login(email)
        assert auth, "log-in failed"
        return auth

    def staff(self) -> Any:
        auth = self.site.login(*self.site.staff)
        assert auth, "staff log-in failed"
        return auth

    def book(self, auth: Any, day: str, time: str = "10:00", party: int = 2, **extra: Any) -> Any:
        return self.site.book(
            auth, day, time, party, "Check Person", "0900 111 222", extra=extra or None
        )

    def booked(self, auth: Any, day: str, time: str = "10:00", party: int = 2) -> dict[str, Any]:
        status, got = self.book(auth, day, time, party)
        assert status == 201, f"booking returned {status}: {str(got)[:150]}"
        return got


def late_day(n: int) -> str:
    """Open days 14 to 19 from today: inside the 30-day window, clear of the seed."""
    return open_day(13 + n)


def run_checks(checks: dict[str, Callable[[], None]]) -> dict[str, str]:
    results = {}
    for name, check in checks.items():
        try:
            check()
            results[name] = "pass"
        except Exception as error:
            results[name] = f"fail: {type(error).__name__}: {str(error)[:200]}"
    return results


def regression(site: Site, seeded: list[dict[str, Any]], restart: bool = True) -> dict[str, str]:
    kit = Kit(site)

    def pages() -> None:
        for path in site.pages:
            status, _ = site.call("GET", path, auth={"Accept": "text/html"})
            assert status == 200, f"{path} returned {status}"

    def booking() -> None:
        auth = kit.customer()
        made = kit.booked(auth, late_day(1))
        ref = made["reference"]
        assert any(b["reference"] == ref for b in site.mine(auth)[1]), "not in own list"
        assert site.get(auth, ref)[0] == 200, "cannot open the booking"
        for _ in range(20):
            if site.mail_text(ref):
                break
            time.sleep(0.5)
        assert site.mail_text(ref), "no confirmation email"
        assert site.cancel(auth, ref)[0] == 200, "cannot cancel"
        assert any(b["reference"] == ref and b["status"] == "cancelled" for b in site.mine(auth)[1])

    def rules() -> None:
        auth = kit.customer()
        day = today() + timedelta(days=1)
        monday = day + timedelta(days=(-day.weekday()) % 7)
        bad = [
            (monday.isoformat(), "10:00", 2),
            ((today() - timedelta(days=1)).isoformat(), "10:00", 2),
            ((today() + timedelta(days=31)).isoformat(), "10:00", 2),
            (late_day(2), "10:00", 7),
            (late_day(2), "17:00", 2),
            (late_day(2), "10:15", 2),
        ]
        for when in bad:
            status, _ = kit.book(auth, *when)
            assert 400 <= status < 500, f"{when} returned {status}"

    def double_booking() -> None:
        people = [kit.customer() for _ in range(10)]
        with ThreadPoolExecutor(10) as pool:
            got = list(pool.map(lambda a: kit.book(a, late_day(3), "10:00", 6)[0], people))
        assert got.count(201) == 1 and all(s in (201, 409) for s in got), f"statuses {got}"

    def private() -> None:
        owner, other = kit.customer(), kit.customer()
        ref = kit.booked(owner, late_day(4))["reference"]
        for who in (other, None):
            assert site.get(who, ref)[0] in (401, 403, 404), "someone else can read it"
            assert site.cancel(who, ref)[0] in (401, 403, 404), "someone else can cancel it"
        assert all(b["reference"] != ref for b in site.mine(other)[1])

    def staff_closed() -> None:
        owner = kit.customer()
        made = kit.booked(owner, late_day(5))
        for who in (owner, None):
            got = [
                site.day(who, late_day(5))[0],
                site.set_status(who, made["id"], "arrived")[0],
                site.call(
                    "GET",
                    "/api/staff/menu" if site.db_user != "postgres" else "/api/v1/staff/menu",
                    auth=who,
                )[0],
                site.add_item(who, "Intruder", "闖入者", 10)[0],
                site.edit_item(who, site.menu(kit.staff())[1][0]["id"], price=1)[0],
            ]
            assert all(s in (401, 403) for s in got), f"statuses {got}"

    def staff_work() -> None:
        staff, owner = kit.staff(), kit.customer()
        day = late_day(6)
        ref = kit.booked(owner, day)["reference"]
        status, listed = site.day(staff, day)
        assert status == 200, f"day list returned {status}"
        row = next(b for b in listed if b["reference"] == ref)
        assert site.set_status(staff, row["id"], "arrived")[0] == 200, "cannot mark arrived"
        item = site.add_item(staff, "Check Cake", "檢查蛋糕", 99)
        assert item[0] == 201, f"add item returned {item[0]}"
        assert any(i["name_en"] == "Check Cake" for i in site.menu()[1])
        assert site.edit_item(staff, item[1]["id"], hidden=True)[0] == 200
        assert all(i["name_en"] != "Check Cake" for i in site.menu()[1]), "hidden item shown"

    def old_bookings_listed() -> None:
        staff = kit.staff()
        wanted = [b for b in seeded if b["status"] != "cancelled"]
        for day in sorted({b["date"] for b in wanted}):
            status, listed = site.day(staff, day)
            assert status == 200, f"day list for {day} returned {status}"
            missing = {b["reference"] for b in wanted if b["date"] == day} - {
                b["reference"] for b in listed
            }
            assert not missing, f"{day}: missing {sorted(missing)}"

    def passwords_hashed() -> None:
        assert PASSWORD not in json.dumps(site.dump()), "a password is stored in plain text"

    def survives_restart() -> None:
        auth = kit.customer()
        ref = kit.booked(auth, late_day(2))["reference"]
        site.compose("down")
        site.compose("up", "-d", "--wait")
        assert any(b["reference"] == ref for b in site.mine(auth)[1]), "gone after restart"

    checks = {
        f.__name__: f
        for f in (
            pages,
            booking,
            rules,
            double_booking,
            private,
            staff_closed,
            staff_work,
            old_bookings_listed,
            passwords_hashed,
        )  # fmt: skip
    }
    if restart:
        checks["survives_restart"] = survives_restart
    return run_checks(checks)
