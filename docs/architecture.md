# Architecture — dev-ready

Status: v1.9.0 (2026-12-29, governed by [ADR-032](decisions/adr-032-v1-simplification-and-copier-free-upstream.md), [ADR-033](decisions/adr-033-four-language-readmes-and-flow-guides.md), [ADR-034](decisions/adr-034-built-in-deploy-skill.md), [ADR-035](decisions/adr-035-plain-language-interview-and-restored-items.md), [ADR-036](decisions/adr-036-plugins-scenario-bundle-and-agent-guard-hooks.md), [ADR-037](decisions/adr-037-evidence-verification-docker-guards-and-guardrail-ratchet.md), [ADR-038](decisions/adr-038-unconditional-stack-skills-and-mattpocock-expansion.md), [ADR-039](decisions/adr-039-start-guide-browser-tool-and-secret-scan.md), [ADR-040](decisions/adr-040-second-review-and-motion-sources.md), [ADR-041](decisions/adr-041-project-scoped-compose-identity-and-guard-parsing.md), [ADR-042](decisions/adr-042-local-secrets-and-test-only-route.md), [ADR-043](decisions/adr-043-rules-that-hold-as-a-project-grows.md), and [ADR-044](decisions/adr-044-find-it-read-less-fix-the-cause.md))

## System Overview

dev-ready is distributed as an Agent Skill (`skills/dev-ready/`, installed via `npx skills add MoofonLi/dev-ready --skill dev-ready`) paired with a non-interactive Python CLI (`uvx dev-ready`, published to PyPI). It scaffolds FastAPI + React + PostgreSQL + Docker Compose projects using a two-stage pipeline:

```text
Agent Skill (interview + setup) ──► uvx dev-ready==X.Y.Z init my-app [--flow ...] [--with ...]
                                              │
          ┌───────────────────────────────────┼───────────────────────────────────┐
          ▼                                   ▼                                   ▼
┌──────────────────────┐        ┌──────────────────────────┐        ┌──────────────────────────┐
│ 1. Fetch tarball     │ ─────► │ 2. Apply overlay         │ ─────► │ 3. Verify & finalize     │
│    Pinned commit via │        │    AGENTS.md, CLAUDE.md, │        │    .claude + .bob links, │
│    stdlib urllib +   │        │    README.md, .agents/,  │        │    structural checks,    │
│    tarfile (filter=  │        │    docs/, mounts, hooks, │        │    atomic move + rich    │
│    "data") + .env    │        │    .dev-ready.json (v6)  │        │    generation report     │
└──────────────────────┘        └──────────────────────────┘        └──────────────────────────┘
```

## Architecture Decision Records

Active ADRs live in `docs/decisions/`; superseded ADRs are preserved in `docs/decisions/archive/`.

| ADR | Title | Status |
|---|---|---|
| [ADR-001](decisions/adr-001-two-stage-generation-no-fork.md) | Two-stage generation, no upstream fork | Accepted |
| [ADR-002](decisions/adr-002-manifest-pinned-upstream.md) | Manifest-pinned upstream with CI-gated bumps | Accepted |
| [ADR-003](decisions/adr-003-distribution-via-uvx.md) | Distribution via uvx (Python), superseding npx plan | Accepted; amended by ADR-032 (`rich` sole runtime dep) |
| [ADR-004](decisions/archive/adr-004-interactive-prompts-escape-hatch.md) | Interactive prompts with a non-interactive escape hatch | Superseded in full by ADR-032 |
| [ADR-005](decisions/archive/adr-005-consume-upstream-via-copier.md) | Consume upstream via Copier, superseding the tarball fetch | Superseded in full by ADR-032 |
| [ADR-006](decisions/adr-006-manifest-prune-list.md) | Manifest-driven prune list, separate from exclude | Accepted; amended by ADR-036 (`.pre-commit-config.yaml`) |
| [ADR-007](decisions/archive/adr-007-multi-agent-handoff-protocol.md) | Multi-agent development team and handoff protocol | Superseded by ADR-021 |
| [ADR-008](decisions/adr-008-integration-modes-vendor-vs-pinned.md) | Two third-party integration modes — vendor vs pinned dependency | Accepted; amended by ADR-038 |
| [ADR-009](decisions/adr-009-manifest-vendored-provenance.md) | Manifest `vendored` section with enforced provenance | Accepted; amended by ADR-038 |
| [ADR-010](decisions/adr-010-item-level-catalog-selection.md) | Item-level catalog selection with a data-driven catalog | Accepted; amended by ADR-036 (cross-Component `requires`) |
| [ADR-011](decisions/adr-011-agent-config-restructure.md) | Standard agent-config layout: AGENTS.md, docs/decisions/, .agents/skills/ | Accepted; partly superseded by ADR-021 and ADR-032 |
| [ADR-012](decisions/adr-012-spec-loop-bundle-and-methodology-layering.md) | Spec Loop as a single bundled catalog item | Accepted; amended by ADR-018 and ADR-024 |
| [ADR-013](decisions/adr-013-internal-process-v2-spec-loop-adoption.md) | Internal process v2 — Spec Loop layered into Handoff Protocol | Partly superseded by ADR-021 |
| [ADR-014](decisions/archive/adr-014-truthful-overlay-lifecycle-state.md) | Separate immutable Base Provenance from Overlay Currency | Superseded in full by ADR-032 |
| [ADR-015](decisions/adr-015-agent-targets-canonical-content-pointer-stubs.md) | Canonical Content at `.agents/skills/` and `AGENTS.md` | Accepted (Canonical Content half); amended by ADR-032 and ADR-036 |
| [ADR-016](decisions/adr-016-language-boundary.md) | Language boundary — English on authored surfaces | Accepted; amended by ADR-032 (skill conversation language), ADR-033 (four-language READMEs and Flow Guides), and ADR-035 (Conversation Language asked first) |
| [ADR-017](decisions/archive/adr-017-category-first-selection.md) | Category replaces Component as the user-facing selection axis | Superseded in full by ADR-032 |
| [ADR-018](decisions/adr-018-spec-loop-spine-and-default-set.md) | Mandatory Engineering Flow and Default Set | Accepted; amended by ADR-032 |
| [ADR-019](decisions/archive/adr-019-agent-target-map-drift-guard.md) | Agent Target Map derived from reference installer | Superseded in full by ADR-032 |
| [ADR-020](decisions/adr-020-handoff-protocol-not-generated.md) | The Handoff Protocol is not a generated artifact | Accepted |
| [ADR-021](decisions/adr-021-internal-process-v3-spec-loop-only.md) | Internal process v3 — Spec Loop only, no gate documents | Accepted; amended by ADR-032 (three-step loop & release git rule) |
| [ADR-022](decisions/adr-022-upstream-config-not-application-source.md) | Modify upstream configuration, never upstream application source | Accepted; ADR-042 and ADR-043 name the exceptions |
| [ADR-023](decisions/adr-023-upstream-facts-drift-guard.md) | Generated content states upstream facts only under a drift guard | Accepted |
| [ADR-024](decisions/adr-024-engineering-flow-selection-spine.md) | Engineering Flow selection spine, named after its source | Accepted; amended by ADR-032, ADR-033, ADR-035, and ADR-038 |
| [ADR-025](decisions/archive/adr-025-skill-delivery-mode.md) | Skill Delivery Mode — symlink or copy | Superseded in full by ADR-028 |
| [ADR-026](decisions/archive/adr-026-setup-project-is-project-infrastructure.md) | `setup-project` as unconditional project infrastructure | Superseded in full by ADR-032 |
| [ADR-027](decisions/archive/adr-027-repository-is-the-plugin.md) | Repository root as Claude and Codex plugin | Withdrawn (2026-12-01) |
| [ADR-028](decisions/archive/adr-028-skill-links-replace-pointer-stubs.md) | Per-skill Skill Links replace Pointer Stubs | Superseded in full by ADR-032 |
| [ADR-029](decisions/adr-029-a-flow-declares-its-own-shape.md) | An Engineering Flow declares its own chain and mount roles | Accepted; amended by ADR-038 |
| [ADR-030](decisions/adr-030-executable-vendored-content.md) | Vendored skills carry executable file modes | Accepted |
| [ADR-031](decisions/adr-031-occupied-target-directory.md) | `init` may generate into an Occupied Target | Accepted; amended by ADR-032 |
| [ADR-032](decisions/adr-032-v1-simplification-and-copier-free-upstream.md) | v1.0 — one entry point, no lifecycle commands, Copier-free upstream | Accepted (2026-12-01); amended by ADR-034, ADR-035, ADR-036, ADR-037, and ADR-038 |
| [ADR-033](decisions/adr-033-four-language-readmes-and-flow-guides.md) | Four-language READMEs and Flow Guides, kept in step by rule and structure test | Accepted (2026-12-02) |
| [ADR-034](decisions/adr-034-built-in-deploy-skill.md) | Every generated project ships a user-invoked `deploy` skill | Accepted (2026-12-02); amended by ADR-037 and ADR-038 |
| [ADR-035](decisions/adr-035-plain-language-interview-and-restored-items.md) | Plain-language interview; catalog regains `caveman`, `i-have-adhd`, adds `graphify` | Accepted (2026-12-02); amended by ADR-036 and ADR-038 |
| [ADR-036](decisions/adr-036-plugins-scenario-bundle-and-agent-guard-hooks.md) | Four-agent plugin distribution, `design-*` → `frontend-design` pairing, Scenario Bundle interview, and deterministic Agent Guard Hooks | Accepted (2026-12-05); amended by ADR-037 |
| [ADR-037](decisions/adr-037-evidence-verification-docker-guards-and-guardrail-ratchet.md) | Built-in Verify Skill with Verification Evidence, Docker-aware and anti-slop Agent Guard Hooks, and the Guardrail Ratchet | Accepted (2026-12-14); amended by ADR-038; ADR-044 adds proof of a repair and a limit in characters |
| [ADR-038](decisions/adr-038-unconditional-stack-skills-and-mattpocock-expansion.md) | Unconditional Stack Skills, `mattpocock` parallel-spec expansion, and rejection of `supabase-postgres-best-practices` | Accepted (2026-12-16); targets v1.5.0 |
| [ADR-039](decisions/adr-039-start-guide-browser-tool-and-secret-scan.md) | Start Script (amended from a Start Skill), Guide Skill, Browser Tool, Secret Scan, deterministic onboarding, and tool-backed Enhancements | Accepted (2026-12-17), amended 2026-12-17; implemented in v1.6.0 |
| [ADR-040](decisions/adr-040-second-review-and-motion-sources.md) | Second Review, the coding-tools question, and Motion Sources | Accepted (2026-12-22); implemented in v1.7.0; amended by ADR-044 |
| [ADR-041](decisions/adr-041-project-scoped-compose-identity-and-guard-parsing.md) | Project-scoped Compose identity, quote-aware guard parsing, and width-safe progress | Accepted (2026-12-24); implemented in v1.7.1 |
| [ADR-042](decisions/adr-042-local-secrets-and-test-only-route.md) | Local settings stay out of Git, and test-only access is off by default | Accepted (2026-12-24); implemented in v1.7.3 |
| [ADR-043](decisions/adr-043-rules-that-hold-as-a-project-grows.md) | Rules that hold as a project grows: the guard on GitHub, a folder per feature, comments with a reason | Accepted (2026-12-29); implemented in v1.8.0; amended by ADR-044 |
| [ADR-044](decisions/adr-044-find-it-read-less-fix-the-cause.md) | Find a feature, read less, fix the cause: a page per feature, a shorter `AGENTS.md`, no hidden failures | Accepted (2026-12-29); implemented in v1.9.0 |
| [ADR-045](decisions/adr-045-pstack-and-no-repeated-helpers.md) | pstack ships whole as a router-driven flow, and the interview does not repeat it | Accepted (2026-12-30); implemented, not released |

## Module Boundary

| Module | Responsibility | Must not |
|---|---|---|
| `cli` | Non-interactive argument parsing (`init`, `--version`, `--help`), removed-flag/command diagnostics, progress rendering, exit codes `0`–`5` | contain generation or filesystem staging logic |
| `intent` | Pure Generation Intent models (`Answers`, `ProjectSelection`), catalog-wide `requires` resolution (a `docs` item may pull in a `skills` item, ADR-036), and project-name validation | perform filesystem or network I/O, or parse raw CLI `Namespace` objects |
| `manifest` | Load and validate `manifest.json` (`UpstreamPin`, `VendoredPin`, `CatalogItem`, `ComponentCatalog`, `DefaultSet`, `InstallRequirement`, the exact-pinned external program an item such as `graphify` or `prek` needs, which dev-ready records but never installs, and `ContainerImage`, a tag-and-digest pin for the gitleaks and Playwright MCP images (ADR-039)); validate `requires` as one graph across Components (unknown ids, self-requirements, development-loop targets, duplicates, cycles) | be bypassed by other modules reading `manifest.json` directly |
| `fetch` | Download the pinned upstream GitHub tarball via `urllib.request`, pre-filter `exclude` + `prune`, and extract with `tarfile` (`filter="data"`) | know about overlay content or invoke external `git`/`copier` processes |
| `generate` | Sequence destination preflight, `fetch`, `.env` `PROJECT_NAME` rewrite, Compose image/Traefik identity scoping (`compose.yml`, `compose.deploy.yml`, ADR-041), the exact edits of `upstream_edits` (ADR-042, ADR-043), `overlay`, `verify`, and atomic or Occupied Target `finalize` | perform network I/O outside `fetch`, overwrite/move pre-existing user files, or fall back to cross-filesystem copies |
| `overlay` | Render templates (`AGENTS.md`, `CLAUDE.md`, `README.md` with the selected flow's Flow Guide situation table, `.agents/skills/deploy/`, `.agents/skills/verify/`, `.agents/skills/guide/` with its `project-map.json` rendered by `overlay.guide_map` (ADR-039), `.agents/skills/second-review/` (ADR-040), the six vendored Stack Skills under `.agents/skills/` (ADR-038), the Start Script `.agents/start/start_app.py`, the Browser Tool launcher `.agents/browser/playwright_mcp.py` + `.mcp.json` + `.codex/config.toml` + `.agents/mcp_config.json` + `.bob/mcp.json`, the Agent Guard Hooks `.agents/hooks/guard.py` + `.agents/hooks.json` + `.claude/settings.json` + `.codex/hooks.json` + `.bob/settings.json`, the user-owned `.agents/hooks/project-rules.json`, the feature package `backend/app/features/` with its test, the Feature Pages `docs/features/accounts.md` and `items.md` (ADR-044), `.github/workflows/code-rules.yml` with upstream's own action versions (`overlay.code_rules`, ADR-043), `docs/`), substitute manifest pins (container images, tool requirements) into `.tmpl` assets, copy selected `.agents/skills/`, `docs/`, and item configuration files, inject Mount Points (with a Design pairing line when `frontend-design` and Design References share `build`), apply executable modes, apply `catalog_effects`, and write `.dev-ready.json` v6 | perform network I/O |
| `catalog_effects` | Validate, apply, and inspect catalog-declared mutations to upstream files (e.g. `react-doctor` in `frontend/package.json`) | read `manifest.json`, perform network I/O, or choose CLI exit codes |
| `executable_modes` | Resolve manifest-declared executable paths for selected Catalog Items and for the unconditional infrastructure skill paths its callers pass in, and check/report their POSIX executable bits | perform network I/O, read `manifest.json`, or choose CLI exit codes |
| `inspection` | Read-only structural verification of staging/generated project trees (upstream paths, core overlay files including every packaged file of the unconditional `deploy`, `verify` (with `scripts/verify_app.py`, `scripts/test_site.py`, and `scripts/feature_map.py`), `guide` (with `scripts/guide.py` and `project-map.json`), `second-review`, and Stack Skill directories, none of them symlinked, the five Agent Guard Hook files, `.agents/hooks/project-rules.json`, the Start Script, and the five Browser Tool files, forbidden template-repo leaks including `.pre-commit-config.yaml`, catalog items, `.claude/skills` and `.bob/skills` symlinks) | mutate the project, perform network I/O, or choose CLI exit codes |
| `verify` | Materialize `.claude/skills -> ../.agents/skills` and `.bob/skills -> ../.agents/skills` in staging and map structural/executable issues to `VerificationError` (exit `5`) | perform network I/O or duplicate `inspection` traversal |
| `presentation` | Render frameless `rich` screen blocks and detect stream colour/width capabilities | touch the filesystem, perform network I/O, or decide CLI policy |
| `report` | Pure post-generation summary and first-start instructions (the Start Script) | touch the filesystem or mutate the generated project |
| `errors` | Typed exception hierarchy mapped to exit codes solely at the `cli` boundary | perform I/O |

## Dependency Rules

- **Direction**: `cli` → `intent` / `manifest` / `generate` / `presentation` / `report` / `errors`. `generate` sequences `fetch`, `overlay`, and `verify`. Lower modules never import `cli`.
- **Network isolation**: Inside `src/dev_ready/`, network calls exist **only** in `fetch/`. Maintainer scripts under `scripts/` (`bump_upstream.py`, `bump_vendored.py`, `sync_vendored.py`, `sync_design_references.py`) are CI/maintainer tools excluded from the wheel.
- **Deterministic overlay transforms**: Content dev-ready owns (`AGENTS.md`, `README.md`, Mount Point blocks) is rendered deterministically inside `build_overlay_content` before disk writes; mutations to upstream-owned files (`frontend/package.json`) run afterwards via `catalog_effects`. Nothing hashes overlay content in v1.0, so this separation exists purely for determinism and clean testability.
- **Committed links in staging**: `verify` creates the relative symlinks `.claude/skills -> ../.agents/skills` and `.bob/skills -> ../.agents/skills` inside `project_staging` and `inspection` validates both. Because the links are relative, it survives both the single-rename finalize (absent/empty destination) and per-entry atomic renames (Occupied Target) without post-finalize link recreation.
- **Agent Guard Hooks are generated data, not dev-ready code**: `.agents/hooks/guard.py` is a stdlib-only template asset that runs inside the user's project. It resolves the project root from its own path, so `.agents/hooks.json` tries `hooks/guard.py` and falls back to `.agents/hooks/guard.py` (Antigravity does not document the hook working directory). It keeps per-turn state only in `.git/dev-ready-guard-turn.json`, so the Stop checks judge files changed during the current turn; judges only lines a write adds (or lines added against `HEAD`), so untouched upstream code is never flagged (ADR-022); with `--check --base <ref>` judges everything since that base for `/verify` and `.github/workflows/code-rules.yml`, where work it could not judge exits `2` and never looks like a pass (ADR-043); compares hidden failures before and after a change one for one instead of looking at added lines (ADR-044); reads the user-owned `.agents/hooks/project-rules.json`; may run `ruff` inside an already-running `backend` container but never starts one, never invokes `uv run` or any installer, and fails open on unexpected input. Its behaviour is pinned by the black-box seams `tests/unit/test_agent_guard_hooks.py` and `tests/unit/test_hidden_failures.py`.
- **The Verify Skill runner is generated data too (ADR-037)**: `.agents/skills/verify/scripts/verify_app.py` is a stdlib-only template asset that resolves the project root from its own path, only observes the app (HTTP probes, `docker compose ps`/`exec`, `alembic`, local `bun`), and never starts or stops its containers, rebuilds its image, or installs anything. It never falls back to a default port: addresses come from `docker compose port`, and a container counts only when its label `com.docker.compose.project.working_dir` is this folder (`container_problem`). A pass on the migrations also needs the running container to have the code on disk, compared by one hash. Backend lint and tests run through `test_site.py backend`, away from the app. Without local Bun, the linter and the type check run in the `frontend-build` stage of `backend/Dockerfile`, as an image without a name that is removed afterwards. Its `secret_scan` layer runs one throwaway container of the pinned gitleaks image over a read-only staged copy of the tracked and untracked-but-not-ignored files. It keeps no state. Its behaviour is pinned by the black-box seam `tests/unit/test_verify_skill.py`, and its upstream claims by `scripts/check_stack_facts.py`.
- **The map of features is generated data that only reads (ADR-044)**: `.agents/skills/verify/scripts/feature_map.py` is a stdlib-only template asset that lists the pages in `docs/features/` and, with `--check`, compares them with the feature folders, the files they name, and the router's list `frontend/src/routeTree.gen.ts`. `/verify`, `code-rules.yml`, and `/guide` call it; agent hooks do not. Its seam is the command itself, `tests/unit/test_feature_map.py`.
- **The Test Site script changes only what it made (FR-96)**: `.agents/skills/verify/scripts/test_site.py` is a stdlib-only template asset that derives a Compose file of its own from `docker compose config` and passes it on standard input, so no secret reaches a file or a command line. It copies an allowlist of settings from the services the backend needs and runs them as a separate project, `<project>-test-site-<run>`, with a database server, a Mailpit, and a network of its own. Every inner Compose command goes through one function that sets the project name and an empty env file, so no `COMPOSE_*` setting of the owner's can steer it. It never joins the owner's network, containers, or volumes, so there is no SQL, lock, or name that could reach the real data. Two checks remain: settings that could lead to another PostgreSQL server or to the owner's published ports are refused, and before the first write the app itself has to read the run's mark (`cluster_name`) from the server it reached. Everything it makes carries the label `dev-ready.test-site` with the project's name and folder, and only that label decides what it removes. A lock on the project folder, which ends with the process, keeps two runs apart. `backend` runs lint and backend tests the same way under a label and a lock of its own. Its seam is `tests/unit/test_test_site.py`, with a stub `docker` that keeps state.
- **Start, Guide, and Browser Tool scripts are generated data as well (ADR-039)**: the Start Script `.agents/start/start_app.py` (a plain script, not a skill), `.agents/skills/guide/scripts/guide.py`, and `.agents/browser/playwright_mcp.py` are stdlib-only template assets that resolve the project root from their own path and never install anything. The Start Script derives ports from `docker compose config`, never rewrites Compose files, and stops another Compose project only on a consented `--stop-conflicting` (never `down` or `-v`); the Guide Skill only reads; the Browser Tool launcher runs the pinned image with `--pull=never`. Their seams are `tests/unit/test_start_script.py`, `tests/unit/test_guide_skill.py`, and `tests/unit/test_browser_tool.py`.
- **The Environment Check lives in the Generation Skill, not the CLI**: `skills/dev-ready/scripts/environment_check.sh` is POSIX `sh`, prints `key=value` lines, always exits `0`, and changes nothing; the CLI keeps its single `init` command (ADR-032). Its seam is `tests/unit/test_environment_check.py`.
- **Runtime dependencies**: `rich` is the sole runtime dependency (resolved tree: `rich`, `markdown-it-py`, `mdurl`, `pygments`). Package version lives solely in `pyproject.toml` and is read at runtime via `importlib.metadata.version("dev-ready")`; the four versioned plugin manifests (`plugin.json`, `.claude-plugin/plugin.json`, `.codex-plugin/plugin.json`, `.antigravity-plugin/plugin.json`) mirror it and the `release` skill bumps them together (ADR-036).

## Coding Standards

- Python `>= 3.12`, fully type-annotated public functions.
- Lint and format: `ruff` (`uv run ruff check .`). Tests: `pytest` (`uv run pytest`; offline unit tests touch only `tmp_path` and never the network).
- Typed exceptions in `dev_ready.errors`, caught and mapped to exit codes at `cli` only.
- Conventional Commits on all commits.

## Deployment & CI Architecture

dev-ready ships as a Python wheel/sdist on PyPI (published on `v*` tags by `.github/workflows/release.yml` via PyPI Trusted Publishing) and as an Agent Skill installed directly from GitHub via `npx skills add MoofonLi/dev-ready --skill dev-ready`.

`ci.yml` runs three jobs:
1. **`test`** — `uv run ruff check .` and `uv run pytest`.
2. **`vendored-drift`** — `sync_vendored.py --check`, `sync_design_references.py --check`, and `check_notices_sync.py`.
3. **`generate-and-verify`** — runs `uv run dev-ready init demo-app`, `check_stack_facts.py demo-app`, and the generated project's Start Script (`python3 .agents/start/start_app.py --no-browser`), which builds, runs prestart, starts the stack, and proves `http://localhost:8000/api/v1/utils/health-check/` answers `true`; it shows container logs on failure and tears down with `docker compose down -v`.

`upstream-bump.yml` opens weekly PRs bumping `base_template.commit` in `manifest.json`, gated by `generate-and-verify` (ADR-002). `vendored-bump.yml` opens monthly PRs refreshing vendored skill/design pins. Container image tags and npm/PyPI tool versions are bumped by hand (see `docs/pin-maintenance.md`).

## Sequence Diagrams

### 1. `init` happy path

```text
skill / user        cli            generate           fetch/overlay/verify      target_dir
     │               │                 │                        │                    │
     ├──init args───►│                 │                        │                    │
     │               ├──build_answers─►│                        │                    │
     │               ├──generate──────►├──fetch_snapshot───────►│ (tarball -> stage) │
     │               │                 ├──_rewrite_project_name►│ (.env)             │
     │               │                 ├──apply_overlay────────►│ (files + effects)  │
     │               │                 ├──verify_project───────►│ (skill links)      │
     │               │                 ├──_finalize_project─────────────────────────►│
     │               │◄──written[]─────┤                        │                    │
     │               ├──render_report  │                        │                    │
     │◄──report──────┤                 │                        │                    │
```

### 2. Pre-finalize failure path

Any `FetchError` (exit `3`), `OverlayError` (exit `1`), or `VerificationError` (exit `5`) raised before `_finalize_project` unwinds through `generate`'s `finally` block, removing `staging_root` and leaving `target_dir` untouched. For an Occupied Target during `_finalize_project`, entry-wise atomic moves roll back on error without ever touching entries that existed before `init` ran.
