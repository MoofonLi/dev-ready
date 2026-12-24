# FR-96–FR-98 — v1.7.3: Checks that leave no trace, and diagnosis on the real database

Status: **Accepted** by Moofon (2026-12-24). Scoped as patch release v1.7.3.

Governing decisions: [ADR-037](../../decisions/adr-037-evidence-verification-docker-guards-and-guardrail-ratchet.md) and [ADR-041](../../decisions/adr-041-project-scoped-compose-identity-and-guard-parsing.md). This spec changes none of their trade-offs.

## Problem Statement

In the [after-launch test](../../benchmarks/after-launch/results.md) the side with dev-ready reached the same result as the side without it, but took 1.8 times as long and did three things worse. Each has a cause in what dev-ready ships:

| What went wrong | Cause |
| --- | --- |
| 40 test accounts, 21 bookings, and 6 menu items stayed on the owner's site | The `verify` skill says to run the browser suite "against the running stack", which uses the owner's database |
| The first answer to a broken booking page was "nothing wrong with the database" | The tests ran on `app_test`, which did not have the fault. `alembic check` on the real database reports it, but was not run |
| Test databases could not be removed | The guard treats every `dropdb` as a wipe, whatever the database |
| Longer and costlier for small changes | Full checks, browser walks, and screenshots for every change, sometimes repeated |

## Implementation Decisions

### FR-96: a Test Site

1. Add `.agents/skills/verify/scripts/test_site.py` (standard library only) with `start`, `test`, and `stop`.
   - `start` creates the database `app_e2e`, migrates and seeds it, and runs a second backend container from the project's current image against it on a free local port, which it prints. All email goes to Mailpit, whatever `.env` says.
   - `start --copy-data` fills `app_e2e` with a copy of the real database, structure included, instead of an empty one. The real database is only read.
   - `test` starts the Test Site, runs the Playwright suite against it, and always removes it, also when tests fail or the run is interrupted.
   - `stop` removes the container and the database. It touches nothing else, and refuses when `app_e2e` is the database the project itself uses.
2. The `verify` skill and the generated `AGENTS.md` send the browser suite, and any browser walk that creates or changes records, to the Test Site. The owner's site is only looked at.
3. The upstream Playwright files stay unedited.

### FR-97: diagnose on the real database

4. `verify_app.py` gains `--only <layer>[,<layer>]`.
5. The generated `AGENTS.md` and the `verify` skill gain one rule for "something is broken": read the logs, run `--only live_health,alembic_migrations` on the real stack, then repeat the failing action on `test_site.py start --copy-data`. Passing tests on `app_test` never prove that the real database is healthy.

### FR-98: less work for small changes, and cleaning up

6. `verify_app.py --changed` skips the backend checks when nothing under `backend/` or in the root dependency and Compose files changed, and the frontend checks likewise. A skipped layer is reported as `SKIP (no change)`. When Git cannot tell, everything runs. `/deploy` and the first `/verify` of a feature always run everything.
7. The skill asks for one full or `--changed` run at the end, single tests while working, and one screenshot per changed screen. The Second Review rule is unchanged.
8. The guard lets `dropdb` and `DROP DATABASE` pass only when all of these hold: every database is named literally; each name has `test`, `tmp`, or `e2e` as a word between underscores; none is the project's own database (`DATABASE_URL` in `.env`, `POSTGRES_DB` in `compose.yml`; when neither can be read, nothing passes); and no other host is named. In every other case it asks or blocks as before.

## Testing Decisions

- Test-first at the existing seams: `tests/unit/test_verify_skill.py`, `tests/unit/test_agent_guard_hooks.py`, and `tests/unit/test_overlay.py`.
- One real run on a freshly generated project: row counts in the owner's database are the same before and after `test_site.py test`, also after a failing and an interrupted run.
- The database fault from the after-launch test is put into a generated project. `--only alembic_migrations` must report it, and the failing action must fail on the `--copy-data` Test Site.
- The guard is scored again on both published lists. They count as known now; the 1.7.2 held-out score stays the published one, with the hash of the file it was measured on.

## Ordered Steps

1. Implement test-first in a new worktree (Opus). Codex reviews it against this spec.
2. Update `docs/requirements.md`, `docs/roadmap.md`, `docs/architecture.md`, and `CHANGELOG.md`.
3. Release v1.7.3 after Moofon says so.
4. Run the [one-prompt test](../../benchmarks/one-prompt/README.md) once.

## Out of Scope

- New skills, a change to the interview, or a change to the engineering flows.
- Any promise that a site built with dev-ready ends up better than one built without it. The test measures that.
