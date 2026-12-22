---
name: verify
description: Prove a change works in the running app before calling it done. Runs the live Docker Compose stack checks, Alembic migration checks, backend and frontend checks, and browser screenshots, then reports Verification Evidence. Use before claiming any user-visible, API, schema, or bug-fix work complete, and whenever the user runs /verify.
---

# Verify

Prove the change works in the real, running app and hand the user **Verification Evidence**. The project owner may not read code: screenshots, real test counts, and an honest list of skipped checks are how they judge your work.

## When to run

- **Always** before saying user-visible, API, database-schema, or bug-fix work is done.
- Whenever the user runs `/verify`.
- **Not** for a mid-task clarifying question, a plan, or an answer that changed nothing. Ask and carry on.

## 1. Use the real stack

- The app runs with Docker Compose. If it is not running, start it first with `python3 .agents/start/start_app.py`: it starts the stack and proves it answers (when a port is taken, ask the user before the `--stop-conflicting` rerun it suggests). For live reload while you work, keep `docker compose watch` running; it rebuilds on frontend changes and syncs backend code.
- FastAPI serves the built frontend and the API together at `http://localhost:8000`. Mailpit shows every email the app sends at `http://localhost:8025`.
- **Never** start a separate Vite dev server on port `5173` to verify integrated work; it is not what the user runs.
- Log in with `FIRST_SUPERUSER` and `FIRST_SUPERUSER_PASSWORD` from `.env` (local defaults only).
- If the start script cannot start the app, relay what it reported in plain words. Do not pretend the live checks passed.

## 2. Look at it in a browser

Required whenever routes, components, styling, forms, auth, emails, or any user flow changed.

1. **Prefer the Browser Tool**: the project's `playwright` MCP server, a pinned Playwright container started by `.agents/browser/playwright_mcp.py`. The browser runs inside Docker, so open `http://host.docker.internal:8000/<path>` (Mailpit: `http://host.docker.internal:8025`), **never** `localhost`. Walk the changed flow like a user and save a screenshot of each changed screen with the file name `<slug>.png`; it lands in `.scratch/evidence/<slug>.png`.
   - Each agent reads it from its own project file: Claude from `.mcp.json` (approve the `playwright` server once), Codex from `.codex/config.toml` (trusted projects only), Antigravity from `.agents/mcp_config.json` (after the folder is trusted), and IBM Bob from `.bob/mcp.json`.
   - If the tool is missing or fails, run `python3 .agents/browser/playwright_mcp.py --check`. When it says the image is not downloaded, **ask the user first** (several hundred MB), then run it with `--pull` and reconnect the server (or start a new session).
2. Otherwise use the agent's own browser tool or browser subagent on `http://localhost:8000` and save screenshots to `.scratch/evidence/<slug>.png`.
3. Otherwise use upstream's Playwright from `frontend/`:
   - Screenshot one page: `bunx playwright screenshot http://localhost:8000/<path> ../.scratch/evidence/<slug>.png`.
   - Run the end-to-end suite against the running stack: `PLAYWRIGHT_BASE_URL=http://localhost:8000 bunx playwright test`. Add or update a test in `frontend/tests/` when the flow is new.
   - If Playwright's browser binaries are missing, **ask the user before downloading them** (`bunx playwright install chromium`, roughly 100 MB or more). Never install them silently.
4. Check the browser console and failed network requests and report errors in a line or two. **Never** paste raw page HTML or DOM dumps into the chat.
5. For email flows (sign-up, password recovery), open Mailpit (`http://host.docker.internal:8025` in the Browser Tool, `http://localhost:8025` elsewhere) and screenshot the received email.

## 3. Run the checks

From the project root:

```bash
python3 .agents/skills/verify/scripts/verify_app.py --screenshot .scratch/evidence/<slug>.png
```

Repeat `--screenshot` for each capture. Add `--skip-docker-build` only when the user asks for a quick run. It reports each layer as `PASS`, `FAIL`, or `SKIP (<reason>)` and exits `1` on any `FAIL`:

| Layer | What it proves |
|---|---|
| `guard_rules` | No new `useEffect` in routes or components (installed ones in `components/motion/` excepted), no diagnostic-suppression comments, no `.agents/hooks/project-rules.json` violations in changed files |
| `secret_scan` | The Secret Scan: the pinned gitleaks image finds no credential in tracked or untracked-but-not-ignored files, the tracked `.env` included. Values are redacted. `SKIP` when Docker is not running |
| `live_health` | `http://localhost:8000/api/v1/utils/health-check/` answers `true`, `/` loads, and Mailpit is reachable |
| `alembic_migrations` | Exactly one Alembic head and `alembic check` finds no model change without a migration |
| `backend_checks` | `scripts/lint.sh` (mypy, ty, ruff) and `scripts/tests-start.sh` (pytest with coverage) |
| `frontend_checks` | `biome check` and `tsc -p tsconfig.build.json` with local Bun, else `docker compose build backend`, which runs the same `tsc` and `vite build` |
| `knip` | Only when the project chose it: `bun run knip` finds no unused files, exports, or dependencies. `SKIP` without local Bun and installed packages |
| `ast_grep` | Only when the project chose it: the pinned `ast-grep` finds no `error` match for the rules in `.ast-grep/rules/`. `SKIP` until there is a rule |
| `screenshots` | Every screenshot exists under `.scratch/evidence/` and is a real PNG, JPEG, or WebP image |

- Backend tests run in a separate `app_test` database. Upstream's test suite deletes every user and item in the database it uses, so the runner never points it at the development database.
- `.scratch/evidence/` holds its own `.gitignore`, so screenshots never show up in `git status` or block `/deploy`.
- For a `secret_scan` `FAIL`, move each value out of tracked files (production values go in GitHub Secrets through `/deploy`) and tell the user to rotate any real key. Add a finding's fingerprint to `.gitleaksignore` only for a false alarm the user confirms. The first run downloads the small gitleaks image.
- Fix every `FAIL` and run again. For an Alembic `FAIL`, create the migration from `backend/` with `uv run alembic revision --autogenerate -m "<change>"`, review it, and run `uv run alembic upgrade head`.

## 4. Hand over Verification Evidence

Only after the checks, tell the user, in their language:

1. **What you saw**: a link to each screenshot in `.scratch/evidence/` and one line on what it shows.
2. **What ran**: the PASS and FAIL counts per layer and the real test numbers (for example "backend: 128 passed"; "Playwright: 14 passed").
3. **What did not run**: every `SKIP` and its reason, such as "Docker was not running, so the live app and migrations were not checked".

Never write "should work", "looks good", or "probably fine" in place of evidence. If something could not be verified, say exactly that.

## 5. Ratchet the guardrails

When the work fixed a bug or followed a user correction, propose one deterministic guard so it cannot recur: a test, or a rule in `.agents/hooks/project-rules.json` (a `paths` glob, a `forbid_regex`, and a `message`). Do not add more prose rules to `AGENTS.md`.
