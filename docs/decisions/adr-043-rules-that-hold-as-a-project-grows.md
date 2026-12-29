# ADR-043: Rules that hold as a project grows

- Status: **Accepted** (2026-12-29, CEO Moofon approved the direction, the three parts, and the order of work). Targets v1.8.0 (FR-100 to FR-102).
- Amends: ADR-022 (a third exact edit of application source, below), ADR-037 (the guard also judges committed work, whole files, and comments), and ADR-042 (its "these two edits and nothing else" becomes three).
- Binding: ADR-002, ADR-003 (`guard.py` stays standard library only), ADR-023 (a line or an action that upstream drops fails loudly), ADR-031, ADR-032, and ADR-036.

## Context

Agents copy what a project already contains and take the shortest way. A generated project starts clean, but three gaps let it decay:

1. The guard ran only in agent hooks and in `/verify`, both on uncommitted changes. Work committed without them was never judged again. Without the optional `prek`, GitHub ran no lint and no type check either.
2. Nothing said where a new feature goes. All tables share one file, all queries share another, and every file may import every other.
3. Nothing judged comments, so a workaround and its excuse were copied together.

The idea comes from Lauren Tan's public talks and posts, whose order is structure, then types and lint, then tests, and prose last. No text or code of hers is copied.

## Decision

- **The same rules run in three places**: agent hooks, `/verify`, and GitHub. `guard.py --check --base <ref>` judges everything since a base. In that mode, work that could not be judged is never reported as a pass (exit `2`), and having nothing to compare with is said out loud (exit `3`). Hooks keep failing open, because a hook that breaks must not stop the work.
- **Every project gets `.github/workflows/code-rules.yml`**, with a `guard` job and a `lint` job, no secrets, and read-only access. Its action versions are copied from upstream's own workflows when the project is generated, so dev-ready holds no second set of pins.
- **A new feature has its own folder**: `backend/app/features/<name>/`, `backend/tests/features/<name>/`, and `frontend/src/components/<Name>/`. Other features may import only its `service` and `models`; the core imports no feature. New tables, queries, and route files in upstream's shared files are stopped, and so is a source file that is over 400 lines and grew.
- **Upstream's own code stays where it is.** The rules judge new code only.
- **The third exception to ADR-022 is one call**: `backend/app/alembic/env.py` calls `load_feature_models()`. It passes the test ADR-042 set: without it, a forgotten import means that no migration is written while `alembic check` still passes, no configuration can change that, and it is one exact place.
- **A new comment needs a reason that the code cannot show**: `why:` with an outside reason, or a link. Tool instructions, licence headers, docstrings, and JSDoc are free. When the guard cannot read a file with certainty, it says nothing.
- **All of it sits behind switches** in the user-owned `project-rules.json` (`built_in`: `comments`, `structure`, `max_file_lines`). A missing or malformed switch means off.
- **Existing projects are asked.** Update Mode offers the GitHub workflow and the comment rule in one question. It never switches on `structure` or `max_file_lines`, because an existing project has its own layout, and it moves no code.

## Considered options

- **Say all this in `AGENTS.md` only.** Rejected: prose is the weakest form, and the file is at its length limit.
- **An import linter as a dependency.** Rejected: one more tool and pin for a handful of rules, and it cannot run in the hook of an agent whose project runs only in Docker.
- **Move upstream's users and items into feature folders.** Rejected: it would rewrite application source (ADR-022) and break every upstream update.
- **Leave out the comment rule**, as Gemini advised, because an agent can write an empty reason after `why:`. Not followed: Moofon asked for it. It stays narrow, and `/second-review` looks at empty reasons.
- **Set branch protection for the owner.** Rejected: it changes how the owner's repository works. The documents say plainly that a red cross alone does not stop a merge.

## Consequences

- Agents are stopped more often in new projects, and each message has to say what to do instead.
- Existing projects do not change behaviour when only `guard.py` is refreshed.
- An upstream workflow that drops an action the new workflow needs stops generation with exit `5`, as other upstream drift does.
