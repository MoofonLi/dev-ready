# CLI Specification — dev-ready

Status: v1.0 contract (governed by [ADR-032](decisions/adr-032-v1-simplification-and-copier-free-upstream.md), FR-55 through FR-59). `dev-ready` is a non-interactive CLI driven by the `dev-ready` Agent Skill or invoked directly from a shell. It never reads from stdin or prompts interactively.

## Synopsis

```text
dev-ready init [PROJECT_NAME] [--dir PATH] [--flow ID] [--with IDS] [-y|--yes]
dev-ready --version
dev-ready --help
```

## `dev-ready init`

Scaffolds a FastAPI + React + PostgreSQL + Docker Compose project at the manifest-pinned upstream commit and applies the dev-ready overlay.

### Arguments and Options

| Argument / Flag | Default | Description |
|---|---|---|
| `PROJECT_NAME` | Directory basename when `--dir` names an existing directory; otherwise required | Project identifier (`[A-Za-z0-9][A-Za-z0-9_-]*`). Missing or invalid names exit `2`. |
| `--dir PATH` | `./PROJECT_NAME` | Destination directory (`.` targets the current working directory). |
| `--flow ID` | `mattpocock` | Engineering Flow single-select: `mattpocock`, `superpowers`, `addyosmani`, or `pstack`. |
| `--with IDS` | *(none)* | Comma-separated optional Catalog Item ids (`security-audit`, `react-doctor`, `knip`, `ast-grep`, `prek`, `caveman`, `i-have-adhd`, `graphify`, `frontend-design`, `motion-ui`, `design-<slug>`). `all`, `none`, empty items, and unknown ids exit `2` and list valid ids. |
| `-y`, `--yes` | `false` | Accepted as a compatibility no-op (`init` is always non-interactive). |

Running `dev-ready init my-app` with no optional flags generates the **Default Set** (`mattpocock` and no `--with` items) plus the unconditional `docs/architecture.md` and `docs/requirements.md` skeletons, the built-in `deploy`, `verify`, `guide`, and `second-review` skills, the six Stack Skills, the Start Script, and the Browser Tool configuration.

### Removed Commands and Flags

Pre-v1.0 commands and flags always exit `2` with an error message that names the removed command or flag, states that it was removed in dev-ready 1.0, and instructs the user to reinstall the skill (`npx skills add MoofonLi/dev-ready --skill dev-ready`):

- **Removed commands**: `check`, `upgrade`
- **Removed flags**: `--categories`, `--dev`, `--security`, `--quality`, `--design`, `--token-optimize`, `--agents`, `--development-loop`, `--skills`, `--no-skills`, `--mcp`, `--no-mcp`, `--no-docs`, `--no-handoff`, `--no-agents`

Former selectable loop step ids (`spec-loop` in `--with`, `tdd`, `diagnosing-bugs`, `code-review`, `setup-all`) also exit `2`. Passing `spec-loop` to `--flow` exits `2` explaining that it was renamed to `mattpocock`.

### Progress Output (stderr) and Report (stdout)

`init` emits four stages on `stderr` in order:

1. `[1/4] Fetching base template (commit <40-hex>)…`
2. `[2/4] Applying dev-ready overlay…`
3. `[3/4] Verifying generated project…`
4. `[4/4] Finalizing project…`

When `stderr` is a TTY, an inline spinner updates in place and truncates active frames to `columns - 1` (with `…`) so lines never wrap on 80-column or narrower terminals; when redirected, plain start/completion lines with elapsed seconds and the full 40-hex commit are written without ANSI escapes.

On success (`exit 0`), `stdout` prints the `rich`-rendered generation report (`NO_COLOR` and non-TTY aware) covering location, upstream pin, Next Steps (`python3 .agents/start/start_app.py`, or asking the agent to start the app), selected Engineering Flow and enhancements, `.claude/skills -> ../.agents/skills`, First Login (`admin@example.com` / `changethis` in `.env`), and Overlay Summary.

### Destination Atomicity, Symlink, and `.env` Rules

- **Absent or empty destination**: staged beside the target and finalized via one same-filesystem atomic rename. Any pre-finalize failure removes staging and leaves the destination untouched.
- **Occupied Target (ADR-031)**: accepted when no top-level entry in the destination collides with an entry dev-ready will write (collisions exit `4` naming the colliding entries). Finalize performs atomic per-entry moves with best-effort restoration on failure, never touching, moving, or removing pre-existing user entries.
- **Committed Claude symlink**: verification creates `.claude/skills -> ../.agents/skills` in staging before finalize. If the filesystem refuses symlink creation (for example, native Windows without Developer Mode), verification fails with exit `5` and suggests WSL or Windows Developer Mode.
- **`.env` and Compose identity rewrite**: upstream `.env` is preserved byte-for-byte except `PROJECT_NAME`, which is set to `json.dumps(project_name)`. A missing or unreadable `.env` or missing `PROJECT_NAME=` line raises a verification error (exit `5`). In `compose.yml` (and `compose.deploy.yml` when present), host-shared identifiers — `image: backend:latest` and the Traefik router/service keys (`backend-http`, `adminer-http`, `backend`, `adminer`, plus `backend-https` and `adminer-https`) — are prefixed with `<normalized-project-name>-` (lowercased, with `.` replaced by `-` for single-segment Traefik keys), keeping every other byte identical and failing with exit `5` if upstream drops or renames those lines (ADR-041). Host ports are untouched.
- **`.env` stays out of Git (ADR-042)**: `/.env` is added to the root `.gitignore`, and `.env.example` is written as a byte-for-byte copy of the generated `.env`. The same step makes the other exact edits listed in `src/dev_ready/upstream_edits.py`; a missing line raises a verification error (exit `5`).
- **Write-only stamp (`.dev-ready.json`)**: written at `stamp_version: 6` with `dev_ready_version`, `upstream` (`repo`, `commit`), `project_name`, `flow`, and `with`.

## Exit Codes

| Code | Meaning |
|---|---|
| `0` | Success |
| `1` | Unexpected or internal error |
| `2` | Invalid CLI arguments, unknown `--flow` / `--with` id, or removed pre-1.0 flag/command |
| `3` | Network or upstream tarball download/extraction failure |
| `4` | Destination conflict (non-directory target, top-level collision in an Occupied Target, or finalize move collision) |
| `5` | Post-generation verification failure (missing required path, missing `PROJECT_NAME=` in `.env`, executable bit mismatch, or symlink failure) |

Exit codes `6`–`9` (formerly used by `check` and `upgrade`) are retired.
