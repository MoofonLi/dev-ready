# Requirements — dev-ready (v1.1)

Status: v1.1 product contract (governed by [ADR-032](decisions/adr-032-v1-simplification-and-copier-free-upstream.md), [ADR-033](decisions/adr-033-four-language-readmes-and-flow-guides.md), [ADR-034](decisions/adr-034-built-in-deploy-skill.md), [FR-55–FR-61](specs/v1.0/fr-55-fr-61-simplify-and-migrate.md), and [FR-62–FR-65](specs/v1.1/fr-62-fr-65-readmes-flow-guides-and-deploy.md)). Pre-v1.0 historical requirements live in [docs/archive/requirements.md](archive/requirements.md).

## Functional Requirements

### Generation & Upstream Base

- **Two-stage Copier-free generation (ADR-001, ADR-002, ADR-006, ADR-032 / FR-59)**: `dev-ready init` downloads the manifest-pinned `fastapi/full-stack-fastapi-template` tarball (`https://codeload.github.com/<repo>/tar.gz/<commit>`) in `fetch/`, filters manifest `exclude` and `prune` entries, extracts safely with `tarfile` (`filter="data"`), rewrites `PROJECT_NAME` in `.env` (failing with exit 5 if missing), and applies the dev-ready overlay. Generation never resolves upstream `latest` at runtime and does not require `git`.
- **Destination safety (ADR-031 / FR-53, FR-55)**: Absent or empty destinations commit with one same-filesystem atomic rename and leave no partial directory on failure. Occupied destinations are accepted when no top-level entry collides (exit 4 on collision) and commit via atomic per-entry renames with best-effort restoration; pre-existing user files are never touched, moved, or deleted.
- **Post-generation verification & report (FR-51, FR-57, FR-59, FR-65)**: Staging verification confirms required upstream paths, overlay files (`AGENTS.md`, `CLAUDE.md`, `README.md`, `.agents/skills/deploy/SKILL.md`, `.dev-ready.json`, `docs/`), catalog effects, executable file bits (ADR-030), and the relative symlink `.claude/skills -> ../.agents/skills` (exit 5 on failure). On success, `init` prints a `rich`-formatted summary and first-start report.
- **Write-only provenance stamp (FR-56)**: Every generated project receives `.dev-ready.json` at `stamp_version: 6` recording `dev_ready_version`, `upstream` (`repo`, `commit`), `project_name`, `flow`, and `with`. No CLI command reads it; the Generation Skill's update mode consumes it.

### Non-Interactive CLI & Flat Catalog

- **CLI surface (FR-55)**: `dev-ready init [PROJECT_NAME] [--dir PATH] [--flow ID] [--with IDS] [-y|--yes]`, plus `--version` and `--help`. Nothing ever prompts on stdin. Removed pre-1.0 commands (`check`, `upgrade`) and flags (`--categories`, `--dev`, `--security`, `--quality`, `--design`, `--token-optimize`, `--agents`, `--development-loop`, `--skills`, `--mcp`, `--no-docs`, `--no-handoff`, `--no-agents`) exit 2 naming the flag/command and instructing the user to reinstall the skill (`npx skills add MoofonLi/dev-ready --skill dev-ready`).
- **Engineering Flows & flat enhancements (ADR-008, ADR-009, ADR-010, ADR-024, ADR-029, ADR-032 / FR-58, FR-64)**:
  - `--flow` selects one mandatory Engineering Flow: `mattpocock` (default, including `wayfinder` and `research` alongside the Spec Loop skills), `superpowers`, or `addyosmani`. Running `dev-ready init my-app` installs the Default Set (`mattpocock` and no optional items) plus unconditional `docs/architecture.md` and `docs/requirements.md` skeletons and the built-in `deploy` skill.
  - `--with` accepts comma-separated item ids: `security-audit`, `react-doctor` (pinned npm dependency effect in `frontend/package.json`), `webapp-testing`, `frontend-design`, and derived `design-*` Design References from `VoltAgent/awesome-design-md`. Selected mounted enhancements are injected into the chosen flow's declared role skills at generation time.

### Canonical Agent Layout, Flow Guides, Deploy Skill & Generation Skill

- **Canonical content + committed Claude symlink (ADR-015, ADR-032, ADR-033, ADR-034 / FR-57, FR-60, FR-63, FR-65)**: Every generated project carries `AGENTS.md` (stack, commands, repo layout, flow chain, `## Changing configuration`, Karpathy guardrails, provenance line, and `## Project context`), `CLAUDE.md` (`@AGENTS.md`), canonical skill directories in `.agents/skills/` (including the unconditional user-invoked `deploy` skill), one committed relative symlink `.claude/skills -> ../.agents/skills`, and a `README.md` with first-login details, deployment configuration pointers, and the selected flow's one-paragraph introduction plus English situation table rendered from the same source as its Flow Guide.
- **Four-language READMEs and Flow Guides (ADR-033 / FR-62, FR-63)**:
  - `README.md`, `README.fr.md`, `README.zh-CN.md`, and `README.zh-TW.md` present a 10-section user-journey overview in English, French, Simplified Chinese, and Traditional Chinese with an absolute-URL language switcher; `pyproject.toml` points PyPI's `readme` at `README.md`.
  - Each Engineering Flow has a four-language Flow Guide at `docs/flows/<flow-id>/README{,.fr,.zh-CN,.zh-TW}.md` mapping eight shared development situations to shipped `/skill-id`s only.
- **Built-in `deploy` skill and Deployment Route (ADR-034 / FR-65)**:
  - Every generated project includes `.agents/skills/deploy/SKILL.md` (`disable-model-invocation: true`). It reads the Deployment Route from `## Project context` (`FastAPI Cloud` via `.github/workflows/deploy.yml`, `Docker Compose on a Linux VM` via `.github/workflows/deploy-docker-compose.yml`, or asks when `undecided`), warns before best-effort help on unsupported platforms (noting architecture changes for Vercel), configures GitHub Secrets and Variables via `gh` without writing or echoing generated secrets and refusing `changethis`, runs pre-flight checks (clean tree, tests/lint, migrations, green CI), polls `/api/v1/utils/health-check/`, tags live releases as `vYYYY.MM.DD` / `vYYYY.MM.DD.N` without a CHANGELOG, and provides tag rollback instructions on failure.
- **Generation Skill package (`skills/dev-ready/`, FR-60, FR-65)**: Distributed via `npx skills add MoofonLi/dev-ready --skill dev-ready` (`SKILL.md` + `references/{flows,items,project-context,setup,update}.md`), with every CLI call pinned to `uvx dev-ready==<version>`:
  - **Create mode**: converses in the user's language, checks `uv`/Docker/`git`, interviews the Must-Asks including the Deployment Route (quoting `choose_when` verbatim for flows), confirms and runs one `init` command, fills `## Project context` (recording the Deployment Route and never storing secrets), offers superuser and flow setup before first start, offers `git init` + FastAPI Cloud `deploy.yml` push-branch alignment (with consent) + initial commit, and gives first-start commands plus `/deploy` guidance.
  - **Update mode**: requires Git and stamp v6, regenerates into a temp directory, updates untouched `.agents/skills/` entries via Git history while prompting with diffs on local edits (bringing in new skills such as `deploy`, `wayfinder`, and `research` automatically), leaves app code / `.env` / `## Project context` untouched, offers a diff of `AGENTS.md`'s fixed part, and updates `dev_ready_version` in `.dev-ready.json`.

## Non-Functional Requirements

- **NFR-1 — Minimal dependencies (ADR-003, ADR-032)**: Python `>= 3.12`; `rich` is the sole runtime dependency.
- **NFR-2 — Provenance & byte-identical vendoring (ADR-008, ADR-009, FR-16)**: Every third-party asset is pinned by 40-hex commit in `manifest.json`, attributed in `THIRD_PARTY_NOTICES.md`, and verified byte-identical in CI (`vendored-drift`).
- **NFR-3 — Grounded upstream facts (ADR-022, ADR-023, ADR-034)**: dev-ready never modifies upstream application source, and every upstream stack/config/deployment claim in generated files (including `.agents/skills/deploy/SKILL.md`), `README.md`, and the Generation Skill is checked against the pinned tree by `scripts/check_stack_facts.py` and live Docker health checks in CI (`generate-and-verify`).
- **NFR-4 — Language boundary (ADR-016, ADR-032, ADR-033)**: All CLI output, source, tests, internal `docs/`, and generated files are English. Full French, Simplified Chinese, and Traditional Chinese translations exist solely for the root README and the three Flow Guides, updated in the same commit as their English sources and guarded by offline structure tests; the Generation Skill converses in the user's language at runtime.
- **NFR-5 — Supported platforms (FR-57)**: macOS and Linux natively; Windows through WSL.

## Out of Scope

- Migration or `upgrade` commands for pre-v1.0 projects (`stamp_version` 1–5).
- Interactive terminal prompts, TUI menus, or Web UIs.
- Multiple Agent Target projections, Windows directory junctions, or `.mcp.json` generation.
- First-class tested workflows for container platforms or Vercel (recorded as a roadmap candidate).
- Secondary application templates (e.g. Next.js) or editor plugin marketplaces.
