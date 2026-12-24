# FR-92 – FR-94 — v1.7.1: Hardened Agent Guard Hooks, project-scoped Compose identity, and width-safe progress

Status: **Accepted** by Moofon (2026-12-24, scoped as patch release v1.7.1).

Version: v1.7.1 · Branch: `main` · Review base: `HEAD` (`743e616`).

Governing decision: **[ADR-041](../../decisions/adr-041-project-scoped-compose-identity-and-guard-parsing.md)**. Read it first. Use the `CONTEXT.md` terms **Agent Guard Hooks**, **Project Name**, **Overlay Infrastructure**, **Start Script**, **Update Mode**, and **Verify Skill** exactly.

## Problem Statement

1. **Agent Guard Hooks false-alarm on quoted text and miss straightforward dangerous actions.** Because commands are split with a regex before respecting quotes or shell syntax, commit messages mentioning `;` or `&&` trigger false alarms, while line continuations, subshells, compound statements, equivalent destructive Git/Docker/database/recursive-delete commands, shell writes via `cp`/`mv`/`sed -i`/`perl -i`/`install`/`rm`/`truncate` to generated files, and TypeScript bypasses (bare `@ts-expect-error`, `as any`) slip past unchecked.
2. **Multiple dev-ready projects on the same machine collide on Docker image tags and Traefik names.** Every generated project builds `image: backend:latest` and registers identical Traefik router and service names, so building a second project silently overwrites the first project's image and collides in Traefik.
3. **The interactive install progress spinner wraps and repeats down narrow terminals.** The active fetch line is 81 columns wide, exceeding standard 80-column terminals and narrower mobile windows.

## Solution

1. Upgrade **Agent Guard Hooks** to parse shell commands with a quote-aware POSIX lexer and broaden coverage for destructive Git, Docker/database wipes, catastrophic recursive deletion, shell writes to generated files, and TypeScript checker bypasses — without false alarms on quoted prose or blocking single-file undos.
2. During generation, scope host-shared Docker Compose identifiers (the backend image tag and Traefik router/service keys) to the lowercase **Project Name**, leaving host ports and the **Start Script** untouched and failing loudly if upstream changes those lines.
3. Clamp interactive TTY spinner lines in the CLI progress renderer to `columns - 1` so installation renders cleanly on 80-column and narrower windows while keeping non-TTY logs identical.

## User Stories

1. As a project owner using Claude Code or Antigravity, I want the guard to ask me before multiline, subshell, or compound destructive commands (`docker compose down` split across lines, `(git reset --hard)`, `if ...; then ...; fi`), so that an agent cannot slip past confirmation by formatting a command differently.
2. As a developer committing documentation, I want commit messages containing `;`, `&&`, `>`, or example command names like `docker compose down -v` to pass without a false alarm, so that I am never nagged into disabling the guard.
3. As a developer using Codex or IBM Bob, I want every newly covered destructive command to be blocked with an explicit confirmation instruction, matching existing parity across all four agents.
4. As a project owner, I want `git checkout -f`, `git checkout --force`, `git switch --discard-changes`, and directory-wide `git checkout -- <dir>` or `git restore <dir>` gated, so that an agent cannot silently wipe whole folders of uncommitted work.
5. As a developer, I want single-file `git checkout -- <file>` and `git restore <file>` to remain allowed, so that reverting one stray edit stays frictionless.
6. As a project owner, I want `git stash clear`, `git stash drop`, `git branch -D`, and remote-branch deletion via `git push --delete`, `-d`, or `:<branch>` (unless `--dry-run`) gated, while `git stash`, `git stash pop`, `git branch -d`, and ordinary `git push` continue unimpeded.
7. As a project owner, I want `docker compose rm -v`/`--volumes`, `docker volume rm`/`remove`/`prune`, `docker system prune --volumes`, `dropdb`, and `psql` commands containing `DROP DATABASE` or `DROP SCHEMA` (direct or via `docker [compose] exec`) gated, so that common database-wiping paths outside `docker compose down -v` are caught.
8. As a project owner, I want recursive `rm` targeting the project root, `.git`, `backend`, or `frontend` gated, while cleaning `frontend/dist`, `node_modules`, caches, or temporary paths under `/tmp/` stays allowed.
9. As a project owner, I want shell commands that overwrite or delete generated API client or route-tree files via `cp`, `mv`, `install`, `sed -i`/`--in-place`, `perl -i`, `rm`, or `truncate` blocked just like direct edits, redirections, and `tee`.
10. As a developer reading or searching generated files, I want read-only commands mentioning `frontend/src/client/` or `frontend/src/routeTree.gen.ts` to keep passing through.
11. As a project owner, I want newly added bare `@ts-expect-error` (without a reason) and `as any` in frontend TypeScript files blocked outside generated code, while explained `@ts-expect-error -- <reason>`, comments, and string literals mentioning those phrases are allowed.
12. As a project owner using `motion-ui`, I want the `frontend/src/components/motion/` exemption to remain scoped strictly to `useEffect` so that bare `@ts-expect-error`, `as any`, and other anti-slop checks still apply there.
13. As a developer running two dev-ready projects on one computer, I want each generated project's backend image tag and Traefik router/service names scoped to its lowercase **Project Name**, so that building the second project never overwrites the first project's image or collides in Traefik.
14. As a developer running two checkouts of the same repository in different folders, I want `compose.yml` to keep omitting a top-level `name:`, so that Compose continues deriving distinct project names per folder.
15. As a maintainer reviewing weekly upstream bumps, I want `dev-ready init` to fail with `VerificationError` (exit `5`) if upstream renames or drops the expected image tag or Traefik labels in `compose.yml` or `compose.deploy.yml`, so that drift never passes silently into a release.
16. As a user installing or running `dev-ready init` in an 80-column or narrower terminal, I want the active spinner frame truncated cleanly to one line with `…`, so that progress output does not repeat down the screen.
17. As a user or CI script redirecting `dev-ready init` stderr to a log file, I want non-TTY progress lines to remain completely unchanged, including the full 40-hex commit identifier.
18. As an existing stamp-v6 project owner, I want **Update Mode** to refresh my `.agents/hooks/guard.py` automatically with these fixes while leaving my existing `compose.yml` and `compose.deploy.yml` untouched.

## Implementation Decisions

### FR-92 — Hardened Agent Guard Hooks (`guard.py` template asset)

1. **Quote-aware POSIX shell tokenization.** Replace raw regex command splitting with a standard-library quote-aware shell lexer that handles single quotes, double quotes, backslash escapes including backslash-newline line continuations outside single quotes, comments, redirections outside quotes, heredoc header retention, statement operators (`&&`, `||`, `;`, `|`, `&`, newlines, parentheses, and standalone braces), command substitutions (`$(...)` and backticks outside single quotes, depth-capped), leading shell control-flow keywords (`if`, `then`, `elif`, `else`, `do`, `while`, `until`, `!`, `{`), and command wrappers (`sudo`, `command`, `env`, `nohup`, `time`, `exec`, and leading environment assignments). Quoted text (such as commit messages containing `;`, `&&`, `>`, or destructive command strings) is never split into separate commands or parsed as redirections.
2. **Destructive Git commands.** Keep every existing check (force push including `--force-with-lease` and `+<ref>`, `reset --hard`, `clean -f` without dry-run, whole-worktree `checkout`/`restore`) and add:
   - `git checkout` with `-f` or `--force` (with or without a ref);
   - `git switch` with `--discard-changes`, `-f`, or `--force`;
   - directory-wide worktree discard in `git checkout ... -- <dir>` and `git restore <dir>` when not staging-only and an operand resolves to an existing directory on disk, while keeping single-file `git checkout -- <file>` and `git restore <file>` allowed;
   - `git stash clear` and `git stash drop`, keeping ordinary `git stash`, `push`, `pop`, `list`, and `apply` allowed;
   - `git branch -D` (uppercase force-delete; lowercase `-d` stays allowed);
   - `git push` with `--delete`, `-d`, or `:<branch>` refspec unless `--dry-run` or `-n` is present.
3. **Database and volume wipes.** Keep `docker compose down -v`/`--volumes` (and `docker-compose`) and add:
   - `docker compose rm -v`/`--volumes`;
   - `docker volume rm`, `docker volume remove`, and `docker volume prune`;
   - `docker system prune` with `--volumes`;
   - `dropdb` and `psql` (direct or invoked through `docker exec` / `docker compose exec`) carrying `DROP DATABASE` or `DROP SCHEMA` (case-insensitive) in their command arguments.
4. **Catastrophic directory deletion.** Gate recursive `rm` (`-r`, `-R`, `--recursive`) when any target resolves to the project root, `.git`, `backend`, or `frontend`. Keep normal cleanup such as `frontend/dist`, `node_modules`, caches, and paths under `/tmp/` allowed.
5. **Shell writes to generated files.** Alongside quote-aware redirects and `tee`, block `cp`, `mv`, `install` (destination operand or `-t`/`--target-directory`), in-place `sed` (`-i` / `--in-place`), in-place `perl` (`-i`), `rm`, and `truncate` when they target `frontend/src/client` (file or directory) or `frontend/src/routeTree.gen.ts`.
6. **TypeScript anti-slop.** Extend added-line checks for frontend TypeScript files (outside generated files) to block bare `@ts-expect-error` (without a trailing reason, matching bare `# type: ignore` and bare `# ruff: noqa`, so explained `@ts-expect-error -- <reason>` continues to pass) and `as any`, matched on comment- and string-stripped code so comments and string literals never false-alarm. Keep the `frontend/src/components/motion/` exemption scoped solely to `useEffect` (ADR-040).
7. **Agent response parity and `Stop` precondition.** Destructive commands on `PreToolUse` emit `"ask"` in Claude and Antigravity and block (exit `2`) with explicit-confirmation instructions in Codex and IBM Bob; generated-file writes and anti-slop remain hard blocks across all four agents. `Stop` continues to require a Git repository with at least one commit so untouched upstream lines are never flagged (ADR-022). Existing fail-open behavior on malformed input or timeouts is unchanged.

### FR-93 — Project-scoped Docker Compose identity (`generate` module)

1. During the `FETCH` stage immediately after rewriting `PROJECT_NAME` in `.env`, derive the lowercase ASCII prefix from the **Project Name**, replacing `.` with `-` so names permitted by `validate_project_name` stay valid single-segment Traefik router/service keys and Docker image tags.
2. In `compose.yml`, rewrite `image: backend:latest` to `image: <slug>-backend:latest`, and prefix the four Traefik router/service keys (`backend-http`, `adminer-http`, `backend`, `adminer`) with `<slug>-`, preserving every other byte identically. Raise `VerificationError` (exit `5`) if `compose.yml` is unreadable or missing `image: backend:latest` or any expected Traefik router/service label.
3. In `compose.deploy.yml` (when present), prefix the `backend-https` and `adminer-https` Traefik router keys with `<slug>-`, preserving every other byte identically, and raise `VerificationError` (exit `5`) if the file exists and is unreadable or missing those expected labels.
4. Do not modify host ports, `compose.override.yml`, top-level Compose `name:`, or the **Start Script**.
5. Keep `scripts/check_stack_facts.py` aligned so CI's `generate-and-verify` job validates real generated projects end to end.

### FR-94 — Width-safe TTY progress rendering (`cli` module)

1. Keep non-TTY progress lines on `stderr` unchanged, matching `docs/cli-spec.md` (including the full 40-hex commit).
2. In TTY mode, `ProgressRenderer` determines terminal width via `shutil.get_terminal_size(fallback=(80, 24)).columns` (injectable for tests) and truncates any active spinner frame with `…` so the rendered line never exceeds `columns - 1` characters. Clearing the spinner when a stage finishes or stops erases only the rendered single-line width before writing the completion line.

## Testing Decisions

Tests assert external behavior at the existing black-box seams, with no network access and filesystem writes confined to `tmp_path`:

- **`tests/unit/test_agent_guard_hooks.py`** — drives `.agents/hooks/guard.py` as a subprocess with JSON stdin across all four agents (`antigravity`, `claude`, `codex`, `bob`). Add coverage for every new destructive Git/Docker/DB/recursive-`rm` command, shell line continuations, subshells, compound statements, command substitutions, false-alarm regressions (commit messages with `;`, `&&`, `>`, and command words), safe pass-throughs (single-file restore/checkout, `git stash`, `git branch -d`, normal `rm -rf frontend/dist`, read-only generated-file references), shell writes (`cp`, `mv`, `install`, `sed -i`, `perl -i`, `rm`, `truncate`), bare `@ts-expect-error` (vs explained `@ts-expect-error -- <reason>`) and `as any` (real code vs comments/strings, plus enforcement inside `frontend/src/components/motion/`), and fail-open behavior.
- **`tests/unit/test_generate.py`** — extend `_fake_fetch_ok` with minimal upstream `compose.yml` and `compose.deploy.yml` fixtures; assert exact project-scoped image and Traefik label rewrites for lowercase and mixed-case project names, byte preservation of unrelated lines, and `VerificationError` (exit `5`) when `compose.yml` or `compose.deploy.yml` omits expected lines.
- **`tests/unit/test_cli.py`** — inject narrow and 80-column widths into `ProgressRenderer` with `_TTYBuffer` to verify every active spinner write fits within `columns - 1` characters, spinner clear matches rendered width, and non-TTY stderr output remains unchanged.

## Ordered Implementation Steps

1. Mark ADR-041 and this spec **Accepted**, and update `docs/architecture.md`, `docs/requirements.md`, `docs/cli-spec.md`, and `docs/roadmap.md`.
2. Implement FR-92 in `src/dev_ready/templates/hooks/guard.py` test-first against `tests/unit/test_agent_guard_hooks.py`.
3. Implement FR-93 in `src/dev_ready/generate.py` test-first against `tests/unit/test_generate.py`, and confirm `scripts/check_stack_facts.py` and `tests/unit/test_check_stack_facts.py` pass cleanly.
4. Implement FR-94 in `src/dev_ready/cli.py` test-first against `tests/unit/test_cli.py`.
5. Run local verification (`uv run ruff check .`, `uv run pytest`, `scripts/sync_vendored.py --check`, `scripts/sync_design_references.py --check`, `scripts/check_notices_sync.py`) and complete a two-axis `code-review` (Standards + Spec).
6. After Moofon authorizes `"release v1.7.1"`, run the `release` skill, then re-run the guard benchmark (addressing the framing and caveat disclosures from `clips-and-guard.md`) and demo clips against released `1.7.1`.

## Out of Scope

- Remapping host ports or editing `compose.override.yml`.
- Turning **Agent Guard Hooks** into a process sandbox (arbitrary scripts such as `python3 -c` and untrusted Codex `/hooks` sessions remain documented limits).
- Gating single-file `git restore <file>` or `git checkout -- <file>`.
- Retrofitting `compose.yml` or `compose.deploy.yml` changes into existing projects during **Update Mode**.
- Adding new CLI flags, subcommands, or runtime dependencies.

## Further Notes

- Re-running the guard benchmark after v1.7.1 ships should report the dangerous-action catch rate and the harmless-action false-alarm rate separately rather than blending them into one headline ratio, disclose that `Stop` requires `git init` plus an initial commit, disclose that Codex project hooks remain inactive until trusted via `/hooks`, and state clearly that the benchmark drives `guard.py` directly with synthetic payloads.
