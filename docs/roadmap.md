# Roadmap — dev-ready

## What dev-ready is

dev-ready is an agent skill (`npx skills add MoofonLi/dev-ready --skill dev-ready`) backed by a small non-interactive Python CLI (`uvx dev-ready`). It scaffolds FastAPI + React + PostgreSQL + Docker Compose projects from a manifest-pinned `fastapi/full-stack-fastapi-template` commit, layers on a selected Engineering Flow and optional enhancements, and guides initial project setup.

## What v1.0 contains

- **One entry point**: the `dev-ready` Generation Skill interviews the user in their own language, runs a pinned `uvx dev-ready==X.Y.Z init` command, writes `## Project context` into `AGENTS.md`, offers superuser and flow setup plus an initial Git commit, and supports an LLM-driven update mode for `.agents/skills/`.
- **Non-interactive CLI**: `dev-ready init [PROJECT_NAME] [--dir PATH] [--flow ID] [--with IDS] [-y|--yes]`, fetching the pinned upstream commit as a stdlib-extracted tarball (`filter="data"`) with `rich` as the sole runtime dependency.
- **Universal skill layout**: canonical skills under `.agents/skills/`, `AGENTS.md` + `CLAUDE.md` (`@AGENTS.md`), one committed relative symlink `.claude/skills -> ../.agents/skills`, and a write-only `.dev-ready.json` v6 provenance stamp.
- **Curated flat catalog**: three Engineering Flows (`mattpocock`, `superpowers`, `addyosmani`), three optional skills (`security-audit`, `react-doctor`, `webapp-testing`), `frontend-design`, and derived `design-*` Design References.
- **Automated drift & boot gates**: weekly upstream-pin PRs gated by real generation, `check_stack_facts.py`, and live Docker Compose `prestart.sh` + health-check verification, plus monthly vendored-snapshot drift checks.

## Known candidates (unscheduled)

- **Issue #11 (`pc-init`)** — evaluate project-context initialization patterns against `## Project context`.
- **`headroom`** — evaluate context/output compression approaches only if real usage demonstrates a measurable need.

## Explicitly not planned

- **A Next.js or second base template** — dev-ready targets `fastapi/full-stack-fastapi-template` only.
- **A Web UI** — the user's coding agent is the interface.
- **Editor or agent plugin marketplaces** — `npx skills add MoofonLi/dev-ready --skill dev-ready` is the single distribution channel.
- **CLI `check` or `upgrade` commands** — generated files belong to the user from creation; skill refreshes run through the Generation Skill's person-in-the-loop update mode.
