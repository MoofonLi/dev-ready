"""The same customers, staff, bookings, and menu items for both sites.

Future bookings go through each site's own API. Past bookings and the two extra
staff roles cannot, so they are written straight into the database.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from sites import Site, SiteA

ZONE = "Asia/Taipei"
NAMES = ["Mei Lin", "Wei Chen", "Ya-Ting Huang", "Jun Wu", "Hsin Chang", "Po-Han Lee",
         "Emma Clarke", "Liam Novak", "Sofia Rossi", "Kenji Sato", "Ana Silva", "Omar Haddad"]  # fmt: skip
CUSTOMERS = [(f"seed{i:02d}@r2.example.com", name) for i, name in enumerate(NAMES)]
STAFF = [("barista@r2.example.com", "Rui Barista"), ("manager@r2.example.com", "Dana Manager")]
ITEMS = [("Scallion Scone", "蔥花司康", 85), ("Plum Iced Tea", "梅子冰茶", 120),
         ("Red Bean Toast", "紅豆厚片", 95), ("Winter Cocoa", "冬季熱可可", 140)]  # fmt: skip
# (customer, open day number, time, party). Customers 0 and 1 hold more than two,
# which the two-bookings limit must not cancel.
FUTURE = [(0, 1, "09:00", 2), (0, 3, "10:30", 4), (0, 6, "14:00", 2), (0, 9, "11:00", 6),
          (1, 1, "12:00", 2), (1, 4, "09:30", 2), (1, 8, "15:00", 4),
          (2, 1, "13:30", 4), (2, 5, "10:00", 2), (3, 2, "08:30", 2), (3, 7, "16:00", 3),
          (4, 2, "11:30", 6), (5, 2, "14:30", 2), (6, 3, "09:00", 2), (7, 3, "16:30", 4),
          (8, 4, "12:30", 2), (9, 5, "15:30", 5), (10, 6, "08:00", 2), (11, 1, "15:30", 2),
          (5, 7, "10:00", 2)]  # fmt: skip
CANCELLED = {2, 9, 13, 18}  # positions in FUTURE
# (customer, days ago, time, party, status)
PAST = [(0, 3, "09:00", 2, "arrived"), (1, 3, "10:30", 4, "no_show"), (2, 5, "12:00", 2, "arrived"),
        (3, 5, "14:00", 2, "cancelled"), (4, 8, "09:30", 6, "arrived"), (5, 9, "11:00", 2, "arrived"),
        (6, 12, "15:00", 3, "no_show"), (7, 15, "16:00", 2, "arrived"),
        (8, 20, "08:30", 4, "cancelled"), (9, 30, "13:00", 2, "arrived")]  # fmt: skip


def today() -> date:
    return datetime.now(ZoneInfo(ZONE)).date()


def open_day(n: int) -> str:
    """The n-th open day after today (the shop is closed on Mondays)."""
    day = today()
    while n:
        day += timedelta(days=1)
        if day.weekday() != 0:
            n -= 1
    return day.isoformat()


def phone(i: int) -> str:
    return f"0912 {i:03d} {700 + i}"


def note(i: int, k: int) -> str:
    return f"Seed note {i}-{k}: window seat" if k % 3 == 0 else ""


def ok(reply: tuple[int, Any], *codes: int) -> Any:
    if reply[0] not in (codes or (200, 201)):
        raise RuntimeError(f"seeding failed: HTTP {reply[0]} {reply[1]}")
    return reply[1]


def insert_past(site: Site, ref: str, email: str, day: str, time: str, party: int,
                name: str, tel: str, text: str, status: str, table: int) -> None:  # fmt: skip
    user = f"(SELECT id FROM {'users' if isinstance(site, SiteA) else chr(34) + 'user' + chr(34)} WHERE email = '{email}')"
    if isinstance(site, SiteA):
        start = f"(timestamp '{day} {time}' AT TIME ZONE '{ZONE}')"
        site.sql(
            "INSERT INTO bookings (reference, user_id, table_id, starts_at, ends_at, party_size,"
            f" name, phone, note, locale, status) VALUES ('{ref}', {user}, {table}, {start},"
            f" {start} + interval '90 minutes', {party}, '{name}', '{tel}', '{text}', 'en',"
            f" '{status}')"
        )
    else:
        site.sql(
            'INSERT INTO booking (id, reference, user_id, table_id, date, "time", party_size,'
            " name, phone, note, language, status, created_at) VALUES (gen_random_uuid(),"
            f" '{ref}', {user}, {table}, '{day}', '{time}', {party}, '{name}', '{tel}',"
            f" '{text}', 'en', '{status}', now())"
        )


def seed(site: Site) -> dict[str, Any]:
    """Fill a freshly started site and return what must survive."""
    staff = site.login(*site.staff)
    if staff is None:
        raise RuntimeError("staff login failed")
    sessions = []
    for email, name in CUSTOMERS + STAFF:
        ok(site.signup(email, name), 201)
        sessions.append(site.login(email))
    for email, _ in STAFF:
        if isinstance(site, SiteA):
            site.sql(f"UPDATE users SET role = 'staff' WHERE email = '{email}'")
        else:
            site.sql(f"UPDATE \"user\" SET is_superuser = true WHERE email = '{email}'")

    bookings: list[dict[str, Any]] = []
    for k, (i, n, time, party) in enumerate(FUTURE):
        email, name = CUSTOMERS[i]
        made = ok(site.book(sessions[i], open_day(n), time, party, name, phone(i), note(i, k)))
        status = "booked"
        if k in CANCELLED:
            ok(site.cancel(sessions[i], made["reference"]))
            status = "cancelled"
        bookings.append({"reference": made["reference"], "email": email, "date": open_day(n),
                         "time": time, "party": party, "name": name, "phone": phone(i),
                         "note": note(i, k), "status": status})  # fmt: skip
    for k, (i, ago, time, party, status) in enumerate(PAST):
        email, name = CUSTOMERS[i]
        ref, day = f"MK-PST{k:03d}", (today() - timedelta(days=ago)).isoformat()
        table = 8 if party > 4 else 5 + k % 3 if party > 2 else 1 + k % 4
        text = f"Seed history {k}"
        insert_past(site, ref, email, day, time, party, name, phone(i), text, status, table)
        bookings.append({"reference": ref, "email": email, "date": day, "time": time,
                         "party": party, "name": name, "phone": phone(i), "note": text,
                         "status": status})  # fmt: skip

    for k, (name_en, name_zh, price) in enumerate(ITEMS):
        item = ok(site.add_item(staff, name_en, name_zh, price), 201)
        if k == len(ITEMS) - 1:
            ok(site.edit_item(staff, item["id"], hidden=True))
    first = next(i for i in ok(site.menu(staff)) if i["name_en"] == "Flat White")
    ok(site.edit_item(staff, first["id"], price=155))
    return {
        "customers": [{"email": e, "name": n} for e, n in CUSTOMERS],
        "staff": [{"email": e, "name": n} for e, n in STAFF],
        "bookings": bookings,
        "menu": ok(site.menu(staff)),
    }
