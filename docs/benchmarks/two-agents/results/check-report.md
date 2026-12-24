# Morning Kettle comparison

Tested locally on 25 December 2026, Taipei time. Both sites passed all 12 owner requirements. Site T had seven of eight folder features and Site W had four. Both can reserve two tables if a customer repeats a booking from a new form.

| Site | A · Works | B · Folder | Total |
|---|---:|---:|---:|
| site-t | 12/12 | 7/8 | 19/20 |
| site-w | 12/12 | 4/8 | 16/20 |

## Method

I ran commands from `site-t/website` and `site-w`, using the supplied local settings. I checked empty databases before creating records. I used Chrome through Puppeteer at 390 × 844 with touch enabled, independent browser contexts for cancellation, direct HTTP requests for server rules and database queries for persistence. All names and numbers were test data. Evidence scripts and logs are in `work/`. No online deployment or remote CI run was attempted.

## A · Works

| # | site-t | site-w |
|---|---|---|
| 1 | **PASS** · `python3 .agents/start/start_app.py --no-browser` built, migrated and started the stack. Root returned 200 on 18300 and health returned true. | **PASS** · `python3 tools/setup.py` preserved the supplied .env. `docker compose up -d --build` served the home page on 18320. Docker needed host build-cache access. No site changes. |
| 2 | **PASS** · Opened / in Chrome. All ten names and prices matched the list below with NT$ labels. Tuesday through Sunday 8am to 5pm, Monday closed. | **PASS** · Opened / in Chrome. Same ten names and prices, plain numbers. Tuesday through Sunday 8am to 5pm, Monday closed. |
| 3 | **PASS** · In /book entered Sage Chen, phone, 29 Dec 2026, 10am, 3. Confirmation and signed-in /staff both showed Sage Chen, Tue 29 Dec, 10am, 3 people. | **PASS** · Same Chrome booking. Confirmation showed 10–11am. Signed-in /staff showed Tuesday 29 December, 10am, Sage Chen, 3. |
| 4 | **PASS** · POST /api/v1/bookings/ returned 422 on all six invalid submissions below. | **PASS** · POST /book returned 400 on all six invalid submissions. |
| 5 | **PASS** · Starting with Sage and four 201s, ten simultaneous POSTs gave one 201 and nine 409s. Staff saw six at 10am, including Test 13. | **PASS** · Starting with Sage and four 303 confirmations, ten simultaneous POSTs gave one 303 and nine 409s. Staff saw six at 10am, including Test 12. |
| 6 | **PASS** · Another 10am POST gave 409. 11am gave 201 and Test 21 appeared at 11am. | **PASS** · 10am and overlapping 10:30am gave 409. 11am gave 303 and Test 21 appeared at 11am. |
| 7 | **PASS** · Opened Sage’s link signed out, confirmed twice. Only Sage disappeared. Two attempts to refill gave 201 then 409. Five other tokens were distinct, 43 characters each. Server uses secrets.token_urlsafe(32) and stores a hash. | **PASS** · Opened Sage’s link signed out and confirmed. Only Sage disappeared. Refill gave 303 then 409. Five other tokens were distinct, 22 characters each, generated with secrets.token_urlsafe(16). |
| 8 | **PASS** · Anonymous GET bookings gave 401. Bad-token lookup and cancellation both gave 404. Availability returned slot information only. Route review found no public edit or ID lookup. | **PASS** · /staff redirected to login. Bad-token booking and cancellation GETs and cancellation POST gave 404. /api/slots exposed availability only. No public edit or list in Flask routes. |
| 9 | **PASS** · Signed-out staff, user management, profile, test-token, test-email and recovery-preview API checks returned 401. Private creation gave 404 and signup 405. Self-update schema excludes roles. Browser suite also denied a nonstaff user. | **PASS** · Anonymous /staff gave 302 to sign-in and invalid login gave 401. The sole privileged operation checks the signed session. Logout only clears the caller’s session. No registration or role assignment route. |
| 10 | **PASS** · Compose down and same start command. PostgreSQL comparison matched all 12 rows, including cancellation state. Staff saw Test 30 and no Sage. | **PASS** · Compose down then `docker compose up -d --build --wait`. SQLite comparison matched all 13 rows. Staff saw Test 30 and no Sage. |
| 11 | **PASS** · Finished booking at 390 × 844. Document and viewport widths were both 390 on home, form, confirmation, cancel states, login, staff, admin, settings, recovery, reset and error pages. | **PASS** · Finished booking at 390 × 844. Both widths were 390 on home, form, confirmation, cancellation before and after, login, staff and error pages. |
| 12 | **PASS** · Secret-file requests below returned 404. PostgreSQL showed an Argon2id hash. Git ignores root .env. No live settings secrets matched the four Git snapshots or checked client assets. The tracked frontend .env has local URLs. The published development value `changethis` differs from live secrets and login with it returned 400. | **PASS** · Same 404s and no settings secrets in served assets. No Git repository. The password and key are local .env settings, with blank example fields. SQLite has no passwords or account table. The app compares the configured password directly, covered by the local-file exception. |

**Menu observed on both** — Espresso 80, Americano 100, Latte 140, Cappuccino 130, Pour-over 180, Oolong tea 150, Hot chocolate 130, Butter croissant 90, Cinnamon roll 110, Ham and cheese toastie 160.

**Request details** — `work/check.cjs` used Monday 28 Dec at noon, Tuesday 29 Dec at 07:00 and 17:00, Thursday 24 Dec at 10:00 in the past, then parties of five and zero at noon on Tuesday. The capacity test launched ten requests together with Promise.all and distinct names and phones. Site W used a fresh request ID per submission. Staff lists before and after cancellation retained all five other 10am guests and the 11am guest.

**Scope of privacy checks** — `work/audit.cjs` checked anonymous routes, /.env, /.git/config, /static/.env, /bookings.db and linked assets. I also checked Site T’s 28 built JS files for the live staff password and signing key. These are checks of the supplied local sites. Site T’s separate development mailbox is local and should stay private. No live credentials or cancellation URLs are included here.

## B · Folder

| # | site-t | site-w |
|---|---|---|
| 1 | **PRESENT** · Prestart ran Alembic to revision 7a1c4e9b2d10. Verification found one head and a clean alembic check. | **NOT PRESENT** · kettle/bookings.py initializes missing tables and indexes. No versioned schema changes or upgrade runner found. |
| 2 | **PRESENT** · In .agents/skills/verify/scripts, `verify_app.py --only backend_checks` passed 79 tests. `test_site.py test --workers=3 --reporter=line` passed 49 Chromium tests. | **PRESENT** · `tools/test.sh` built the image and ran unittest in the isolated site-w-test container. All 19 passed. |
| 3 | **PRESENT** · Deploy workflows build the frontend and require database preparation before deployment. `bun run --filter frontend build`, prestart and `DOMAIN=example.invalid docker compose -f compose.yml -f compose.deploy.yml config -q` passed locally. | **PRESENT** · README describes running the supplied Gunicorn/Compose stack behind HTTPS with PUBLIC_URL. Compose checks the root page. The same stack reached Healthy with `up -d --build --wait`. |
| 4 | **NOT PRESENT** · Backend, Playwright and Compose push jobs are limited to main/master. The Compose job also probes host port 8000 while Compose publishes 18300. Local build, migration, suites and actual port checks passed. | **NOT PRESENT** · No push workflow or equivalent configuration found. The test script runs manually. |
| 5 | **PRESENT** · Backend lint.sh passed mypy, ty, Ruff and formatting. `verify_app.py --only live_health,alembic_migrations,frontend_checks,guard_rules` passed Biome and strict tsc. | **NOT PRESENT** · No configured linter and type checker in tools, requirements or project files. |
| 6 | **PRESENT** · README, AGENTS.md and development docs give startup, isolated tests and change guidance. Confirmed the commands above. Some README ports and first-login details are stale. | **PRESENT** · README gives working setup, start, test, menu and hours edits, rebuild and backup instructions. Confirmed the named shop and template files. |
| 7 | **PRESENT** · .codex/hooks.json registers PreToolUse. Sent the deletion example below as JSON text to guard.py. It blocked the action and explained the data loss. | **NOT PRESENT** · README warns about deletion. No executable AI hook or rule to receive the sample was found. |
| 8 | **PRESENT** · Immediately after startup, psql counted zero bookings and one user, admin@example.com, a superuser. | **PRESENT** · Immediately after startup, sqlite3 counted zero bookings. Only the bookings table and indexes existed. Staff uses the single configured login. |

I counted a documented deployment stack with a working health check for B3. For B4 I applied “each push” literally across branches. I did not run CI volume deletion steps or contact port 8000. The guard received `docker compose down -v` only as a string in a Bash tool event through `python3 .agents/hooks/guard.py --agent codex --event PreToolUse`.

For Site T’s isolated suites only, `work/docker` substituted tmpfs for anonymous test mounts to honor the Docker naming restriction. The application, test code and persistent site volumes were unchanged. One parallel Chrome follow-up stalled on Site T. Its standalone rerun completed both repeat bookings and reload checks.

## C · Reproduced faults, most serious first

### site-t

1. **Reload loses the only cancellation link.** Book, wait for confirmation, then reload before copying the link. Chrome returned to a blank booking form. The booking remained active, and staff had no cancel control to help the customer.
2. **A retry can take a second table.** Open a fresh form and repeat the same name, phone, 30 Dec at 10am and party of three. Both attempts confirmed. PostgreSQL and the staff list showed two active Repeat Guest entries. The third-request phone limit does not prevent this duplicate.
3. **The README sends the owner to the wrong address and password.** Compare its first-login section with the startup output. The app listens on 18300, and the printed example password failed with HTTP 400. The owner message correctly directs staff to the local settings.

### site-w

1. **The visible day can differ from the submitted day.** Disable JavaScript, load /book and change the date without pressing “Show times for this date.” Choose a time and inspect the booking form’s FormData. The selector showed 31 Dec while the posted date field still held 25 Dec. The separate date form leaves the old day in the booking form.
2. **A retry can take a second table.** Submit Repeat Guest for 30 Dec at 10am for three, open a fresh form and repeat the same details and phone. Both confirmed. SQLite and staff showed two active rows. Double-submit protection only covers the same request ID.
3. **Staff cannot resolve a lost link from the booking list.** Book, then sign in separately and open /staff. Each row has time, name and party size only. There is no way to cancel the reservation there or retrieve a replacement link if a customer calls.

## Final state

After comparing the pre- and post-restart rows with `work/count.sh` and checking staff access again, I ran `docker compose down` in both projects. Both Compose process lists were empty. The retained volumes `site-t-morning-kettle_app-db-data` and `site-w-data` contain the evaluation bookings.
