# Post-Generation Project Setup

Run these steps right after filling `## Project context` in `AGENTS.md` and before the first container start.

## 1. Superuser credentials in `.env` (Step 7)

1. Explain how upstream initializes the superuser:
   - `backend/scripts/prestart.sh` creates the initial superuser on first start (`FIRST_SUPERUSER` and `FIRST_SUPERUSER_PASSWORD` in `.env`, defaulting to `admin@example.com` / `changethis`).
   - The superuser is looked up by email and creation is skipped once that email exists, so editing `FIRST_SUPERUSER_PASSWORD` after the first start has no effect unless the database volume is reset.
2. Offer to change `FIRST_SUPERUSER` and/or `FIRST_SUPERUSER_PASSWORD` in `.env` now, before first start:
   - Keep `.env` for local development only; remind the user not to reuse a real production password in a tracked `.env` file.
   - If the user declines, leave the local defaults in place.
   - If the user changes `FIRST_SUPERUSER`, also update any non-secret note in `## Project context` if relevant (never write the password into `AGENTS.md`).

## 2. Selected Engineering Flow setup (Step 8)

- **`mattpocock`**: Specs and tickets default to local Markdown under `.scratch/` (`docs/agents/issue-tracker.md`, `docs/agents/triage-labels.md`, `docs/agents/domain.md`). Ask whether the user wants to customize the issue tracker (e.g. GitHub Issues / Linear) or domain conventions now; if yes, follow `.agents/skills/setup-matt-pocock-skills/SKILL.md`.
- **`superpowers`**: No additional flow setup is needed.
- **`addyosmani`**: No additional flow setup is needed.

## 3. Initial Git setup, FastAPI Cloud branch alignment, and hand-off (Steps 9–10)

1. Check whether `<target_dir>/.git` exists. If absent, ask whether to run `git init`; run it only with explicit user consent.
2. **FastAPI Cloud branch alignment**: If the chosen Deployment Route is **FastAPI Cloud** and the directory is a Git repository, inspect `<target_dir>/.github/workflows/deploy.yml` (`on.push.branches`, which upstream sets to `master`) and compare it with the repository's actual default branch (`git symbolic-ref --short HEAD`, typically `main`). If they differ, explain that pushes to `main` will not deploy until `deploy.yml` matches, and offer to update `deploy.yml`'s push branch to the actual default branch — modify `deploy.yml` **only with the user's explicit consent**.
3. If the user wanted Git initialized (or modified setup files), offer to create the initial commit; run `git commit` only after explicit confirmation.
4. Share the first-start commands:
   ```bash
   docker compose run --rm backend bash scripts/prestart.sh
   docker compose watch
   ```
5. Tell the user to open a **new agent session** rooted at `<target_dir>` so the generated skills load, and add: when you are ready to go live, type `/deploy`.
