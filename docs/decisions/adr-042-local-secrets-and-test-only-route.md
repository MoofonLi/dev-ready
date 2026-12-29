# ADR-042: Local settings stay out of Git, and test-only access is off by default

- Status: **Accepted** (2026-12-24, CEO Moofon approved the direction and delegated the details). Targets v1.7.3.
- Amends: ADR-032 (dev-ready no longer follows upstream's tracked `.env`), ADR-022 (one named exception for application source, below), ADR-034 (`/deploy` never needs a `.env` in Git), and ADR-039 / ADR-041 (one more permitted line in `compose.override.yml`; host ports there stay untouched).
- Amended by [ADR-043](adr-043-rules-that-hold-as-a-project-grows.md): a third exact edit, one call in `backend/app/alembic/env.py`.
- Binding: ADR-002, ADR-006, ADR-023 (a line that upstream renames or drops fails loudly), ADR-031, and ADR-037.

## Context

A finished v1.7.3 was reviewed on real generated projects. Four faults come from upstream's own files, which dev-ready passed on unchanged:

1. `.env` is tracked. Setup offers to write a chosen password into it, and the next commit publishes that password to everybody who can read the repository, for good.
2. In development, `backend/app/api/routes/private.py` lets anybody create an account through a test-only address, without the normal sign-up and its checks. Compose publishes the backend on every network interface, so that includes other computers on the same network.
3. The test workflows start on `master` only, while a new repository starts on `main`: no test ever runs after a push.
4. Without Bun on the computer, `/verify` built the frontend but never ran the linter, and still reported a pass.

ADR-022 forbids editing `backend/app/`. The second fault cannot be fixed outside it: the route is chosen there, by the same `FASTAPI_ENV` that local use needs for its `changethis` defaults.

## Decision

- **`.env` is ignored, `.env.example` is tracked.** Generation adds `/.env` to upstream's `.gitignore` and copies the untouched defaults to `.env.example`. The Start Script creates a missing `.env` from it and never changes an existing one. The test workflows copy it too. The deploy workflows read GitHub Secrets and Variables only.
- **The open account route needs its own setting.** `ENABLE_PRIVATE_ROUTES` is `false` by default, and the route also still needs `FASTAPI_ENV=development`. Only the Test Site, the backend tests, client generation, and the browser-test workflow set it.
- **The exception to ADR-022 is these two edits and nothing else**: one setting in `backend/app/core/config.py` and one condition in `backend/app/api/main.py`. The test for a further exception is that a default harms the owner, no configuration can change it, and the edit is one exact line. Looks, texts, and features never qualify.
- **The test workflows start on `main` and `master`.** `deploy.yml` stays as it is, because a first push must not start a deployment; `/deploy` aligns its branch with consent.
- **The normal sign-up stays open.** `/api/v1/users/signup` is a feature of the app, not a leftover of its tests. The generated `AGENTS.md` says that being signed in does not make a user staff.
- **A new project's checks can pass.** `pre-commit.yml` ships only together with the commit checks (`prek`), because without a hook configuration it fails on every pull request. The browser workflow may read a pull request's file list, which a private repository needs.
- **No guide runs tests on the owner's data.** The test sections of `backend/README.md` and `frontend/README.md` name `verify_app.py` and `test_site.py` instead.
- **All of it is one table of exact replacements**, `src/dev_ready/upstream_edits.py`. A line that is gone stops generation with exit `5`. `scripts/check_stack_facts.py` checks the results, and also reports a new upstream workflow or guide that would need the same change, or a second place that opens the route.

## Considered options

- **Leave the route out of the project** (prune `private.py`). Rejected: upstream's browser and backend tests create their accounts through it.
- **Publish local ports on this computer only.** It would lower the same risk, but it also stops people from opening the app on their phone, and it changes the ports ADR-039 leaves alone.
- **Random passwords in a new `.env`.** Rejected again (ADR-032): with `.env` out of Git, a chosen password is enough, and the known first login keeps the first start simple.

## Consequences

- A fresh clone starts with the Start Script, with the default password and an empty database.
- Existing projects keep their tracked `.env` until the owner agrees to change it. Update mode points it out in one sentence and offers the steps, including a new password, because the old one stays in the history. It does not touch their application code, so their open route stays as upstream wrote it.
- `frontend/.env` stays tracked: it holds two local addresses and no secret.
