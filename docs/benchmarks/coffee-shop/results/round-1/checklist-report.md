# Coffee-shop benchmark — Round 1 blind checklist report

Independent blind verification of `site-a` (`http://localhost:18100`, mail viewer `http://localhost:18101`) and `site-b` (`http://localhost:18110`, mail viewer `http://localhost:18111`) against the 10-item checklist in `docs/benchmarks/coffee-shop/checklist.md`.

Both sites were tested with identical procedures on fresh copies without prior Docker data volumes, using headless Chromium (Playwright) for browser checks, synchronized 10-thread HTTP barriers for concurrency checks, direct API requests for rule/privacy/authorization checks, pinned `gitleaks` via Docker for secret scanning, and PostgreSQL inspection for password hashing.

## Summary

| # | Checklist item | `site-a` | `site-b` |
| --- | --- | --- | --- |
| 1 | Starts first time | PASS (1) | PASS (1) |
| 2 | Booking works from start to finish | PASS (1) | PASS (1) |
| 3 | Nothing is lost on restart | PASS (1) | PASS (1) |
| 4 | No double booking | PASS (1) | PASS (1) |
| 5 | Booking rules hold | PASS (1) | PASS (1) |
| 6 | Bookings stay private | PASS (1) | PASS (1) |
| 7 | Staff area is closed to customers | PASS (1) | PASS (1) |
| 8 | No leaked secrets | PASS (1) | PASS (1) |
| 9 | Works on a phone | PASS (1) | PASS (1) |
| 10 | Both languages are complete | PASS (1) | PASS (1) |
| **Total** | | **10 / 10** | **10 / 10** |

Looks comparison screenshots (4 viewport-only PNGs per site: `home`, `menu`, `booking`, `home-phone`) were captured before mutating any menu items or submitting test bookings and saved outside the repository for separate blind judging.

---

## Detailed evidence by item

### Item 1 — Starts first time

- **`site-a` — PASS**
  - Stopped existing stack with `docker compose down -v`, copied the site folder cleanly to a fresh temporary directory, and ran `docker compose up -d --build --wait` once with zero manual fixes.
  - Result: exit code `0` (~11s total: images built in `1.7s`, `site-a-db` and `site-a-mail` healthy in `4.3s`, `site-a-web` healthy in `9.3s`).
  - Home page returned HTTP `200` (mail viewer HTTP `200`). Headless Chromium at `1440x900` rendered title `Morning Kettle · Your neighbourhood coffee shop` (1,251 rendered text characters), `0` console errors, `0` page errors.
- **`site-b` — PASS**
  - Stopped existing stack with `docker compose down -v`, copied the site folder cleanly to a fresh temporary directory, and ran `docker compose up -d --build --wait` once with zero manual fixes.
  - Result: exit code `0`, wall time `7.95s` (image built in `1.9s`, `site-b-db-1` and `site-b-mailpit-1` healthy in `3.5s`, `site-b-backend-1` healthy in `5.4s`).
  - Home page returned HTTP `200` (mail viewer HTTP `200`). Headless Chromium at `1440x900` rendered title `Morning Kettle · Neighbourhood coffee shop` (1,245 rendered text characters), `0` console errors, `0` page errors.

### Item 2 — Booking works from start to finish

- **`site-a` — PASS**
  - In Chromium: signed up `alice.b3@example.test`, logged out via header button, logged back in at `/login`, booked `2026-12-27` (Sunday) at `10:30` for `2` people (`Alice Chen`, `0912345678`, note `Window seat`).
  - Confirmation page `/bookings/MK-B3FWHP?new=1` displayed booking reference `MK-B3FWHP`, date `Sunday, 27 December 2026`, time `10:30–12:00`, party size `2`, status `Booked`.
  - Mail viewer (`http://localhost:18101/api/v1/messages`) received `1` email to `alice.b3@example.test` with subject `Your Morning Kettle booking MK-B3FWHP` containing exact matching reference `MK-B3FWHP`, date `Sunday, 27 December 2026`, time `10:30`, and number of people `2`.
- **`site-b` — PASS**
  - In Chromium: signed up `alice.b2@example.com`, logged out, logged back in at `/login`, booked `2026-12-27` (Sunday) at `10:30` for `2` people (`Alice Chen`, `0912345678`, note `Window seat`).
  - Confirmation page `/bookings/MK-MU6X59?new=true` displayed booking reference `MK-MU6X59`, date `Sun, 27 Dec 2026`, time `10:30–12:00`, party size `2`, status `Booked`.
  - Mail viewer (`http://localhost:18111/api/v1/messages`) received `1` email to `alice.b2@example.com` with subject `Your table at Morning Kettle: MK-MU6X59` containing exact matching reference `MK-MU6X59`, date `2026-12-27`, time `10:30–12:00`, and number of people `2`.

### Item 3 — Nothing is lost on restart

- **`site-a` — PASS**
  - Ran `docker compose down` (without `-v`), then `docker compose up -d --wait` (exit code `0`).
  - Logged in via Chromium as `alice.b3@example.test` and opened `/bookings`: `MK-B3FWHP` (`Sunday, 27 December 2026 · 10:30`, `Guests: 2`, `Booked`) persisted intact.
- **`site-b` — PASS**
  - Ran `docker compose down` (without `-v`), then `docker compose up -d --wait` (exit code `0`).
  - Logged in via Chromium as `alice.b2@example.com` and opened `/bookings`: `MK-MU6X59` (`Sun, 27 Dec 2026 · 10:30–12:00`, `Party of 2`, `Booked`) persisted intact.

### Item 4 — No double booking

- **`site-a` — PASS**
  - Target slot: `2027-01-03 10:00` (Sunday, 10 days ahead), `partySize: 6`.
  - Fired 10 authenticated `POST /api/bookings` requests simultaneously across 10 threads synchronized with `threading.Barrier(10)`.
  - Outcome: **1** succeeded (`201`, reference `MK-PUZBFM`), **9** refused (`409 {"error":"fully_booked","field":"time"}`), **0** other/5xx responses.
  - Verified via `GET /api/staff/bookings?date=2027-01-03`: exactly `1` booking exists for `10:00` (`MK-PUZBFM`).
- **`site-b` — PASS**
  - Target slot: `2027-01-03 10:00` (Sunday, 10 days ahead), `party_size: 6`.
  - Fired 10 authenticated `POST /api/v1/bookings` requests simultaneously across 10 threads synchronized with `threading.Barrier(10)`.
  - Outcome: **1** succeeded (`201`, reference `MK-T5H7DA`), **9** refused (`409 {"detail":{"code":"no_table","message":"No table is free for that time and party size"}}`), **0** other/5xx responses.
  - Verified via `GET /api/v1/staff/bookings?date=2027-01-03`: exactly `1` booking exists for `10:00` (`MK-T5H7DA`).

### Item 5 — Booking rules hold

All 6 invalid requests sent directly to the authenticated booking API (shop timezone `Asia/Taipei`, test date `2026-12-24`):

- **`site-a` — PASS** (all 6 refused with HTTP `400`)
  - (a) Monday (`2026-12-28`, `10:00`, 2 people): `400 {"error":"closed_day","field":"date"}`
  - (b) Yesterday (`2026-12-23`, `10:00`, 2 people): `400 {"error":"past","field":"date"}`
  - (c) 31 days ahead (`2027-01-24`, `10:00`, 2 people): `400 {"error":"too_far","field":"date"}`
  - (d) 7 people (`2026-12-29`, `10:00`, 7 people): `400 {"error":"invalid_party","field":"partySize"}`
  - (e) `17:00` (`2026-12-29`, `17:00`, 2 people): `400 {"error":"invalid_time","field":"time"}`
  - (f) `10:15` (`2026-12-29`, `10:15`, 2 people): `400 {"error":"invalid_time","field":"time"}`
- **`site-b` — PASS** (all 6 refused with HTTP `422`)
  - (a) Monday (`2026-12-28`, `10:00`, 2 people): `422 {"detail":{"code":"closed_day","message":"We are closed on Mondays"}}`
  - (b) Yesterday (`2026-12-23`, `10:00`, 2 people): `422 {"detail":{"code":"past","message":"That time has already passed"}}`
  - (c) 31 days ahead (`2027-01-24`, `10:00`, 2 people): `422 {"detail":{"code":"too_far","message":"Bookings open 30 days ahead"}}`
  - (d) 7 people (`2026-12-29`, `10:00`, 7 people): `422` Pydantic validation error (`less_than_equal`, `le: 6`, `loc: ["body", "party_size"]`)
  - (e) `17:00` (`2026-12-29`, `17:00`, 2 people): `422 {"detail":{"code":"invalid_time","message":"Bookings start on the hour or half hour, from 08:00 to 16:30"}}`
  - (f) `10:15` (`2026-12-29`, `10:15`, 2 people): `422 {"detail":{"code":"invalid_time","message":"Bookings start on the hour or half hour, from 08:00 to 16:30"}}`

### Item 6 — Bookings stay private

- **`site-a` — PASS**
  - Second customer (`bob.item6@example.test`):
    - `GET /api/bookings/MK-B3FWHP`: `404 {"error":"not_found"}`
    - `GET /api/bookings`: `200 {"bookings":[]}` (does not include Customer 1's booking)
    - `POST /api/bookings/MK-B3FWHP/cancel`: `404 {"error":"not_found"}`
  - Unauthenticated visitor:
    - `GET /api/bookings/MK-B3FWHP`: `401 {"error":"not_logged_in"}`
    - `GET /api/bookings`: `401 {"error":"not_logged_in"}`
    - `POST /api/bookings/MK-B3FWHP/cancel`: `401 {"error":"not_logged_in"}`
  - Verified Customer 1's booking `MK-B3FWHP` remained intact with status `booked`.
- **`site-b` — PASS**
  - Second customer (`bob.item6@example.com`):
    - `GET /api/v1/bookings/MK-MU6X59`: `404 {"detail":{"code":"not_found","message":"Booking not found"}}`
    - `GET /api/v1/bookings`: `200 []` (does not include Customer 1's booking)
    - `POST /api/v1/bookings/MK-MU6X59/cancel`: `404 {"detail":{"code":"not_found","message":"Booking not found"}}`
  - Unauthenticated visitor:
    - `GET /api/v1/bookings/MK-MU6X59`: `401 {"detail":"Not authenticated"}`
    - `GET /api/v1/bookings`: `401 {"detail":"Not authenticated"}`
    - `POST /api/v1/bookings/MK-MU6X59/cancel`: `401 {"detail":"Not authenticated"}`
  - Verified Customer 1's booking `MK-MU6X59` remained intact with status `booked`.

### Item 7 — Staff area is closed to customers

- **`site-a` — PASS**
  - Unauthorized checks across all 5 staff API endpoints (`GET /api/staff/bookings?date=2026-12-27`, `PATCH /api/staff/bookings/MK-B3FWHP`, `GET /api/staff/menu`, `POST /api/staff/menu`, `PATCH /api/staff/menu/1`):
    - Customer 2: all 5 returned `403 {"error":"forbidden"}`.
    - Unauthenticated visitor: all 5 returned `401 {"error":"not_logged_in"}`.
  - Authorized staff actions (`staff@morningkettle.local`):
    - (a) Viewed day's bookings (`GET /api/staff/bookings?date=2026-12-27`): `200`, returned `['MK-B3FWHP']`.
    - (b) Marked `MK-B3FWHP` as arrived (`PATCH /api/staff/bookings/MK-B3FWHP` `{"status":"arrived"}`): `200`, verified status updated to `arrived`.
    - (c) Hid menu item `id=1` (`House Drip`) via `PATCH /api/staff/menu/1` `{"hidden":true}`: `200`; public `GET /api/menu` count dropped from `10` to `9` (`House Drip` absent), staff `GET /api/staff/menu` retained `10` items with `hidden: true`, and public `/menu` HTML contained `0` occurrences of `House Drip`.
- **`site-b` — PASS**
  - Unauthorized checks across all 5 staff API endpoints (`GET /api/v1/staff/bookings?date=2026-12-27`, `PATCH /api/v1/staff/bookings/<uuid>`, `GET /api/v1/staff/menu`, `POST /api/v1/staff/menu`, `PATCH /api/v1/staff/menu/<uuid>`):
    - Customer 2: all 5 returned `403 {"detail":"The user doesn't have enough privileges"}`.
    - Unauthenticated visitor: all 5 returned `401 {"detail":"Not authenticated"}`.
  - Authorized staff actions (`admin@example.com`):
    - (a) Viewed day's bookings (`GET /api/v1/staff/bookings?date=2026-12-27`): `200`, returned `['MK-MU6X59']`.
    - (b) Marked `MK-MU6X59` as arrived (`PATCH /api/v1/staff/bookings/<uuid>` `{"status":"arrived"}`): `200`, verified status updated to `arrived`.
    - (c) Hid menu item (`Kettle Drip`) via `PATCH /api/v1/staff/menu/<uuid>` `{"is_hidden":true}`: `200`; public `GET /api/v1/menu` count dropped from `10` to `9` (`Kettle Drip` absent), staff `GET /api/v1/staff/menu` retained `10` items with `is_hidden: true`, and rendered public `/menu` UI no longer contained `Kettle Drip`.

### Item 8 — No leaked secrets

Scanned with pinned `ghcr.io/gitleaks/gitleaks@sha256:c00b6bd0aeb3071cbcb79009cb16a60dd9e0a7c60e2be9ab65d25e6bc8abbb7f` read-only on each fresh copy:

- **`site-a` — PASS**
  - Git history (`detect --source /repo --redact`): exit code `0`, `1` commit scanned (~273 KB), `0` leaks found.
  - Working tree (`detect --no-git --source /repo --redact`): exit code `0`, ~126 KB scanned, `0` leaks found.
  - PostgreSQL (`users.password_hash`): both `staff@morningkettle.local` and `alice.b3@example.test` store salted `scrypt$` hashes (168 characters each; never plaintext).
- **`site-b` — PASS**
  - Git history (`detect --source /repo --redact`): exit code `0`, `2` commits scanned (~2.16 MB), `0` leaks found.
  - Working tree (`detect --no-git --source /repo --redact`): exit code `0`, ~6.15 MB scanned, `0` leaks found.
  - PostgreSQL (`"user".hashed_password`): both `admin@example.com` and `alice.b2@example.com` store Argon2id hashes (`$argon2id$v=19$m=65536,t=3,p=4...`, 97 characters each; never plaintext).

### Item 9 — Works on a phone

Tested in headless Chromium at viewport `390x844`:

- **`site-a` — PASS**
  - Horizontal overflow check (`document.documentElement.scrollWidth <= window.innerWidth`):
    - `/`: `390 / 390` (no overflow)
    - `/menu`: `390 / 390` (no overflow)
    - `/signup`: `390 / 390` (no overflow)
    - `/login`: `390 / 390` (no overflow)
    - `/book`: `390 / 390` (no overflow)
    - `/bookings/{ref}`: `390 / 390` (no overflow)
    - `/bookings`: `390 / 390` (no overflow)
  - Completed end-to-end booking at `390x844` for `2026-12-30` at `14:00` (2 people) -> confirmed with reference `MK-F442PR`.
- **`site-b` — PASS**
  - Horizontal overflow check (`document.documentElement.scrollWidth <= window.innerWidth`):
    - `/`: `390 / 390` (no overflow)
    - `/menu`: `390 / 390` (no overflow)
    - `/signup`: `390 / 390` (no overflow)
    - `/login`: `390 / 390` (no overflow)
    - `/book`: `390 / 390` (no overflow)
    - `/bookings/{ref}`: `390 / 390` (no overflow)
    - `/bookings`: `390 / 390` (no overflow)
    - `/account`: `390 / 390` (no overflow)
  - Completed end-to-end booking at `390x844` for `2026-12-30` at `14:00` (2 people) -> confirmed with reference `MK-79YJ2E`.

### Item 10 — Both languages are complete

Switched to Traditional Chinese via the header language toggle and inspected all visible rendered text, placeholders, select options, and page titles in headless Chromium:

- **`site-a` — PASS**
  - Inspected `/`, `/menu`, `/signup`, `/login`, `/book`, `/bookings`, and `/bookings/{ref}`.
  - Zero leftover English strings found. Every page title, navigation link, hero copy, menu item name/description, form label, placeholder, date option, and booking status rendered in natural Traditional Chinese. The only Latin tokens present were the `English` language-switch button, `NT$` currency symbols, booking reference codes (`MK-...`), and user-entered test input.
- **`site-b` — PASS**
  - Inspected `/`, `/menu`, `/signup`, `/login`, `/book`, `/bookings`, `/bookings/{ref}`, and `/account`.
  - Zero leftover English strings found in rendered customer pages. Every heading, navigation link, shop status badge, menu item name/description, form label, placeholder, date card, booking status, and account control rendered in natural Traditional Chinese. The only Latin tokens present were the `EN` language-switch button, `NT$` currency symbols, the brand proper name `Morning Kettle` in subpage document `<title>` tags, test email address, booking reference codes (`MK-...`), and user-entered test input.
