# AGENTS.md — dev-ready

Rules for all AI agents working in this repository (`CLAUDE.md` imports this file via `@AGENTS.md`).

## What this project is

dev-ready is an Agent Skill (`skills/dev-ready/`, installed via `npx skills add MoofonLi/dev-ready --skill dev-ready`) paired with a non-interactive Python CLI (`uvx dev-ready`) that scaffolds FastAPI + React + PostgreSQL + Docker Compose projects from a manifest-pinned `fastapi/full-stack-fastapi-template` tarball, layers on a selected Engineering Flow (`mattpocock`, `superpowers`, or `addyosmani`) and optional `--with` enhancements, and sets up the project for AI-assisted development.

Current phase: **v1.6 accepted, ready to implement** (governed by [ADR-039](docs/decisions/adr-039-start-guide-browser-tool-and-secret-scan.md) and [docs/specs/v1.6/fr-81-fr-87-start-guide-browser-tool-and-secret-scan.md](docs/specs/v1.6/fr-81-fr-87-start-guide-browser-tool-and-secret-scan.md)). v1.5.0 is released.

### v1.6 handoff note

Moofon does not read code. Report progress to him in plain Traditional Chinese.

- **Implementing (triggered by `"實作 v1.6"`):**
  - Read [ADR-039](docs/decisions/adr-039-start-guide-browser-tool-and-secret-scan.md) and [docs/specs/v1.6/fr-81-fr-87-start-guide-browser-tool-and-secret-scan.md](docs/specs/v1.6/fr-81-fr-87-start-guide-browser-tool-and-secret-scan.md) first.
  - Start only when the spec's Status line reads **Accepted**. If it does not, stop and tell Moofon.
  - Create branch `v1.6` from `main`, then follow the spec's Implementation order.
  - Commit each step on `v1.6` without asking. Never push and never touch `main`.
  - Two checks need Moofon's Mac (the Session Launch in FR-82.6 and the Browser Tool's reach in FR-84.2). Tell him in one plain sentence exactly what to click or look at, wait for his answer, and ship the spec's fallback if the check fails.
  - When done, tell Moofon to open a new agent session and say `"審查 v1.6"`.
- **Reviewing (new agent session, triggered by `"審查 v1.6"`):**
  - Run `code-review` on `v1.6` against the commit that added the accepted spec, checking the Spec axis against the spec and ADR-039.
  - Tick every item of the spec's Review checklist.
  - Fix and commit any issues, merge `v1.6` into `main`, push, and watch CI until it is green. Close PR #20 as superseded by the v1.6 base-template bump.
  - Then ask Moofon once whether to publish `v1.6.0`. If yes, run the `release` skill.

## Read before writing code

1. `docs/requirements.md` — v1.0 / v1.1 product contract and out-of-scope boundaries
2. `docs/architecture.md` — system overview, ADR index, module boundaries, dependency rules
3. `docs/decisions/` — active ADRs (superseded ADRs are archived under `docs/decisions/archive/`)
4. `docs/cli-spec.md` — CLI synopsis, removed-flag behavior, and exit codes (`0`–`5`)
5. `docs/roadmap.md` and `CONTEXT.md` — roadmap boundaries and domain glossary

## Commands

- `uv sync --dev` — install dependencies (`rich` is the sole runtime dependency)
- `uv run dev-ready init my-app` — run CLI locally
- `uv run pytest` — offline unit test suite
- `uv run pytest -m network` — real network tarball fetch & generation tests
- `uv run ruff check .` — lint

## Hard rules

- Never fetch upstream `latest` at generation time; pins live in `src/dev_ready/manifest.json` only (ADR-002).
- Network calls inside `src/dev_ready/` exist **only** in `src/dev_ready/fetch/`.
- Generation into an absent or empty destination commits via one same-filesystem atomic rename and leaves no partial directory on failure. Generation into an Occupied Target (ADR-031) commits via bounded atomic per-entry moves with best-effort restoration — failure leaves only reported whole entries, never a half-written file — and never touches, moves, or removes content that existed first. State both parts wherever the guarantee is claimed.
- Never modify byte-identical vendored third-party snapshots under `src/dev_ready/templates/` by hand (FR-16; enforced by `scripts/sync_vendored.py --check`).
- Unit tests: no network access, no filesystem writes outside `tmp_path`.
- Package version lives only in `pyproject.toml` (`src/dev_ready/__init__.py` reads `importlib.metadata.version("dev-ready")`), and every `uvx dev-ready==X.Y.Z` pin in `skills/dev-ready/` and the `version` in the four plugin manifests (`plugin.json`, `.claude-plugin/plugin.json`, `.codex-plugin/plugin.json`, `.antigravity-plugin/plugin.json`) must match it (ADR-036).
- Conventional Commits on all commits.
- English everywhere dev-ready authors, emits, or generates — CLI output, generated content, source, tests, and internal `docs/` (ADR-016, ADR-032, ADR-033). The Generation Skill converses in the user's own language at runtime. The root README translations (`README.fr.md`, `README.zh-CN.md`, `README.zh-TW.md`) and the per-flow Flow Guide translations (`docs/flows/<flow-id>/README.{fr,zh-CN,zh-TW}.md`) are the only non-English authored files in this repository.
- Any change to an English README (`README.md`) or English Flow Guide (`docs/flows/<flow-id>/README.md` / `src/dev_ready/templates/flows/<flow-id>/readme.md`) must update its three translations (`.fr.md`, `.zh-CN.md`, `.zh-TW.md`) in the same commit (ADR-033).

## How this repo is developed (ADR-021, amended by ADR-032)

Development runs a three-step **Spec Loop**:

```text
grill-with-docs  →  to-spec  →  implement
  (interrogate)     (decide)   (TDD + review)
```

1. **`grill-with-docs`** — interrogate scope against `docs/requirements.md`, `docs/roadmap.md`, and `docs/decisions/`. Durable terms go to `CONTEXT.md`; architectural trade-offs go to `docs/decisions/`.
2. **`to-spec`** — write a durable, committed spec at `docs/specs/<version>/fr-NN-<slug>.md` (including an optional inline step/ticket list when the work is large). Moofon accepts the spec before implementation starts.
3. **`implement`** — build test-first (`tdd`) at public seams, verify (`uv sync --dev`, `uv run pytest`, `uv run ruff check .`), and finish with a two-axis `code-review` pass (Standards + Spec).

## Git authority (ADR-032)

- **Standard work**: Never run state-changing git (`commit`, `push`, `branch`, `merge`, `reset`, `tag`) without Moofon's explicit permission for that specific action, asked at the moment it is due (unless an active in-repo handoff note above explicitly delegates commits for that branch). Read-only git (`status`, `diff`, `log`) is always allowed.
- **Releases**: A single `"release vX.Y.Z"` instruction from Moofon authorizes that release's entire commit, push, and tag sequence in `.agents/skills/release/SKILL.md`.

## Process skills

Process skills live in `.agents/skills/` with `.claude/skills -> ../.agents/skills` symlinked for Claude Code discovery:

- Spec Loop: `grill-with-docs` (`grilling` + `domain-modeling`) → `to-spec` → `implement` (`tdd` + `code-review`)
- Release: `release`
