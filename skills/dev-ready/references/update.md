# Update Mode — Refreshing Skills in an Existing v1.0 Project

Run update mode when the user asks to update or refresh an existing project's dev-ready skills. There is no `dev-ready check` or `dev-ready upgrade` CLI command.

## Procedure

1. **Require Git.** Check that the target project is inside a Git repository (`git rev-parse --is-inside-work-tree`). Update mode relies on Git history to tell whether a skill was edited locally; if Git is absent, stop and tell the user that update mode requires Git.
2. **Read `.dev-ready.json` (stamp version 6 only).**
   - Parse `<project>/.dev-ready.json`.
   - Require `"stamp_version": 6`. If the file is missing or has an older `stamp_version` (v3–v5 from dev-ready 0.x), refuse to run and explain that v1.0 update mode supports stamp version 6 projects only.
   - Read the recorded `"project_name"`, `"flow"`, and `"with"` list.
3. **Regenerate into a temporary directory at this skill's pinned CLI version.**
   - Create an empty temporary directory outside the project tree (e.g. `mktemp -d`).
   - Run `uvx dev-ready==1.7.3 init <project_name> --dir <temp_dir>/fresh --flow <flow>` (adding `--with <comma-joined with>` when `"with"` is non-empty).
   - Leave out any recorded `with` id that dev-ready no longer offers (such as `webapp-testing`, removed in v1.6): tell the user, and treat its skill directory like any skill missing from the fresh copy.
4. **Compare and update `.agents/skills/` directory by directory.**
   - For each skill directory in `<temp_dir>/fresh/.agents/skills/<skill>/` and `<project>/.agents/skills/<skill>/`:
     - **Unchanged locally since generation** (judged by `git log` / `git diff` on `.agents/skills/<skill>` showing no user edits since the commit that introduced or last updated `.agents/skills/<skill>`, and clean working tree): replace `<project>/.agents/skills/<skill>/` with the fresh copy.
     - **Modified locally**: show a concise diff between the project's `.agents/skills/<skill>/` and the fresh copy, and ask the user whether to keep theirs, replace it, or merge specific changes.
     - **New skill in the fresh copy**: copy it into `<project>/.agents/skills/<skill>/`. Projects from before v1.4 gain the built-in `verify` skill (`.agents/skills/verify/`) this way. Projects from before v1.5 gain the six official Stack Skills (`fastapi`, `sqlmodel`, `shadcn`, `router-core`, `react-router`, `router-query`), and `mattpocock` projects also gain `wizard`, `implement-spec`, and `handoff`. Projects from before v1.6 gain the built-in `guide` skill. Projects from before v1.7 gain the built-in `second-review` skill. Projects from before v1.7.3 gain `scripts/test_site.py` inside `verify`; when the user keeps their own version of that skill, still offer to add this file, because the new `AGENTS.md` names it. The guide's `project-map.json` is dev-ready's: it is refreshed with the rest of `.agents/skills/guide/`.
     - **Skill present in `<project>/.agents/skills/` that no longer exists in the fresh copy**: ask the user before removing it (it may be a custom project skill they authored).
   - **Glossary rename (`mattpocock`, before v1.5)**: the updated skills read a root `GLOSSARY.md` instead of `CONTEXT.md`. If the project has a root `CONTEXT.md` glossary, tell the user and suggest `/setup-matt-pocock-skills`, which offers to rename it and update `docs/agents/domain.md`. Never rename it yourself.
   - **Start script and Browser Tool**: compare `.agents/start/start_app.py`, `.agents/browser/playwright_mcp.py`, `.mcp.json`, `.codex/config.toml`, `.agents/mcp_config.json`, and `.bob/mcp.json` with the fresh copies: add each one that is absent, replace it when unchanged locally, otherwise show the diff and ask. When the user keeps their own configuration file, offer to add just the `playwright` entry to it.
   - **Agent Guard Hooks script**: only when `<project>/.agents/hooks/guard.py` already exists (v1.3 and later), compare it with the fresh `.agents/hooks/guard.py` the same way: replace it when unchanged locally, otherwise show the diff and ask. Never add `.agents/hooks/` to a project that lacks it.
5. **Never touch application code, `.env`, `## Project context` (except the line step 7 offers), or Project Guard Rules.** Leave `backend/`, `frontend/`, `compose*.yml`, `.env`, user docs, the `## Project context` section of `AGENTS.md`, and the user-owned `.agents/hooks/project-rules.json`, `.gitleaksignore`, and `.ast-grep/rules/` completely untouched; never overwrite them. A v1.3 project that has `.agents/hooks/guard.py` but no `project-rules.json` yet receives the fresh starter copy.
6. **Offer (do not auto-apply) a diff of `AGENTS.md`'s fixed part.** Compare the portion of `AGENTS.md` above `## Project context` against the fresh `<temp_dir>/fresh/AGENTS.md`. If they differ, show the diff and let the user decide whether to apply it, preserving their `## Project context` verbatim.
7. **Offer the Review setup line.** When `## Project context` has no **Review setup** line, ask once which coding tools the user has, as the Coding tools Must-Ask in `SKILL.md` describes, and add the line from `project-context.md` only with consent. This is the only change update mode ever makes to `## Project context`. If the user declines, `second-review` treats the project as having one tool.
8. **Update `dev_ready_version` in `.dev-ready.json` and clean up.** Set `"dev_ready_version": "1.7.3"` in `<project>/.dev-ready.json` (keeping all other fields intact) and remove `<temp_dir>`.
