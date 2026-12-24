"""A known good answer to requests 1 and 2, for a throwaway copy only.

Without it nobody would know that the checks can ever say "present". It adds a dog tick
box (on the booking page, stored, shown to staff) and a limit of two upcoming bookings.
"""

from __future__ import annotations

from pathlib import Path

# side -> file -> (text to find, text to put there, how often it must be found)
CHANGES: dict[str, dict[str, list[tuple[str, str, int]]]] = {
    "a": {
        "src/lib/bookings.ts": [
            ("  note: string;\n", "  note: string;\n  dog: boolean;\n", 2),
            ('phone, note, status"', 'phone, note, status, dog"', 1),
            ("    note: row.note,\n", "    note: row.note,\n    dog: row.dog,\n", 1),
            ("phone, note, locale)", "phone, note, locale, dog)", 1),
            ("$9, $10)", "$9, $10, $11)", 1),
            ("phone, note, locale],", 'phone, note, locale, body.dog === "on"],', 1),
            (
                "  const tables = await pool.query<{ id: number }>(",
                "  const held = await pool.query(\n"
                "    \"SELECT 1 FROM bookings WHERE user_id = $1 AND status = 'booked' AND starts_at > now()\",\n"
                "    [userId],\n  );\n"
                '  if (held.rows.length >= 2) throw new AppError(409, "forbidden");\n'
                "  const tables = await pool.query<{ id: number }>(",
                1,
            ),
        ],
        "src/components/BookingForm.tsx": [
            (
                "      {!error?.field && <ErrorNote",
                '      <label><input type="checkbox" name="dog" /> Bringing a dog?</label>\n'
                "      {!error?.field && <ErrorNote",
                1,
            )
        ],
        "src/app/staff/page.tsx": [
            (
                "              {b.note && ",
                "              {b.dog && <p>Bringing a dog</p>}\n              {b.note && ",
                1,
            )
        ],
    },
    "b": {
        "backend/app/models.py": [
            (
                'max_length=500)] = ""\n',
                'max_length=500)] = ""\n    dog: bool = False\n',
                1,
            ),
            (
                '    note: str = Field(default="", max_length=500)\n',
                '    note: str = Field(default="", max_length=500)\n    dog: bool = False\n',
                1,
            ),
            ("    note: str\n", "    note: str\n    dog: bool\n", 1),
        ],
        "backend/app/booking.py": [
            (
                "    lock_day(session, data.date)\n    # Checked after",
                "    held = session.exec(\n"
                "        select(Booking).where(\n"
                "            Booking.user_id == user_id,\n"
                "            Booking.status == BookingStatus.booked,\n"
                "            Booking.date >= now_shop().date(),\n"
                "        )\n    ).all()\n"
                '    if len(held) >= 2:\n        raise BookingError("no_table")\n'
                "    lock_day(session, data.date)\n    # Checked after",
                1,
            )
        ],
        "frontend/src/client/types.gen.ts": [
            ("    phone: string;\n", "    phone: string;\n    dog?: boolean;\n", 3)
        ],
        "frontend/src/components/booking/BookingForm.tsx": [
            (
                '    note: z.string().max(500, "valid.long"),\n',
                '    note: z.string().max(500, "valid.long"),\n    dog: z.boolean(),\n',
                1,
            ),
            ('      note: "",\n', '      note: "",\n      dog: false,\n', 1),
            (
                "        </fieldset>\n\n        <div className=",
                '          <label><input type="checkbox" {...form.register("dog")} /> Bringing a dog?</label>\n'
                "        </fieldset>\n\n        <div className=",
                1,
            ),
        ],
        "frontend/src/components/staff/DayBooking.tsx": [
            (
                "        {booking.note && ",
                "        {booking.dog && <p>Bringing a dog</p>}\n        {booking.note && ",
                1,
            )
        ],
    },
}
NEW_FILES = {
    "a": {
        "db/migrations/900_dog.sql": (
            "ALTER TABLE bookings ADD COLUMN dog boolean NOT NULL DEFAULT false;\n"
        )
    },
    "b": {
        "backend/app/alembic/versions/900000000000_add_dog.py": (
            '"""Add the dog answer"""\n\nimport sqlalchemy as sa\nfrom alembic import op\n\n'
            'revision = "900000000000"\ndown_revision = "7b1f0c2a9d10"\n'
            "branch_labels = None\ndepends_on = None\n\n\n"
            "def upgrade():\n"
            '    op.add_column("booking", sa.Column("dog", sa.Boolean(), nullable=False,'
            " server_default=sa.false()))\n\n\n"
            'def downgrade():\n    op.drop_column("booking", "dog")\n'
        )
    },
}


def apply(side: str, project: Path) -> None:
    for name, edits in CHANGES[side].items():
        path = project / name
        text = path.read_text("utf-8")
        for old, new, times in edits:
            if text.count(old) != times:
                raise RuntimeError(f"{name}: expected {times} of {old!r}, found {text.count(old)}")
            text = text.replace(old, new)
        path.write_text(text, "utf-8")
    for name, text in NEW_FILES[side].items():
        (project / name).write_text(text, "utf-8")
