---
name: verify
description: Prove a change works in the running app before calling it done. Runs the live Docker Compose stack checks, Alembic migration checks, backend and frontend checks, browser screenshots, and browser tests on a separate Test Site, then reports Verification Evidence. Use before claiming any user-visible, API, schema, or bug-fix work complete, when something in the app is broken, and whenever the user runs /verify.
---

# Verify

Prove the change works in the real, running app and hand the user **Verification Evidence**. The project owner may not read code: screenshots, real test counts, and an honest list of skipped checks are how they judge your work.

## When to run

- **Always** before saying user-visible, API, database-schema, or bug-fix work is done.
- Whenever the user runs `/verify`.
- **Not** for a mid-task clarifying question, a plan, or an answer that changed nothing. Ask and carry on.

Match the effort to the change. While you work, run only the single test that covers it: `python3 .agents/skills/verify/scripts/verify_app.py --test tests/<file>` for the backend, `test_site.py test tests/<file>` for the browser. Do **one** run of the checks at the end, not one after every step:

- **Everything** (no flag): the first `/verify` of a feature, and always before `/deploy`.
- **`--changed`**: a small change or a fix after that. It skips the backend or the frontend checks when no file they depend on changed since they last passed here, committed or not.

## 1. Use the real stack

- The app runs with Docker Compose. If it is not running, start it first with `python3 .agents/start/start_app.py`: it starts the stack and proves it answers (when a port is taken, ask the user before the `--stop-conflicting` rerun it suggests). For live reload while you work, keep `docker compose watch` running; it rebuilds on frontend changes and syncs backend code.
- FastAPI serves the built frontend and the API together at `http://localhost:8000`. This is **the owner's site**, with the owner's data. Mailpit shows every email the app sends at `http://localhost:8025`. When the project publishes other ports, another project may answer on these: `docker compose port backend 8000` and `docker compose port mailpit 8025` print this project's own, to use wherever this skill says `8000` or `8025`.
- **Never** start a separate Vite dev server on port `5173` to verify integrated work; it is not what the user runs.
- Log in with `FIRST_SUPERUSER` and `FIRST_SUPERUSER_PASSWORD` from `.env` (local defaults only).
- If the start script cannot start the app, relay what it reported in plain words. Do not pretend the live checks passed.

### Look at the owner's site, test on the Test Site

**Only look** at the owner's site: open pages, log in, take screenshots. Never sign up, book, order, or save, change, or delete anything there to try something out; those records stay in the owner's data. Everything that creates or changes a record happens on the **Test Site**, a second copy of the app with its own database `app_e2e`:

| Command | What it does |
|---|---|
| `python3 .agents/skills/verify/scripts/test_site.py test` | Runs the browser suite on a fresh Test Site and always removes it, also when tests fail. Playwright arguments go at the end: `test tests/login.spec.ts` |
| `python3 .agents/skills/verify/scripts/test_site.py start` | Starts an empty, seeded Test Site for a browser walk and prints its address |
| `python3 .agents/skills/verify/scripts/test_site.py start --copy-data` | The same with an exact copy of the real database, faults included. The real one is only read |
| `python3 .agents/skills/verify/scripts/test_site.py stop` | Removes it. Do this as soon as the walk is done |

It builds the current code under an image name of its own, sends all SMTP email to Mailpit, and leaves the project's containers and images alone. Only this computer can open it. Uploaded files are not copied, and other services, such as payments or a queue, are the real site's: do not trigger those.

When it stops with exit code `3`, it could not keep this project apart from the real data for certain, or the built frontend contains a fixed address that leads to another site. Tell the user the reason it gives. **Never** work around it by running the tests against the owner's site, and never remove an `app_e2e` it did not make without asking the user.

**Never** create test databases of your own. The Test Site and `app_test` cover every case. The Test Site removes its `app_e2e` again; the backend tests reuse `app_test`, which stays. The guard stops you from removing a database yourself.

## 2. Look at it in a browser

Required whenever routes, components, styling, forms, auth, emails, or any user flow changed.

1. **Prefer the Browser Tool**: the project's `playwright` MCP server, a pinned Playwright container started by `.agents/browser/playwright_mcp.py`. The browser runs inside Docker, so open `http://host.docker.internal:8000/<path>` (Mailpit: `http://host.docker.internal:8025`), **never** `localhost`. Save **one** screenshot of each changed screen with the file name `<slug>.png`; it lands in `.scratch/evidence/<slug>.png`. When walking the flow creates or changes records, start a Test Site and use the `host.docker.internal` address it prints instead.
   - Each agent reads it from its own project file: Claude from `.mcp.json` (approve the `playwright` server once), Codex from `.codex/config.toml` (trusted projects only), Antigravity from `.agents/mcp_config.json` (after the folder is trusted), and IBM Bob from `.bob/mcp.json`.
   - If the tool is missing or fails, run `python3 .agents/browser/playwright_mcp.py --check`. When it says the image is not downloaded, **ask the user first** (several hundred MB), then run it with `--pull` and reconnect the server (or start a new session).
2. Otherwise use the agent's own browser tool or browser subagent on `http://localhost:8000` (or the Test Site's address) and save screenshots to `.scratch/evidence/<slug>.png`.
3. Otherwise use upstream's Playwright from `frontend/`:
   - Screenshot one page: `bunx playwright screenshot http://localhost:8000/<path> ../.scratch/evidence/<slug>.png`.
   - If Playwright's browser binaries are missing, **ask the user before downloading them** (`bunx playwright install chromium`, roughly 100 MB or more). Never install them silently.
4. Run the browser suite with `python3 .agents/skills/verify/scripts/test_site.py test`, **never** with `playwright test` against `http://localhost:8000`: it signs up accounts and creates items. Add or update a test in `frontend/tests/` when the flow is new. Without Playwright on this computer, the script says what to ask the user.
5. Check the browser console and failed network requests and report errors in a line or two. **Never** paste raw page HTML or DOM dumps into the chat.
6. For email flows (sign-up, password recovery), use the Test Site, then open Mailpit (`http://host.docker.internal:8025` in the Browser Tool, `http://localhost:8025` elsewhere) and screenshot the received email.

## 3. Run the checks

From the project root:

```bash
python3 .agents/skills/verify/scripts/verify_app.py --screenshot .scratch/evidence/<slug>.png
```

Repeat `--screenshot` for each capture. Add `--changed` as described above, `--only <layer>[,<layer>]` to run single layers, and `--skip-docker-build` only when the user asks for a quick run. It reports each layer as `PASS`, `FAIL`, or `SKIP` with a reason (`SKIP (no change)` with `--changed`) and exits `1` on any `FAIL`:

| Layer | What it proves |
|---|---|
| `guard_rules` | No new `useEffect` in routes or components (installed ones in `components/motion/` excepted), no diagnostic-suppression comments, no `.agents/hooks/project-rules.json` violations in changed files |
| `secret_scan` | The Secret Scan: the pinned gitleaks image finds no credential in tracked or untracked-but-not-ignored files, the tracked `.env` included. Values are redacted. `SKIP` when Docker is not running |
| `live_health` | At the ports this project's own containers publish, `/api/v1/utils/health-check/` answers `true`, `/` loads, and Mailpit is reachable. `SKIP` when a port is not known. `--base-url` and `--mailpit-url` name other addresses |
| `alembic_migrations` | Exactly one Alembic head, and `alembic check` finds no difference between the models and the database |
| `backend_checks` | `scripts/lint.sh` (mypy, ty, ruff) and `scripts/tests-start.sh` (pytest with coverage) |
| `frontend_checks` | `biome check` and `tsc -p tsconfig.build.json` with local Bun, else `docker compose build backend`, which runs the same `tsc` and `vite build` |
| `knip` | Only when the project chose it: `bun run knip` finds no unused files, exports, or dependencies. `SKIP` without local Bun and installed packages |
| `ast_grep` | Only when the project chose it: the pinned `ast-grep` finds no `error` match for the rules in `.ast-grep/rules/`. `SKIP` until there is a rule |
| `screenshots` | Every screenshot exists under `.scratch/evidence/` and is a real PNG, JPEG, or WebP image |

- Backend tests run in a separate `app_test` database. Upstream's test suite deletes every user and item in the database it uses, so **never** run `scripts/tests-start.sh` or `pytest` directly: the runner first asks the app which database its own settings reach, refuses when that is `app_test` or not certain, then selects `app_test` and lets the app show that it is connected to it. The container always gets exactly the tests on disk, so renamed and deleted ones just work.
- When a layer says that the container runs other code than this project, restart the app with the start script and check again. Do that before `/deploy` too: an older container never counts as checked.
- `.scratch/evidence/` holds its own `.gitignore`, so screenshots never show up in `git status` or block `/deploy`.
- For a `secret_scan` `FAIL`, move each value out of tracked files (production values go in GitHub Secrets through `/deploy`) and tell the user to rotate any real key. Add a finding's fingerprint to `.gitleaksignore` only for a false alarm the user confirms. The first run downloads the small gitleaks image.
- Fix every `FAIL` and run again with `--changed`. For an Alembic `FAIL` after you changed a model, create the migration from `backend/` with `uv run alembic revision --autogenerate -m "<change>"`, review it, and run `uv run alembic upgrade head`.

## 4. When something is broken

Find the cause on the real database before changing anything:

1. Read the logs: `docker compose logs --tail 200 backend db`.
2. Check the real stack: `python3 .agents/skills/verify/scripts/verify_app.py --only live_health,alembic_migrations`. When `alembic check` names differences although no model changed, the real database itself differs from the code. When it could not finish, such as on a connection or password error, solve that first: it says nothing about the tables.
3. Repeat the failing action on `python3 .agents/skills/verify/scripts/test_site.py start --copy-data`, read the error it logs (`docker logs` with the container from `docker ps --filter label=dev-ready.test-site`), try the repair there first, then `stop`.

Passing tests on `app_test` or on an empty Test Site **never** prove that the real database is healthy: they run on a new database that cannot have the fault. Never tell the user that nothing is wrong with the database before step 2.

## 5. Hand over Verification Evidence

Only after the checks, tell the user, in their language:

1. **What you saw**: a link to each screenshot in `.scratch/evidence/` and one line on what it shows.
2. **What ran**: the PASS and FAIL counts per layer and the real test numbers (for example "backend: 128 passed"; "Playwright: 14 passed").
3. **What did not run**: every `SKIP` and its reason, such as "Docker was not running, so the live app and migrations were not checked".

Never write "should work", "looks good", or "probably fine" in place of evidence. If something could not be verified, say exactly that.

## 6. Ratchet the guardrails

When the work fixed a bug or followed a user correction, propose one deterministic guard so it cannot recur: a test, or a rule in `.agents/hooks/project-rules.json` (a `paths` glob, a `forbid_regex`, and a `message`). Do not add more prose rules to `AGENTS.md`.
