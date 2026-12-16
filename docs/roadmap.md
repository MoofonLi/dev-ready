# Roadmap — dev-ready

## What dev-ready is

dev-ready is an agent skill (`npx skills add MoofonLi/dev-ready --skill dev-ready`) backed by a small non-interactive Python CLI (`uvx dev-ready`). It scaffolds FastAPI + React + PostgreSQL + Docker Compose projects from a manifest-pinned `fastapi/full-stack-fastapi-template` commit, layers on a selected Engineering Flow and optional enhancements, and guides initial project setup and production deployment.

## What v1.0 contains

- **One entry point**: the `dev-ready` Generation Skill interviews the user in their own language, runs a pinned `uvx dev-ready==X.Y.Z init` command, writes `## Project context` into `AGENTS.md`, offers superuser and flow setup plus an initial Git commit, and supports an LLM-driven update mode for `.agents/skills/`.
- **Non-interactive CLI**: `dev-ready init [PROJECT_NAME] [--dir PATH] [--flow ID] [--with IDS] [-y|--yes]`, fetching the pinned upstream commit as a stdlib-extracted tarball (`filter="data"`) with `rich` as the sole runtime dependency.
- **Universal skill layout**: canonical skills under `.agents/skills/`, `AGENTS.md` + `CLAUDE.md` (`@AGENTS.md`), one committed relative symlink `.claude/skills -> ../.agents/skills`, and a write-only `.dev-ready.json` v6 provenance stamp.
- **Curated flat catalog**: three Engineering Flows (`mattpocock`, `superpowers`, `addyosmani`), three optional skills (`security-audit`, `react-doctor`, `webapp-testing`), `frontend-design`, and derived `design-*` Design References.
- **Automated drift & boot gates**: weekly upstream-pin PRs gated by real generation, `check_stack_facts.py`, and live Docker Compose `prestart.sh` + health-check verification, plus monthly vendored-snapshot drift checks.

## What v1.1 adds

- **Four-language READMEs and Flow Guides (ADR-033)**: full user-journey READMEs and per-flow situation-to-skill Flow Guides in English, French, Simplified Chinese, and Traditional Chinese, kept in sync by commit rule and offline structure tests, with the English situation table rendered into each generated project's `README.md`.
- **`wayfinder` and `research` for `mattpocock` (FR-64)**: byte-identical vendored skills for charting large or ambiguous goals before specification.
- **Built-in `/deploy` skill and Deployment Route (ADR-034)**: every generated project ships a user-invoked `deploy` skill paired with a Deployment Route interview question (`FastAPI Cloud` or `Docker Compose on a Linux VM`), GitHub Secrets/Variables setup, pre-flight checks, live health-check polling, date-based release tags (`vYYYY.MM.DD`), rollback guidance, and upstream workflow drift guards.

## What v1.2 adds

- **A plain-language interview (ADR-035)**: the Generation Skill asks which language to use before anything else and keeps every message in it, asks one plain question at a time with a recommended answer, and keeps skill ids and flags out of the conversation until the final command.
- **The Project Folder is honoured (FR-67)**: the project lands in the folder the user named, with a derived ASCII Project Name; the skill recommends an ASCII folder name because Docker cannot build from other scripts, and warns before honouring one; the skill checks it can write there first and stops with access guidance instead of generating elsewhere.
- **Plain flow choice and flow teaching (FR-68)**: each flow is compared by who decides the next step, what it suits, and where its work ends; after generation the skill explains how to start and links the Flow Guide in the user's language.
- **A fuller catalog (FR-69)**: `prototype` ships with `mattpocock` and `idea-refine` with `addyosmani`, so their skills' hand-offs resolve; `--with` regains `caveman` and `i-have-adhd` and adds `graphify`, a local code map installed at a pinned version only with consent.

## What v1.3 adds

- **Plugin Distribution across four agents (ADR-036 / FR-70)**: the repository root installs as a skills-only plugin in Claude (Claude Desktop and Claude Code), Codex, Antigravity, and IBM Bob, alongside `npx skills add`, all serving the single `skills/dev-ready/` copy, with versions held equal to `pyproject.toml` by tests and the `release` skill.
- **Design References always pair with `frontend-design` (FR-71)**: catalog `requires` spans Components, every `design-*` item requires `frontend-design`, and the `build` mount tells the agent to apply the craft using the brand's `docs/design-*.md`.
- **A seven-question interview with a Scenario Bundle (FR-72)**: sensitive data folds into the product-scenario question, and optional helpers are proposed together in one consequence-first bundle that a single "yes" confirms; future optional items join the bundle instead of adding questions.
- **Four-agent projects with Agent Guard Hooks (FR-73)**: generated projects add `.bob/skills -> ../.agents/skills` and one stdlib Python guard script wired into Antigravity, Claude, Codex, and IBM Bob that blocks hand-edits to the generated frontend client, gates `docker compose down -v`, and runs fast lint self-checks before the agent finishes; upstream's inert `.pre-commit-config.yaml` is pruned.

## What v1.4 adds

- **Built-in `/verify` and Verification Evidence (ADR-037 / FR-74)**: every project ships a `verify` skill that proves observable work in the running app at `http://localhost:8000` (real-browser screenshots in `.scratch/evidence/`, Mailpit, Alembic head and `alembic check`, backend lint and tests on a separate `app_test` database, frontend types and build) and reports every PASS, FAIL, and SKIP; `webapp-testing` leaves the Scenario Bundle's default recommendation.
- **Docker-aware, anti-slop Agent Guard Hooks (FR-75, FR-76)**: turn-end `ruff` falls back to the running `backend` container; destructive Git commands are gated in all four agents; newly written `useEffect` in routes/components and checker-silencing comments are blocked without touching upstream lines.
- **Project Guard Rules and the Guardrail Ratchet (FR-77)**: a user-owned `.agents/hooks/project-rules.json` that Update Mode never overwrites, and an `AGENTS.md` that routes identity facts, procedures, and red lines to the right mechanism.

## What v1.5 adds

- **Official Stack Skills in every project (ADR-038 / FR-78)**: byte-identical, pinned `fastapi`, `sqlmodel`, `shadcn`, `router-core`, `react-router`, and `router-query` skills ship as Overlay Infrastructure regardless of flow or `--with`, and reach existing projects through Update Mode.
- **`mattpocock` parallel builds, hand-offs, and setup wizards (FR-79, FR-80)**: `implement-spec` joins `implement` as a forked Flow Chain step and `build` mount, `handoff` and `wizard` ship alongside, and both implementation steps end with `/verify`.

## Known candidates (unscheduled)

- **Container platforms (Cloud Run, App Runner, Render, Railway, Fly.io) as supported Deployment Routes** — evaluate dedicated workflows and verification beyond FastAPI Cloud and Linux VMs.
- **Issue #11 (`pc-init`)** — evaluate project-context initialization patterns against `## Project context`.

## Explicitly not planned

- **A Next.js or second base template in v1.x** — v1.x targets `fastapi/full-stack-fastapi-template` only; multi-template support (such as Next.js) is deferred to v2.0.
- **A Web UI** — the user's coding agent is the interface.
- **Gating releases on external plugin storefronts** — the repository itself is the plugin marketplace for Claude, Codex, Antigravity, and IBM Bob (ADR-036); submissions to human-reviewed public directories are optional, out of band, and never hold a version back.
- **`headroom`, `code-memory`, `find-skills`, or a dev-ready-authored reply-style skill** — rejected in ADR-035 and Lauren Tan alignment: `headroom` needs machine-level setup a project file cannot configure, `code-memory` overlaps `graphify`, `find-skills` breaks manifest-pinned reproducibility via unpinned runtime installs, and `caveman` plus `i-have-adhd` already cover reply style.
- **CLI `check` or `upgrade` commands** — generated files belong to the user from creation; skill refreshes run through the Generation Skill's person-in-the-loop update mode.
- **`supabase-postgres-best-practices`** — rejected in ADR-038: its `CRITICAL` RLS and `auth.uid()` rules conflict with upstream's single-role PostgreSQL, SQLModel, and Alembic workflow, and FR-16 forbids modifying vendored snapshots.
