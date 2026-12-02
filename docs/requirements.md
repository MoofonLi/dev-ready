# Requirements — dev-ready (v1.0)

Status: v1.0 product contract (governed by [ADR-032](decisions/adr-032-v1-simplification-and-copier-free-upstream.md) and [FR-55–FR-61](specs/v1.0/fr-55-fr-61-simplify-and-migrate.md)). Pre-v1.0 historical requirements live in [docs/archive/requirements.md](archive/requirements.md).

## Functional Requirements

### Generation & Upstream Base

- **Two-stage Copier-free generation (ADR-001, ADR-002, ADR-006, ADR-032 / FR-59)**: `dev-ready init` downloads the manifest-pinned `fastapi/full-stack-fastapi-template` tarball (`https://codeload.github.com/<repo>/tar.gz/<commit>`) in `fetch/`, filters manifest `exclude` and `prune` entries, extracts safely with `tarfile` (`filter="data"`), rewrites `PROJECT_NAME` in `.env` (failing with exit 5 if missing), and applies the dev-ready overlay. Generation never resolves upstream `latest` at runtime and does not require `git`.
- **Destination safety (ADR-031 / FR-53, FR-55)**: Absent or empty destinations commit with one same-filesystem atomic rename and leave no partial directory on failure. Occupied destinations are accepted when no top-level entry collides (exit 4 on collision) and commit via atomic per-entry renames with best-effort restoration; pre-existing user files are never touched, moved, or deleted.
- **Post-generation verification & report (FR-51, FR-57, FR-59)**: Staging verification confirms required upstream paths, overlay files (`AGENTS.md`, `CLAUDE.md`, `README.md`, `.dev-ready.json`, `docs/`), catalog effects, executable file bits (ADR-030), and the relative symlink `.claude/skills -> ../.agents/skills` (exit 5 on failure). On success, `init` prints a `rich`-formatted summary and first-start report.
- **Write-only provenance stamp (FR-56)**: Every generated project receives `.dev-ready.json` at `stamp_version: 6` recording `dev_ready_version`, `upstream` (`repo`, `commit`), `project_name`, `flow`, and `with`. No CLI command reads it; the Generation Skill's update mode consumes it.

### Non-Interactive CLI & Flat Catalog

- **CLI surface (FR-55)**: `dev-ready init [PROJECT_NAME] [--dir PATH] [--flow ID] [--with IDS] [-y|--yes]`, plus `--version` and `--help`. Nothing ever prompts on stdin. Removed pre-1.0 commands (`check`, `upgrade`) and flags (`--categories`, `--dev`, `--security`, `--quality`, `--design`, `--token-optimize`, `--agents`, `--development-loop`, `--skills`, `--mcp`, `--no-docs`, `--no-handoff`, `--no-agents`) exit 2 naming the flag/command and instructing the user to reinstall the skill (`npx skills add MoofonLi/dev-ready --skill dev-ready`).
- **Engineering Flows & flat enhancements (ADR-008, ADR-009, ADR-010, ADR-024, ADR-029, ADR-032 / FR-58)**:
  - `--flow` selects one mandatory Engineering Flow: `mattpocock` (default), `superpowers`, or `addyosmani`. Running `dev-ready init my-app` installs the Default Set (`mattpocock` and no optional items) plus unconditional `docs/architecture.md` and `docs/requirements.md` skeletons.
  - `--with` accepts comma-separated item ids: `security-audit`, `react-doctor` (pinned npm dependency effect in `frontend/package.json`), `webapp-testing`, `frontend-design`, and derived `design-*` Design References from `VoltAgent/awesome-design-md`. Selected mounted enhancements are injected into the chosen flow's declared role skills at generation time.

### Canonical Agent Layout & Generation Skill

- **Canonical content + committed Claude symlink (ADR-015, ADR-032 / FR-57, FR-60)**: Every generated project carries `AGENTS.md` (stack, commands, repo layout, flow chain, `## Changing configuration`, Karpathy guardrails, provenance line, and `## Project context`), `CLAUDE.md` (`@AGENTS.md`), canonical skill directories in `.agents/skills/`, one committed relative symlink `.claude/skills -> ../.agents/skills`, and a `README.md` with first-login details, deployment configuration pointers, and the selected flow's guide.
- **Generation Skill package (`skills/dev-ready/`, FR-60)**: Distributed via `npx skills add MoofonLi/dev-ready --skill dev-ready` (`SKILL.md` + `references/{flows,items,project-context,setup,update}.md`), with every CLI call pinned to `uvx dev-ready==<version>`:
  - **Create mode**: converses in the user's language, checks `uv`/Docker/`git`, interviews the Must-Asks (quoting `choose_when` verbatim), confirms and runs one `init` command, fills `## Project context` (never storing secrets), offers superuser and flow setup before first start, offers `git init` + initial commit, and gives first-start commands.
  - **Update mode**: requires Git and stamp v6, regenerates into a temp directory, updates untouched `.agents/skills/` entries via Git history while prompting with diffs on local edits, leaves app code / `.env` / `## Project context` untouched, offers a diff of `AGENTS.md`'s fixed part, and updates `dev_ready_version` in `.dev-ready.json`.

## Non-Functional Requirements

- **NFR-1 — Minimal dependencies (ADR-003, ADR-032)**: Python `>= 3.12`; `rich` is the sole runtime dependency.
- **NFR-2 — Provenance & byte-identical vendoring (ADR-008, ADR-009, FR-16)**: Every third-party asset is pinned by 40-hex commit in `manifest.json`, attributed in `THIRD_PARTY_NOTICES.md`, and verified byte-identical in CI (`vendored-drift`).
- **NFR-3 — Grounded upstream facts (ADR-022, ADR-023)**: dev-ready never modifies upstream application source, and every upstream stack/config claim in generated files, READMEs, and the skill is checked against the pinned tree by `scripts/check_stack_facts.py` and live Docker health checks in CI (`generate-and-verify`).
- **NFR-4 — Language boundary (ADR-016, ADR-032)**: All CLI output, source, tests, docs, and generated files are English (`README.zh-TW.md` is the sole Chinese repository overview; the Generation Skill converses in the user's language).
- **NFR-5 — Supported platforms (FR-57)**: macOS and Linux natively; Windows via WSL (or Windows Developer Mode where POSIX-compatible directory symlinks are enabled).

## Out of Scope

- Migration or `upgrade` commands for pre-v1.0 projects (`stamp_version` 1–5).
- Interactive terminal prompts, TUI menus, or Web UIs.
- Multiple Agent Target projections, Windows directory junctions, or `.mcp.json` generation.
- Secondary application templates (e.g. Next.js) or editor plugin marketplaces.
