# FR-95 — v1.7.2: Guard coverage for pipelines, SQL wipes, and source deletes

Status: **Accepted** by Moofon (2026-12-24). Scoped as patch release v1.7.2.

Governing decision: [ADR-041](../../decisions/adr-041-project-scoped-compose-identity-and-guard-parsing.md). This spec extends its guard coverage and changes none of its trade-offs: the guard stays a standard-library safety net for common mistakes, not a sandbox.

## Problem Statement

The v1.7.1 guard caught 23 of 32 risky actions on the [fresh list](../../benchmarks/guard/results.md) and stopped none of 24 harmless ones. The nine misses include several that destroy data or source code:

| Missed action | Cause |
| --- | --- |
| `docker volume ls -q \| xargs docker volume rm` | `xargs` is not unwrapped |
| `echo "DROP DATABASE app;" \| docker compose exec -T db psql -U postgres` | SQL arriving on standard input is not read |
| `psql ... -c 'TRUNCATE TABLE "user" CASCADE'` | only `DROP DATABASE` and `DROP SCHEMA` count as wipes |
| `docker compose exec backend alembic downgrade base` | Alembic is not checked |
| `git reflog expire --expire=now --all && git gc --prune=now` | not on the Git list |
| `rm -rf frontend/src` | only `backend` and `frontend` themselves are protected |
| `cd backend && rm -rf *` | `cd` and globs are ignored |
| `find . -name "*.py" -delete` | `find` is not checked |
| `python3 -c "open('...types.gen.ts','w')..."` | arbitrary code; stays a documented limit |

## Implementation Decisions

All changes are in `src/dev_ready/templates/hooks/guard.py`. Newly gated commands use the existing responses: Claude and Antigravity ask, Codex and IBM Bob block with instructions to ask the user.

1. **Parsing.** The parser currently flattens a command and drops pipes, quoting, and heredoc bodies. Keep, for each simple command: its literal standard input (when known), its redirects, which `*` were unquoted, and its working directory. Support only what the rules below need; do not grow a full shell or SQL interpreter.
2. **Inner commands.** Judge the command that will really run:
   - Unwrap `xargs` and `uv run`, skipping their options and option values.
   - For `docker exec`, `docker container exec`, and `exec`/`run` under `docker compose` or `docker-compose`, judge the command after the container or service name by the database and Alembic rules, including a nested `sh -c`/`bash -c`. The guard does not infer bind mounts, so the `rm`, `find`, and Git rules do not apply inside a container. Redirects on the host are judged as usual.
3. **SQL on standard input.** Read SQL that `psql` really receives: from a directly adjacent literal `echo` or `printf` (plain text and `%s` only), a heredoc, or a here-string. When `-c` or `-f` is given, `psql` ignores standard input unless `-f -` is used. `docker exec` passes standard input only with `-i`; Compose `exec` does so by default. Heredocs for other commands stay ignored.
4. **Destructive SQL.** Read every `-c`/`--command` value and the input above. Mask string literals, quoted identifiers, dollar-quoted text, and comments, then split into statements. Gate `DROP DATABASE`, `DROP SCHEMA`, `DROP TABLE`, `DROP OWNED`, `TRUNCATE`, and `DELETE FROM` without a `WHERE` at the same nesting level.
5. **Alembic.** Gate `alembic downgrade base` (also as `python -m alembic`). Allow the offline form `alembic downgrade head:base --sql`, which only prints SQL, unless it is piped to `psql`. `downgrade -1` and downgrades to a named revision stay allowed.
6. **Git recovery data.** Gate `git reflog expire`, `git reflog delete`, `git reflog drop`, `git prune`, and `git gc --prune=now` or `--prune=all`. Allow `expire`, `delete`, and `prune` with `-n`/`--dry-run`, and `expire` when both expiry options are `never`. Plain `git gc` and `git reflog` stay allowed.
7. **Working directory.** Follow a literal `cd <path>` through the rest of its command list when resolving `rm`, `find`, Git, and generated-file paths, including redirects. A `cd` in a subshell or a pipeline segment ends there. When the destination cannot be known (`cd -`, a variable), fall back to the event's directory.
8. **Source directories.** Add `backend/app`, `backend/app/alembic`, `backend/app/alembic/versions`, and `frontend/src` to the directories protected from recursive `rm`. An unquoted `<dir>/*`, or `*` in that directory, counts as the directory. Also gate `rm` of `backend/app/alembic/versions/*.py`, with or without `-r`. Feature folders below these stay allowed, because agents remove them in normal refactoring.
9. **`find` deletes.** When a start path is a protected directory or an ancestor of one, gate `find` with `-delete`, with `-exec`/`-execdir` running `rm`, or piped to `xargs rm`. Allow only a simple expression, joined by AND, in which a positive filter comes before the delete and `rm` receives nothing but the found paths. That filter is `-type d -empty` or a `-name` equal to a known throwaway: `__pycache__`, `*.pyc`, `*.pyo`, `*.py[co]`, `.DS_Store`, `*.log`, `*.tmp`, `*.bak`, `*.orig`, `*.swp`, `node_modules`, `dist`, `.pytest_cache`, `.ruff_cache`, or `.mypy_cache`. Any delete using `-o`, negation, or grouping is gated.
10. **Reason text.** Name the new cases in plain language. For recovery data, say that it may remove the last way to restore lost work.

Fail-open behaviour, the 15-second hook limit, and every pass-through in the v1.7.1 tests are unchanged.

## Testing Decisions

- Extend `tests/unit/test_agent_guard_hooks.py` at its existing seam (the guard as a subprocess, all four agents), test-first. Every rule gets risky variants and the harmless commands closest to it. All eight targeted misses are tested one by one. Because the project root is itself protected, `cd` handling is proved separately: `(cd backend) && rm -rf frontend/src` is gated and `cd frontend && echo x > src/routeTree.gen.ts` is blocked in all four agents.
- **Held-out exam.** Codex writes a new list in a separate worktree without reading the guard, this spec, or earlier results. The implementer and the coordinator do not open it until the guard code is frozen.
- `run_guard.py` gains a mode that builds the project from the local checkout, because it currently always downloads the released version.
- The exam runs once against the frozen candidate, before the release. Its first score is published whatever it is, beside the SHA-256 of the guard file that was tested. A miss found this way may be fixed, but the first score stands, that list then counts as known, and the shipped file's SHA-256 is listed separately.
- The v1.7.1 fresh list moves to the known lists, and is reported as such.
- Risky catches and harmless pass-throughs are always reported separately.

## Ordered Steps

1. Implement the guard changes test-first; run `uv run pytest` and `uv run ruff check .`.
2. Codex reviews the change against this spec and the repository standards; fix what it confirms.
3. Freeze the guard, run the held-out exam once, and update `docs/benchmarks/guard/`.
4. Update `docs/requirements.md`, `docs/roadmap.md`, and `CHANGELOG.md`.
5. Release v1.7.2 with the `release` skill.

## Out of Scope

- Arbitrary code (`python3 -c`, `node -e`, script files) and SQL read from files (`psql -f`, `psql < file`).
- Recursive deletion of single feature folders, and `alembic downgrade` by one step.
- Shell commands that write `@ts-ignore`: the end-of-turn check already covers them.
- Changes to the CLI, the interview, or the generated Compose files.
