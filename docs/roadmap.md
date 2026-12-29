# Roadmap — dev-ready

## What dev-ready is

dev-ready is an agent skill (`npx skills add MoofonLi/dev-ready --skill dev-ready`) backed by a small non-interactive Python CLI (`uvx dev-ready`). It scaffolds FastAPI + React + PostgreSQL + Docker Compose projects from a manifest-pinned `fastapi/full-stack-fastapi-template` commit, layers on a selected Engineering Flow and optional enhancements, and guides initial project setup and production deployment.

## What v1.0 contains

- **One entry point**: the `dev-ready` Generation Skill interviews the user in their own language, runs a pinned `uvx dev-ready==X.Y.Z init` command, writes `## Project context` into `AGENTS.md`, offers superuser and flow setup plus an initial Git commit, and supports an LLM-driven update mode for `.agents/skills/`.
- **Non-interactive CLI**: `dev-ready init [PROJECT_NAME] [--dir PATH] [--flow ID] [--with IDS] [-y|--yes]`, fetching the pinned upstream commit as a stdlib-extracted tarball (`filter="data"`) with `rich` as the sole runtime dependency.
- **Universal skill layout**: canonical skills under `.agents/skills/`, `AGENTS.md` + `CLAUDE.md` (`@AGENTS.md`), one committed relative symlink `.claude/skills -> ../.agents/skills`, and a write-only `.dev-ready.json` v6 provenance stamp.
- **Curated flat catalog**: three Engineering Flows (`mattpocock`, `superpowers`, `addyosmani`), optional skills (`security-audit`, `react-doctor`), `frontend-design`, and derived `design-*` Design References.
- **Automated drift & boot gates**: weekly upstream-pin PRs gated by real generation, `check_stack_facts.py`, and a live Docker Compose start and health check, plus monthly vendored-snapshot drift checks.

## What v1.1 to v1.3 add

- **Four-language READMEs and Flow Guides (ADR-033)**: full user-journey READMEs and per-flow situation-to-skill Flow Guides in English, French, Simplified Chinese, and Traditional Chinese, kept in sync by commit rule and offline structure tests, with the English situation table rendered into each generated project's `README.md`; `mattpocock` gains `wayfinder` and `research` (FR-64).
- **Built-in `/deploy` skill and Deployment Route (ADR-034)**: every generated project ships a user-invoked `deploy` skill paired with a Deployment Route interview question (`FastAPI Cloud` or `Docker Compose on a Linux VM`), GitHub Secrets/Variables setup, pre-flight checks, live health-check polling, date-based release tags (`vYYYY.MM.DD`), rollback guidance, and upstream workflow drift guards.
- **A plain-language interview in the user's folder (ADR-035 / FR-67, FR-68)**: the Generation Skill asks the Conversation Language first, asks one plain question at a time with a recommended answer, keeps ids and flags out until the final command, honours the named Project Folder with an ASCII Project Name, compares flows by who decides and what they suit, and links the Flow Guide in the user's language.
- **A fuller catalog (FR-69)**: `prototype` ships with `mattpocock` and `idea-refine` with `addyosmani`; `--with` regains `caveman` and `i-have-adhd` and adds `graphify`, a local code map installed at a pinned version only with consent.
- **Plugin Distribution across four agents (ADR-036 / FR-70)**: the repository root installs as a skills-only plugin in Claude, Codex, Antigravity, and IBM Bob, alongside `npx skills add`, all serving the single `skills/dev-ready/` copy; Design References always pair with `frontend-design` (FR-71).
- **A seven-question interview and four-agent projects (FR-72, FR-73)**: optional helpers are proposed together in one consequence-first Scenario Bundle; projects add `.bob/skills` and one stdlib Agent Guard Hooks script wired into all four agents that blocks hand-edits to the generated client, gates `docker compose down -v`, and runs lint self-checks before the agent finishes.

## What v1.4 and v1.5 add

- **Built-in `/verify` and Verification Evidence (ADR-037 / FR-74)**: every project ships a `verify` skill that proves observable work in the running app at `http://localhost:8000` (real-browser screenshots in `.scratch/evidence/`, Mailpit, Alembic head and `alembic check`, backend lint and tests on a throwaway database, frontend types and build) and reports every PASS, FAIL, and SKIP.
- **Docker-aware, anti-slop Agent Guard Hooks (FR-75, FR-76)**: turn-end `ruff` falls back to the running `backend` container; destructive Git commands are gated in all four agents; newly written `useEffect` in routes/components and checker-silencing comments are blocked without touching upstream lines; user-owned Project Guard Rules (`.agents/hooks/project-rules.json`, FR-77) carry the Guardrail Ratchet and are never overwritten by Update Mode.
- **Official Stack Skills in every project (ADR-038 / FR-78)**: byte-identical, pinned `fastapi`, `sqlmodel`, `shadcn`, `router-core`, `react-router`, and `router-query` skills ship as Overlay Infrastructure regardless of flow or `--with`, and reach existing projects through Update Mode.
- **`mattpocock` parallel builds, hand-offs, and setup wizards (FR-79, FR-80)**: `implement-spec` joins `implement` as a forked Flow Chain step and `build` mount, `handoff` and `wizard` ship alongside, and both implementation steps end with `/verify`.

## What v1.6 to v1.8 add

- **Start Script and Guide Skill (ADR-039 / FR-81, FR-83)**: every project ships `.agents/start/start_app.py`, which the agent runs when asked to start the app; it brings the stack up from the resolved Compose ports, names whatever holds a port, stops another Compose project only with consent (never `down -v`), and proves health, and `/guide`, which maps the flow, every installed skill, and where the work stands; CI starts generated projects through it.
- **Deterministic onboarding (FR-82)**: an Environment Check with consented installs, fixed flow-recommendation rules, a start offer that names the starting template, the Guide map at hand-off, and, on macOS in Claude Desktop, a Session Launch into the Project Folder.
- **Browser Tool, Secret Scan, and tool-backed Enhancements (FR-84–FR-87)**: pinned Playwright MCP and gitleaks images (the Secret Scan runs in `/verify` and `/deploy`), `knip`, `ast-grep`, and `prek`, and `mattpocock` `wait-what`.
- **Second Review (ADR-040 / FR-88, FR-89)**: every project ships `/second-review`, where a reviewer that did not write the code checks finished work and changes nothing. The interview asks which coding tools the user has, never how many agents, so one tool can build and another review; with one tool, a fresh sub-agent checks the fixes made after code review.
- **Movement (FR-90)**: the look question settles calm, some movement, or lively, and `motion-ui` points the agent at three checked component sources with rules for restraint and reduced motion. **IBM Bob is no longer named (FR-91)** in the READMEs, the interview, or `/guide`; its project files and plugin manifests stay.
- **Hardened guards, project-scoped Compose identity, and width-safe progress (v1.7.1, ADR-041 / FR-92–FR-94)**: quote-aware shell parsing in Agent Guard Hooks eliminates false alarms on quoted text while covering compound/multiline variants, equivalent destructive Git/Docker/database/recursive-`rm` commands, shell writes to generated files, and bare `@ts-expect-error`/`as any`; `init` prefixes host-shared backend image and Traefik router/service names with the lowercase Project Name; interactive TTY progress spinner clamps cleanly to terminal width.
- **Guard coverage for pipelines, SQL wipes, and source deletes (v1.7.2, FR-95)**: the guard follows pipes, `xargs`, heredocs, `cd`, and `*`, judges the SQL that reaches `psql`, and gates `alembic downgrade base`, Git recovery-data deletion, and bulk source deletes; a held-out exam written by another AI measures it before release. **Checks that leave no trace, and diagnosis on the real database (v1.7.3, FR-96–FR-98)**: browser tests run on a temporary Test Site with a database server of its own, and faults are looked for in the real database first and then reproduced by entering the same case on the Test Site. Taken out before the release and not planned: a copy of the real database on the Test Site (a large risk for a small gain) and skipping checks by what changed (`--only` does it by choice). **Safe defaults (v1.7.3, ADR-042 / FR-99)**: a new project's passwords stay out of Git, the test-only account route is off, tests run on `main`, and `/verify` lints the frontend without Bun.
- **Rules that hold as a project grows (v1.8.0, ADR-043 / FR-100–FR-102)**: the guard, lint, and type checks also run on GitHub and on committed work; each new feature has its own folder with a small public side, and files that are too long may not grow; new comments need a reason the code cannot show. Planned next: a map of features, a shorter `AGENTS.md`, and a rule to fix the cause instead of the symptom.

## Known candidates (unscheduled)

- **Starting the reviewing tool automatically** — deferred in ADR-040 until each vendor's non-interactive mode, sign-in, and read-only sandbox are confirmed, and the user agrees to their code being sent to the second vendor.
- **Switching an existing project's Engineering Flow** — deferred in ADR-039: it must remove one flow's skills, rewrite a user-edited `AGENTS.md`, and cannot carry in-progress specs, plans, or tickets across formats.
- **Container platforms (Cloud Run, App Runner, Render, Railway, Fly.io) as supported Deployment Routes** — evaluate dedicated workflows and verification beyond FastAPI Cloud and Linux VMs.

## Explicitly not planned

- **Swarms, agent roles, or a setting for the number of agents** — rejected in ADR-040: they suit many independent small tasks and a mature verification setup, not a new project.
- **Bundling animated components, or Aceternity UI, Animate UI, Skillry, and Libraries.dev as sources** — rejected in ADR-040 for licence terms, registry problems, failed installs, or paid plans that overlap existing design guidance.
- **A Next.js or second base template in v1.x** — v1.x targets `fastapi/full-stack-fastapi-template` only; multi-template support (such as Next.js) is deferred to v2.0.
- **A Web UI** — the user's coding agent is the interface.
- **Gating releases on external plugin storefronts** — the repository itself is the plugin marketplace for Claude, Codex, Antigravity, and IBM Bob (ADR-036); submissions to human-reviewed public directories are optional, out of band, and never hold a version back.
- **`headroom`, `code-memory`, `find-skills`, or a dev-ready-authored reply-style skill** — rejected in ADR-035 and Lauren Tan alignment: `headroom` needs machine-level setup a project file cannot configure, `code-memory` overlaps `graphify`, `find-skills` breaks manifest-pinned reproducibility via unpinned runtime installs, and `caveman` plus `i-have-adhd` already cover reply style.
- **`pc-init` (Issue #11)** — the need it names, checks before every commit, is met by the optional `prek` item (ADR-039) with a fixed, tested hook configuration; generating that file with a second tool at creation time would add a dependency and a pin for the same result.
- **CLI `check` or `upgrade` commands** — generated files belong to the user from creation; skill refreshes run through the Generation Skill's person-in-the-loop update mode.
- **`supabase-postgres-best-practices`** — rejected in ADR-038: its `CRITICAL` RLS and `auth.uid()` rules conflict with upstream's single-role PostgreSQL, SQLModel, and Alembic workflow, and FR-16 forbids modifying vendored snapshots.
- **`mattpocock` `teach`** — rejected in ADR-039: it writes lesson workspaces (`MISSION.md`, `lessons/`, `reference/`) into the project root, mixing learning material with application code.
