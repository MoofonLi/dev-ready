# Post-Generation Project Setup

Run these steps right after filling `## Project context` in `AGENTS.md` and before the first container start.

## 1. Superuser credentials in `.env` (Step 7)

1. Explain how upstream initializes the superuser:
   - `backend/scripts/prestart.sh` creates the initial superuser on first start (`FIRST_SUPERUSER` and `FIRST_SUPERUSER_PASSWORD` in `.env`, defaulting to `admin@example.com` / `changethis`).
   - The superuser is looked up by email and creation is skipped once that email exists, so editing `FIRST_SUPERUSER_PASSWORD` after the first start has no effect unless the database volume is reset.
2. Offer to change `FIRST_SUPERUSER` and/or `FIRST_SUPERUSER_PASSWORD` in `.env` now, before first start:
   - Git ignores `.env`, so the password stays on this computer. `.env.example` is tracked and keeps the defaults: never write a chosen value there. `.env` is for local development only; remind the user not to reuse a real production password.
   - If the user declines, leave the local defaults in place.
   - If the user changes `FIRST_SUPERUSER`, also update any non-secret note in `## Project context` if relevant (never write the password into `AGENTS.md`).

## 2. Selected Engineering Flow setup (Step 8)

- **`mattpocock`**: Specs and tickets default to local Markdown under `.scratch/` (`docs/agents/issue-tracker.md`, `docs/agents/triage-labels.md`, `docs/agents/domain.md`). Ask whether the user wants to customize the issue tracker (e.g. GitHub Issues / Linear) or domain conventions now; if yes, follow `.agents/skills/setup-matt-pocock-skills/SKILL.md`.
- **`superpowers`**: No additional flow setup is needed.
- **`addyosmani`**: No additional flow setup is needed.
- **`pstack`**: It works with no extra setup. Say what depends on the coding tool, in one or two plain sentences, and offer these parts without pressing. Do each only with explicit consent:
  - **Choosing AI models** (`/setup-pstack`): it writes a settings file in the user's home folder (`~/.cursor/rules/` in Cursor, `~/.claude/rules/` in Claude Code), which changes how the agent picks models in every project on this computer. Never run it as part of this setup; the user types it later if they want it. Without it, pstack uses its own defaults or the tool's current model.
  - **Named helpers.** The two helper definitions in `.agents/agents/` are registered in no coding tool. Use a general helper with the same instructions if available. If the user wants local registration, copy the definitions into the project's `.cursor/agents/` for Cursor. For Claude Code, adapt copies in `.claude/agents/` with the Models table in `.agents/docs/harness/claude-code.md`. Remove the Cursor slug from the copy and pass the mapped model and effort at each launch. Use project-local names without the plugin's `pstack:` prefix. Confirm the tool lists both helpers before relying on them. Leave existing definitions untouched and report any unsupported steps.
  - **Cursor's own plugin.** A user who already installed pstack in Cursor or Claude Code may see each command twice, once from the plugin and once from this project. Tell them; the project's copy is the pinned one. The plugin `cursor-team-kit`, which a few steps mention, is not included.
  - **Automations.** Never switch on, copy, or schedule anything from `.agents/automations/`: they need Cursor's cloud service and access to chat and GitHub. They are files to read until the user sets them up with that service themselves.

## 3. Extra programs (Step 8, only for the selected items)

Install nothing without explicit consent, and only at the version shown here.

### Code map (`graphify`)

The `graphify` skill drives a separate program, `graphifyy`, pinned in dev-ready's manifest.

1. Check whether it is installed (`graphify --version`). If the pinned version is already installed, skip to step 3.
2. Explain in the Conversation Language that the code map needs one small extra program, and ask for consent to install it. Install only with explicit consent, at the pinned version:
   ```bash
   uv tool install graphifyy==0.9.124
   ```
   Install it before the first map is built: the skill would otherwise install the newest, unpinned version on its own. If the user declines, say that the code map will not work until the program is installed.
3. Tell the user to build the first map once the project has code of their own, by typing `/graphify .` in the agent session, and that the agent then uses the map to find things faster.

### Leftover-code finder (`knip`) and movement (`motion-ui`): Bun

`knip` runs with Bun on this computer. Check `bun --version`. If Bun is missing, explain that finding leftover code needs Bun and ask for consent; only then install it from `https://bun.sh` (`curl -fsSL https://bun.sh/install | bash` on macOS and Linux). Then run `bun install` once inside `frontend/` so the pinned `knip` is installed. If the user declines, say that `/verify` will skip the leftover-code check. `motion-ui` needs the same Bun and `bun install` when the agent adds its first animated component; without Bun, the agent can still use plain CSS movement.

### Checks on every commit (`prek`)

Check `prek --version`. If the pinned version is missing, explain that commit checks need one small program and ask for consent; only then install it:

```bash
uv tool install prek==0.6.1
```

Once the directory is a Git repository (Section 4), ask before turning the checks on with `prek install`.

## 4. Initial Git setup, FastAPI Cloud branch alignment, first start, and hand-off (Steps 9–11)

1. Check whether `<target_dir>/.git` exists. If absent, ask whether to run `git init`; run it only with explicit user consent.
2. **FastAPI Cloud branch alignment**: If the chosen Deployment Route is **FastAPI Cloud** and the directory is a Git repository, inspect `<target_dir>/.github/workflows/deploy.yml` (`on.push.branches`, which upstream sets to `master`) and compare it with the repository's actual default branch (`git symbolic-ref --short HEAD`, typically `main`). If they differ, explain that pushes to `main` will not deploy until `deploy.yml` matches, and offer to update `deploy.yml`'s push branch to the actual default branch — modify `deploy.yml` **only with the user's explicit consent**.
3. If the user wanted Git initialized (or modified setup files), offer to create the initial commit; run `git commit` only after explicit confirmation. Before it, make sure that `git ls-files --cached .env` prints nothing: an already existing `.gitignore` or an earlier `git add -f` could still bring the password into Git.
4. **First start (Step 10).** Ask once whether to start the app now. On yes, run from `<target_dir>`:
   ```bash
   python3 .agents/start/start_app.py
   ```
   It checks Docker, starts the database setup and the app, proves `http://localhost:8000` answers, and opens the browser. It exits `0` when the app answers, `1` when a step failed, `3` when a port is taken (nothing changed), and `4` when Docker is unavailable. On a port conflict (exit `3`), name each holder in plain words; rerun with `--stop-conflicting <project>` only after the user agrees, and never stop a program outside Docker. On success, say in one sentence that this is still the starting template (a login page and a sample items list), and that it becomes the user's app as they build it through the chosen flow.
5. **Map (Step 11).** Run `python3 .agents/skills/guide/scripts/guide.py` in `<target_dir>`. Present its map in the Conversation Language: the flow's steps in order, then every skill and tool grouped as "you type", "the agent uses", and "always on", one line each, including `/verify`, `/second-review`, `/guide`, and `/deploy`; say that asking the agent to start the app runs the start script. For `pstack`, replace the last group with "built into this project". In Cursor, dev-ready does not configure live guard hooks or the Browser Tool. Identify skipped checks and never promise screenshots without a working browser.
6. Say in one sentence who reviews finished work, from the **Review setup** line: with two tools, the user opens the reviewing tool in `<target_dir>` and types `/second-review`; with one, a fresh helper checks the fixes made after the code review.
7. For `pstack`, introduce `/bro` for plain explanations and `/ketchup` for progress summaries. Mention only installed reply helpers from the optional pair. If only one is installed, explain just that one. Use `/caveman` for brief answers and `/i-have-adhd` for structured, skimmable ones. Say "normal mode" to stop either (keep that phrase unchanged). If both are installed, say they do not conflict.
8. Give the chosen flow's How to start from `references/flows.md` in the Conversation Language, and link the Flow Guide whose language matches (English when none matches).
9. **Next session.** The generated skills load only in a **new agent session** rooted at `<target_dir>`.
   - **Session Launch**, only when the Environment Check reported `os=macos` and `host_app=claude-desktop`: offer once to open the new Claude Code session for the user. On yes, build the link with the absolute Project Folder and the flow's **First prompt** from `references/flows.md`, written in the Conversation Language:
     ```bash
     python3 -c 'import sys, urllib.parse as u; print("claude://code/new?folder=" + u.quote(sys.argv[1], safe="") + "&q=" + u.quote(sys.argv[2], safe=""))' "<target_dir>" "<first prompt>"
     ```
     Then run `open "<printed link>"`. A new Code session opens in the Project Folder with the first prompt filled in; tell the user to press send there.
   - Otherwise, or if the user declines, tell them to open a new agent session in `<target_dir>` themselves.
10. Add: type `/guide` any time to see where the work stands, and when you are ready to go live, type `/deploy`.
