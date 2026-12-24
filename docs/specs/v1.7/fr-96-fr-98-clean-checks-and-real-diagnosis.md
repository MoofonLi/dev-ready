# FR-96–FR-99 — v1.7.3: Checks that leave no trace, diagnosis on the real database, and safe defaults

Status: **Accepted** by Moofon (2026-12-24) and **made smaller before release** (2026-12-25): the finished version was tested, and what no test had shown a need for was taken out again. Four old faults were added as FR-99. Nothing of the larger version was released. Scoped as patch release v1.7.3.

Governing decisions: [ADR-042](../../decisions/adr-042-local-secrets-and-test-only-route.md) for FR-99, [ADR-037](../../decisions/adr-037-evidence-verification-docker-guards-and-guardrail-ratchet.md) and [ADR-041](../../decisions/adr-041-project-scoped-compose-identity-and-guard-parsing.md).

## Problem Statement

In the [after-launch test](../../benchmarks/after-launch/results.md) the side with dev-ready reached the same result as the side without it, but took 1.8 times as long and did three things worse. Each has a cause in what dev-ready ships:

| What went wrong | Cause |
| --- | --- |
| 40 test accounts, 21 bookings, and 6 menu items stayed on the owner's site | The `verify` skill says to run the browser suite "against the running stack", which uses the owner's database |
| The first answer to a broken booking page was "nothing wrong with the database" | The tests ran on `app_test`, which did not have the fault. `alembic check` on the real database reports it, but was not run |
| Test databases could not be removed | The agent made databases of its own, and the guard rightly treats every `dropdb` as a wipe. The Test Site removes its own database, so the agent needs none |
| Longer and costlier for small changes | Full checks, browser walks, and screenshots for every change, sometimes repeated |

A review of real generated projects then found four faults that are older than v1.7.3:

| What was wrong | Cause |
| --- | --- |
| A password chosen at setup ended up in Git | Upstream tracks `.env` |
| Anybody who could reach the local site could create accounts through a test-only address | Upstream opens that route in development |
| No test ran after a push to `main` | Upstream's test workflows start on `master` only |
| `/verify` passed the frontend without running its linter | Without Bun it only built the frontend |

## Implementation Decisions

### FR-96: a Test Site

1. `.agents/skills/verify/scripts/test_site.py` (standard library only) has three commands for people and agents, and one that `verify_app.py` uses:
   - `start` builds the current code under an image tag of its own, migrates and seeds a new, empty database, and prints the site's address, its Mailpit's address, and where to read its errors.
   - `test` starts the site, runs the Playwright suite against it, and always removes it, also when tests fail or the run is interrupted.
   - `stop` removes the site.
   - `backend [PATHS]` runs the linter and the backend tests, or only the named tests, in a throwaway copy of the backend.
2. The Test Site is a Compose project of its own with a **database server, a Mailpit, and a network of its own**. It copies an allowlist of settings from the services the backend needs. It never uses the owner's containers, images, volumes, network, or data, and works when the owner's app is stopped.
3. Its safety proofs:
   - Before the first write, the app itself connects, as the app does and as Alembic does, and has to read this run's mark (`cluster_name`) from the server it reached.
   - Settings that lead to a PostgreSQL server outside its own services, or to the owner's site at its published ports, are refused with exit `3` and one sentence saying why.
   - Its frontend is always built to talk to the site that serves it. A built frontend that still contains another address of an API, or a port of this computer, is refused.
   - All that it makes carries the label `dev-ready.test-site` with the project's name and folder. Only what carries it is ever removed.
   - It listens on the loopback address only, on Linux also on Docker's bridge gateway when it is found.
   - Passwords never appear in its output.
   - Every Compose command for it names its project and ignores the owner's Compose settings, also those in `.env`. When Compose would still use another project name, it refuses.
   - The browser runner always gets the Test Site's own addresses, whatever the project sets.
   - One run at a time works on a project. What a killed run left behind is removed by the next.
4. The `verify` skill and the generated `AGENTS.md` send the browser suite, and any browser walk that creates or changes records, to the Test Site. The owner's site is only looked at. The upstream Playwright files stay unedited.

### FR-97: diagnose on the real database

5. `verify_app.py` has `--only <layer>[,<layer>]`. Without `--base-url` and `--mailpit-url`, `live_health` asks the ports that this project's running containers publish. When they are not known it is a `SKIP`, never a pass from a default port. A known Mailpit that does not answer is a `FAIL`. Compose finds containers by the project's name alone, so a running container counts only when it was started from this folder; otherwise the layer is a `SKIP` that names the other folder.
6. One rule for "something is broken": read the logs, run `--only live_health,alembic_migrations` on the real stack, read what the failing record looks like in the real database, and then enter the same case on a Test Site. Passing tests on a new database never prove that the real one is healthy.

### FR-98: less work for small changes

7. `--test <path>` runs single backend tests. The skill asks for single tests while working, one run at the end (every layer the change can affect), and one screenshot per changed screen. `/deploy` and the first `/verify` of a feature always run everything.
8. Backend tests never run on the app's own database: upstream's suite deletes every user and item. `backend_checks` builds the current code and runs it on the throwaway server of item 1, so old code, renamed tests, and other dependencies cannot matter.
9. `alembic_migrations` runs in the app's own container, because it judges the real database. When that container has other code than the project, a pass becomes a `FAIL` that asks for a restart. A fault it finds is reported either way.

### FR-99: four old faults

10. **Passwords stay out of Git.** A new project ignores `/.env` and tracks `.env.example` with the defaults. The Start Script creates a missing `.env` from it, and so do the test workflows. The deploy workflows never read `.env`. Update mode points out a tracked `.env` in one plain sentence and offers the steps: stop tracking it, and change the password, because the old one stays in the history.
11. **The test-only account route is closed.** `ENABLE_PRIVATE_ROUTES`, `false` by default, now also has to be on for upstream's test-only route. Only the Test Site, the backend tests, client generation, and the browser-test workflow turn it on. The normal sign-up stays open, and the generated `AGENTS.md` says that staff pages and routes need their own permission check.
12. **Tests run on `main` too.** The test workflows start on `main` and `master`. The deploy workflows are unchanged, so a first push deploys nothing. Every workflow of a default project that runs on a pull request can pass without extra setup: `pre-commit.yml` ships only with the commit checks (`prek`), and the browser workflow may read the pull request's file list, also in a private repository.
13. **The linter runs without Bun.** `frontend_checks` then runs `biome` and `tsc` in the stage of `backend/Dockerfile` that builds the frontend, as an image without a name that is removed afterwards. When that stage is missing, the layer is a `SKIP`.
14. **Guides keep tests away from the owner's data.** The test sections of upstream's `backend/README.md` and `frontend/README.md` name the commands of this spec. The Start Script does not show Compose's message about a broken `.env`, which can quote a password.
15. Items 10, 11, 12, and the guides are exact replacements in `src/dev_ready/upstream_edits.py`. `scripts/check_stack_facts.py` reports upstream changes to every line that items 10 to 14 rely on.

## What Was Left Out, and Why

The first version of v1.7.3 held all of this. None of it was released.

- **A copy of the real database on the Test Site (`start --copy-data`).** A second copy of customer data is a large risk for a small gain. In the after-launch test, reading the real database was enough to find what the tests had missed.
- **Skipping checks by what changed (`--changed`).** It needed a stored record, the hash of every input, and a comparison of Compose setups. An agent can choose the layers with `--only`.
- **The database `app_e2e` on the owner's server.** It needed ownership marks in SQL, a lock in the database, rewritten addresses, and refusals for many setups. With a server of its own, none of that can go wrong, because nothing of the owner's is within reach.
- **The database `app_test`, and tests in the app's own container or in a local `.venv`.** They needed a comparison of code, scripts, and installed dependencies, and proof of which server the tests reached. The throwaway copy needs neither.
- **An exception in the guard for test databases.** Review found ways around every version of that rule. The guard stays the v1.7.2 file, byte for byte.

## Testing Decisions

- Test-first at the existing seams: `tests/unit/test_test_site.py`, `tests/unit/test_verify_skill.py`, `tests/unit/test_generate.py`, `tests/unit/test_start_script.py`, and `tests/unit/test_check_stack_facts.py`.
- Real runs on a freshly generated project:
  - the owner's row counts and image IDs are the same before and after the complete browser suite, after Ctrl-C, and after a kill followed by a new run;
  - a fault put into the real database is named by `--only live_health,alembic_migrations`;
  - an anonymous request cannot use the test-only account route on the owner's site, and the browser suite still passes on the Test Site;
  - a fresh clone starts with the Start Script, and its history holds no chosen password;
  - a wrongly ordered import is reported by `/verify` on a computer without Bun.
- The guard file is unchanged (SHA-256 `cac5c092ca691138ac4bb0602f9f1e764b27f7ec357209dd7c9d39cc9002d653`), so the published 1.7.2 scores still describe it.

## Out of Scope

- New skills, a change to the interview, or a change to the engineering flows.
- Any promise that a site built with dev-ready ends up better than one built without it. The [one-prompt test](../../benchmarks/one-prompt/README.md) measures that.
- Edits to the application code of existing projects. Their test-only route stays as upstream wrote it.
