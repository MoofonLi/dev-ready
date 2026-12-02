---
name: deploy
description: Deploy this FastAPI + React + PostgreSQL application, configure production GitHub Secrets and Variables for the recorded Deployment Route, run pre-flight checks, poll the live health check, and tag releases by date.
disable-model-invocation: true
---

# Deploy

Deploy this application safely to production. This skill is strictly user-invoked — never run it unless the user explicitly invoked `/deploy`.

## 1. Resolve the Deployment Route

Read `## Project context` at the bottom of `AGENTS.md` and look for `- **Deployment Route**: ...`.

The two supported Deployment Routes match upstream's workflows:

1. **FastAPI Cloud** — `.github/workflows/deploy.yml` (documented in `deployment.md`).
2. **Docker Compose on a Linux VM** (any provider: AWS EC2, Google Compute Engine, DigitalOcean, Hetzner, etc.) — `.github/workflows/deploy-docker-compose.yml` (documented in `deployment-docker-compose.md`).

- **If the route is missing or `undecided`**: ask the user now to choose between **FastAPI Cloud**, **Docker Compose on a Linux VM** (explaining that a Linux VM from any cloud provider counts as this route), or another platform. Record their answer under `## Project context` in `AGENTS.md` before continuing.
- **If the user chooses an unsupported platform** (container platforms such as Cloud Run, AWS App Runner, Render, Railway, or Fly.io, or Vercel, or anything else):
  1. State clearly before helping:
     - dev-ready **does not recommend** that platform for this stack,
     - it is **untested by dev-ready**,
     - **CI does not verify** it, and
     - any assistance is **best-effort from the platform's own documentation**.
  2. **If the platform is Vercel**, also state explicitly that **the application's architecture must change**, because Vercel does not run a long-lived FastAPI server with PostgreSQL.
  3. Stop and wait for **explicit confirmation** from the user. Proceed only if they confirm.

## 2. Verify GitHub CLI, Remote, and First-Run Setup

1. **Check `gh` and the GitHub remote:**
   - Run `gh --version`, `gh auth status`, and `git remote get-url origin` (or `gh repo view --json nameWithOwner,defaultBranchRef`).
   - If `gh` is missing, unauthenticated, or the repository has no GitHub remote, explain clearly how to fix it (`gh auth login`, `gh repo create`, or `git remote add origin ...`) and **stop**.

2. **Check production Secrets and Variables (`gh secret list` and `gh variable list`) against the route's workflow:**

   ### Route A — FastAPI Cloud (`.github/workflows/deploy.yml`, see `deployment.md`)

   - **Workflow triggers**: upstream `.github/workflows/deploy.yml` triggers on pushes to `master` and on `workflow_dispatch`.
   - **Branch alignment**: compare `on.push.branches` in `.github/workflows/deploy.yml` against the repository's actual default branch (`gh repo view --json defaultBranchRef -q .defaultBranchRef.name`). If they differ (for example, `deploy.yml` lists `master` while the repository uses `main`), offer to align `deploy.yml` to the actual default branch and commit the change — **modify `deploy.yml` only with the user's explicit consent**.
   - **Repository Variables** read by `.github/workflows/deploy.yml` (`gh variable set`):
     - `PROJECT_NAME`
     - `FIRST_SUPERUSER`
   - **Repository Secrets** read by `.github/workflows/deploy.yml` (`gh secret set`):
     - `DATABASE_URL`
     - `SECRET_KEY`
     - `FIRST_SUPERUSER_PASSWORD`
     - `FASTAPI_CLOUD_TOKEN`
     - `FASTAPI_CLOUD_APP_ID`
   - Remind the user on first run that the FastAPI Cloud app itself needs its own environment variables and secrets, and that `deployment.md` lists them and explains how to obtain `FASTAPI_CLOUD_TOKEN` and `FASTAPI_CLOUD_APP_ID`.
   - **Production domain**: the app's public URL (the generated FastAPI Cloud URL or a custom domain). If `## Project context` has no `- **Production domain**: ...` line, ask for it and record it there.

   ### Route B — Docker Compose on a Linux VM (`.github/workflows/deploy-docker-compose.yml`, see `deployment-docker-compose.md`)

   - **Workflow trigger & runner**: `.github/workflows/deploy-docker-compose.yml` triggers via `workflow_dispatch` and runs on `self-hosted`.
   - **Self-hosted runner requirement**: explain that the Linux VM must have Docker Engine installed and a registered GitHub Actions `self-hosted` runner running as a service (with the runner user in the `docker` group), pointing to `deployment-docker-compose.md` for step-by-step runner setup and noting GitHub's recommendation to use self-hosted runners on private/trusted repositories. Verify an online runner is registered (`gh api repos/{owner}/{repo}/actions/runners`) before triggering a run.
   - **Repository Variables** read by `.github/workflows/deploy-docker-compose.yml` (`gh variable set`):
     - Required: `DOMAIN`, `PROJECT_NAME`, `FIRST_SUPERUSER`
     - Optional (email & Sentry): `SMTP_HOST`, `SMTP_USER`, `EMAILS_FROM_EMAIL`, `SENTRY_DSN`
   - **Repository Secrets** read by `.github/workflows/deploy-docker-compose.yml` (`gh secret set`):
     - Required: `POSTGRES_PASSWORD`, `SECRET_KEY`, `FIRST_SUPERUSER_PASSWORD`
     - Optional (authenticated email): `SMTP_PASSWORD`
   - **Production domain**: the `DOMAIN` Variable. Record it in `## Project context` as `- **Production domain**: <domain>` if it is not there yet.

3. **Secret & Variable hygiene (mandatory rules):**
   - List every missing Secret and Variable to the user and get confirmation before setting anything.
   - **Refuse `changethis` placeholders**: never set or accept `changethis` for any production value (`SECRET_KEY`, `FIRST_SUPERUSER_PASSWORD`, `POSTGRES_PASSWORD`, the `DATABASE_URL` password, and so on).
   - **Generate cryptographic secrets locally and pipe directly to `gh secret set` — never write them to a file or print them in the conversation:**
     ```bash
     python3 -c "import secrets; print(secrets.token_urlsafe(32), end='')" | gh secret set SECRET_KEY
     # Docker Compose on a Linux VM only:
     python3 -c "import secrets; print(secrets.token_urlsafe(32), end='')" | gh secret set POSTGRES_PASSWORD
     ```
   - For secrets the user supplies or needs to know (`DATABASE_URL`, `FASTAPI_CLOUD_TOKEN`, `FASTAPI_CLOUD_APP_ID`, `SMTP_PASSWORD`, or a chosen `FIRST_SUPERUSER_PASSWORD`), instruct the user to run `gh secret set <NAME>` interactively in their own terminal rather than pasting secret values into chat, or generate `FIRST_SUPERUSER_PASSWORD` locally only if the user explicitly asks. Never store secrets in `.env`, `AGENTS.md`, or any file.
   - Ask the user for non-secret values (`DOMAIN`, `PROJECT_NAME`, `FIRST_SUPERUSER`, optional `SMTP_HOST`, `SMTP_USER`, `EMAILS_FROM_EMAIL`, `SENTRY_DSN`) and set them after confirmation with `gh variable set <NAME> --body "<value>"`.

## 3. Pre-Flight Checks (Every Deployment)

Run all four checks before deploying. Stop immediately and report if any check fails:

1. **Clean working tree**: `git status --porcelain` must be empty.
2. **Backend and frontend tests and lint pass**: run the backend tests, backend checks, frontend checks, and type-check commands listed in `AGENTS.md`. Run the frontend Playwright tests too when the stack and browsers are available locally; CI must run them green in any case (check 4).
3. **Alembic migrations accounted for**:
   - Confirm any SQLModel change in `backend/app/models.py` has a corresponding migration under `backend/app/alembic/versions/`, and verify single-head consistency (`cd backend && uv run alembic heads`).
4. **CI is green for the commit being deployed**, before anything reaches the deploy branch:
   - **FastAPI Cloud**: a push to the branch listed in `deploy.yml` deploys at once, so never push an unverified commit there. If `HEAD` is not yet on the remote deploy branch, push it to a separate branch and open a pull request (`gh pr create`), with consent; the test workflows run on pull requests. Wait for those checks (`gh pr checks --watch`). Only when all are green, merge or push to the deploy branch (Section 4).
   - **Docker Compose on a Linux VM**: deploying is a manual dispatch, so push `HEAD` to its branch (ask first if unpushed) and inspect its runs (`gh run list --commit $(git rev-parse HEAD)`).
   - Wait while CI is still running; refuse to deploy if any check failed.

## 4. Trigger and Watch the Deployment

- **FastAPI Cloud (`.github/workflows/deploy.yml`)**:
  - Once CI is green, merging or pushing to the branch listed in `deploy.yml` starts the deploy workflow; confirm the run started for that commit (`gh run list --workflow=deploy.yml --limit 5`). If the commit was already on the deploy branch before the Secrets were set, trigger `gh workflow run deploy.yml --ref <branch>` instead.
- **Docker Compose on a Linux VM (`.github/workflows/deploy-docker-compose.yml`)**:
  - Trigger `gh workflow run deploy-docker-compose.yml --ref <branch>` and confirm the run started (`gh run list --workflow=deploy-docker-compose.yml --limit 5`).
- Watch the run to completion:
  ```bash
  gh run watch <run-id> --exit-status
  ```
  If it fails, inspect `gh run view <run-id> --log-failed` and jump to **Section 7 (Failure & Rollback)**.

## 5. Poll the Production Health Check

Poll `https://<domain>/api/v1/utils/health-check/`, where `<domain>` is the Production domain recorded in `## Project context`, with bounded retries (for example, up to 12 attempts, 5 seconds apart, expecting HTTP `200` and `true`):

```bash
curl -fsS --max-time 10 "https://<domain>/api/v1/utils/health-check/"
```

Report the result clearly. If the health check does not pass within the retry budget, treat the deployment as failed and go to **Section 7**.

## 6. Tag Successful Deployment by Date (No CHANGELOG)

1. Fetch remote tags (`git fetch --tags`).
2. Compute today's date tag `vYYYY.MM.DD` (for example, `v2026.12.02`). If tags for today already exist (`git tag -l "vYYYY.MM.DD*"`), append `.N` for the Nth deployment of the day (`vYYYY.MM.DD.2` for the second, `vYYYY.MM.DD.3` for the third, and so on).
3. Tag the deployed commit and push the tag:
   ```bash
   git tag -a <tag> <commit-sha> -m "Deploy <tag>"
   git push origin <tag>
   ```
4. **Do not create or edit a `CHANGELOG.md`.** Report the live URL, health-check confirmation, and pushed tag to the user.

## 7. On Failure: Report and Roll Back to Previous Tag

If the deployment workflow or health-check poll fails:

1. Summarize what failed (failing workflow step or health-check response).
2. Find the latest previous deployment tag (`git tag -l 'v20*' --sort=-creatordate | head -n 5`).
3. Give clear rollback instructions to redeploy `<previous-tag>`:
   - Check first whether any Alembic migration ran between `<previous-tag>` and `HEAD` (`git diff --name-only <previous-tag>..HEAD -- backend/app/alembic/versions/`), and warn the user before rolling code back across a schema change.
   - **FastAPI Cloud**: dispatch `.github/workflows/deploy.yml` at the previous tag (`gh workflow run deploy.yml --ref <previous-tag>`).
   - **Docker Compose on a Linux VM**: dispatch `.github/workflows/deploy-docker-compose.yml` at the previous tag (`gh workflow run deploy-docker-compose.yml --ref <previous-tag>`).
