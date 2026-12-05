# FR-70 – FR-73 — v1.3: four-agent plugin distribution, paired Design References, Scenario Bundle interview, and deterministic Agent Guard Hooks

Status: **Accepted** by Moofon (2026-12-05) after the `grill-with-docs` session that produced ADR-036.

Version: v1.3.0 · Branch: `v1.3` · Review base: the commit that adds this accepted spec.

Governing decision: **[ADR-036](../../decisions/adr-036-plugins-scenario-bundle-and-agent-guard-hooks.md)**. Read it first. ADR-002, ADR-006 (as amended), ADR-008, ADR-009, ADR-010 (as amended), ADR-015 (as amended), ADR-016 (as amended), ADR-022, ADR-023, ADR-024 (as amended), ADR-031, ADR-032 (as amended), ADR-033, ADR-034, and ADR-035 (as amended) remain binding. Use the `CONTEXT.md` terms **Plugin Distribution**, **Design Reference**, **Must-Ask**, **Scenario Bundle**, **Agent Guard Hooks**, **Overlay Infrastructure**, and **Canonical Content** exactly.

## Problem Statement

Moofon tested v1.2.0 by building an IBM-styled coffee-shop website and reviewed the workflow against Lauren Tan's AI Engineer Code Summit 2026 talk (*All Code Is Slop (Except Mine)*). Four gaps emerged:

1. **Terminal-only skill installation strands desktop and IDE users.** `npx skills add MoofonLi/dev-ready --skill dev-ready` installs into local shell directories, so users working in Claude Desktop (or managing extensions through Codex, Antigravity, or IBM Bob plugin systems) cannot load `dev-ready` from the GitHub repository without plugin and marketplace manifests.
2. **Picking a brand Design Reference omits the UI engineering skill that makes it work.** Choosing "like IBM" selected `design-ibm` (`docs/design-ibm.md`, a static colour and typography reference) without `frontend-design` (the skill that teaches layout, visual hierarchy, and spacing), because the interview allowed `design-*` alone and the catalog loader forbade `requires` across Components (`docs` → `skills`).
3. **The ten-question interview asks per-skill sales prompts instead of grouping around the user's scenario.** Asking separate questions for sensitive data (`security-audit`), React quality (`react-doctor` + `webapp-testing`), reply skills (`caveman` + `i-have-adhd`), and the code map (`graphify`) felt repetitive and would grow whenever another optional skill joined `--with`.
4. **Generated projects rely on `AGENTS.md` prose ("sticky notes") instead of deterministic hooks, and do not wire Codex and IBM Bob inside the project.** Critical rules — never hand-editing generated frontend API client or route files, never running `docker compose down -v` without consent, and checking lint errors before finishing a turn — lived only as prose reminders. Meanwhile, upstream's `.pre-commit-config.yaml` is inert without extra tooling, calls `npm` instead of `bun`, uses `prek`-specific syntax, and references a pruned upstream release script; and generated projects lacked `.bob/skills` and lifecycle hook configurations across Claude, Codex, Antigravity, and IBM Bob.

## Solution

- **Dual-channel Plugin Distribution across four ecosystems.** Package the repository root as a skills-only plugin for **Claude** (Claude Desktop and Claude Code), **Codex**, **Antigravity**, and **IBM Bob**, all serving the single `skills/dev-ready/` package without copying it, and document both `npx skills add` and repository plugin installation/updating across all four READMEs without gating releases on external storefront review queues.
- **System-enforced pairing of Design References with `frontend-design`.** Lift catalog `requires` across Components so every `design-*` item requires `frontend-design` in `manifest.json` and `scripts/sync_design_references.py`, and render paired `build`-mount guidance combining both.
- **A seven-question interview built around a Scenario Bundle.** Fold sensitive data into the product-scenario question (question 2), and replace the separate optional-skill prompts with one consequence-first **Scenario Bundle** confirmation (question 6) tailored to what the user is building.
- **Four-agent generated projects with deterministic Agent Guard Hooks.** Wire every generated project for Claude, Codex, Antigravity, and IBM Bob over one Canonical Content copy (adding `.bob/skills -> ../.agents/skills`), prune upstream's broken `.pre-commit-config.yaml`, and ship one stdlib Python guard script invoked by all four agents' lifecycle hook configs to block hand-edits to generated files, gate `docker compose down -v`, and run fast turn-end lint self-checks before the agent yields.

## User Stories

1. As a Claude Desktop user, I want to add `MoofonLi/dev-ready` directly as a plugin repository, so that I can scaffold projects without dropping to a local shell.
2. As a Claude Code CLI user, I want `/plugin marketplace add MoofonLi/dev-ready` and `/plugin install dev-ready@dev-ready` to work out of the box, so that I can manage `dev-ready` through Claude's plugin system.
3. As a Codex user, I want `codex plugin marketplace add MoofonLi/dev-ready` to discover and install `dev-ready`, so that I can invoke the skill natively in Codex.
4. As an Antigravity user, I want `agy plugin install https://github.com/MoofonLi/dev-ready` to install `dev-ready` cleanly, so that its skill loads with full metadata and starter prompts.
5. As an IBM Bob user, I want `MoofonLi/dev-ready` to carry Agent Plugins 1.0 and Bob Bazaar manifests, so that I or my team can install `dev-ready` in IBM Bob.
6. As a reader of the English, French, Simplified Chinese, or Traditional Chinese README, I want both installation methods (`npx skills add` and plugin installation across Claude, Codex, Antigravity, and IBM Bob) and how to update each shown clearly, so that I can pick the method that matches my environment.
7. As a maintainer, I want an offline test and the `release` skill to keep every plugin manifest's version equal to `pyproject.toml` and forbid stray root plugin directories, so that plugin installs never go stale or leak internal files.
8. As a user who asks for an IBM-styled (or Stripe-, Linear-, or Starbucks-styled) app, I want `frontend-design` installed automatically alongside `design-ibm`, so that the agent has both the brand tokens and the UI layout craft to make the site look good.
9. As a CLI user running `uvx dev-ready init cafe --with design-ibm`, I want `frontend-design` resolved automatically into `.agents/skills/frontend-design` and recorded in `.dev-ready.json`, so that direct CLI invocations get the same complete design pairing as the interview.
10. As an agent running a flow's `build` step in a project with both `frontend-design` and `design-ibm`, I want the mounted guidance to tell me to apply `frontend-design` using `docs/design-ibm.md`, so that I combine method and brand reference intentionally.
11. As a user answering what I am building, I want logins, payments, and personal data asked as part of that same product question, so that I describe my app once instead of answering a separate security-tool prompt.
12. As a non-engineer being interviewed, I want optional helper skills proposed together in one plain Scenario Bundle ("to get X and Y for your app, I recommend attaching... — does that work?"), so that a single "yes" confirms the whole tailored package instead of stepping through a per-skill checklist.
13. As a user in the Scenario Bundle step, I want screen health checks, real-browser testing, and the two on-demand reply skills recommended by default, security checks included whenever my app handles logins/payments/personal data, and the large-project code map mentioned briefly as off by default unless I ask for it, so that the defaults fit a real new web app.
14. As a user in the Scenario Bundle step, I want to be able to add (such as the code map) or drop any piece in that same turn before the final command is proposed, so that I stay in control without extra back-and-forth.
15. As a maintainer adding a future `--with` enhancement, I want it to slot into the Scenario Bundle rules rather than adding another Must-Ask, so that the interview stays at seven questions.
16. As an IBM Bob user opening a generated project, I want `.bob/skills` linked to `.agents/skills` and `AGENTS.md` ready at the root, so that every flow skill and `/deploy` works in Bob just as in Claude, Codex, and Antigravity.
17. As a project owner using Claude, Codex, Antigravity, or IBM Bob, I want a deterministic `PreToolUse` hook to block the agent whenever it tries to hand-edit `frontend/src/client/**` or `frontend/src/routeTree.gen.ts` and tell it to run `bash scripts/generate-client.sh`, so that API client drift cannot happen silently.
18. As a project owner using Claude, Codex, Antigravity, or IBM Bob, I want a deterministic `PreToolUse` hook to intercept `docker compose down -v` (or `--volumes`), so that an agent never wipes my local PostgreSQL database without my explicit consent.
19. As a project owner using Claude, Codex, or Antigravity, I want a deterministic `Stop` hook to run fast lint checks on modified backend Python (`ruff`) and frontend TypeScript/React (`Biome`) files before the agent finishes its turn and feed any errors back to the agent, so that the agent fixes its own syntax and lint mistakes before handing work back to me.
20. As a non-engineer running the stack purely via Docker without `bun` or `frontend/node_modules` installed on my host machine, I want the `Stop` hook to skip unavailable local toolchains cleanly rather than failing or blocking my conversation, so that hooks never lock me out of editing code.
21. As an agent inside a hook-triggered continuation turn, I want the `Stop` hook to honour the continuation/re-entry flag so that an unfixable pre-existing lint error cannot trap the session in an infinite loop.
22. As a developer inspecting a newly generated project, I want upstream's half-broken `.pre-commit-config.yaml` pruned, so that the repository contains no broken `npm` or pruned-script hooks.

## Requirements

### FR-70 — Four-ecosystem Plugin Distribution and dual-channel READMEs (ADR-036)

1. Ship six plugin and marketplace files from the repository root, all pointing at the single `skills/dev-ready/` directory without duplicating any skill file:
   - **Claude (Claude Desktop and Claude Code):** `.claude-plugin/plugin.json` (`name: "dev-ready"`, `version`, metadata, `skills: ["./skills/dev-ready"]`) and `.claude-plugin/marketplace.json` (`name: "dev-ready"`, plugin `source: "./"`, `skills: ["./skills/dev-ready"]`).
   - **Codex:** `.codex-plugin/plugin.json` (`name: "dev-ready"`, `version`, metadata, `skills: "./skills/"`) and `.agents/plugins/marketplace.json` (`name: "dev-ready"`, `interface.displayName: "dev-ready"`, plugin `source: {"source": "local", "path": "./"}`).
   - **Antigravity:** `.antigravity-plugin/plugin.json` (`name: "dev-ready"`, `displayName: "dev-ready"`, `version`, `description`, `author`, `homepage`, `repository`, and three `suggestedPrompts`, using only documented Antigravity manifest fields).
   - **IBM Bob (Agent Plugins 1.0 + Bob Bazaar):** root `plugin.json` (`$schema: "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"`, `name: "dev-ready"`, `version`, `description`, `author`, `homepage`, `repository`, `license: "MIT"`, `keywords`, and `extensions["com.ibm.bob"]` with `category: "productivity"`) and `.bob-plugin/marketplace.json` (`name: "dev-ready"`, `description`, `owner`, and plugin entry with `source: "./"`).
2. Update `.agents/skills/release/SKILL.md` so step 1 bumps `version` in `.claude-plugin/plugin.json`, `.codex-plugin/plugin.json`, `.antigravity-plugin/plugin.json`, and `plugin.json` alongside `pyproject.toml` and `skills/dev-ready/`, and step 4 stages them in the release commit.
3. Guard repository-root cleanliness in unit tests: because the repository root is the plugin root, assert that the root contains none of `agents/`, `commands/`, `hooks/`, `rules/`, `bin/`, `monitors/`, `.mcp.json`, `mcp.json`, `mcp_config.json`, `hooks.json`, `.lsp.json`, or `settings.json`, and that `skills/` contains solely `dev-ready`.
4. Update `README.md` and its three translations (`README.fr.md`, `README.zh-CN.md`, `README.zh-TW.md`) in the same commit (ADR-033):
   - **Quick Start** presents two ways to install `dev-ready`: (a) `npx skills add MoofonLi/dev-ready --skill dev-ready` for terminal/CLI sessions, and (b) installing from GitHub (`MoofonLi/dev-ready`) as a plugin for Claude Desktop / Claude Code, Codex, Antigravity (`agy plugin install https://github.com/MoofonLi/dev-ready`), and IBM Bob.
   - **Keeping Skills Current** notes updating either via `npx skills update dev-ready` or via the host agent's plugin update before running Update Mode.
5. External public plugin-directory submissions are out of band and never gate a version.

### FR-71 — Cross-Component `requires` and mandatory `frontend-design` pairing (ADR-036)

1. Lift catalog `requires` validation in the manifest loader across all `CATALOG_COMPONENTS` (`skills` and `docs`):
   - An enhancement in any Component may list `requires` referencing enhancement ids in any Component (`skills` or `docs`).
   - Reject unknown item ids, self-requirements, requirements targeting `development-loop` items, duplicate entries, and dependency cycles across the combined catalog graph.
2. Lift `ProjectSelection.from_items` requirement resolution across `CATALOG_COMPONENTS` so transitive requirements in any Component are added before partitioning resolved ids back into `skills` and `docs_items`.
3. Update `scripts/sync_design_references.py` to emit `"requires": ["frontend-design"]` on every derived `design-*` item, regenerate `src/dev_ready/manifest.json` via the script, and keep `scripts/sync_design_references.py --check` green.
4. Update `build`-mount rendering: when both `frontend-design` and one or more `design-*` Design References are mounted onto a flow's `build` skill, the rendered `## Mounted enhancements` block explicitly instructs the agent to pair `frontend-design`'s UI methodology with the selected `docs/design-*.md` Design Reference file(s).
5. Update `skills/dev-ready/SKILL.md` and `skills/dev-ready/references/items.md` so the look-and-design Must-Ask states that choosing a named product's look automatically pairs its design guide with polished frontend design craft (`frontend-design` + `design-<slug>`).

### FR-72 — Seven-question interview and the Scenario Bundle (ADR-036)

1. Compress the `Must-Asks` list in `skills/dev-ready/SKILL.md` from ten questions to **seven**, asked one question per message with a recommended answer and zero skill ids/flags before the command summary:
   1. **Conversation Language** — asked first, before anything else (unchanged).
   2. **What, for whom, and sensitive data** — one product-scenario question: what are you building, who is it for, and will it handle logins, payments, or personal data?
   3. **Project Folder** — ASCII folder-name recommendation, derived ASCII `PROJECT_NAME`, and write pre-check (unchanged).
   4. **How much to steer** — plain three-flow comparison recommending `mattpocock` when unsure (unchanged).
   5. **Look and design language** — plain and standard, distinctive and polished (`frontend-design`, recommended), or inspired by a named product listed in `references/items.md` (`design-<slug>`, automatically paired with `frontend-design`).
   6. **Scenario Bundle** — one consequence-first message tailored to the user's scenario from question 2 ("To ensure X and Y for your app, I recommend attaching ... — does that work, or would you like to add or drop anything?"):
      - Recommend **by default**: automatic screen health checks and real-browser testing (`react-doctor`, `webapp-testing`), plus the two non-conflicting on-demand reply skills (`caveman` for brief replies while implementing, `i-have-adhd` for structured skimmable replies while learning or thinking a problem through).
      - Include security review (`security-audit`) in the recommended bundle whenever the app handles logins, payments, or personal data (noting that dev-ready apps include user accounts out of the box unless the site is purely public).
      - Note in one brief parenthetical that a local code map (`graphify`, which installs one small extra program) is available for large codebases and left off by default for a new project unless the user asks to include it.
      - State explicitly in `SKILL.md` that optional `--with` skills are never asked one by one.
   7. **Deployment Route** — FastAPI Cloud, Docker Compose on a Linux VM, another platform (unsupported), or undecided (recommended when no plan yet).
2. Procedure step 10 (hand-off) continues to explain `/caveman`, `/i-have-adhd` ("normal mode" to stop), `/graphify .` (when selected), Flow Guide link, and `/deploy`. If Codex was used or may be used, step 10 may note in one short clause that Codex asks once via `/hooks` to trust the project's safety hooks.

### FR-73 — Four-agent generated project layout, Agent Guard Hooks, and `.pre-commit-config.yaml` pruning (ADR-036)

1. **Prune broken upstream `.pre-commit-config.yaml`:**
   - Add `".pre-commit-config.yaml"` to `upstream.base_template.prune` in `src/dev_ready/manifest.json` and to `FORBIDDEN_PATHS` in `src/dev_ready/inspection.py` so every generated project is verified free of it.
2. **Align four-agent skill discovery in generated projects:**
   - Alongside `.claude/skills -> ../.agents/skills`, materialize a second committed relative directory symlink `.bob/skills -> ../.agents/skills` in `verify`, inspect both in `inspection`, and include `.bob/skills` in Occupied Target preflight (`generate.py`).
   - Update generated `README.md.tmpl` and `AGENTS.md.tmpl` (outside `check_stack_facts.py`'s strict upstream-fact sections, or with matching `check_stack_facts.py` updates) so generated documentation accurately describes four-agent compatibility and the built-in Agent Guard Hooks.
3. **Ship deterministic Agent Guard Hooks across Claude, Codex, Antigravity, and IBM Bob:**
   - Add one stdlib-only Python 3 script at `.agents/hooks/guard.py` in every generated project (`src/dev_ready/templates/`), invoked via `python3` from four committed hook configuration files:
     - **Antigravity:** `.agents/hooks.json` (`PreToolUse` matching file-edit and command tools, plus `Stop`). Note that Antigravity runs hook commands with CWD set to `.agents/`, so `.agents/hooks.json` invokes `python3 hooks/guard.py --agent antigravity --event <Event>`, and `guard.py` resolves the project root via `Path(__file__).resolve().parents[2]`.
     - **Claude:** `.claude/settings.json` (`hooks.PreToolUse` matching `Write|Edit|MultiEdit|Bash` and `hooks.Stop`, invoking `python3 "${CLAUDE_PROJECT_DIR:-.}/.agents/hooks/guard.py" --agent claude --event <Event>`).
     - **Codex:** `.codex/hooks.json` (`hooks.PreToolUse` and `hooks.Stop`, invoking `python3 .agents/hooks/guard.py --agent codex --event <Event>`).
     - **IBM Bob:** `.bob/settings.json` (`hooks.PreToolUse` matching file-write/diff and shell command tools, invoking `python3 .agents/hooks/guard.py --agent bob --event PreToolUse`; omit blocking expectations on `Stop` because Bob's `Stop` event is non-blocking).
   - Add `.agents/hooks/guard.py`, `.agents/hooks.json`, `.claude/settings.json`, `.codex/hooks.json`, and `.bob/settings.json` to `_CORE_OVERLAY_FILES` in `inspection.py`.
4. **Deterministic behaviours of `.agents/hooks/guard.py`:**
   - Reads the JSON event payload from `stdin` (handling empty or malformed JSON fail-open so an unexpected payload never bricks the user's agent).
   - **Guard 1 — Generated files (`PreToolUse`):** Inspects target file path(s) in file-writing/editing tool arguments (`file_path`, `path`, `Path`, `TargetFile`, patch headers in `apply_patch`, or shell redirections/writes if unambiguous; at minimum all structured file-write/edit tool payloads across the four agents). If any target resolves inside `frontend/src/client/` or equals `frontend/src/routeTree.gen.ts`, blocks the call (`{"decision": "deny", "reason": ...}` on stdout with exit `0` for Antigravity; reason on `stderr` with exit `2` for Claude, Codex, and Bob) telling the agent to update backend models/routes and run `bash scripts/generate-client.sh`.
   - **Guard 2 — Database-wiping command (`PreToolUse`):** Inspects shell command strings (`command`, `CommandLine`, `cmd`) for `docker compose` (or `docker-compose`) `down` combined with `-v` or `--volumes` (including combined short flags such as `-rv` / `-vr`). For Antigravity, emits `{"decision": "ask", "reason": ...}` so the UI prompts the user directly; for Claude, Codex, and Bob, blocks with exit `2` (or structured `"ask"` where supported — blocking with exit `2` and instructing the agent to ask the user for explicit confirmation first is deterministic and portable across Claude, Codex, and Bob; or `"permissionDecision": "ask"` for Claude/Codex and exit `2` for Bob). Keep the contract uniform and tested: either prompt via `"ask"` where documented (Antigravity `{"decision": "ask", ...}`, Claude/Codex `hookSpecificOutput.permissionDecision = "ask"`, Bob exit `2` asking user confirmation) or hard-block until user runs/confirms. Prefer native `"ask"` for Antigravity, Claude, and Codex so a consenting user can click Allow in the UI, and exit `2` with clear reason for Bob!
   - **Guard 3 — Fast turn-end lint self-check (`Stop` for Antigravity, Claude, and Codex):**
     - **Loop breaker:** If the payload indicates a forced continuation is already active (`continuationActive is True` in Antigravity, or `stop_hook_active is True` in Claude/Codex), immediately allow stopping (`{"decision": "allow"}` / exit `0`) so the agent can never loop infinitely.
     - **Changed-file detection:** If `.git` exists and `git` is on `PATH`, query `git status --porcelain` (or `git diff --name-only HEAD` + untracked files) inside `REPO_ROOT`. If not a git repo or no relevant source files changed, allow stopping immediately in milliseconds.
     - **Backend Python check:** When one or more existing `.py` files under `backend/` are modified/added and `uv` is on `PATH` (with `backend/.venv` present, or `uv run --no-sync` / `ruff` on `PATH` so it never triggers a slow virtualenv download during a hook!), run `ruff check` and `ruff format --check` on those changed files with a short timeout (≤ 10s). Wait — critical rule: **never let the Stop hook trigger package installation or network downloads** (`uv run --offline` / check `backend/.venv/bin/ruff` or `shutil.which("ruff")`). If neither `ruff` nor `backend/.venv/bin/ruff` is installed locally (for example, a Docker-only user), skip cleanly!
     - **Frontend check:** When one or more existing `.ts`/`.tsx` files under `frontend/src/` (excluding `frontend/src/client/` and `frontend/src/routeTree.gen.ts`) are modified/added and `frontend/node_modules/.bin/biome` (or `bun` + `frontend/node_modules`) exists locally, run `biome check` on those changed files with a short timeout (≤ 10s). If local frontend dependencies are not installed, skip cleanly!
     - **Blocking feedback on failure:** If either fast check exits non-zero, block the stop (`{"decision": "continue", "reason": <trimmed diagnostics>}` for Antigravity; `{"decision": "block", "reason": <trimmed diagnostics>}` on stdout with exit `0` — or `stderr` + exit `2` — for Claude and Codex) instructing the agent to fix the reported lint/format issues before finishing.

### Repository updates (all FRs)

- `AGENTS.md`: update `Current phase` and the `v1.3` handoff note.
- `docs/requirements.md`: record FR-70–FR-73, update catalog `requires`, interview Must-Asks, four-agent project layout, `.pre-commit-config.yaml` pruning, and dual-channel Plugin Distribution (removing "editor plugin marketplaces" from Out of Scope, keeping external storefront review queues out of scope).
- `docs/roadmap.md`: add "What v1.3 adds" and update "Explicitly not planned" to reflect repository-hosted plugins vs gating on external store review queues.
- `docs/architecture.md`: update status header, module boundary notes (`manifest`, `intent`, `overlay`, `inspection`, `verify`), and symlink/hook notes.
- `README.md`, `README.fr.md`, `README.zh-CN.md`, and `README.zh-TW.md`: update Quick Start, "What the skill does for you" (7-question Scenario Bundle interview), "What you get" (four-agent compatibility + deterministic Agent Guard Hooks + paired Design References), and Keeping Skills Current in the same commit.
- `CHANGELOG.md`: add an `Unreleased` or `1.3.0` user-facing summary as appropriate for the branch, finalized at release time.

## Implementation Decisions

- **One skill source, six root metadata files.** Every plugin manifest and marketplace catalog resolves against the repository root (`./` or `./skills/dev-ready`), preserving single-source truth for the Generation Skill. Keeping `.antigravity-plugin/plugin.json` pure Antigravity schema while root `plugin.json` carries Agent Plugins 1.0 + `com.ibm.bob` metadata lets every ecosystem validate cleanly, and keeping shared metadata fields (`name`, `version`, `description`, `author`, `homepage`, `repository`) identical across both files guarantees Antigravity loads consistent metadata regardless of manifest precedence.
- **Catalog-wide dependency graph.** `Component` (`skills`, `docs`) remains purely an internal destination grouping rather than a boundary on `requires`. Lifting requirement validation and resolution to the whole `ComponentCatalog` lets any `docs` item pull in a `skills` item without inventing special-case code for `design-*`.
- **Hooks live inside `.agents/hooks/` and use only Python's standard library.** Every dev-ready user already has Python `>= 3.12` (required for `uvx dev-ready`). Avoiding third-party Python packages, shell-quoting gymnastics, and `jq` dependencies makes the guard script portable across macOS, Linux, and WSL, while checking local tool presence (`backend/.venv/bin/ruff` or `ruff`, `frontend/node_modules/.bin/biome`) before running linters ensures Docker-only non-engineers never hit missing-binary errors or unexpected network installs during a turn.
- **Update Mode stays untouched in mechanism.** Because Update Mode already regenerates at the recorded selection and copies new `.agents/skills/` directories, any existing project with `design-*` that runs Update Mode automatically receives `frontend-design` as a new skill; retrofitting hook files or `.bob/skills` into pre-v1.3 projects is intentionally omitted.

## Testing Decisions

Prefer existing high-level seams; add exactly one black-box subprocess seam for the generated hook script. Offline unit tests never access the network or write outside `tmp_path`.

- **Repository Plugin & Skill seam** (`tests/unit/test_generate_skill.py`, `tests/unit/test_readme_and_flow_guides.py`):
  - Assert all six plugin/marketplace JSON files exist, parse cleanly, declare `"dev-ready"`, match `pyproject.toml` version where versioned, and resolve to `./` or `./skills/dev-ready`.
  - Assert the repository root holds none of the forbidden stray plugin component paths and `skills/` holds only `dev-ready`.
  - Assert `SKILL.md` stays within its `< 150` line budget, enforces the 7-question `Must-Asks` order, folds sensitive data into question 2, defines the Scenario Bundle in question 6 without naming skill ids in interview prose, and forbids asking optional skills one by one.
  - Assert all four READMEs document both `npx skills` and plugin installation in lockstep.
- **Catalog & Generation seam** (`tests/unit/test_manifest.py`, `tests/unit/test_intent.py`, `tests/unit/test_sync_design_references.py`, `tests/unit/test_overlay.py`, `tests/unit/test_generate.py`, `tests/unit/test_verify.py`):
  - Cross-component `requires` (`docs` → `skills`) loads cleanly, rejects cycles across Components, and rejects requiring a `development-loop`.
  - `ProjectSelection.from_items` with `docs_items={"design-ibm"}` resolves `"frontend-design"` into `skills`, writes both in `generate`, records `"with": ["design-ibm", "frontend-design"]` in `.dev-ready.json`, and renders paired `build`-mount prose.
  - `sync_design_references.py --check` verifies `"requires": ["frontend-design"]` on all derived `design-*` items.
  - Generated projects materialize both `.claude/skills -> ../.agents/skills` and `.bob/skills -> ../.agents/skills`, all four hook config JSON files, and `.agents/hooks/guard.py`; `.pre-commit-config.yaml` is pruned and rejected by `inspect_project` if present; Occupied Target preflight detects `.bob` / `.codex` collisions alongside `.claude` / `.agents`.
- **Agent Guard Hook black-box seam** (new `tests/unit/test_agent_guard_hooks.py`):
  - Render/generate a project into `tmp_path`, parse each of `.agents/hooks.json`, `.claude/settings.json`, `.codex/hooks.json`, and `.bob/settings.json` to confirm valid structure and command wiring, and invoke `.agents/hooks/guard.py` via `subprocess.run([sys.executable, ...], input=...)`:
    - Blocks `PreToolUse` edits to `frontend/src/client/sdk.gen.ts` and `frontend/src/routeTree.gen.ts` across all four agents, naming `scripts/generate-client.sh`.
    - Allows `PreToolUse` edits to normal files (`backend/app/main.py`, `frontend/src/routes/index.tsx`).
    - Gates/blocks `PreToolUse` shell commands running `docker compose down -v`, `docker compose down --volumes`, and `docker-compose down -rv` across all four agents, while allowing `docker compose down` and `docker compose watch`.
    - Honours `continuationActive: true` (Antigravity) and `stop_hook_active: true` (Claude/Codex) on `Stop` by allowing stop immediately.
    - On `Stop` in a temporary `git init` project: skips cleanly when no local `ruff`/`biome` binary exists; when a stub or real `ruff` binary is provided on `PATH` and a tracked/untracked `backend/app/bad.py` has a lint error, blocks stop for Antigravity (`decision == "continue"`), Claude (`decision == "block"`), and Codex (`decision == "block"`) with the diagnostic output, and allows stop once fixed.

## Implementation order

Each step ends with `uv run pytest` and `uv run ruff check .` green. Each step is one Conventional Commit on branch `v1.3`, made by the implementer without asking. Never push and never touch `main`.

1. **FR-70 — Four-agent repository plugins & release sync:** add `.claude-plugin/{plugin,marketplace}.json`, `.codex-plugin/plugin.json`, `.agents/plugins/marketplace.json`, `.antigravity-plugin/plugin.json`, `plugin.json`, and `.bob-plugin/marketplace.json`; update `.agents/skills/release/SKILL.md`; add plugin manifest and repo-root cleanliness tests in `test_generate_skill.py`. `feat: add Claude, Codex, Antigravity, and IBM Bob plugin manifests`
2. **FR-71 — Cross-component `requires` & `design-*` → `frontend-design` pairing:** lift `requires` validation in `manifest/loader.py` and resolution in `intent.py` across `CATALOG_COMPONENTS`; update `scripts/sync_design_references.py` and regenerate `manifest.json`; update `overlay/rendering.py` paired `build`-mount prose; add unit tests and verify `sync_design_references.py --check`. `feat: pair every design reference with frontend-design via catalog requires`
3. **FR-73 — Four-agent project layout, Agent Guard Hooks, and `.pre-commit-config.yaml` prune:** prune `.pre-commit-config.yaml` in `manifest.json` and `FORBIDDEN_PATHS`; add `.bob/skills -> ../.agents/skills` in `verify.py`, `inspection.py`, and `generate.py`; author `.agents/hooks/guard.py` and the four hook config files in `templates/` + `overlay/` + `inspection.py`; update `AGENTS.md.tmpl` and `README.md.tmpl` (keeping `scripts/check_stack_facts.py` green); add `test_agent_guard_hooks.py` and update generation/verification tests. `feat: ship deterministic Agent Guard Hooks and four-agent project wiring`
4. **FR-72 — Seven-question Scenario Bundle interview:** rewrite `skills/dev-ready/SKILL.md` and `skills/dev-ready/references/items.md` for the 7-question Must-Ask order, Scenario Bundle, and automatic `design-*` + `frontend-design` pairing; update `test_generate_skill.py`. `feat: compress interview to seven questions with a Scenario Bundle`
5. **Repository docs & four-language READMEs:** update `AGENTS.md` (`Current phase`), `docs/requirements.md`, `docs/roadmap.md`, `docs/architecture.md`, `README.{md,fr.md,zh-CN.md,zh-TW.md}` (in the same commit per ADR-033), and `CHANGELOG.md`; run full verification (`uv run pytest`, `uv run ruff check .`, `sync_vendored.py --check`, `sync_design_references.py --check`, `check_notices_sync.py`). `docs: record v1.3 plugins, Scenario Bundle, and Agent Guard Hooks`

A hard bug means stop and report. Do not grind, and do not relax a guard to get green.

## Out of Scope

- Submitting plugins to external human-reviewed storefronts or gating releases on external review queues (ADR-036).
- Retrofitting `.bob/skills` or Agent Guard Hooks into pre-v1.3 projects during Update Mode.
- Banning `React.useEffect` in `frontend/biome.json` (upstream's `useMobile.ts` uses `React.useEffect`, and ADR-022 forbids modifying upstream source).
- Formal verification tools (`TLA+`, `Lean`) or autonomous post-release UI exploration daemons.
- Running slow or Docker-dependent checks (`pytest`, `mypy`, `playwright`) inside synchronous `Stop` hooks.
- Publishing the `v1.3.0` release (handled after review via the `release` skill).

## Further Notes

- **Watch `scripts/check_stack_facts.py` when editing `AGENTS.md.tmpl`:** `check_stack_facts.py` tokenizes every word inside `## Stack`, `## Commands`, `## Repo layout`, and `## Standards Source` against `STACK_FACTS`. Place any prose describing Agent Guard Hooks in its own section (such as `## Agent guardrails`) or outside those four sections so `generate-and-verify` stays green without weakening `check_stack_facts.py`.
- **Never run `uv run` without guarding virtualenv/binary presence inside `.agents/hooks/guard.py`:** bare `uv run` in an uninitialized directory downloads Python/packages over the network and violates fast offline hook execution. Check `backend/.venv/bin/ruff` (or `shutil.which("ruff")`) and `frontend/node_modules/.bin/biome` directly before invoking them.

## Review checklist (for the reviewing session)

- [ ] All six plugin/marketplace files exist at their documented paths, parse cleanly, share `pyproject.toml`'s version, and point to `./` or `./skills/dev-ready`; `release/SKILL.md` updates all four versioned plugin manifests; repository-root cleanliness test passes.
- [ ] `README.md`, `README.fr.md`, `README.zh-CN.md`, and `README.zh-TW.md` document both `npx skills` and four-agent plugin installation/updating in sync, and `test_readme_and_flow_guides.py` passes.
- [ ] Every `design-*` item in `manifest.json` declares `"requires": ["frontend-design"]`, `sync_design_references.py --check` passes, and `dev-ready init demo --with design-ibm` installs both `docs/design-ibm.md` and `.agents/skills/frontend-design/` with paired `build`-mount guidance.
- [ ] `skills/dev-ready/SKILL.md` is under 150 lines, asks exactly 7 Must-Asks in FR-72.1 order, folds sensitive data into question 2, presents optional enhancements as one consequence-first Scenario Bundle in question 6, and names zero skill ids or flags before step 4.
- [ ] Every generated project prunes `.pre-commit-config.yaml`, creates both `.claude/skills -> ../.agents/skills` and `.bob/skills -> ../.agents/skills`, and ships `.agents/hooks/guard.py` plus `.agents/hooks.json`, `.claude/settings.json`, `.codex/hooks.json`, and `.bob/settings.json`.
- [ ] `test_agent_guard_hooks.py` verifies generated-file blocking, `docker compose down -v` gating/blocking, continuation-loop prevention, fast `Stop` lint blocking when `ruff`/`biome` finds an error, and clean skip when local toolchains are absent.
- [ ] Run `uv run pytest`, `uv run ruff check .`, `uv run python scripts/sync_vendored.py --check`, `uv run python scripts/sync_design_references.py --check`, `uv run python scripts/check_notices_sync.py`, and generate one real project checked with `scripts/check_stack_facts.py`.
