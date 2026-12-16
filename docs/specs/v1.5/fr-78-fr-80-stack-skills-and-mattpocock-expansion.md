# FR-78 – FR-80 — v1.5: unconditional official Stack Skills, mattpocock parallel-spec expansion, and Flow Guide alignment

Status: **Accepted** by Moofon (2026-12-16) after the `grill-with-docs` session that produced ADR-038.

Version: v1.5.0 · Branch: `v1.5` · Review base: the commit that adds this accepted spec.

Governing decision: **[ADR-038](../../decisions/adr-038-unconditional-stack-skills-and-mattpocock-expansion.md)**. Read it first. ADR-002, ADR-003, ADR-006 (as amended), ADR-008 (as amended), ADR-009 (as amended), ADR-010 (as amended), ADR-015 (as amended), ADR-016 (as amended), ADR-022, ADR-023, ADR-024 (as amended), ADR-029 (as amended), ADR-030, ADR-031, ADR-032 (as amended), ADR-033, ADR-034 (as amended), ADR-035 (as amended), ADR-036 (as amended), and ADR-037 (as amended) remain binding. Use the `CONTEXT.md` terms **Stack Skills**, **Overlay Infrastructure**, **Engineering Flow**, **Flow Chain**, **Flow Guide**, **Flow Selection Criteria**, **Mount Point**, **Catalog Item**, **Scenario Bundle**, **Verify Skill**, **Verification Evidence**, **Generation Skill**, and **Update Mode** exactly.

## Problem Statement

After v1.4 locked down `/verify` **Verification Evidence**, Docker-aware `Stop` checks, and day-1 anti-slop hooks, three framework and methodology gaps remain in generated projects:

1. **Every project uses the same core frameworks, yet ships zero official framework skills.** Upstream `fastapi/full-stack-fastapi-template` checks in dangling `.venv/` symlinks for `fastapi` and `sqlmodel` (which dev-ready must exclude during tarball extraction), and dev-ready does not yet vendor the official `fastapi`, `sqlmodel`, `shadcn`, or `TanStack Router` (and Router + Query composition) skills. As a result, agents rely on pretraining memory instead of version-pinned, upstream-maintained patterns (`Annotated` dependencies, SQLModel table vs. schema separation, `shadcn` CLI usage, and TanStack Router's client-first inferred types and `defaultPreloadStaleTime: 0` with TanStack Query).
2. **`mattpocock` lacks upstream's new parallel spec execution, session handoff, and setup wizard skills.** Upstream `mattpocock/skills` added `implement-spec` (parallel subagents in isolated git worktrees over `/to-spec` + `/to-tickets`), `handoff` (cross-session and cross-harness `$TMPDIR` handoff summaries), and `wizard` (interactive bash setup wizard generation for human-only steps), while dev-ready's pinned snapshot, `chain`, `roles.build`, Flow Selection Criteria, and Flow Guides still assume `implement` is the sole implementation step.
3. **`supabase-postgres-best-practices` had an open roadmap evaluation item.** Auditing it against upstream shows an unresolvable conflict with the generated single-role PostgreSQL + SQLModel + Alembic stack.

## Solution

- **Six official `Stack Skills` shipped unconditionally as `Overlay Infrastructure` (FR-78).** Vendor `fastapi`, `sqlmodel`, `shadcn`, `router-core`, `react-router`, and `router-query` as byte-identical MIT snapshots in `manifest.json` and `THIRD_PARTY_NOTICES.md` (with `executable` omitted because upstream carries zero `100755` files), strip upstream's dangling `.venv` symlinks as before, materialize all six unconditionally via `overlay/infrastructure.py` and verify them in `inspection.py`, support infrastructure executable resolution in `executable_modes.py`, and prevent catalog id/step collisions in `manifest/loader.py`. Leave the seven-question interview and `.dev-ready.json` v6 untouched while delivering the six skills automatically to stamp-v6 projects via **Update Mode**.
- **`mattpocock` sync with `wizard`, `implement-spec`, and `handoff` (FR-79).** Bump the `mattpocock/skills` pin, vendor `wizard`, `implement-spec`, and `handoff` (18 steps total), fork `mattpocock`'s **Flow Chain** (`["implement", "implement-spec"]`) and `roles.build` (`["implement", "implement-spec"]`) so `frontend-design` and brand `Design Reference` build mounts inject into both skills, require `/verify` **Verification Evidence** at the end of both, and update `mattpocock`'s plain `choose_when` **Flow Selection Criteria** without naming any skill id or backtick.
- **Four-language documentation, Generation Skill, and `supabase-postgres-best-practices` closure (FR-80).** Update `skills/dev-ready/` (`SKILL.md < 150` lines, `references/flows.md`, `references/update.md`), generated `README.md` (`mattpocock/readme.md`), the four-language `mattpocock` **Flow Guide**s, the four-language root `README`s (in lockstep per ADR-033), `docs/requirements.md`, `docs/architecture.md`, `docs/roadmap.md` (`< 60` lines, recording the ADR-038 rejection of `supabase-postgres-best-practices`), and `CHANGELOG.md`.

## User Stories

1. As a user generating a new project with any **Engineering Flow**, I want `.agents/skills/` to include official `fastapi`, `sqlmodel`, `shadcn`, `router-core`, `react-router`, and `router-query` skills automatically, so that my AI coding agent follows official library conventions from day one without extra CLI flags.
2. As a user going through the **Generation Skill** interview, I want the seven **Must-Ask**s and **Scenario Bundle** to remain concise without adding framework-skill toggles, so that onboarding stays effortless.
3. As a user running **Update Mode** on an existing v1.0–v1.4 stamp-v6 project, I want the six official **Stack Skills** and new `mattpocock` skills delivered automatically as new skills while preserving my local edits and `.agents/hooks/project-rules.json`, so that existing projects stay current.
4. As a frontend developer working with React and Vite in a generated project, I want only the relevant TanStack Router skills (`router-core`, `react-router`, and `router-query`) rather than Vue, Solid, or TanStack Start SSR skills, so that the agent never suggests incompatible SSR server functions or wrong-framework APIs.
5. As a user using `shadcn/ui` with a `Design Reference` (`docs/design-*.md`), I want the official `shadcn` skill available alongside `frontend-design`, so that the agent uses `bunx --bun shadcn@latest` and project `components.json` properly.
6. As a user running `mattpocock` on a multi-ticket spec, I want to invoke `/implement-spec` to dispatch parallel implementer subagents in isolated worktrees across the ready ticket frontier, so that independent tickets finish faster on one integration branch.
7. As a user running `mattpocock` on a single-session feature or one ticket at a time, I want `/implement` to remain available alongside `/implement-spec`, so that I choose sequential or parallel execution per task.
8. As a user who selected `frontend-design` or a brand `Design Reference` with `mattpocock`, I want the mounted design guidance attached to both `/implement` and `/implement-spec`, so that parallel subagents honor my project's visual language as consistently as single-session builds.
9. As a non-code-reading project owner using `/implement-spec`, I want observable builds to still end with `/verify` and **Verification Evidence** (screenshots, test counts, and explicit skip disclosures), so that parallel automation never bypasses visual or migration verification.
10. As a developer switching AI tools (e.g., Claude to Codex) or resetting context mid-feature in `mattpocock`, I want `/handoff` to write a concise `$TMPDIR` handoff summary referencing existing specs/tickets without duplicating them or leaking secrets, so that the next session picks up cleanly.
11. As a developer needing manual third-party setup (OAuth apps, API keys, DNS, or production dashboard secrets), I want `/wizard` to generate an interactive bash script guiding the human step-by-step and writing `.env` or GitHub secrets safely, so that manual steps are repeatable and error-free.
12. As a user reading the **Flow Selection Criteria** during project creation, I want plain-language descriptions of `mattpocock` that reflect both single-session and multi-ticket parallel builds without exposing skill ids or CLI jargon, so that I can pick a flow easily.
13. As a user reading `README.md` or the `mattpocock` **Flow Guide** in English, French, Simplified Chinese, or Traditional Chinese, I want clear guidance on when to pick `/implement`, `/implement-spec`, `/wizard`, and `/handoff`, so that every shipped skill is discoverable in my language.
14. As a maintainer, I want `scripts/sync_vendored.py --check` and `scripts/check_notices_sync.py` to enforce byte-identity, clean license files, and notice parity across all five MIT vendored pins, and `tests/unit/test_flow_handoffs.py` and `tests/unit/test_flow_frontmatter.py` to enforce hand-off closure and asymmetric invocation invariants across all shipped skills.
15. As a user working with PostgreSQL and SQLModel in a generated project, I want `supabase-postgres-best-practices` excluded so that agents do not inject Supabase-only `auth.uid()` or `FORCE ROW LEVEL SECURITY` policies that break Alembic and FastAPI queries.

## Requirements

### FR-78 — Unconditional official `Stack Skills` in `Overlay Infrastructure` (ADR-038)

1. **Exact verified vendored pins (`src/dev_ready/manifest.json` and `THIRD_PARTY_NOTICES.md`)**:
   - Keep `upstream.base_template.exclude` intact (`.git`, `.agents/skills/fastapi`, `.agents/skills/sqlmodel`, `.claude/skills/fastapi`, `.claude/skills/sqlmodel`) so upstream's dangling `.venv` symlinks are never extracted.
   - Add four MIT `vendored` entries at their verified 40-hex commits (none carry upstream `100755` executable files, so omit `"executable"` on all four):
     - `fastapi/fastapi` @ `fa942656050bc6f5db4b0191f8edb54cabc8a7af` (`license: "MIT"`):
       - `fastapi/.agents/skills/fastapi` → `src/dev_ready/templates/claude/skills/fastapi`
       - `LICENSE` → `src/dev_ready/templates/claude/skills/fastapi/LICENSE`
     - `fastapi/sqlmodel` @ `57cbdff132940337de776a489fb79f1791a0ed2d` (`license: "MIT"`):
       - `sqlmodel/.agents/skills/sqlmodel` → `src/dev_ready/templates/claude/skills/sqlmodel`
       - `LICENSE` → `src/dev_ready/templates/claude/skills/sqlmodel/LICENSE`
     - `shadcn-ui/ui` @ `e6e247e855b0a72d056db5645541a39399ddf6da` (`license: "MIT"`):
       - `skills/shadcn` → `src/dev_ready/templates/claude/skills/shadcn`
       - `LICENSE.md` → `src/dev_ready/templates/claude/skills/shadcn/LICENSE.md` (`check_notices_sync.py` recognizes `LICENSE.md`)
     - `TanStack/router` @ `980967ff45c981447c89d12066202be310a87d97` (`license: "MIT"`):
       - `packages/router-core/skills/router-core` → `src/dev_ready/templates/claude/skills/router-core`
       - `packages/react-router/skills/react-router` → `src/dev_ready/templates/claude/skills/react-router`
       - `packages/react-router/skills/compositions/router-query` → `src/dev_ready/templates/claude/skills/router-query`
       - `LICENSE` → copied into each of `router-core/LICENSE`, `react-router/LICENSE`, and `router-query/LICENSE`.
   - Sync snapshots cleanly using `scripts/sync_vendored.py` (never edit vendored snapshots by hand; FR-16) and document all four entries in `THIRD_PARTY_NOTICES.md`.
2. **Unconditional materialization, inspection, loader safety, and executable-mode parity**:
   - Register all six **Stack Skills** in `overlay/infrastructure.py` (`infrastructure_skill_paths()`), mapping `claude/skills/<id>` → `.agents/skills/<id>`.
   - Extend `inspection.py` so every unconditional infrastructure skill directory and every packaged file beneath it (`_CORE_OVERLAY_FILES` / infrastructure skill tree check) is verified present and non-symlinked during generation verification (exit `5` if missing).
   - Extend `executable_modes.declared_executable_paths()` so any `VendoredPin.executable` covering an unconditional infrastructure skill path resolves alongside selected **Catalog Item**s.
   - Extend `manifest/loader.py` so no selectable `CatalogItem.id` or `development-loop` `step` can collide with an unconditional infrastructure skill name (`deploy`, `verify`, `fastapi`, `sqlmodel`, `shadcn`, `router-core`, `react-router`, `router-query`).
   - Do NOT add any `CatalogItem` entries for these six skills; keep `--with`, the seven **Must-Ask**s, and `.dev-ready.json` v6 unchanged.

### FR-79 — `mattpocock` sync with `wizard`, `implement-spec`, and `handoff` (ADR-038)

1. **Bump `mattpocock/skills` vendored pin and snapshots**:
   - Update `mattpocock/skills` in `manifest.json` and `THIRD_PARTY_NOTICES.md` to `0cf239c83ccd814b53e8d526dd7bef0e9a49aca3` (`license: "MIT"`).
   - Add `skills/engineering/wizard`, `skills/engineering/implement-spec`, and `skills/productivity/handoff` (plus root `LICENSE` into each of those three directories) under `src/dev_ready/templates/claude/skills/`, keeping all 18 vendored directories byte-identical via `scripts/sync_vendored.py` (omit `"executable"` because upstream `wizard/template.sh` is `100644`).
2. **Update `mattpocock` catalog definition (`manifest.json`)**:
   - Add `"wizard"`, `"implement-spec"`, and `"handoff"` to `mattpocock`'s `steps` and `paths` (18 skills + `docs/agents`).
   - Update `mattpocock.chain` to `["grill-with-docs", "to-spec", "to-tickets", ["implement", "implement-spec"], "improve-codebase-architecture"]`. Verify `invocation: "user"` remains green (`implement-spec` carries `disable-model-invocation: true`).
   - Update `mattpocock.roles.build` to `["implement", "implement-spec"]` so `build`-mounted enhancements (`frontend-design` and selected `Design Reference` pairings) inject into both `implement` and `implement-spec`.
   - Update `mattpocock.choose_when` to three plain clauses matching `test_flow_selection_criteria.py` (clause 2 starts with `"Best "`, clause 3 starts with `"Ends "`, zero backticks, zero shipped skill ids — avoid `"implement"`, `"handoff"`, `"wizard"`, `"research"`, `"prototype"`, `"verify"`, `"deploy"`):
     - `"You start every step yourself, and nothing moves on until you say so."`
     - `"Best when the idea is still fuzzy and you want the agent to question you until the details are clear, then build in one session or across parallel tasks."`
     - `"Ends when the code is built, tested, and reviewed."`
3. **Wire `/verify` and `AGENTS.md` budget**:
   - Update `src/dev_ready/templates/flows/mattpocock/convention.md` so both `implement` and `implement-spec` end with `/verify` and **Verification Evidence** whenever the change is observable, keeping `convention.md` at most 3 lines so rendered `AGENTS.md` remains `<= 75` lines across every flow and selection combination (`test_overlay.py`).
4. **Update hand-off closure test helpers**:
   - Update `tests/unit/catalog_helpers.py` (`shipped_skill_ids()`) to include `"verify"` and the six **Stack Skills**.
   - Add `"deferred"` (`react-router/SKILL.md` route example), `"throw"` (`router-core/auth-and-guards/SKILL.md` `return/throw` prose), and `"path"` (`router-core/code-splitting/SKILL.md` `/path` route example) with explanatory comments to `KNOWN_NON_HANDOFFS` in `tests/unit/test_flow_handoffs.py`.

### FR-80 — Flow Guides, READMEs, Generation Skill, and `supabase-postgres-best-practices` closure (ADR-038)

1. **Generated `README.md` & four-language `mattpocock` Flow Guides**:
   - Update `src/dev_ready/templates/flows/mattpocock/readme.md` and `docs/flows/mattpocock/README{,.fr,.zh-CN,.zh-TW}.md` in lockstep (ADR-033): preserve all eight `EXPECTED_SITUATIONS` headings, reflect `/implement` or `/implement-spec` in multi-conversation/spec execution, mention `/wizard` and `/handoff` cleanly in relevant guidance/situations, and keep `/verify` evidence paragraph accurate.
2. **Generation Skill (`skills/dev-ready/`)**:
   - Update `skills/dev-ready/SKILL.md` (strictly `< 150` lines per `test_generate_skill.py`) `Fixed project facts` and step 10 hand-off to note that every generated project includes official **Stack Skills** alongside `deploy` and `verify`.
   - Update `skills/dev-ready/references/flows.md` (`mattpocock` Comparison, How to start, and Reference sections) to match `manifest.json` (`18` skills, forked chain, `/implement-spec`, `/wizard`, `/handoff`) without leaking skill ids into Comparison.
   - Update `skills/dev-ready/references/update.md` to note that stamp-v6 projects updating from pre-v1.5 gain the six official **Stack Skills** (and `mattpocock` projects gain `wizard`, `implement-spec`, and `handoff`) automatically.
3. **Repository docs & four-language root READMEs**:
   - Update `README{,.fr,.zh-CN,.zh-TW}.md` in lockstep (ADR-033), `docs/requirements.md`, `docs/architecture.md`, `docs/roadmap.md` (`< 60` lines; move v1.5 to `## What v1.5 adds` and keep ADR-038's rejection of `supabase-postgres-best-practices` in `## Explicitly not planned`), and `CHANGELOG.md` (`[Unreleased]`).

## Implementation Decisions

- **Unconditional infrastructure over `--with` items.** Modeling `Stack Skills` in `overlay/infrastructure.py` (with `manifest.json` `vendored` pins) instead of `components.skills.items` guarantees zero interview bloat, unchanged `.dev-ready.json` v6 provenance, and automatic rollout to existing stamp-v6 projects during **Update Mode**.
- **Curated `TanStack/router` subset.** Selecting `router-core`, `react-router`, and `router-query` matches the generated `package.json` (`@tanstack/react-router` + `@tanstack/react-query`) while excluding Vue, Solid, TanStack Start SSR, and migration skills.
- **No `executable` flags on the five MIT vendored pins.** Upstream tree inspection confirmed zero `100755` files in the selected paths (including `wizard/template.sh` at `100644`); omitting `executable` keeps `scripts/sync_vendored.py --check` (`_compare_executable_modes`) green while `executable_modes.py` gains infrastructure-skill support for future pins.
- **Rejection of `supabase-postgres-best-practices` without vendored patches.** Keeping FR-16 byte-identity intact prohibits editing out Supabase's `auth.uid()` / `FORCE ROW LEVEL SECURITY` directives, making rejection the only safe option.

## Testing Decisions

Good tests assert observable external behavior at existing repository contract boundaries, remain 100% offline, and write only inside `tmp_path`.

- **`manifest` & `executable_modes` contract tests (`tests/unit/test_manifest.py`, `tests/unit/test_executable_modes.py` or existing mode tests)**:
  - Verify `load_default_manifest()` parses all five MIT `vendored` pins (including the bumped `mattpocock/skills` commit and 18 `mattpocock` steps/paths, forked `chain`, and `roles.build`), and rejects any `CatalogItem` id or `step` that collides with an unconditional infrastructure skill name.
  - Verify `declared_executable_paths()` resolves executable declarations carried by unconditional infrastructure skill paths cleanly alongside catalog items.
- **Overlay, inspection, and generation seams (`tests/unit/test_overlay.py`, `tests/unit/test_inspection.py`, `tests/unit/test_verify.py`, `tests/unit/test_generate.py`)**:
  - Verify all six **Stack Skills** (and their license files + reference subtrees) are materialized unconditionally into `.agents/skills/` regardless of `--flow` or `--with`, verified by `inspect_project` / `verify_project` (raising `VerificationError` if any required skill file is missing), and never depend on `.venv` symlinks.
  - Verify `mattpocock` + `--with design-stripe` (or `frontend-design`) injects the `## Mounted enhancements` and Design pairing block into both `.agents/skills/implement/SKILL.md` and `.agents/skills/implement-spec/SKILL.md`.
  - Verify rendered `AGENTS.md` stays `<= 75` lines for every flow and enhancement combination.
- **Skill contract & doc parity seams (`test_flow_frontmatter.py`, `test_flow_handoffs.py`, `test_flow_selection_criteria.py`, `test_readme_and_flow_guides.py`, `test_generate_skill.py`, `test_notices_sync.py`, `test_sync_vendored.py`, `test_repo_hygiene.py`)**:
  - Assert `mattpocock` passes asymmetric `invocation: "user"` frontmatter checks (covering `implement-spec`), every shipped skill passes hand-off closure (with `KNOWN_NON_HANDOFFS` covering TanStack's non-skill slash tokens), `choose_when` contains zero skill ids or backticks, four-language READMEs and `mattpocock` Flow Guides preserve identical structure, `skills/dev-ready/SKILL.md` stays `< 150` lines, and `docs/roadmap.md` stays `< 60` lines.
  - After implementation, run real-network verification (`scripts/sync_vendored.py --check`, `scripts/check_notices_sync.py`, `uv run pytest -m network`, and real generation + `scripts/check_stack_facts.py`).

## Implementation order

Each step ends with `uv run pytest` and `uv run ruff check .` green. Each step is one Conventional Commit on branch `v1.5`, made without pushing or touching `main`.

1. **FR-78 — Official `Stack Skills` vendoring & unconditional infrastructure wiring:** add the four `vendored` entries (`fastapi/fastapi`, `fastapi/sqlmodel`, `shadcn-ui/ui`, `TanStack/router`) in `src/dev_ready/manifest.json`, sync their snapshots with `uv run python scripts/sync_vendored.py`, update `THIRD_PARTY_NOTICES.md`, wire `overlay/infrastructure.py`, `inspection.py`, `executable_modes.py`, and `manifest/loader.py` collision checks, and update `test_manifest.py`, `test_overlay.py`, `test_inspection.py`, `test_verify.py`, `test_generate.py`, `catalog_helpers.py`, and `test_flow_handoffs.py`. `feat: vendor and ship official Stack Skills unconditionally`
2. **FR-79 — `mattpocock/skills` bump (`wizard`, `implement-spec`, `handoff`) and build-mount fork:** bump `mattpocock/skills` in `manifest.json` (`0cf239c83ccd814b53e8d526dd7bef0e9a49aca3`), run `uv run python scripts/sync_vendored.py`, update `THIRD_PARTY_NOTICES.md`, update `mattpocock` `steps`, `paths`, `chain`, `roles.build`, and `choose_when` in `manifest.json`, update `src/dev_ready/templates/flows/mattpocock/convention.md` (holding `AGENTS.md <= 75` lines), and update `test_manifest.py`, `test_overlay.py`, `test_flow_frontmatter.py`, and `test_flow_selection_criteria.py`. `feat: sync mattpocock skills with wizard, implement-spec, and handoff`
3. **FR-80 — `mattpocock` Flow Guides and `Generation Skill` updates:** update `src/dev_ready/templates/flows/mattpocock/readme.md` and `docs/flows/mattpocock/README{,.fr,.zh-CN,.zh-TW}.md` in lockstep (ADR-033), update `skills/dev-ready/{SKILL.md,references/flows.md,references/update.md}` (keeping `SKILL.md < 150` lines), and update `test_readme_and_flow_guides.py` and `test_generate_skill.py`. `feat: update mattpocock Flow Guides and Generation Skill for v1.5`
4. **FR-80 — Repository docs & four-language root READMEs:** update `docs/requirements.md`, `docs/architecture.md`, `docs/roadmap.md` (`< 60` lines), `README.{md,fr.md,zh-CN.md,zh-TW.md}` in one commit (ADR-033), and `CHANGELOG.md`; verify `uv run pytest`, `uv run ruff check .`, `sync_vendored.py --check`, `sync_design_references.py --check`, `check_notices_sync.py`, `uv run pytest -m network`, and real generation + `scripts/check_stack_facts.py`. `docs: record v1.5 Stack Skills and mattpocock workflow expansion`

## Out of Scope

- Bundling `supabase-postgres-best-practices` (explicitly rejected in ADR-038).
- Non-stack `TanStack/router` skills (`react-start`, `solid-router`, `vue-router`, `migrate-from-*`).
- Uncurated `mattpocock/skills` entries (`ask-matt`, `pr`, `retro`, `triage`, `in-progress/*`, `misc/*`).
- Container platforms (`Cloud Run`, `App Runner`, `Render`, `Railway`, `Fly.io`) as Deployment Routes or Issue #11 (`pc-init`).
- Secondary base templates such as Next.js (deferred to v2.0).
- Publishing the `v1.5.0` release (handled after review via the `release` skill).

## Further Notes

- **Use `scripts/sync_vendored.py` to materialize every vendored skill snapshot** — never copy or edit files under `src/dev_ready/templates/claude/skills/` by hand (FR-16).
- **Watch `AGENTS.md` (`<= 75` lines), `skills/dev-ready/SKILL.md` (`< 150` lines), and `docs/roadmap.md` (`< 60` lines):** `mattpocock`'s rendered `AGENTS.md` currently sits near the 75-line limit (`74` lines), so keep `mattpocock/convention.md` compact (3 lines max) and keep `## What v1.5 adds` in `docs/roadmap.md` to 2–3 tight bullets.
- **Preserve `upstream.base_template.exclude`:** removing `.agents/skills/fastapi` or `.agents/skills/sqlmodel` from `exclude` would re-break `tarfile` extraction on upstream's dangling `.venv` symlinks.

## Review checklist (for the reviewing session)

- [ ] `fastapi`, `sqlmodel`, `shadcn`, `router-core`, `react-router`, and `router-query` are pinned at MIT commits in `manifest.json`, listed in `THIRD_PARTY_NOTICES.md`, shipped unconditionally via `overlay/infrastructure.py`, verified by `inspection.py`, guarded against catalog collisions in `manifest/loader.py`, and non-colliding with `upstream.base_template.exclude`.
- [ ] `mattpocock/skills` is bumped to `0cf239c83ccd814b53e8d526dd7bef0e9a49aca3` with `wizard`, `implement-spec`, and `handoff` vendored, `chain` and `roles.build` forked across `implement` and `implement-spec`, `/verify` **Verification Evidence** preserved in `mattpocock/convention.md`, and `choose_when` passing plain-language guards.
- [ ] Rendered `AGENTS.md` stays `<= 75` lines across all flows, `skills/dev-ready/SKILL.md` stays `< 150` lines, and `docs/roadmap.md` stays `< 60` lines (recording ADR-038's rejection of `supabase-postgres-best-practices`).
- [ ] `mattpocock` Flow Guides (`README{,.fr,.zh-CN,.zh-TW}.md`), generated `README.md`, `skills/dev-ready/references/{flows,update}.md`, `README{,.fr,.zh-CN,.zh-TW}.md`, `docs/requirements.md`, `docs/architecture.md`, and `CHANGELOG.md` are updated and in four-language lockstep.
- [ ] `uv run pytest`, `uv run ruff check .`, `sync_vendored.py --check`, `sync_design_references.py --check`, `check_notices_sync.py`, `uv run pytest -m network`, and real generation + `check_stack_facts.py` all pass.
