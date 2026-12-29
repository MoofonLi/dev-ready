# FR-100 to FR-102 — v1.8.0: Rules that hold while the project grows

Status: **Accepted** (2026-12-29). Moofon approved the direction, the three parts, and this order of work. Gemini reviewed the draft; its findings are worked in below.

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
- `guard.py`: `load_settings()` reads that block. `Written` holds the whole file `before` and `after` the change, the lines it `added`, and the lines the same change `removed` anywhere. This is true for every kind of write: single and multiple edits of one file are judged together, and a Codex patch is applied to the file on disk. When a patch cannot be applied with certainty, `after` is `None`, and checks that need the whole file say nothing.
- `findings_for` calls `structure_findings` and `comment_findings`, which return nothing yet.
- `AGENTS.md` is already 75 lines long for `mattpocock`, its limit. The base frees the room and writes the few lines for all three parts, so that no part edits that file.
- Every finding names the file, the rule, and what to do instead. The error message is the documentation.

## FR-100: The same rules on GitHub

1. **`guard.py --check --base <ref>`** judges everything that changed between the merge base of `<ref>` and the working tree, including untracked files. Without `--base` nothing changes. A renamed file counts only its changed lines, and a line that the same change removes elsewhere counts as moved, not new.
2. **In this mode nothing unchecked looks like a pass.** Git failing, an unknown ref, a shallow clone, an invalid `project-rules.json`, a timeout, or an internal error exits `2` with one plain sentence. When there is nothing to compare with, because the base is the only commit, it exits `3` and says so. Hooks keep failing open, as today.
3. **`--base auto`**, used by the `guard_rules` layer of `/verify`, takes the first that exists and prints it:
   - on another branch than the default one: the merge base with `origin/HEAD`, else `origin/main`, else `origin/master`;
   - on the default branch: its last pushed state;
   - without a remote: the newest first-parent commit that changed `.agents/hooks/guard.py`.

   So committed but unpushed work is checked too, and an update of the guard does not judge what was committed before it.
4. **New workflow `.github/workflows/code-rules.yml`**, in every project, on pushes to `main` and `master` and on pull requests, with `contents: read` and no secrets:
   - job `guard`: full history, then `guard.py --check --base`. A pull request is compared with the first parent of GitHub's merge commit, so newer work on `main` is not blamed on it. A push is compared with the branch's previous commit; when that is absent or unknown (first push, forced push), with the fallback for a project without a remote. Exit `3` shows as a notice, not as a pass without a word.
   - job `lint`: `uv run bash scripts/lint.sh` (mypy, ty, ruff) in `backend/`, and for the frontend `biome check` without writing and `tsc -p tsconfig.build.json`.
   - The optional tools the project chose keep their place in `/verify`; they do not run here.
5. **Action versions are copied from upstream's own workflows** at generation time, so the weekly update keeps them current. An action that upstream no longer uses stops generation with exit `5`. `actions.lock` stays untouched: GitHub enforces it only for workflows that it lists.
6. **Honest wording**: GitHub shows a red cross. It stops a merge only when the owner turns on branch protection. `/deploy` looks at the latest `code-rules` result for the commit it is about to deploy and says so when it is red or missing; it does not deploy over a red one without consent.
7. **Tables in feature folders are seen**: `pending_table_edits()` in `verify_app.py` and the same check in `/deploy` also look at `backend/app/features/*/models.py`.

## FR-101: A place for every feature

1. **Backend**: a new feature lives in `backend/app/features/<name>/` with `models.py` (tables and schemas), `service.py` (queries and rules), and `routes.py`. Its tests live in `backend/tests/features/<name>/`. Its router is included in `backend/app/api/main.py`.
2. **Frontend**: upstream's habit becomes the rule: one folder per feature, `frontend/src/components/<Name>/`. Pages in `frontend/src/routes/` stay thin.
3. **Upstream's own files stay where they are.** Users, login, and the sample items are not moved. Existing classes and functions may be changed.
4. **What the guard stops**, for new code only:

   | Stopped | Message says |
   | --- | --- |
   | a new class with `table=True` in `backend/app/models.py`, a new function in `backend/app/crud.py`, or a new file in `backend/app/api/routes/` | put it in `backend/app/features/<name>/` |
   | a feature importing another feature's `routes` or internal files | use its `service` or `models` |
   | the core (`backend/app/core/`, `models.py`, `crud.py`, `utils.py`) importing a feature | let the feature or a route call the core, not the other way round |
   | a file in `backend/app/api/` importing more than a feature's `service`, `models`, or (in `main.py`) `routes` | use its `service` |
   | a component folder importing from another feature's component folder | share it through `components/Common/`; `ui`, `Common`, `motion`, and single files directly in `components/` are shared; relative paths count as well |
   | a source file that passes `max_file_lines` and grew in this change | split it by feature or by job |

   The size rule covers `backend/app/` and `frontend/src/`, without tests, migrations, generated files, `components/ui/`, and `components/motion/`.
5. **Tables cannot be forgotten.** dev-ready adds `backend/app/features/__init__.py` with one function, `load_feature_models()`, and `backend/app/alembic/env.py` calls it. Importing one feature never loads the others. Without this, a forgotten import means that no migration is written and `alembic check` still passes. This is the third exact edit to application source under ADR-022: the default harms the owner, no configuration can change it, and it is one exact place. A small backend test, `backend/tests/features/test_load_models.py`, covers it.
6. **How features connect**, stated in `docs/architecture.md` and in the message of the matching rule:
   - A link points one way, from the newer feature to the older one, by foreign key. No `back_populates` across features: on Python 3.14 a two-way link between two files fails either at start or in the linter.
   - Every foreign key to `user.id` states its `ondelete`: `CASCADE` for data that belongs to the person, `RESTRICT` or `SET NULL` for records that must stay, such as payments. A route in `backend/app/api/` may call a feature's `service` first, for example when a user is deleted.
   - A feature's tests remove their own rows, because upstream's shared fixture deletes every user at the end.
7. `docs/architecture.md` starts with these boundaries filled in, instead of an empty table.

## FR-102: Comments need a reason

1. **Scope**: new comments in `backend/app/**/*.py` and `frontend/src/**/*.{ts,tsx}`, without migrations, generated files, `components/ui/`, and `components/motion/`. Tests are left alone.
2. **Allowed**: a comment that starts with `why:` and gives a reason outside this code (a legal rule, a security reason, a fault in somebody else's software); a comment with a link; instructions to tools (`# type: ignore[code]`, `# ty: ignore[code]`, `# noqa`, `# ruff: noqa: X`, `# fmt:`, `# pragma:`, `@ts-expect-error` with a reason, `/// <reference`, `external-sync:`); licence headers; Python docstrings, because FastAPI shows them in the API documentation; and JSDoc.
3. **Stopped**: everything else, such as retelling the code, section banners, switched-off code, `TODO`, and history ("changed because the owner asked"). The message says: use a better name, a test, or delete it; and when a comment excuses a workaround, fix the cause.
4. **Existing comments are not touched.** Changing a line keeps the comment it already had. A moved comment is not new.
5. **False alarms are worse than misses here**, because a hook blocks the write. Python comments are read with the standard `tokenize` module. In TypeScript only a comment that fills its own line counts (`//`, `/*`, or `{/*`), never one behind code, and never inside a template string. When the text cannot be read with certainty, the check says nothing.
6. **Its limit**: an agent can write `why:` before an empty reason. The word makes such comments easy to find, and `/second-review` looks at them. Gemini advised leaving this part out for that reason; Moofon asked for it, so it stays in this narrow form.

## Existing projects

Update Mode refreshes `guard.py` and `/verify` as before. In one question it offers the GitHub workflow and the comment rule, and adds them only after a yes. It never switches on `structure` or `max_file_lines`: an existing project has its own layout. It moves no code.

## Testing Decisions

- Offline tests at the public seams: the hook called with real payloads of all four agents, `--check` with and without `--base` in real temporary Git repositories, the generated tree, and the exact upstream edits.
- Each rule has a test with a real mistake it must stop and a test with allowed code it must leave alone.
- **A freshly generated project passes its own rules**: the import rules find nothing in upstream's files even when all of them count as new.
- CI of this repository, which already generates and starts a project, also adds two small linked features by the rules, writes and runs their migration, deletes a user who has rows in them, and runs the new workflow's commands.
- The published guard exam (`docs/benchmarks/guard`) must not get worse. Result: the held-out exam is unchanged (35 of 40 caught, 39 of 40 left alone). On the known list, two harmless examples are now stopped on purpose, because they are comments that only retell the code (FR-102). No comparison of AI sessions is run.

## Out of Scope

A map of features, a shorter `AGENTS.md`, and the "fix the cause" rule (planned next); moving upstream's code; cycles between features; checking comments in tests; branch protection set by dev-ready; formal verification; and automatic merging.

## Steps

1. Gemini reviews this spec; the shared base is committed.
2. Three worktrees, one per part, built test-first by Opus 5.6 at medium effort.
3. Merge, then ADR-043, the four READMEs, `CONTEXT.md`, the documents, Update Mode, and the changelog.
4. Gemini reviews the finished work; findings are fixed and checked again; release v1.8.0.
