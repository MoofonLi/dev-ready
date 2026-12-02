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

## 3. Initial Git commit & first start (Steps 9–10)

1. Check whether `<target_dir>/.git` exists. If absent, ask whether to run `git init` and create an initial commit; run them only if the user says yes.
2. Share the first-start commands:
   ```bash
   docker compose run --rm backend bash scripts/prestart.sh
   docker compose watch
   ```
3. Tell the user to open a **new agent session** rooted at `<target_dir>` so the generated skills load.
