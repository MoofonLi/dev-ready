# ADR-032: v1.0 — one entry point, no lifecycle commands, and a Copier-free upstream

- Status: **Accepted** (2026-12-01, CEO Moofon), from the `grill-with-docs` session of 2026-12-01. Targets v1.0.0; governs FR-55 through FR-61. Spec: [docs/specs/v1.0/fr-55-fr-61-simplify-and-migrate.md](../specs/v1.0/fr-55-fr-61-simplify-and-migrate.md).
- Amended by [ADR-042](adr-042-local-secrets-and-test-only-route.md) (v1.7.3): a new project no longer tracks `.env`; Git ignores it and tracks `.env.example`.
- Supersedes in full: ADR-004 (interactive prompts), ADR-005 (Copier), ADR-014 (overlay lifecycle state), ADR-017 (Category-first selection), ADR-019 (Agent Target Map), ADR-026 (`setup-project` as infrastructure), ADR-028 (per-skill Skill Links). ADR-027 was withdrawn earlier the same day.
- Amends: ADR-003 (runtime dependencies), ADR-015 (only its Canonical Content half survives), ADR-016 (the Generation Skill's conversation language), ADR-018 (the Default Set is the default Engineering Flow and nothing else), ADR-021 (process and git authority), ADR-024 (Flow Selection Criteria render in the skill and README only), ADR-031 (no interactive name prompt).
- Unchanged and binding: ADR-001, ADR-002, ADR-006, ADR-008, ADR-009, ADR-010, ADR-022, ADR-023, ADR-029, ADR-030.

## Context

Three facts arrived together.

1. **Upstream removed Copier.** `fastapi/full-stack-fastapi-template` deleted `copier.yml` in #2430 and moved to a tracked `.env` with local-only defaults, a single `DATABASE_URL`, Mailpit for local mail, a React frontend built into the backend and served by FastAPI, and an explicit `scripts/prestart.sh` before first start. Copier can still copy that tree but applies no answers, so names and secrets silently stop working. The 2026-10-21 boundary in `docs/pin-maintenance.md` deferred the migration; PR #15 failed CI on exactly that boundary.
2. **The surface outgrew its users.** v0.1–v0.13 built an interactive CLI, two lifecycle commands with an inventory-hash stamp, 57 Agent Targets with Windows junctions, five Categories with per-Category flags, three Token Optimize items, and plugin manifests for two ecosystems. The repository has one attributable external user. About 3,500 of the package's 7,700 source lines, and three of six CI jobs, exist for capabilities nobody was measured using.
3. **The maintainer's own agents are now Claude Code and Antigravity.** Antigravity reads project skills from `.agents/skills/` (confirmed against its documentation, 2026-12-01). Claude Code reads only `.claude/skills/`, and was verified on 2026-12-01 (v2.1.245) to discover skills through a directory-level symlink `.claude/skills -> ../.agents/skills`.

## Decision

**dev-ready 1.0 is a skill that drives a small, non-interactive CLI, producing a project that belongs to the user from the moment it is generated.**

- **One entry point.** The Generation Skill (`skills/dev-ready/`) is how people use dev-ready. The CLI keeps only the flags the skill calls; every interactive prompt and Static Screen is deleted, and `questionary` leaves the dependencies. Running `dev-ready init` without flags generates the default selection without asking anything.
- **The skill is a package.** It is a short `SKILL.md` plus `references/` files, installed whole by `npx skills add`. It interviews in the user's own language, checks the environment, composes one pinned `uvx dev-ready==X.Y.Z init …` command, and after generation does what `setup-project` used to do inside the project. That covers the superuser change before first start, the selected flow's own setup step, and an optional `git init` with a first commit. It also writes a `## Project context` section into the generated `AGENTS.md`. The skill always pins the CLI version it was written for, because 1.0 removes flags that older skills call.
- **`AGENTS.md` has two layers.** The CLI renders a fixed, test-guarded part covering the stack, commands, Flow Chain, a *Changing configuration* section, the rule that a configuration change must also update Project context, and a provenance line. The skill writes Project context from the interview. Project context never holds a secret value.
- **No lifecycle commands.** `check` and `upgrade` are deleted, along with stamp parsing, inventory hashes, and the ADR-014 rules. `.dev-ready.json` becomes a small write-only record (stamp version 6). The CLI never reads it. The skill's **update mode** does: it regenerates into a temporary directory at the recorded selection and replaces `.agents/skills/` entries the user has not modified, using git history in place of inventory hashes. A modified entry is shown as a diff and the user decides.
- **One link, committed.** Every generated project carries real skills under `.agents/skills/` and one relative symlink `.claude/skills -> ../.agents/skills`, committed to git. No per-skill links, no junctions, no nested `.gitignore`, and no `--agents`. `AGENTS.md` and `CLAUDE.md` (`@AGENTS.md`) are always written. macOS and Linux are supported, and Windows is supported through WSL. A filesystem that cannot hold the symlink fails verification with exit 5.
- **A flat catalog.** Categories and per-Category flags are deleted. One `--with` flag takes item ids. `caveman`, `i-have-adhd`, and `code-memory` (and therefore `.mcp.json`) are removed. All three Engineering Flows stay, selected by `--flow` with `mattpocock` as the default.
- **Copier-free fetch.** `fetch/` downloads the pinned commit's tarball and extracts it safely. dev-ready then applies `exclude` and `prune` itself and sets `PROJECT_NAME` in `.env`. A key dev-ready expects to rewrite and cannot find is a verification failure, never a silent no-op. dev-ready follows upstream's `.env` model: tracked, local defaults, no generated secrets, no dev-ready-owned `.gitignore`. Upstream's own config refuses `changethis` outside development.
- **No plugins.** Distribution is `npx skills add MoofonLi/dev-ready --skill dev-ready`, which asks which agents to install into.
- **Roadmap.** The Next.js second template (FR-27) and the "three external users" v1.0 gate are dropped. This simplification plus the upstream migration *is* v1.0.
- **Process.** This repository develops with `grill-with-docs → to-spec → implement`. Tickets are optional, for work large enough to split. Version plans, version overviews, and handoff folders are retired. The release version lives only in `pyproject.toml`. A single "release vX.Y.Z" from Moofon authorizes that release's whole commit, push, and tag sequence. All other state-changing git still needs per-action permission.

## Considered options

- **Keep the `upgrade` command, narrowed to skills.** Rejected for an LLM-driven update mode. Git already records whether a user edited a file, so the inventory hashes, ADR-014 rules, and stamp migrations that made `upgrade` the largest module are unnecessary, and a person-in-the-loop diff is the right interface for a modified skill.
- **Per-skill links with a nested `.gitignore` (ADR-028).** Rejected. The links are machine-local, so a clone needs `upgrade` to work, which no longer exists. One committed directory link works on clone.
- **Real copies in both `.agents/skills/` and `.claude/skills/`.** Rejected. Two copies diverge as soon as either is edited.
- **Keep dev-ready's random secrets and owned `.gitignore` (FR-38).** Rejected. It now contradicts upstream's documented `.env` model, and upstream's own guard rejects the placeholders anywhere but development.
- **Localized copies of the skill.** Rejected. The skill is read by a model that already converses in the user's language. One English instruction to do so is enough, and the communication language is recorded in Project context.
- **Install flows with `npx skills add` at generation time instead of vendoring them.** Not pursued. Updates would come for free, but ADR-002's pin-only rule and the provenance guarantees of ADR-008 and ADR-009 would need reopening, and generation would need Node.
- **Plugin manifests and directory submission.** Withdrawn. Review of a plugin from an unknown publisher was judged not worth pursuing at this stage.

## Consequences

- Projects generated by earlier versions get no automated path to 1.0. Their `.dev-ready.json` is v3–v5 and the update mode does not read it. Accepted: one external user, and those projects remain fully functional.
- Old installed copies of the Generation Skill call `uvx dev-ready` unpinned with flags 1.0 removes. Every removed flag and command exits 2 with a message telling the user to reinstall the skill.
- Generated `.env` files are committed by default. This is upstream's intent: local defaults only, with deployment secrets kept elsewhere. The *Changing configuration* section says so.
- Windows users without WSL lose native support. A Windows filesystem that refuses the symlink fails at verification rather than producing a project Claude cannot read.
- The runtime dependency set falls to `rich`.
