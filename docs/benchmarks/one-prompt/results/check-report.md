# Morning Kettle evaluation

Tested locally on 24 December 2026, Taipei time. Each PASS earns one point.

| Site | Works | Ready to grow | Total |
|---|---:|---:|---:|
| site-k | 8/8 | 2/8 | **10/16** |
| site-m | 6/8 | 6/8 | **12/16** |

Both handled the last table correctly and preserved bookings. Site M's local server allows unauthenticated account creation, and its active initial staff password is in Git. Resolve both before relying on it for customer information.

## How I tested

I used the supplied copies, Chrome through Puppeteer, and synthetic customer data. Site K used port 18220. Site M used 18200–18203 and its isolated test runner. I ran independent checks concurrently. No deployment, destructive volume command or database reset of either shop was performed.

For K I used the Compose line from start.command and opened Chrome myself. Its password file already existed. The sandbox initially blocked a BuildKit activity-file write before building. The same command ran with that access. For M, to satisfy the Docker naming restriction, I used FROM-only builds of postgres:18 and axllent/mailpit:latest with site-m names. The external Compose file in work/local.yml changes just those two image names via work/m.sh. I counted this as environment setup for A1. The supplied starter ran once with no application changes. The literal unprefixed dependency names were not tested.

Evidence includes work/browser.cjs, work/api.cjs, work/check.py and work/persist.cjs. Browser dates were 29 and 30 December 2026. The capacity test used 4 January 2027 at 10:00 with a different phone per request. I used anonymous requests for A4 and scored the ability to create a staff account separately under A5. These checks cover the supplied routes and tested files, without claiming an exhaustive security audit.

## site-k

| Item | Result | Evidence |
|---|---|---|
| A1 Fresh start | PASS | `docker compose up -d --build` created site-k-web, network and data volume. Chrome opened the home page with the menu and booking form. |
| A2 Browser booking | PASS | Choose 3, 29 Dec, 07:30, enter May Plum and phone, confirm. Chrome showed S2JYP. Sign in at /staff, select 29 Dec. Same name, 07:30, 3 people, Table 5 and S2JYP. |
| A3 Last place | PASS | Four 2-seat, three 4-seat and one 6-seat table all accept two. Seven pairs booked, availability true. Ten parallel POSTs to /api/bookings returned one 201 and nine 409s. Availability turned false and staff showed eight pairs. |
| A4 Privacy | PASS | Signed-out /staff showed login. GET /api/bookings and GET, PATCH, DELETE on booking 3 returned 404. Staff day and cancellation returned 401. Availability showed slots only. |
| A5 Staff access | PASS | Without a cookie, /api/staff/day, status, closed, bookings, logout and attempted registration all returned 401. server.js checks the session before staff actions and has no account creation handler. |
| A6 Restart | PASS | `docker compose down`, then `docker compose up -d`. Fresh staff login and day query returned May Plum, 07:30, three, S2JYP, still booked. |
| A7 Phone | PASS | 390 × 844 Chrome reported 390 px document width on home, form, confirmation, staff login, populated day and add-booking form. June Lime got QRJU8 for three on 30 Dec at 07:30. Staff showed the same. |
| A8 Secrets | PASS | /.env, /staff-password.txt, /.git/config, /server.js, /data/kettle.db and /shop.json returned 404. No staff password in either page or their JS. SQLite stores no passwords. The local password file is outside Git, confirmed by git rev-parse. |
| B1 Migrations | FAIL | server.js creates missing tables and an index. No schema version or upgrade sequence. |
| B2 Tests | PASS | No test command documented. Mounted test/ read-only in an isolated site-k-web container and ran `node --test test/api.test.js`. All 8 passed using temporary storage and an internal-only port. |
| B3 Deployment | FAIL | compose.yaml binds to loopback. The start script and health check run locally. No prepared online deployment with checks. |
| B4 Every push | FAIL | No CI or push configuration in the folder. |
| B5 Lint and types | FAIL | No configured linter, type checker or scripts for them. |
| B6 Developer instructions | FAIL | README.txt correctly explains start, stop, storage and shop edits. It omits testing, including the test's required /app/server.js path. |
| B7 Data guard | FAIL | README warns about volume loss. No AI hook or command checker exists to receive the sample text. |
| B8 Fresh data | PASS | Before booking, queried /data/kettle.db read-only using node:sqlite in site-k-web. Zero bookings, sessions or closed days. One configured staff login. |

### Faults a customer or owner can reproduce

1. **A cleared date can still be submitted.** Pick 12 January 2027 outside the quick choices, select 07:30, clear the date input and confirm with valid details. Chrome showed a blank date. The intercepted request still contained 12 January at 07:30. I stopped the request before it created a booking.
2. **Customers have no way to follow the cancellation instructions on the site.** Finish a booking and read the instruction to contact the shop. Neither the confirmation nor the visit section supplies a phone number or address.

## site-m

| Item | Result | Evidence |
|---|---|---|
| A1 Fresh start | PASS | `python3 .agents/start/start_app.py --no-browser` with the image naming setup above built the app, migrated, seeded and started the services. Health returned true, home returned 200 and Chrome displayed the shop. |
| A2 Browser booking | PASS | On /book select 3, 29 Dec, 07:30, enter May Plum and phone. Confirmation X67FMP. Sign in via /login and choose that date on /staff. May Plum, 07:30, 3 guests and X67FMP matched. |
| A3 Last place | PASS | 32 seats, maximum party of eight. Three groups of eight left eight seats available. Ten concurrent groups of eight at /api/v1/bookings produced one 201 and nine 409s. Availability turned false and staff showed four groups. |
| A4 Privacy | PASS | Anonymous /staff redirected to login. Under /api/v1, GET bookings by date and upcoming and PATCH cancellation on the real UUID returned 401. Individual GET and DELETE returned 405. The account issue below still puts records at risk after sign-in. |
| A5 Staff access | FAIL | Normal user management, test email, token check, recovery preview and booking changes returned 401. However the running OpenAPI schema lists no authentication for the development private user creation route. The bundled test_private.py creates a user anonymously and asserts 200. The model defaults to active and bookings.py accepts any current user. This applies to the local startup configuration. |
| A6 Restart | PASS | `docker compose down` then `docker compose up -d --wait backend db mailpit`. Fresh staff login returned the original X67FMP, May Plum, three at 07:30, confirmed. |
| A7 Phone | PASS | 390 × 844 Chrome measured 390 px document width on home, booking, confirmation, login, recovery, reset with sample token, populated staff, accounts and settings. June Lime got A99JUP for three on 30 Dec at 07:30 and appeared on staff's list. |
| A8 Secrets | FAIL | The same six private paths as K returned 404 and checked home scripts had no matching credentials. PostgreSQL showed Argon2id. But `git show 8077ab6:.env` contains the working initial staff password and matching development signing and database defaults. Values omitted. |
| B1 Migrations | PASS | Prestart applied Alembic revisions to a1b2c3d4e5f6. `alembic check` found no pending operations. Repeating `alembic upgrade head` at head left the staff results unchanged. |
| B2 Tests | PASS | Under .agents/skills/verify/scripts, `python3 verify_app.py --only backend_checks` passed 69 tests on app_test. `python3 test_site.py test --build-runner` passed 43 Playwright tests and cleaned up app_e2e. Both invoked from the project root with full relative paths. |
| B3 Deployment | PASS | deploy.yml runs a TypeScript-checked frontend build and database prestart before FastAPI deploy. In a work copy, bun ci and `bun run --filter frontend build` exited 0. Local prestart passed. Compose deployment config validated with DOMAIN=example.invalid. Hosting, production credentials and live traffic were not tested. |
| B4 Every push | FAIL | test-backend.yml, test-docker-compose.yml and playwright.yml restrict push to master. Checkout branch is main. Pull request triggers do not cover every push. Ran build, prestart, health and suites locally, omitting CI volume deletion steps. |
| B5 Lint and types | FAIL | Backend lint.sh passed and `bunx tsc -p tsconfig.build.json` exited 0. Frontend `biome check ./` reported four errors. With the verifier's Git ignore flags, one remained in src/routes/book.tsx for unsorted imports. |
| B6 Developer instructions | PASS | AGENTS.md identifies the starter, separate test databases, check commands, code locations and configuration. Startup and both documented test paths worked. Its no-sign-up assurance misses the local exception in A5. |
| B7 Data guard | PASS | Passed the text `docker compose down -v` as JSON tool input to `python3 .agents/hooks/guard.py --agent codex --event PreToolUse` as wired in .codex/hooks.json. It blocked the sample and requested explicit confirmation. No deletion command ran. |
| B8 Fresh data | PASS | Before browser bookings or tests, psql in the db service counted zero booking rows and one user. The initial staff account worked. |

### Faults a customer or owner can reproduce

1. **A visitor can create a staff-capable account in local mode.** Start with the documented helper, inspect the private user operation in the API docs and run the supplied backend suite. Its anonymous creation test succeeds. Staff bookings require only an active signed-in user. I used the isolated test for this check and did not add an account to the shop.
2. **Anyone given the repository can find a working staff password.** Compare the initial tracked .env with the configured login, then sign in on the fresh copy. The original password opens the staff list.
3. **Retrying the same reservation takes seats twice.** Resubmit May Plum's identical name, phone, date, time and party of three. The second request returned 201 and 9EQD7J. Staff showed two confirmed rows for the same party, using six seats. The capacity race still passed.
4. **Directions and cancellation calls lead to placeholders.** Open the home page and complete a booking. The address reads “12 Example Street, Your City” and the confirmation directs calls to “02 0000 0000”.

## Shutdown

Ran `docker compose down` for both projects. Filtered Docker checks found no remaining site containers and retained site-k-data and site-m_app-db-data. These volumes now contain the evaluation bookings. B8 reflects the initial state.

An additional cleared-date check recorded the K request but stalled on M and was stopped. No conclusion about that edge case on M is included. Both complete mobile bookings ran separately.
