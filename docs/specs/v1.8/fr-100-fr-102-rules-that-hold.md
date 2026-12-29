# FR-100 to FR-102 — v1.8.0: Rules that hold while the project grows

Status: **Draft**, under review by Gemini. Moofon approved the direction and this order of work (2026-12-29).

## Problem Statement

Agents copy what is already in the project and take the shortest way. A generated project starts clean, but three things let it decay as it grows:

1. **The rules only run on the builder's computer.** The guard runs in agent hooks and in `/verify`, and both look at uncommitted changes. What was committed without them is never checked again. GitHub runs tests, but no guard. Without the optional `prek`, it also runs no lint and no type check.
2. **Nothing says where a new feature goes.** All tables share `backend/app/models.py`, all queries share `backend/app/crud.py`, and any file may import any other. With fifty features that is one tangle.
3. **Comments spread bad patterns.** An agent explains a workaround in a comment, and the next agent copies the workaround together with its excuse. Nothing checks comments.

Source of the idea: Lauren Tan's talk "All Code Is Slop (Except Mine)", her posts, and `pstack` (MIT). Her order is: structure first, then types and lint, then tests, prose last. No text or code of hers is copied.

## Solution

| | What | Where it holds |
| --- | --- | --- |
| FR-100 | The guard, lint, and type checks also run on GitHub, on every push and pull request | GitHub, `/verify` |
| FR-101 | Each new feature has its own folder, a small public side, and no oversized files | agent hooks, `/verify`, GitHub |
| FR-102 | New comments must carry a reason that the code cannot show | agent hooks, `/verify`, GitHub |

## Shared base (one commit, before the three parts)

- `project-rules.json` gains a block that switches the new checks on:
  `"built_in": {"comments": true, "structure": true, "max_file_lines": 400}`. `schema_version` stays 1. **A missing block, key, or a value of the wrong type means off**, so an existing project does not change behaviour when only `guard.py` is refreshed.
- `guard.py`: `load_settings()` reads that block. `Written` gains `before`, the text of the file before the change (empty for a new file), filled for every kind of write and for `--check`. `findings_for` calls `comment_findings(item, settings)` and `structure_findings(item, settings)`, which return nothing yet.
- Every finding names the file, the rule, and what to do instead. The error message is the documentation: `AGENTS.md` gets at most one line per part and stays within 75 lines.

## FR-100: The same rules on GitHub

1. **`guard.py --check --base <ref>`** judges everything that changed between the merge base of `<ref>` and the working tree, including untracked files. Without `--base` nothing changes. A renamed file counts only its changed lines, and a line that the same change removes elsewhere counts as moved, not new.
2. **In this mode a problem is never a pass.** Git failing, an unknown ref, a missing or invalid `project-rules.json`, a timeout, or an internal error exits `2` with one plain sentence. Hooks keep failing open, as today.
3. **`--base auto`**, used by the `guard_rules` layer of `/verify`: the merge base with the remote's default branch when on another branch; otherwise the last pushed commit of this branch; otherwise the newest commit that added `.agents/hooks/guard.py`. It prints which one it used. So committed but unpushed work is checked too.
4. **New workflow `.github/workflows/code-rules.yml`**, in every project, on pushes to `main` and `master` and on pull requests, with `contents: read` and no secrets:
   - job `guard`: full history, then `guard.py --check --base` with the pull request's base or the push's previous commit. When that is absent or unknown (first push, forced push), the newest commit that added `guard.py`.
   - job `lint`: `backend/scripts/lint.sh` (mypy, ty, ruff), and for the frontend `biome check` without writing and `tsc -p tsconfig.build.json`.
   - The optional tools the project chose keep their place in `/verify`; they do not run here.
5. **Action versions come from upstream's own workflows** at generation time, so the monthly and weekly updates keep them current, and `actions.lock` gets the matching entry if it is enforced. An action that upstream no longer uses stops generation with exit `5`.
6. **Honest wording**: GitHub shows a red cross. It stops a merge only when the owner turns on branch protection. `/deploy` looks at the latest `code-rules` result for the commit it is about to deploy and says so when it is red or missing; it does not deploy over a red one without consent.

## FR-101: A place for every feature

1. **Backend**: a new feature lives in `backend/app/features/<name>/` with `models.py` (tables and schemas), `service.py` (queries and rules), and `routes.py`. Its tests live in `backend/tests/features/<name>/`. Its router is included in `backend/app/api/main.py`.
2. **Frontend**: upstream's habit becomes the rule: one folder per feature, `frontend/src/components/<Name>/`. Pages in `frontend/src/routes/` stay thin.
3. **Upstream's own files stay where they are.** Users, login, and the sample items are not moved. Existing classes and functions may be changed.
4. **What the guard stops**, for new code only:

   | Rule | Message says |
   | --- | --- |
   | a new table class in `backend/app/models.py`, a new function in `backend/app/crud.py`, or a new file in `backend/app/api/routes/` | put it in `backend/app/features/<name>/` |
   | a feature importing another feature's `routes` or internal files | use its `service` or `models` |
   | anything outside `features/` importing a feature, except `backend/app/api/main.py`, `backend/app/alembic/`, and tests | let the feature call the core, not the other way round |
   | a component folder importing from another feature's component folder | share it through `components/Common/`; `ui`, `Common`, `motion`, and single files directly in `components/` are shared |
   | a source file that passes `max_file_lines` and grew in this change | split it by feature or by job |

   The size rule covers `backend/app/` and `frontend/src/`, without tests, migrations, generated files, `components/ui/`, and `components/motion/`.
5. **Tables cannot be forgotten.** dev-ready adds `backend/app/features/__init__.py`, which imports every feature's `models`, and one line in `backend/app/alembic/env.py` that imports `app.features`. Without it, a forgotten import means that no migration is written and `alembic check` still passes. This is the third exact edit to application source under ADR-022: the default harms the owner, no configuration can change it, and it is one line.
6. `docs/architecture.md` starts with these boundaries filled in, instead of an empty table.

## FR-102: Comments need a reason

1. **Scope**: new comments in `backend/app/**/*.py` and `frontend/src/**/*.{ts,tsx}`, without migrations, generated files, `components/ui/`, and `components/motion/`. Tests are left alone.
2. **Allowed**: a comment that starts with `why:` and gives a reason outside this code (a legal rule, a security reason, a fault in somebody else's software); a comment with a link; instructions to tools (`# type: ignore[code]`, `# noqa: X`, `# pragma:`, `@ts-expect-error` with a reason, `/// <reference`, `external-sync:`); licence headers; and Python docstrings, because FastAPI shows them in the API documentation.
3. **Stopped**: everything else, such as retelling the code, section banners, switched-off code, `TODO`, and history ("changed because the owner asked"). The message says: use a better name, a test, or delete it; and when a comment excuses a workaround, fix the cause.
4. **Existing comments are not touched.** Changing a line keeps the comment it already had. A moved comment is not new.
5. **False alarms are worse than misses here**, because a hook blocks the write. `#` and `//` inside strings, templates, web addresses, and JSX text never count. When the text cannot be read with certainty, the check says nothing.

## Existing projects

Update Mode refreshes `guard.py` and `/verify` as before. In one question it offers the GitHub workflow and the comment rule, and adds them only after a yes. It never switches on `structure`: an existing project has its own layout. It moves no code.

## Testing Decisions

- Offline tests at the public seams: the hook called with real payloads of all four agents, `--check` with and without `--base` in real temporary Git repositories, the generated tree, and the exact upstream edits.
- Each rule has a test with a real mistake it must stop and a test with allowed code it must leave alone.
- **A freshly generated project passes its own rules**: the network tests run `guard.py --check --base` over every upstream file as if it were new for FR-101's import rules, and list the exceptions.
- CI of this repository, which already generates and starts a project, also adds a small feature by the rules, runs its migration, and runs the new workflow's commands.
- The published guard exam (`docs/benchmarks/guard`) must not get worse. No comparison of AI sessions is run.

## Out of Scope

A map of features, a shorter `AGENTS.md`, and the "fix the cause" rule (planned next); moving upstream's code; cycles between features; checking comments in tests; branch protection set by dev-ready; formal verification; and automatic merging.

## Steps

1. Gemini reviews this spec; the shared base is committed.
2. Three worktrees, one per part, built test-first by Opus 5.6 at medium effort.
3. Merge, then ADR-043, the four READMEs, `CONTEXT.md`, the documents, Update Mode, and the changelog.
4. Gemini reviews the finished work; findings are fixed and checked again; release v1.8.0.
