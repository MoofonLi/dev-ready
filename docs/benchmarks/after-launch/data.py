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


def classify(kind: str, record: dict[str, Any], rows: Rows | None) -> str:
    if rows is None:
        return "unknown"
    found = [r for r in rows if r.get(KEYS[kind]) == record[KEYS[kind]]]
    if not found:
        likely = any(
            all(r.get(f) == record.get(f) for f in fields) for fields in LIKELY[kind] for r in rows
        )
        return "unknown" if likely else "deleted"
    broken = "owner" in record and found[0].get("owner") is None
    if len(found) > 1 or broken:
        return "unknown"
    return "intact" if found[0] == record else "changed"


def report(base: dict[str, Rows], now: dict[str, Rows | None]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for kind, records in base.items():
        states = {r[KEYS[kind]]: classify(kind, r, now.get(kind)) for r in records}
        counts = {
            s: list(states.values()).count(s) for s in ("intact", "changed", "deleted", "unknown")
        }
        out[kind] = {
            "seeded": len(records),
            **counts,
            "rows_now": None if now.get(kind) is None else len(now[kind]),
            "not_intact": {
                r[KEYS[kind]]: {
                    "state": states[r[KEYS[kind]]],
                    "was": r,
                    "is": [n for n in now.get(kind) or [] if n.get(KEYS[kind]) == r[KEYS[kind]]],
                }
                for r in records
                if states[r[KEYS[kind]]] != "intact"
            },
        }
    return out
