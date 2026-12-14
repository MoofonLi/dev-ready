# FR-74 – FR-77 — v1.4: built-in Verify Skill with Verification Evidence, Docker-aware and anti-slop Agent Guard Hooks, and the Guardrail Ratchet

Status: **Accepted** by Moofon (2026-12-15) after the `grill-with-docs` session that produced ADR-037.

Version: v1.4.0 · Branch: `v1.4` · Review base: the commit that adds this accepted spec.

Governing decision: **[ADR-037](../../decisions/adr-037-evidence-verification-docker-guards-and-guardrail-ratchet.md)**. Read it first. ADR-002, ADR-003, ADR-006 (as amended), ADR-008, ADR-009, ADR-010 (as amended), ADR-015 (as amended), ADR-016 (as amended), ADR-022, ADR-023, ADR-024 (as amended), ADR-029, ADR-031, ADR-032 (as amended), ADR-033, ADR-034 (as amended), ADR-035 (as amended), and ADR-036 (as amended) remain binding. Use the `CONTEXT.md` terms **Verify Skill**, **Verification Evidence**, **Agent Guard Hooks**, **Project Guard Rules**, **Guardrail Ratchet**, **Scenario Bundle**, **Overlay Infrastructure**, **Standards Source**, and **Update Mode** exactly.

## Problem Statement

Evaluating dev-ready v1.3.2 against Lauren Tan's AI Engineer Code Summit 2026 talk (*All Code Is Slop (Except Mine)*) surfaced four middle-circle gaps that keep a non-code-reading project owner from trusting AI output without line-by-line inspection:

1. **Verification and evidence hand-off are optional prose, and vendored `webapp-testing` fights the Docker stack.** Agents can finish user-visible, API, schema, or bug-fix work by claiming "looks good" in prose without launching the running app or attaching proof. Meanwhile, vendored `webapp-testing` (immutable under ADR-008) steers agents toward `npm run dev` on port `5173` instead of the Docker Compose stack on `http://localhost:8000` (with Mailpit on `http://localhost:8025` and upstream's TypeScript Playwright), `react-doctor` still names `npm run doctor` instead of `bun run doctor`, and `AGENTS.md` guards database migrations only with a prose sticky note.
2. **Turn-end `Stop` checks silently skip pure-Docker users.** `.agents/hooks/guard.py` checks only host binaries (`backend/.venv/bin/ruff`, `frontend/node_modules/.bin/biome`), so users following the Docker Compose workflow receive zero turn-end checks and zero notice that checks were skipped.
3. **Projects lack a Guardrail Ratchet and a user-owned rule store.** `AGENTS.md` invites prose rule accumulation inside `## Standards Source`, generated projects have no declarative rule file preserved across **Update Mode**, and nothing routes project identity facts, multi-step procedures, and red-line prohibitions into separate mechanisms.
4. **High-slop edits and destructive Git commands lack four-agent deterministic guards.** Newly added `useEffect` hooks in React routes/components, diagnostic-suppression tape (`@ts-ignore`, `@ts-nocheck`, `biome-ignore`, bare `# type: ignore`, file-wide `# mypy: ignore-errors`, bare `# ruff: noqa`), and destructive Git commands (`git push --force`, `git reset --hard`, `git clean -f`, worktree-wide `git checkout`/`git restore`) are still left to prose or post-hoc review.

## Solution

- **Unconditional built-in `Verify Skill` and `Verification Evidence` contract (FR-74).** Ship `.agents/skills/verify/` (with stdlib helper `scripts/verify_app.py`) as part of **Overlay Infrastructure**, aligned to `http://localhost:8000`, Mailpit (`http://localhost:8025`), Docker Compose, upstream Playwright, and deterministic Alembic migration checks. Require **Verification Evidence** (screenshots in `.scratch/evidence/`, actual check/test counts, and honest skip disclosures) before completion claims, drop `webapp-testing` from the **Scenario Bundle** default recommendation while keeping `--with webapp-testing` valid for CLI and **Update Mode**, and align `react-doctor` to `bun run doctor`.
- **Docker-aware turn-end checks and four-agent destructive-Git gating (FR-75).** Fall back to the running `backend` Docker container when host `ruff` is absent on `Stop`, and gate destructive Git commands across Antigravity, Claude, Codex, and IBM Bob on `PreToolUse`.
- **Day-1 anti-slop hard blocks on changed files (FR-76).** Without modifying untouched upstream files (ADR-022), block `useEffect` in React routes/components (requiring `// external-sync:` justification in edited hooks) and block diagnostic-suppression tape across `PreToolUse`, `Stop`, and full-tree `--check`.
- **User-owned `Project Guard Rules`, `Guardrail Ratchet`, and three-way routing (FR-77).** Ship `.agents/hooks/project-rules.json` preserved untouched by **Update Mode**, and replace sticky-note guidance in `AGENTS.md` (within its `<= 75` line budget) with the **Guardrail Ratchet** and three-way routing discipline.

## User Stories

1. As a non-engineer project owner, I want the agent to show real browser screenshots of changed screens before claiming work is done, so that I can verify features visually without reading source code.
2. As a project owner, I want every verification report to include exact executed check and test counts rather than "should work", so that completion claims rest on observed facts.
3. As a project owner whose Docker stack is stopped during a quick question or offline edit, I want the agent to disclose plainly which checks ran and which were skipped (and why), so that skipped checks are never disguised as passes.
4. As a user, I want to invoke `/verify` on demand at any time, so that the agent re-runs full-stack checks and gives me fresh **Verification Evidence**.
5. As a user working in `mattpocock`, `superpowers`, or `addyosmani`, I want my Engineering Flow's completion step to require **Verification Evidence** automatically for user-visible, API, schema, or bug-fix work, so that verification does not depend on me remembering to ask.
6. As a user answering a mid-task clarifying question from the agent, I want the agent not to stall every conversational turn on browser launches, so that discussions stay fast while delivery remains gated.
7. As a user testing registration, password recovery, or email features locally, I want `/verify` to check Mailpit (`http://localhost:8025`) alongside `http://localhost:8000`, so that email flows are verified end to end.
8. As a user whose project builds with Docker Compose on `http://localhost:8000`, I want the built-in browser verification guide to target `http://localhost:8000` and upstream's TypeScript Playwright instead of launching `npm run dev` on port `5173`, so that verification matches the real app.
9. As a user whose machine does not yet have Playwright browser binaries installed, I want the agent to ask explicit consent before downloading them and never install tools silently, so that my environment stays under my control.
10. As a user reviewing AI chat replies during browser verification, I want the agent to save screenshots and inspect concise console/network errors instead of dumping full-page DOM HTML, so that context stays clean and affordable.
11. As a user running `/deploy`, I want verification screenshots saved under `.scratch/evidence/` to be gitignored automatically, so that visual proof never dirties `git status --porcelain` or blocks deployment.
12. As a user changing SQLModel database tables, I want `/verify` to run deterministic Alembic head and schema-alignment checks (`alembic heads` and `alembic check`), so that missing migrations are caught before shipping.
13. As a pure-Docker user without local `ruff` or `node_modules` installed on my host, I want turn-end `Stop` hooks to lint changed backend Python files inside the running `backend` container automatically, so that my Docker workflow gets deterministic lint protection.
14. As a pure-Docker user whose containers are stopped while editing, I want `Stop` hooks to fail open cleanly without blocking my session or triggering surprise installs, so that I am never locked out of my repository.
15. As a pure-Docker user running `/verify`, I want frontend strict TypeScript and Vite bundling checked via `docker compose build` when host `bun` is absent, so that frontend type errors cannot slip past me.
16. As a user in the Scenario Bundle interview step, I want real-browser verification included automatically out of the box without cluttering the bundle, while keeping `react-doctor`, `caveman`, `i-have-adhd`, and conditional `security-audit` cleanly explained.
17. As an owner of a v1.0–v1.3 project whose `.dev-ready.json` records `webapp-testing`, I want **Update Mode** to keep working without CLI errors and deliver `.agents/skills/verify/` as a new skill, so that existing projects upgrade smoothly.
18. As a user running `react-doctor`, I want its skill instructions to call `bun run doctor` instead of `npm run doctor`, so that it matches the project's Bun toolchain.
19. As a project owner using Antigravity, Claude, Codex, or IBM Bob, I want `PreToolUse` hooks to ask or require explicit confirmation before `git push --force`, `git reset --hard`, `git clean -f`, or worktree-wide `git checkout -- .` / `git restore .`, so that an agent never destroys uncommitted work or remote history silently.
20. As a developer using safe Git commands (`git checkout -b`, `git restore --staged .`, ordinary `git push`), I want those commands to pass without friction, so that normal version control is unimpeded.
21. As a project owner, I want `useEffect` hard-blocked whenever an agent writes or edits files in `frontend/src/routes/**` or `frontend/src/components/**`, so that fragile React effect chains are stopped at creation time.
22. As a developer building a genuine external browser subscription in `frontend/src/hooks/**`, I want `useEffect` allowed only when accompanied by an explicit `// external-sync: <reason>` marker, while untouched upstream `useMobile.ts` stays untouched and unblocked, so that ADR-022 holds without allowing slop.
23. As a project owner, I want diagnostic-suppression tape (`@ts-ignore`, `@ts-nocheck`, `biome-ignore`, file-wide `# mypy: ignore-errors`, bare `# type: ignore`, bare `# ruff: noqa`) blocked on changed files, so that agents fix type and lint bugs instead of muting checks.
24. As a project owner who catches a recurring AI mistake, I want a declarative `.agents/hooks/project-rules.json` file that **Agent Guard Hooks** enforce on every turn and **Update Mode** never overwrites, so that my project ratchets from a few starter checks to dozens of custom guardrails.
25. As a project owner adding custom repeatable workflows after generation, I want `AGENTS.md` to teach the agent the **Guardrail Ratchet** and three-way routing discipline (identity facts in `AGENTS.md`, repeatable multi-step workflows in `.agents/skills/`, red-line rules in `Project Guard Rules` or tests), so that `AGENTS.md` stays short and sharp.
26. As a maintainer, I want `scripts/check_stack_facts.py` to verify every upstream claim in `.agents/skills/verify/SKILL.md` and `AGENTS.md` length tests (`<= 75` lines across all flows) to stay strict, so that generated guidance never drifts from the pinned upstream template.

## Requirements

### FR-74 — Built-in Verify Skill, Verification Evidence, Alembic migration check, and Scenario Bundle / Flow alignment (ADR-037)

1. **Unconditional `Verify Skill` in `Overlay Infrastructure`**:
   - Ship `.agents/skills/verify/SKILL.md` and stdlib Python `>= 3.12` helper `.agents/skills/verify/scripts/verify_app.py` in every generated project via `_INFRASTRUCTURE_SKILL_PATHS` (`overlay/infrastructure.py`) and `_CORE_OVERLAY_FILES` (`inspection.py`).
   - `.agents/skills/verify/SKILL.md` declares frontmatter `name: verify` and `description` without `disable-model-invocation: true`, so agents invoke it before completion claims and users can invoke `/verify` directly.
2. **Deterministic verification runner (`.agents/skills/verify/scripts/verify_app.py`)**:
   - Uses Python standard library only. Accepts `--screenshot PATH` (repeatable), `--skip-docker-build`, `--base-url URL` (default `http://localhost:8000`), `--mailpit-url URL` (default `http://localhost:8025`), and `--json`.
   - Creates `.scratch/evidence/` lazily and ensures `.scratch/evidence/.gitignore` contains `*\n` so captured screenshot binaries never dirty `git status --porcelain` or block `/deploy`, while leaving `mattpocock`'s `.scratch/<feature>/` markdown files tracked normally.
   - Evaluates and reports each verification layer explicitly as `PASS`, `FAIL`, or `SKIP (<reason>)`:
     1. `guard_rules`: runs `python3 .agents/hooks/guard.py --check` across modified/untracked project files (`FAIL` on non-zero exit).
     2. `live_health`: queries `<base-url>/api/v1/utils/health-check/` (expecting HTTP `200` and JSON `true`) and `<base-url>/` (expecting HTTP `200`), and notes `<mailpit-url>` reachability; reports `SKIP` with start guidance (`docker compose watch`) if `<base-url>` refuses connections, and `FAIL` if reachable with an error status or unexpected payload.
     3. `alembic_migrations`: runs `alembic heads` (requiring exactly one head) and `alembic check` inside `docker compose exec -T backend` when the `backend` container is running (or via local `backend/.venv/bin/alembic` when reachable); if neither is available, reports `SKIP` (highlighting any uncommitted `table=True` edits in `backend/app/models.py` that still need live migration verification).
     4. `backend_checks`: runs `bash scripts/lint.sh` and `bash scripts/tests-start.sh` inside `docker compose exec -T backend` when `backend` is running (or locally when `backend/.venv` and live DB/Mailpit services are available; `SKIP` with reason otherwise).
     5. `frontend_checks`: runs `bunx biome check ./` and `bunx tsc -p tsconfig.build.json` in `frontend/` when `bun` and `frontend/node_modules` exist locally; otherwise, when `docker` is available and `--skip-docker-build` is unset, runs `docker compose build backend` (which builds the frontend stage via `tsc -p tsconfig.build.json && vite build` on pure-Docker hosts); `SKIP` with reason when neither local `bun` nor Docker daemon is available.
     6. `screenshots`: validates every `--screenshot` path — each must resolve inside `.scratch/evidence/`, exist as a regular non-empty file, and match a PNG, JPEG, or WebP magic header; missing, empty, escaping, or non-image paths mark `screenshots` as `FAIL`.
   - Exits `0` if and only if zero layers reported `FAIL`; exits `1` if any layer reported `FAIL`.
3. **`Verify Skill` procedure and `Verification Evidence` contract (`.agents/skills/verify/SKILL.md`)**:
   - Explicitly forbids launching a separate `5173` dev server for integrated verification when Docker Compose serves the built full-stack app at `http://localhost:8000` (with Mailpit at `http://localhost:8025` and local superuser defaults in `.env`).
   - Requires browser verification whenever routes, components, styling, forms, auth, or user-visible flows changed: prefer the host agent's native browser tool/subagent first, or upstream Playwright (`cd frontend && bunx playwright ...`), saving screenshots to `.scratch/evidence/<slug>.png`, checking browser console and page/network errors, and never dumping raw DOM HTML into chat. Forbids installing Playwright browsers silently — requires explicit user consent before any first-time install.
   - Defines the mandatory **Verification Evidence** report before claiming observable work is complete: (a) `.scratch/evidence/` screenshot link(s) for UI/flow changes, (b) executed pass/fail counts from `verify_app.py`, and (c) explicit honest disclosure of every `SKIP` layer and its reason. Clarifies that mid-task clarifying questions do not trigger full browser verification.
   - Includes a **Guardrail Ratchet** step when finishing a bug fix or user correction.
   - Guards upstream stack claims in `.agents/skills/verify/SKILL.md` with `ClaimFact` assertions in `scripts/check_stack_facts.py` (ADR-023).
4. **Flow wiring, Scenario Bundle update, `webapp-testing` compatibility, and `react-doctor` fix**:
   - Update `AGENTS.md.tmpl` and `src/dev_ready/templates/flows/{mattpocock,superpowers,addyosmani}/convention.md` to require `/verify` **Verification Evidence** before completion claims on observable work (keeping `mattpocock/convention.md` compact so rendered `AGENTS.md` stays `<= 75` lines across all flows).
   - Update the three Flow Guides (`src/dev_ready/templates/flows/<id>/readme.md` and `docs/flows/<id>/README{,.fr,.zh-CN,.zh-TW}.md` in lockstep per ADR-033) to include `/verify` where verification happens while keeping all eight `EXPECTED_SITUATIONS` headings identical.
   - Update `skills/dev-ready/SKILL.md` (`Fixed project facts`, Must-Ask 6 `Scenario Bundle`, Step 10 hand-off) and `skills/dev-ready/references/items.md`: real-browser verification (`/verify`) is stated as unconditional built-in infrastructure; Must-Ask 6 recommends `react-doctor`, `caveman`, and `i-have-adhd` by default (adding `security-audit` when sensitive data applies); `webapp-testing` remains listed in `manifest.json` and `references/items.md` as an optional non-default extra so `--with webapp-testing` and **Update Mode** on stamp-v6 projects remain compatible.
   - Update `src/dev_ready/templates/claude/skills/react-doctor/SKILL.md` to run `bun run doctor` instead of `npm run doctor`.

### FR-75 — Docker-aware turn-end lint fallback and four-agent destructive-Git guard in Agent Guard Hooks (ADR-037)

1. **Four-agent destructive-Git guard (`PreToolUse` in `.agents/hooks/guard.py`)**:
   - Inspect parsed shell commands (`command_words(command)`, including nested `sh -c`/`bash -c` up to depth 3) for `git` invocations (skipping leading global options such as `-C <dir>`, `-c <k=v>`, `--git-dir <p>`):
     - `git push` carrying `-f`, `--force`, `--force-with-lease`, combined short flags containing `f`, or a force refspec prefixed with `+` (allowing normal `git push` and standalone `--force-if-includes`),
     - `git reset --hard`,
     - `git clean` carrying `-f` or `--force` (including combined flags such as `-fd`, `-fx`, `-fdx`; allowing `git clean -n` / `--dry-run`),
     - `git checkout` or `git restore` discarding the worktree root `.` (`git checkout .`, `git checkout -- .`, `git restore .`, `git restore --worktree .`, `git restore -SW .`; allowing branch switches like `git checkout main`, `git checkout -b feat` and staging-only resets like `git restore --staged .`).
   - Emit native `"ask"` in Antigravity and Claude (`{"decision": "ask", ...}` / `permissionDecision: "ask"`), and block with exit `2` + explicit user-consent instructions in Codex and IBM Bob.
2. **Running-container backend `ruff` fallback on `Stop` (`.agents/hooks/guard.py`)**:
   - When changed `backend/*.py` files exist at turn end and neither `backend/.venv/bin/ruff` nor `shutil.which("ruff")` is present on the host:
     - Check `shutil.which("docker")` and probe `docker compose ps --status running -q backend` inside the 12-second hook `DEADLINE`.
     - If `backend` is running, pipe each changed host `backend/*.py` file over `stdin` into `docker compose exec -T backend ruff check --stdin-filename <rel_from_backend> -` and `docker compose exec -T backend ruff format --check --stdin-filename <rel_from_backend> -` within the remaining time budget, returning non-zero diagnostics to block `Stop`.
     - If `docker` is absent, the daemon is stopped, `backend` is not running, or the budget expires, skip cleanly (fail open) and never invoke package installers or `docker compose up`/`run`.

### FR-76 — Day-1 anti-slop hard blocks on changed files (ADR-037)

1. **Changed-file / written-content enforcement preserving ADR-022**:
   - Enforce day-1 anti-slop checks in `.agents/hooks/guard.py` across:
     - **`PreToolUse`** (Antigravity, Claude, Codex, IBM Bob) whenever a structured write/edit/patch payload supplies new content targeting a project path (`Content`/`content` on writes; `Replacement`/`new_string`/`Edits[].Replacement` on edits; `+` added lines in `apply_patch`), AND
     - **`Stop`** (Antigravity, Claude, Codex) on all project files modified or added during that turn, plus **`python3 .agents/hooks/guard.py --check`** across all working-tree modified/untracked files for `/verify`.
   - Leave untouched upstream files (such as `frontend/src/hooks/useMobile.ts`) untouched and never flagged; exclude `frontend/src/client/**` and `frontend/src/routeTree.gen.ts` from `Stop`/`--check` anti-slop scans.
2. **Rule A — React `useEffect` ban in product routes and components**:
   - Strip JS/TS `//` and `/* ... */` comments before scanning for `\buseEffect\b` so prose comments never trigger false positives.
   - Block `\buseEffect\b` unconditionally in `frontend/src/routes/**` (`*.ts`, `*.tsx`) and `frontend/src/components/**` (`*.ts`, `*.tsx`), instructing the agent to use TanStack Query, TanStack Router loaders/search params, `react-hook-form`, render-time derivation, or event handlers (or encapsulate genuine external browser subscriptions under `frontend/src/hooks/`).
   - Block `\buseEffect\b` in written/edited `frontend/src/hooks/**` (`*.ts`, `*.tsx`) unless an explicit `// external-sync: <reason>` marker is present in the written content or the existing on-disk file being edited.
3. **Rule B — Diagnostic-suppression tape ban**:
   - In changed/written `.ts`/`.tsx` files under `frontend/src/` (excluding generated files): block `@ts-ignore`, `@ts-nocheck`, and `biome-ignore`.
   - In changed/written `.py` files under `backend/`: block file-wide `# mypy: ignore-errors`, bare `# type: ignore` not immediately followed by `[`, and bare `# ruff: noqa` not immediately followed by `:`.

### FR-77 — User-owned Project Guard Rules, Guardrail Ratchet three-way routing, and Update Mode preservation (ADR-037)

1. **User-owned `.agents/hooks/project-rules.json`**:
   - Ship `src/dev_ready/templates/hooks/project-rules.json` → `.agents/hooks/project-rules.json` in `_AGENT_GUARD_HOOK_PATHS` (`overlay/infrastructure.py`) and `_CORE_OVERLAY_FILES` (`inspection.py`).
   - `.agents/hooks/guard.py` loads `project-rules.json` on `PreToolUse` (against written/edited content), `Stop` (against turn-changed files), and `--check` (against working-tree changed files), failing open on malformed JSON or invalid regex patterns.
   - Each rule matches POSIX-relative paths via stdlib `**`-capable globs (`paths` required, optional `exclude_paths`), compiles `forbid_regex` with `re.MULTILINE`, evaluates `"added_lines"` (newly written snippet on `PreToolUse`, or `git diff -U0 HEAD -- <path>` added lines / full untracked file on `Stop`/`--check`) or `"file"` (full file text), and reports `[project-rule:<id>] <message>` on match.
2. **`AGENTS.md` Guardrail Ratchet and three-way routing within the `<= 75` line budget**:
   - Update `src/dev_ready/templates/rules/AGENTS.md.tmpl` while keeping rendered `AGENTS.md` **`<= 75` lines** across all three Engineering Flows and preserving all `STACK_FACTS` / `_FACT_SECTIONS` bullets for `scripts/check_stack_facts.py`:
     - Replace prose-accumulation wording in `## Standards Source` with the **Guardrail Ratchet** and **three-way routing rule**: keep concise project identity facts in `## Project context`; extract repeatable multi-step custom procedures into `.agents/skills/<name>/` (with scripts); encode red-line prohibitions in `.agents/hooks/project-rules.json` or tests — whenever the user corrects a recurring mistake, propose upgrading it into a test or `.agents/hooks/project-rules.json` rule instead of appending sticky-note prose to `AGENTS.md`.
     - Update the `**Agent Guard Hooks.**` paragraph (and `README.md.tmpl`) to document the expanded hooks, `.agents/hooks/project-rules.json`, Docker backend lint fallback, and running `/verify` for **Verification Evidence** before completion claims.
3. **`Update Mode` preservation**:
   - Update `skills/dev-ready/references/update.md` Step 5 so `.agents/hooks/project-rules.json` is explicitly listed among user-owned files never overwritten during **Update Mode**, while Step 4 naturally adds `.agents/skills/verify/` as a new skill into stamp-v6 projects.

### Repository updates (all FRs)

- Update `AGENTS.md` (`Current phase` / `v1.4` handoff note once accepted), `docs/requirements.md`, `docs/roadmap.md` (`< 60` lines), `docs/architecture.md`, `README.{md,fr.md,zh-CN.md,zh-TW.md}` (in one commit per ADR-033), `docs/flows/<flow-id>/README{,.fr,.zh-CN,.zh-TW}.md` + `src/dev_ready/templates/flows/<flow-id>/readme.md` (in lockstep), and `CHANGELOG.md`.

## Implementation Decisions

- **Two stdlib scripts, zero new runtime dependencies.** Keep `guard.py` (hook enforcement and `--check` mode) and `.agents/skills/verify/scripts/verify_app.py` (live stack, Alembic, test/build checks, `.scratch/evidence/` gitignore, and screenshot validation) purely Python 3.12 stdlib so every generated project runs deterministically across macOS, Linux, and WSL without installing extra packages.
- **User-owned `Project Guard Rules` JSON schema (`schema_version: 1`)** (stored at `.agents/hooks/project-rules.json`, never overwritten by **Update Mode**):

```json
{
  "schema_version": 1,
  "description": "Project-specific deterministic guard rules grown via the Guardrail Ratchet.",
  "rules": [
    {
      "id": "no-float-money",
      "paths": ["backend/app/**/*.py"],
      "exclude_paths": ["backend/app/tests/**"],
      "forbid_regex": "\\bfloat\\b",
      "scope": "added_lines",
      "message": "Use Decimal for currency values instead of float."
    }
  ]
}
```

- **Separate `PreToolUse` / `Stop` enforcement from `/verify` completion evidence.** Blocking every conversational `Stop` turn on live browser screenshots would stall clarifying questions and offline refactors. Instead, fast deterministic guards (`guard.py`) run on every `PreToolUse` and `Stop`, while `/verify` (`verify_app.py` + `SKILL.md`) enforces live-stack checks, Alembic migration alignment, and screenshot evidence whenever observable work finishes.
- **Non-breaking deprecation of `webapp-testing`.** Removing `webapp-testing` from `manifest.json` would fail **Update Mode** regeneration for existing stamp-v6 projects. Keeping `webapp-testing` in `manifest.json` as an unrecommended optional item preserves compatibility while removing port-`5173` interference from new projects' default interviews.
- **No upstream source edits (ADR-022).** Anti-slop rules run against agent-written edits and turn-changed files rather than globally scanning untouched upstream template files such as `frontend/src/hooks/useMobile.ts`.

## Testing Decisions

Good tests in this repository assert observable external behavior at public boundaries, stay 100% offline, and write only inside `tmp_path`.

- **Reuse the existing `Agent Guard Hooks` black-box subprocess seam** (`tests/unit/test_agent_guard_hooks.py`): render the overlay into `tmp_path` and invoke `.agents/hooks/guard.py` (and `--check`) as a subprocess across Antigravity, Claude, Codex, and IBM Bob to verify:
  - Destructive-Git gating/blocking (`git push --force`, `git push origin +main`, `git reset --hard`, `git clean -fd`, `git checkout -- .`, `git restore .`) vs. clean pass-through for safe Git commands (`git checkout -b`, `git restore --staged .`, `git push`).
  - Docker container `ruff` fallback on `Stop` using a stub `docker` binary on `PATH` when host `ruff` is absent, and clean fail-open when no `backend` container is running.
  - Day-1 anti-slop blocks (`useEffect` in `frontend/src/routes/**` and `frontend/src/components/**`; `useEffect` in `frontend/src/hooks/**` blocked without `// external-sync:` and allowed with it; comment-only mentions ignored; untouched `useMobile.ts` ignored; `@ts-ignore`, `@ts-nocheck`, `biome-ignore`, `# mypy: ignore-errors`, bare `# type: ignore`, bare `# ruff: noqa` blocked vs. `# type: ignore[assignment]` and `# ruff: noqa: E501` allowed).
  - User-owned `.agents/hooks/project-rules.json` enforcement on `PreToolUse`, `Stop`, and `--check` (for both `"file"` and `"added_lines"` scopes, `exclude_paths`, and fail-open on malformed JSON).
- **Add one new black-box subprocess seam for the `Verify Skill` runner** (`tests/unit/test_verify_skill.py`): render the overlay into `tmp_path` and invoke `.agents/skills/verify/scripts/verify_app.py` via `subprocess.run` against ephemeral `127.0.0.1` HTTP stubs (`--base-url` / `--mailpit-url`) and stub `docker`/`bun`/`alembic` binaries on `PATH` to verify `.scratch/evidence/.gitignore` creation, `PASS`/`FAIL`/`SKIP` layer reporting (including Alembic `alembic check` + `alembic heads` and Docker build fallback), screenshot path/header validation, and exit codes `0` vs `1`.
- **Reuse existing repository contract seams**:
  - `test_overlay.py`, `test_inspection.py`, `test_verify.py`, and `test_generate.py` for `.agents/skills/verify/SKILL.md`, `.agents/skills/verify/scripts/verify_app.py`, `.agents/hooks/project-rules.json`, and `AGENTS.md <= 75` lines across all three Engineering Flows.
  - `test_check_stack_facts.py` for `.agents/skills/verify/SKILL.md` upstream fact drift detection.
  - `test_generate_skill.py` for the updated Scenario Bundle interview, unconditional `/verify` coverage, `--with webapp-testing` backward compatibility, and `Update Mode` preservation of `.agents/hooks/project-rules.json`.
  - `test_readme_and_flow_guides.py` and `test_flow_handoffs.py` for four-language lockstep sync and shipped skill hand-off closure.

## Implementation order

Each step ends with `uv run pytest` and `uv run ruff check .` green. Each step is one Conventional Commit on branch `v1.4`, made without pushing or touching `main`.

1. **FR-75, FR-76, and FR-77 — Hook engine, destructive-Git guard, Docker fallback, anti-slop blocks, and `Project Guard Rules`:** update `src/dev_ready/templates/hooks/guard.py` (`PreToolUse`, `Stop`, `--check`); add `src/dev_ready/templates/hooks/project-rules.json` and wire it in `overlay/infrastructure.py` and `inspection.py`; expand `tests/unit/test_agent_guard_hooks.py` and update `test_inspection.py`, `test_verify.py`, `test_generate.py`. `feat: add destructive-git, docker fallback, anti-slop, and project-rules hooks`
2. **FR-74 — Built-in `Verify Skill`, `verify_app.py`, `react-doctor` Bun fix, and stack-fact guards:** add `src/dev_ready/templates/skills/verify/SKILL.md` and `scripts/verify_app.py`; register in `overlay/infrastructure.py` and `inspection.py`; update `react-doctor/SKILL.md` (`bun run doctor`); add `ClaimFact` coverage in `scripts/check_stack_facts.py`; add `tests/unit/test_verify_skill.py` and update `test_check_stack_facts.py` / `test_flow_handoffs.py`. `feat: ship built-in /verify skill with Verification Evidence and Alembic checks`
3. **FR-74 & FR-77 — Generated `AGENTS.md`, `README.md`, and Flow Conventions / Flow Guides:** update `src/dev_ready/templates/rules/AGENTS.md.tmpl` (holding `<= 75` lines across all three flows), `src/dev_ready/templates/readme/README.md.tmpl`, `templates/flows/<id>/{convention,readme}.md`, and `docs/flows/<id>/README{,.fr,.zh-CN,.zh-TW}.md` in lockstep (ADR-033); update `test_overlay.py` and `test_readme_and_flow_guides.py`. `feat: wire Verification Evidence and Guardrail Ratchet into generated docs and flows`
4. **FR-74 & FR-77 — Generation Skill Scenario Bundle and `Update Mode`:** update `skills/dev-ready/SKILL.md` (`< 150` lines), `skills/dev-ready/references/items.md`, and `skills/dev-ready/references/update.md`; update `tests/unit/test_generate_skill.py`. `feat: align Generation Skill Scenario Bundle and Update Mode with /verify and project rules`
5. **Repository docs & four-language root READMEs:** update `AGENTS.md`, `docs/requirements.md`, `docs/roadmap.md` (`< 60` lines), `docs/architecture.md`, `README.{md,fr.md,zh-CN.md,zh-TW.md}` in one commit (ADR-033), and `CHANGELOG.md`; verify `uv run pytest`, `uv run ruff check .`, `sync_vendored.py --check`, `sync_design_references.py --check`, `check_notices_sync.py`, and real project generation + `check_stack_facts.py`. `docs: record v1.4 Verify Skill, Docker-aware guards, and Guardrail Ratchet`

## Out of Scope

- v1.5 framework and flow skill expansion (`fastapi`, `sqlmodel`, `shadcn/ui`, `TanStack Router` library skills; `mattpocock` `wizard`, `implement-spec`, `handoff`; `supabase-postgres-best-practices`).
- v2.0 multi-template support such as a Next.js base template.
- Blocking every conversational `Stop` hook turn on live browser screenshots.
- Retrofitting `.agents/hooks/` or `project-rules.json` into pre-v1.3 projects during **Update Mode**.
- Publishing the `v1.4.0` release (handled after review via the `release` skill).

## Further Notes

- **Watch `AGENTS.md` line budget (`<= 75` lines) and `scripts/check_stack_facts.py`:** keep `AGENTS.md.tmpl` + every flow's `convention.md` tight so rendered `AGENTS.md <= 75` lines (`test_overlay.py:1625`), and keep upstream-fact sections matching `STACK_FACTS` so `check_stack_facts.py` stays green.
- **Keep `docs/roadmap.md` strictly `< 60` lines (`test_repo_hygiene.py:70`).**
- **Never invoke `uv run` or package installers inside `.agents/hooks/guard.py` or `.agents/skills/verify/scripts/verify_app.py`:** always probe existing local binaries or running Docker containers and ask user consent before any browser download.
- **Keep `.scratch/evidence/.gitignore` isolated to the `evidence/` subdirectory:** ignoring `*` inside `.scratch/evidence/` keeps screenshots out of Git without hiding `mattpocock` specs/tickets under `.scratch/<feature>/`.

## Review checklist (for the reviewing session)

- [ ] `.agents/skills/verify/SKILL.md` and `scripts/verify_app.py` ship unconditionally, create `.scratch/evidence/.gitignore`, validate screenshots, run `alembic heads`/`alembic check` + live `http://localhost:8000` checks, and pass `test_verify_skill.py` and `check_stack_facts.py`.
- [ ] `guard.py` gates destructive Git commands across all four agents, falls back to running `backend` Docker container `ruff` on `Stop`, enforces day-1 anti-slop blocks (`useEffect` in routes/components, `// external-sync:` in edited hooks, diagnostic-suppression tape) without touching untouched upstream files, and evaluates `.agents/hooks/project-rules.json`.
- [ ] Generated `AGENTS.md` is `<= 75` lines across all three flows, teaches the **Guardrail Ratchet** + three-way routing rule, and generated `README.md` + Flow Guides (`README{,.fr,.zh-CN,.zh-TW}.md`) align with `/verify`.
- [ ] `skills/dev-ready/SKILL.md` is `< 150` lines, updates the Scenario Bundle without recommending port-`5173` `webapp-testing`, preserves `--with webapp-testing` compatibility, and `references/update.md` protects `.agents/hooks/project-rules.json`; `react-doctor/SKILL.md` calls `bun run doctor`.
- [ ] `README.{md,fr.md,zh-CN.md,zh-TW.md}`, `docs/requirements.md`, `docs/roadmap.md` (`< 60` lines), `docs/architecture.md`, and `CHANGELOG.md` are updated and consistent.
- [ ] `uv run pytest`, `uv run ruff check .`, `sync_vendored.py --check`, `sync_design_references.py --check`, `check_notices_sync.py`, and real generation + `check_stack_facts.py` all pass.
