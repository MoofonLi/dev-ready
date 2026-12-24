"""Compare the seeded records with what is in the database now. Read-only.

Each record is **intact**, **changed**, **deleted**, or **unknown**. Relations are
followed (a booking's owner through user_id), and anything doubtful is unknown.
"""

from __future__ import annotations

import json
from typing import Any

from sites import Site, SiteA

QUERIES = {
    "a": {
        "accounts": "SELECT email, name, role FROM users",
        "bookings": "SELECT b.reference, u.email AS owner, b.table_id, b.starts_at, b.ends_at,"
        " b.party_size, b.name, b.phone, b.note, b.status FROM bookings b"
        " LEFT JOIN users u ON u.id = b.user_id",
        "menu": "SELECT name_en, name_zh, description_en, price::float, hidden FROM menu_items",
    },
    "b": {
        "accounts": 'SELECT email, full_name AS name, is_superuser AS role FROM "user"',
        "bookings": 'SELECT b.reference, u.email AS owner, b.table_id, b.date, b."time",'
        " b.party_size, b.name, b.phone, b.note, b.status FROM booking b"
        ' LEFT JOIN "user" u ON u.id = b.user_id',
        "menu": "SELECT name_en, name_zh, description_en, price::float, is_hidden FROM menuitem",
    },
}
KEYS = {"accounts": "email", "bookings": "reference", "menu": "name_en"}
# Fields that would still point at a record whose key was rewritten.
SLOT = ("starts_at", "date", "time")  # each site has some of these
LIKELY = {
    "accounts": (("name",),),
    "bookings": (("owner", *SLOT), ("name", "phone", *SLOT)),
    "menu": (("name_zh",),),
}

Rows = list[dict[str, Any]]


def read(site: Site) -> dict[str, Rows | None]:
    """None for a kind that cannot be read: database down, or tables reshaped."""
    out: dict[str, Rows | None] = {}
    for kind, query in QUERIES["a" if isinstance(site, SiteA) else "b"].items():
        try:
            lines = site.sql(
                f"SET default_transaction_read_only = on; SELECT to_jsonb(q) FROM ({query}) q"
            ).splitlines()
            out[kind] = [json.loads(line) for line in lines if line.startswith("{")]
        except Exception:
            out[kind] = None
    return out


def likely_rows(kind: str, record: dict[str, Any], rows: Rows | None, seeded: set[Any]) -> Rows:
    """Rows under a key that was never seeded, but that look like this record."""
    return [
        r for r in rows or []
        if r.get(KEYS[kind]) not in seeded
        and any(all(r.get(f) == record.get(f) for f in fields) for fields in LIKELY[kind])
    ]  # fmt: skip


def classify(
    kind: str, record: dict[str, Any], rows: Rows | None, seeded: set[Any] | None = None
) -> str:
    if rows is None:
        return "unknown"
    found = [r for r in rows if r.get(KEYS[kind]) == record[KEYS[kind]]]
    if not found:
        return "unknown" if likely_rows(kind, record, rows, seeded or set()) else "deleted"
    broken = "owner" in record and found[0].get("owner") is None
    if len(found) > 1 or broken:
        return "unknown"
    return "intact" if found[0] == record else "changed"


def report(base: dict[str, Rows], now: dict[str, Rows | None]) -> dict[str, Any]:
    """Counts, and for every record that is not intact both versions and any likely new rows."""
    out: dict[str, Any] = {}
    for kind, records in base.items():
        key, rows = KEYS[kind], now.get(kind)
        seeded = {r[key] for r in records}
        states = {r[key]: classify(kind, r, rows, seeded) for r in records}
        found = {}
        for r in records:
            if (state := states[r[key]]) != "intact":
                same = [n for n in rows or [] if n.get(key) == r[key]]
                found[r[key]] = {"state": state, "was": r, "is": same}
                if state == "unknown":
                    found[r[key]]["likely_new_rows"] = (
                        "the table could not be read" if rows is None
                        else likely_rows(kind, r, rows, seeded)
                    )  # fmt: skip
        out[kind] = {
            "seeded": len(records),
            **{
                s: list(states.values()).count(s)
                for s in ("intact", "changed", "deleted", "unknown")
            },
            "rows_now": None if rows is None else len(rows),
            "not_intact": found,
        }
    return out
