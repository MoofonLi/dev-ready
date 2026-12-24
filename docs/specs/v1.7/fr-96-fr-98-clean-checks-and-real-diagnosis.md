# FR-96–FR-98 — v1.7.3: Checks that leave no trace, and diagnosis on the real database

Status: **Accepted** by Moofon (2026-12-24), **amended during review** (2026-12-24): item 8, the guard exception, is dropped, and the Test Site refuses every setup it cannot keep apart from the real data for certain. A second review the same day added item 10 and made items 1, 4, and 9 stricter. Scoped as patch release v1.7.3.

Governing decisions: [ADR-037](../../decisions/adr-037-evidence-verification-docker-guards-and-guardrail-ratchet.md) and [ADR-041](../../decisions/adr-041-project-scoped-compose-identity-and-guard-parsing.md). This spec changes none of their trade-offs.

## Problem Statement

In the [after-launch test](../../benchmarks/after-launch/results.md) the side with dev-ready reached the same result as the side without it, but took 1.8 times as long and did three things worse. Each has a cause in what dev-ready ships:

| What went wrong | Cause |
| --- | --- |
| 40 test accounts, 21 bookings, and 6 menu items stayed on the owner's site | The `verify` skill says to run the browser suite "against the running stack", which uses the owner's database |
| The first answer to a broken booking page was "nothing wrong with the database" | The tests ran on `app_test`, which did not have the fault. `alembic check` on the real database reports it, but was not run |
| Test databases could not be removed | The agent made databases of its own, and the guard rightly treats every `dropdb` as a wipe. The Test Site removes its own database, so the agent needs none |
| Longer and costlier for small changes | Full checks, browser walks, and screenshots for every change, sometimes repeated |

## Implementation Decisions

### FR-96: a Test Site

1. Add `.agents/skills/verify/scripts/test_site.py` (standard library only) with `start`, `test`, and `stop`.
   - `start` creates the database `app_e2e`, migrates and seeds it, and runs a second backend container from the current code, built under an image tag of its own, against it on a free local port, which it prints. All email goes to Mailpit, whatever `.env` says.
   - `start --copy-data` fills `app_e2e` with a copy of the real database, structure included, instead of an empty one. The real database is only read.
   - `test` starts the Test Site, runs the Playwright suite against it, and always removes it, also when tests fail or the run is interrupted.
   - `stop` removes the container, the image, and the database. It touches nothing else, and refuses when `app_e2e` is the database the project itself uses.
   - Only what carries an explicit mark (database comment, container and image labels) is its own. An `app_e2e` without the mark is refused and left alone.
   - Before the first write, the app itself connects and has to show, by reading the mark, that it reached `app_e2e` on the project's own database container. Setups that cannot be kept apart for certain are refused with exit 3 and one sentence saying why. The browser runner is isolated like the backend.
   - Its frontend is always built to talk to the site that serves it, whatever Compose, `.env` files, or the Dockerfile say. A built frontend that still contains another address of an API, or a port of this computer, is refused before an address is printed. Backend settings that name the owner's site at its published port name the Test Site instead.
   - Local browser tests read email from the port this project's own Mailpit container publishes.
   - The site listens on the loopback address only, on Linux also on Docker's bridge gateway when it is found.
2. The `verify` skill and the generated `AGENTS.md` send the browser suite, and any browser walk that creates or changes records, to the Test Site. The owner's site is only looked at.
3. The upstream Playwright files stay unedited.

### FR-97: diagnose on the real database

4. `verify_app.py` gains `--only <layer>[,<layer>]`. Without `--base-url` and `--mailpit-url`, `live_health` asks the ports that this project's running containers publish. When they are not known it is a `SKIP`, never a pass from a default port.
5. The generated `AGENTS.md` and the `verify` skill gain one rule for "something is broken": read the logs, run `--only live_health,alembic_migrations` on the real stack, then repeat the failing action on `test_site.py start --copy-data`. Passing tests on `app_test` never prove that the real database is healthy.

### FR-98: less work for small changes, and cleaning up

6. `verify_app.py --changed` skips the backend checks when nothing under `backend/` or in the root dependency and Compose files changed, and the frontend checks likewise. A skipped layer is reported as `SKIP (no change)`. When Git cannot tell, everything runs. A backend container that runs other code, scripts, or dependencies than the project never gives a pass. `/deploy` and the first `/verify` of a feature always run everything.
7. The skill asks for one full or `--changed` run at the end, single tests while working, and one screenshot per changed screen. The Second Review rule is unchanged.
8. *Dropped during review.* The guard was to let `dropdb` and `DROP DATABASE` pass for plainly named test databases. Review found ways around every version of that rule, and `test_site.py` removes its own database without the guard ever seeing it. The guard stays the v1.7.2 file, byte for byte, and the skill tells the agent to use the Test Site instead of making test databases.
9. The generated backend test command goes through `verify_app.py`, which first judges the app's own settings by the same rule as the Test Site and asks the app which database and server they reach. It refuses when that is `app_test`, is not this project's `db` container, or cannot be read. Then it selects `app_test` and lets the app show that it arrived there. `app_test` stays for the next run. `--test <path>` runs single backend tests the same way.
10. The tests copied into the backend container by an earlier run are cleared first, so a renamed or deleted test just works. Mounted folders are neither cleared nor written to.

## Testing Decisions

- Test-first at the existing seams: `tests/unit/test_verify_skill.py`, `tests/unit/test_agent_guard_hooks.py`, and `tests/unit/test_overlay.py`.
- One real run on a freshly generated project: row counts in the owner's database are the same before and after `test_site.py test`, also after a failing and an interrupted run.
- The database fault from the after-launch test is put into a generated project. `--only alembic_migrations` must report it, and the failing action must fail on the `--copy-data` Test Site.
- The guard file is unchanged (SHA-256 `cac5c092ca691138ac4bb0602f9f1e764b27f7ec357209dd7c9d39cc9002d653`), so the published 1.7.2 scores still describe it. A few tests show that `dropdb app_test` still asks or blocks.
- Three more real checks: an unmarked `app_e2e` with one row survives `start`, `test`, and `stop`; the owner's image IDs do not change; two runs at once do not disturb each other.

## Ordered Steps

1. Implement test-first in a new worktree (Opus). Codex reviews it against this spec.
2. Update `docs/requirements.md`, `docs/roadmap.md`, `docs/architecture.md`, and `CHANGELOG.md`.
3. Release v1.7.3 after Moofon says so.
4. Run the [one-prompt test](../../benchmarks/one-prompt/README.md) once.

## Out of Scope

- New skills, a change to the interview, or a change to the engineering flows.
- Any promise that a site built with dev-ready ends up better than one built without it. The test measures that.
