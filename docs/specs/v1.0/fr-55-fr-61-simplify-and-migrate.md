# FR-55 – FR-61 — v1.0: one entry point, a smaller product, and a Copier-free upstream

Status: **Accepted** by Moofon (2026-12-01) in the `grill-with-docs` session that produced ADR-032.

Version: v1.0.0 · Branch: `v1.0-simplify` · Review base: the commit that adds this file.

Governing decision: **ADR-032** — read it first. It lists every ADR this work supersedes or amends. ADR-001, ADR-002, ADR-006, ADR-008, ADR-009, ADR-010, ADR-022, ADR-023, ADR-029 and ADR-030 remain binding.

## Problem Statement

Upstream (`fastapi/full-stack-fastapi-template`) removed Copier, so the current pipeline can no longer apply a project name. The pin is frozen at 8893c68, and every weekly bump fails. At the same time, dev-ready has grown a surface far larger than its users. That surface includes an interactive CLI, `check`/`upgrade` with an inventory-hash stamp, 57 Agent Targets with Windows junctions, five Categories, three Token Optimize items, and plugin manifests. The maintainer cannot explain the repository's own process and release flow at a glance. People are meant to use dev-ready through its agent skill, yet the skill is the thinnest part of it.

## Solution

dev-ready becomes **a skill that drives a small non-interactive CLI**, and the project it produces belongs to the user from the start.

- **The user's path.** A user runs `npx skills add MoofonLi/dev-ready --skill dev-ready` and asks their agent for a project. The skill interviews them in their own language and generates the project. It then writes a Project context into `AGENTS.md`, sets up the superuser and the chosen flow, offers a first git commit, and explains how to start.
- **The CLI.** It fetches upstream as a plain tarball at the pinned commit and adds the overlay.
- **The project.** It works the same in Claude Code and Antigravity because of one committed symlink.
- **The repository.** It sheds the machinery and documents nobody uses.

## Requirements

### FR-55 — One entry point: the CLI is non-interactive

1. Delete every interactive prompt and every Static Screen (the pre-generation confirmation and the Engineering Flow comparison). `questionary` leaves the runtime dependencies, and `prompt-toolkit` leaves the dev dependencies. `rich` stays for the generation report.
2. The final CLI surface is:
   ```
   dev-ready init [PROJECT_NAME] [--dir PATH] [--flow ID] [--with IDS] [-y|--yes]
   dev-ready --version | --help
   ```
   - `PROJECT_NAME` is optional when `--dir` names an existing directory. The name then defaults to that directory's name, as in FR-53. An invalid name, or neither a name nor `--dir`, is **exit 2**. Nothing is ever prompted for.
   - `--dir` defaults to `./PROJECT_NAME`, and `.` means the current directory. ADR-031's occupied-target rules are unchanged.
   - `--flow` takes one of `mattpocock` (the default), `superpowers`, or `addyosmani`. An unknown id is exit 2 and lists the valid ids.
   - `--with` takes comma-separated Catalog Item ids from FR-58. It is absent by default, meaning no items. There is no `all` and no `none`. An unknown or empty id is exit 2 and lists the valid ids.
   - `-y` / `--yes` is accepted and ignored. It is kept only so commands from older docs still run, and `--help` says it is a no-op.
3. Removed flags exit 2 with a message that names the flag, says it was removed in dev-ready 1.0, and tells the user to reinstall the skill (`npx skills add MoofonLi/dev-ready --skill dev-ready`). The flags are `--categories`, `--dev`, `--security`, `--quality`, `--design`, `--token-optimize`, `--agents`, and `--development-loop`. Removed commands (`check`, `upgrade`) exit 2 the same way. A generic argparse error is not acceptable.
4. Running `dev-ready init my-app` with no other flags generates the Default Set, which is `mattpocock` and nothing else, without asking anything.
5. Exit codes are 0 success, 1 unexpected or internal, 2 invalid arguments, 3 fetch failed, 4 destination collision, 5 verification failed. Codes 6–9 are retired.

### FR-56 — No lifecycle commands; a write-only stamp

1. Delete the `check` and `upgrade` commands and everything that exists only for them:
   - stamp loading, parsing, and validation
   - stamp-version migration
   - the `recorded` resolver
   - inventory hashing
   - the ADR-014 obsolete-file and shared-target rules
   - the inspection paths used only by lifecycle policy
   - their errors
   - the `upgrade-from-release` CI job and its e2e test
2. `init` still writes `.dev-ready.json`, with **stamp version 6**, exactly this shape and nothing more:
   ```json
   {
     "stamp_version": 6,
     "dev_ready_version": "1.0.0",
     "upstream": {"repo": "fastapi/full-stack-fastapi-template", "commit": "<40-hex>"},
     "project_name": "my-app",
     "flow": "mattpocock",
     "with": ["security-audit", "design-stripe"]
   }
   ```
   No CLI code reads it. It is read by the Generation Skill's update mode (FR-60) and by people.

### FR-57 — Every project gets `.agents/skills/` plus one committed Claude link

1. Delete the Agent Target concept from the product. That covers the `--agents` flag, the Agent Target projection module, the manifest's `agent_targets` and `standard_compliant_agents`, the `vercel-labs/skills` vendored entry that fed the map, the map's sync script, the `agent-target-drift` CI job, and their tests.
2. Every generated project contains:
   - `AGENTS.md`
   - `CLAUDE.md` (`@AGENTS.md`)
   - real skill directories under `.agents/skills/`
   - **one relative symlink `.claude/skills -> ../.agents/skills`**, created in staging so that it survives the finalize rename
3. There are no per-skill links, no junctions, and no nested `.gitignore`. The link is meant to be committed.
4. If the symlink cannot be created, generation fails at verification with **exit 5**, naming the path and suggesting WSL or Windows Developer Mode. This is the case on Windows without symlink privilege.
5. Delete the `windows-lifecycle` CI job and all junction code. NFR-5 becomes: macOS and Linux are supported; Windows through WSL.
6. Fact this rests on (verified 2026-12-01, Claude Code 2.1.245): Claude Code discovers project skills through a directory-level `.claude/skills` symlink. Antigravity reads `.agents/skills/` natively.

### FR-58 — A flat catalog

1. Delete Categories as a user-facing and manifest concept: the `categories` data, the Category ids, and the per-Category flags. The internal Component grouping (`skills` / `docs`) may stay as a write-location detail. `default_set` reduces to the default flow.
2. Remove `caveman`, `i-have-adhd`, and `code-memory`, together with their:
   - vendored provenance entries
   - THIRD_PARTY_NOTICES entries and propagated notice files
   - Mount Point declarations
   - the `mcp` Component
   - `.mcp.json` rendering, and any MCP-only code path
3. The valid `--with` ids are `security-audit`, `react-doctor`, `webapp-testing`, `frontend-design`, and every `design-*` Design Reference (74 at the current pin).
4. Mount Points, catalog effects (react-doctor's `package.json` injection), executable modes, and the FR-16 vendored drift guard are unchanged.
5. All three Engineering Flows stay unchanged, including `choose_when`.

### FR-59 — Copier-free upstream at the new pin

1. Replace Copier with a tarball fetch in `fetch/`, which remains the only module that touches the network:
   - Download `https://codeload.github.com/{repo}/tar.gz/{commit}` with the standard library, with a timeout. Any network or HTTP failure is a FetchError (exit 3) naming the URL.
   - Extract with `tarfile`'s `filter="data"`. Strip the single top-level directory.
   - Apply the manifest's `exclude` and `prune` lists with the same path semantics as today.
   - Remove `copier` from the dependencies. Generation no longer needs `git`.
2. Set the pin to `77e550a73bb49dd2967622c5ed11bf7a49603c93`. Audit `exclude` and `prune` against that tree:
   - Drop entries for files that no longer exist (`copier.yml`, `.copier/`, the labeler files, `deploy-production.yml`, `deploy-staging.yml`, `hooks/**`).
   - Prune the new upstream-maintenance files: `create-draft-release.yml`, `prepare-release.yml`, `.github/latest-changes.yml`, `scripts/prepare_release.py`, and any other workflow that only serves the template repository. Keep any workflow that tests or deploys the user's app (`deploy.yml`, `deploy-docker-compose.yml`, the test workflows, `dependabot.yml`).
   - Keep pruning `/README.md`, `img/**`, and `release-notes.md`.
   - Record the audited list in `docs/pin-maintenance.md`.
3. `.env` follows upstream's model. It is kept byte-for-byte except that `PROJECT_NAME` is set to the project name.
   - If the `PROJECT_NAME=` line is missing, that is a **VerificationError (exit 5)**, never a silent no-op, so a future upstream rename fails the bump PR.
   - No secrets are generated. Delete the random-secret logic, the third-party CORS rewrite (the key no longer exists), and the Copier metadata cleanup.
4. dev-ready stops pruning `/.gitignore` and stops writing its own. Delete the gitignore template, `scripts/check_ignore_drift.py`, and its unit and integration tests. Upstream's `.env` is tracked by design.
5. Rewrite every dev-ready surface that describes upstream to match the new topology. The topology is:
   - The React frontend is built into the backend and served by FastAPI at `http://localhost:8000`.
   - First start is `docker compose run --rm backend bash scripts/prestart.sh`, then `docker compose watch`.
   - Local mail goes to Mailpit.
   - The superuser is `admin@example.com` / `changethis` from `.env`.
   - Deployment docs are `deployment.md` (FastAPI Cloud) and `deployment-docker-compose.md`.

   The surfaces to rewrite are the generated `README.md`, the stack and commands in the generated `AGENTS.md`, the generation report's next steps, flow conventions, `scripts/check_stack_facts.py` and its tests (ADR-023 still applies), and the Generation Skill's known facts. Confirm the health-check URL and port against `compose.override.yml` at the pin.
6. CI `generate-and-verify` runs:
   - `uv run dev-ready init demo-app`
   - the stack-facts check
   - `docker compose build`
   - `docker compose run --rm backend bash scripts/prestart.sh`
   - `docker compose up -d`
   - a bounded poll of the health endpoint
7. `docs/pin-maintenance.md` replaces its "compatibility boundary" section with one sentence: generation is Copier-free since v1.0. Moofon re-enables `upstream-bump.yml` after the release. It was disabled on 2026-12-01.

### FR-60 — The Generation Skill is a package that also sets up the project

1. Lay out `skills/dev-ready/` as a short `SKILL.md`, which is the procedure only (aim for under 150 lines), plus `references/`:
   - `flows.md` — the three flows, with each `choose_when` quoted verbatim from the manifest.
   - `items.md` — the `--with` ids, with the Design Reference list owned by `scripts/sync_design_references.py`, as today.
   - `project-context.md` — the template for the section the skill writes.
   - `setup.md` — superuser setup and per-flow setup.
   - `update.md` — the update mode.
2. The procedure:
   1. Converse in the user's language. Do not ask for it unless it is unclear.
   2. Check `uv`, Docker, and git. Tell the user how to install anything missing, and never install silently.
   3. Interview the Must-Asks: name and destination, sensitive data (`security-audit`), how much they want to steer (the flow, quoting `choose_when`), interface ambition and design language (`frontend-design` / `design-*`), and React quality tooling (`react-doctor`, `webapp-testing`, offered because every project has a React frontend). The agent question is gone.
   4. Propose one command and wait for confirmation.
   5. Run `uvx dev-ready==X.Y.Z init …`.
   6. Fill `## Project context` in the generated `AGENTS.md`: what is being built, who it is for, sensitive data, the chosen flow and why, the design reference, and the communication language (and a response-style preference if the user states one). Never write a password or key.
   7. Offer to change `FIRST_SUPERUSER` / `FIRST_SUPERUSER_PASSWORD` in `.env` before first start, and explain that the user is created on first start and looked up by email.
   8. Run the selected flow's setup: `mattpocock` hands off to the vendored `setup-matt-pocock-skills`; `superpowers` and `addyosmani` have none.
   9. If the destination has no `.git`, offer `git init` and an initial commit.
   10. Give the first-start commands, and tell the user to open a new agent session inside the project so its skills load.
3. **Update mode** (`references/update.md`) runs when the user asks to update an existing project's dev-ready skills.
   1. Read `.dev-ready.json` (stamp version 6 only; refuse older stamps with an explanation).
   2. Regenerate into a temporary directory with the recorded `project_name`, `flow`, and `with` at the skill's pinned version.
   3. For each directory under `.agents/skills/`:
      - If it is unchanged since the project's generation, judged by git history, replace it.
      - If it has been modified, show the diff and ask.
      - Add new skills.
      - Ask before removing a skill that no longer exists upstream.
   4. Never touch application code, `.env`, or Project context.
   5. Offer, but do not apply automatically, a diff of `AGENTS.md`'s fixed part.
   6. Update `dev_ready_version` in `.dev-ready.json`.
   7. Update mode requires git and says so if it is absent.
4. Every `uvx dev-ready` invocation in the skill's files is pinned to the package version, as `uvx dev-ready==X.Y.Z`.
5. Delete `setup-project` from generated projects, along with its templates, its chain-head entry, and the overlay code that injects Setup Contributions. Move what remains useful about SMTP and Sentry into a short "Deployment configuration" pointer in the generated README.
6. The generated `AGENTS.md` fixed part gains three things:
   - **Changing configuration**: `.env` is tracked and holds local-development defaults only; superuser timing and the `docker compose down -v` consequence (destroys data, never run without the user's explicit consent); local mail in Mailpit; deployment secrets go where the deployment docs say, never in `.env`.
   - The rule: *"When you change project configuration, update the Project context section of this file."*
   - The provenance line: *"Generated by dev-ready X.Y.Z. Every file is yours to edit. To pull newer dev-ready skills, ask your agent to run the dev-ready skill's update mode; there is no `dev-ready upgrade` command."*

   It ends with an empty `## Project context` heading and a one-line note that the dev-ready skill fills it. A project generated without the skill keeps the empty section.
7. Generated `docs/agents/<flow>.md` is folded into the generated README as a section about the selected flow. Separately, the `mattpocock` flow's own `docs/agents/issue-tracker.md`, `triage-labels.md`, and `domain.md` stay.

### FR-61 — This repository's process, docs, and release

1. **Process skills.** In `.agents/skills/`, keep `grill-with-docs`, `grilling`, `domain-modeling`, `to-spec`, `implement`, `tdd`, `code-review`, and `release`.
   - Delete `planning`, `to-tickets`, `codebase-design`, `improve-codebase-architecture`, `diagnosing-bugs`, and `resolving-merge-conflicts`.
   - Delete every `agents/openai.yaml` in the kept skills.
   - Fix references in kept skills to deleted ones. For example, `grill-with-docs`, `to-spec`, and `implement` name the four-step loop or `to-tickets`. The loop becomes `grill-with-docs → to-spec → implement`, with tickets optional for large work, written as a list inside the spec.
   - Replace the stub directories in `.claude/skills/` with one symlink `.claude/skills -> ../.agents/skills`, the same mechanism as generated projects. Vendored `openai.yaml` files inside generated-project templates are **not** touched (FR-16 byte equality).
2. **Docs.**
   - Move superseded ADRs (004, 005, 007, 014, 017, 019, 025, 026, 027, 028) to `docs/decisions/archive/` and re-point the ADR index in `docs/architecture.md`. Partially amended ADRs stay and get a one-line status note pointing at ADR-032.
   - Move `docs/version-plan.md` to `docs/archive/`. Write `docs/roadmap.md` (under about 60 lines): what dev-ready is, what 1.0 contains, known candidates (#11 `pc-init`, `headroom`), and what is explicitly not planned (Next.js template, Web UI, plugins).
   - Delete `docs/version_overview/`, `docs/handoff/`, `docs/temp/`, and `docs/catalog-candidates.md`.
   - Condense `docs/requirements.md` to the v1.0 product (current FRs, NFRs, out of scope), with the old file moved to `docs/archive/`.
   - Rewrite `docs/cli-spec.md` and the module table in `docs/architecture.md` for the new surface.
   - In `CONTEXT.md`, remove the retired terms (Category, Default Set's Enhancement wording, Agent Target, Pointer Stub, Skill Link (old meaning), Agent Target Map, Standard-Compliant Agent, Base Provenance, Overlay Currency, Static Screen, Setup Step, Setup Contribution, Ticket, File footprint, Hat, Recorded Capture). Keep the new terms added with ADR-032.
3. **READMEs.** Update `README.md`, `README-pypi.md`, and `README.zh-TW.md` for the changed product facts:
   - the skill is the way in
   - what a project receives
   - requirements: no git for generation, Docker to run, WSL on Windows
   - no `check` / `upgrade`

   Delete the Recorded Capture (`docs/assets/demo.tape`, `demo.gif`), since the interactive screens it shows no longer exist. `README.zh-TW.md` stays a focused overview (AGENTS.md rule).
4. **Release.**
   - The version lives only in `pyproject.toml`. `__version__` comes from `importlib.metadata`.
   - The `release` skill becomes: bump `pyproject.toml` and the skill's pinned version, write the CHANGELOG entry, verify locally, commit, push, wait for CI, tag. There is no version overview.
   - A test asserts the skill pin equals the package version.
5. **Repository `AGENTS.md`.** Rewrite it for the current phase, the three-step process, the trimmed skill list, the new docs layout, and the git rule: one "release vX.Y.Z" from Moofon authorizes that release's full commit, push, and tag sequence, while every other state-changing git action still needs per-action permission.
6. **CI.** `ci.yml` keeps exactly `test`, `vendored-drift`, and `generate-and-verify`. `vendored-bump.yml` and `upstream-bump.yml` stay.
7. **CHANGELOG.** Add a `1.0.0` entry: Removed, Changed, Added, written for users.

## Implementation Decisions

- The old `prompts` package disappears. Flag parsing lives at the `cli` boundary, and Generation Intent stays the pure model `generate` consumes.
- The ADR-031 occupied-target finalize stays. Its link-failure recovery path simplifies because the only link is created in staging.
- The stamp is rendered by overlay code from Generation Intent. Nothing hashes overlay content any more, so the architecture rule about transforms inside `build_overlay_content` only matters for determinism now, and the docs should say so.
- The skill's Must-Ask list, the `choose_when` strings, and the design list remain manifest-driven or script-owned. Nothing about a flow is retyped by hand.
- Prefer deleting code to adapting it. When a module's only callers were lifecycle commands, prompts, or Agent Targets, delete the module and its tests rather than leaving unused seams.

## Testing Decisions

- The existing seams stay the test seams: the CLI parser (`build_parser` / `build_answers`), `generate()` into `tmp_path` with the fetch stubbed, overlay rendering, and the Generation Skill contract test that parses every example command through the real parser. Unit tests: no network, nothing outside `tmp_path`.
- New tests:
  - every removed flag and command exits 2 with the reinstall message
  - `init` with no flags produces the Default Set and asks nothing (no TTY interaction possible)
  - `--with` rejects unknown ids and lists valid ones
  - the tarball extractor rejects path traversal and strips the top directory (fixture tarballs built in `tmp_path`)
  - `PROJECT_NAME` is rewritten, and a missing key is exit 5
  - the generated tree has `.claude/skills` as a relative symlink to `../.agents/skills` and no `.mcp.json`
  - the stamp v6 shape is exact
  - the skill pin equals the package version
  - the generated `AGENTS.md` contains the three FR-60(6) items and an empty Project context heading
- Network-marked tests (`-m network`) cover a real tarball fetch at the pin. `generate-and-verify` covers the real Docker run.
- Expect the suite to shrink substantially. Deleted features take their tests with them, and that is the point.

## Implementation order

Each step ends with `uv run pytest` and `uv run ruff check .` green and is one Conventional Commit on `v1.0-simplify`, made by the implementer without asking (Moofon's standing instruction, 2026-12-01). The implementer never pushes or touches `main`; the reviewing session merges and pushes after review (see the v1.0 block in `AGENTS.md`).

1. **FR-56** — remove `check` / `upgrade` and the lifecycle machinery; stamp v6. `refactor!: remove check and upgrade commands`
2. **FR-55 + FR-58** — non-interactive CLI, `--with`, removed-flag errors, flat catalog, Token Optimize removal. `feat!: non-interactive CLI with a flat --with catalog`
3. **FR-57** — Agent Targets removed; one committed Claude link; Windows job removed. `feat!: one committed .claude/skills link replaces Agent Targets`
4. **FR-59** — tarball fetch, new pin, `.env` model, content rewrite, CI verify. Also run `uv run pytest -m network` and one real generation plus Docker start locally. `feat!: fetch upstream as a tarball at 77e550a`
5. **FR-60** — skill package, update mode, `setup-project` removal, `AGENTS.md` fixed part. `feat: the dev-ready skill sets up the project it generates`
6. **FR-61** — repository process, docs, READMEs, release, CI trim, CHANGELOG. `docs!: simplify the repository for v1.0`

A hard bug means stop and report. Do not grind and do not relax a guard to get green.

## Out of Scope

- Any migration path for projects generated by v0.x.
- A Next.js or any second template; a Web UI; plugin manifests.
- Issue #11 (`pc-init`). It is recorded in the roadmap and not implemented here.
- Changing the content of any vendored skill (FR-16).
- Publishing the release. That is a separate `release` run after review.

## Review checklist (for the reviewing session)

- [ ] `dev-ready --help` shows only `init`, `--dir`, `--flow`, `--with`, `--yes`; every removed flag and command exits 2 with the reinstall message.
- [ ] Runtime dependencies are `rich` only; `copier` and `questionary` are gone from `pyproject.toml` and `uv.lock`.
- [ ] Network access exists only in `fetch/`; extraction uses `filter="data"`.
- [ ] A generated project contains `AGENTS.md`, `CLAUDE.md`, `.agents/skills/`, the `.claude/skills` relative symlink, and `.dev-ready.json` v6, and does not contain `.mcp.json`, `setup-project`, a dev-ready `.gitignore`, or generated secrets.
- [ ] `PROJECT_NAME` is set; removing that key upstream would fail generation with exit 5.
- [ ] Generated `README.md`, `AGENTS.md`, and the report describe the new topology (prestart, port 8000, Mailpit, deployment docs) and agree with `check_stack_facts.py`.
- [ ] The skill pins `uvx dev-ready==<pyproject version>`; `choose_when` is quoted verbatim; update mode never touches app code, `.env`, or Project context.
- [ ] CI has exactly three jobs in `ci.yml`; `generate-and-verify` runs prestart before polling health.
- [ ] Repo `.agents/skills/` has the eight kept skills, no `openai.yaml`; `.claude/skills` is a symlink.
- [ ] Docs match ADR-032: archive moves, `roadmap.md`, condensed `requirements.md`, rewritten `cli-spec.md`, architecture index links resolve (`tests/unit/test_adr_index.py`).
- [ ] No vendored file changed bytes (`vendored-drift` green).
