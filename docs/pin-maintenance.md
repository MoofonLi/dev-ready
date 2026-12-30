# Pin Maintenance — pinned tool integrations

All version pins live in `src/dev_ready/manifest.json` only (ADR-002). These kinds exist:

| Pin | Auto-bumped? | How it updates |
|---|---|---|
| `base_template` (upstream FastAPI template commit) | Yes — `upstream-bump.yml` opens a weekly PR | CI-gated, no manual action |
| `vendored` (copied skills and Design References) | Yes, except the pins listed under [Vendored pins moved by hand](#vendored-pins-moved-by-hand) — `vendored-bump.yml` opens a monthly PR | Read the copied text before merging; held-back pins below |
| Catalog item pins (`components.*.items[].pin`, e.g. `react-doctor`, `knip`) | **No** | Manual review, checklist below |
| Install requirements (`components.*.items[].install_requirement`, e.g. `graphify` → `graphifyy`, `ast-grep` → `ast-grep-cli`, `prek` → `prek`) | **No** | Manual review, checklist below; `graphify` is bumped together with its vendored commit |
| Container images (`images`, `gitleaks` and `playwright-mcp`, ADR-039) | **No** | Manual review, [Container images](#container-images-images) below |

Catalog item pins, install requirements, and container images are NOT covered by either workflow. They rot silently: when the
pinned tool publishes a new release (feature, compatibility, or security fix), dev-ready
keeps shipping the old pin until a human updates the manifest.

## Vendored pins that are held back

`scripts/bump_vendored.py` moves a pin only when the copied files changed. It keeps the old pin, names the repository, and fails the monthly run when a person must decide:

- **A copied path no longer exists**: find where it went, then change or remove its `paths` entry.
- **A licence file changed**: read it, then update `license` in `manifest.json` and `THIRD_PARTY_NOTICES.md`, or stay on the old commit.
- **The executable files or links changed**: read them, then update `executable` (ADR-030).

After the decision, set the new commit in `manifest.json` and `THIRD_PARTY_NOTICES.md` and run `scripts/sync_vendored.py`.

## Vendored pins moved by hand

`MANUAL_REPOS` in `scripts/bump_vendored.py` lists the pins the monthly run leaves alone:

- **`Graphify-Labs/graphify`** moves with the `graphifyy` release, see [below](#graphify-install-requirement-plus-vendored-skill).
- **`cursor/plugins`** (the `pstack` flow, ADR-045) ships complete, and the monthly run cannot see a skill that upstream adds. To move it: list `pstack/` at the new commit; give every new top-level entry and every new `skills/<name>` its vendored `paths` entry (plus the `LICENSE` copy for a skill) and its place in the item's `steps` and `paths`; update `executable`, the inventory in `tests/unit/test_pstack.py`, and `THIRD_PARTY_NOTICES.md`. Then read again what upstream lets the agent do without asking (`poteto-mode`, its playbooks, `setup-pstack`, `automations/`), and check that `templates/flows/pstack/convention.md` still limits all of it.
- **`fastapi/fastapi`** must not be newer than the FastAPI version in the template's `uv.lock`, or the skill teaches features the project does not have. In December 2026 the skill already described `app.mcp()` (FastAPI 0.169.0) while the template locked 0.165.0. After a `base_template` bump that raises FastAPI, move this pin to the commit of that FastAPI release.
- **`cloudflare/security-audit-skill`** stays on `8bac42001ddd`. Later versions grew from 11 files (124 KB) to 85 files (2.1 MB) with many Node scripts, which every project that picks the item would carry. Look again when upstream offers a small version, or when the pinned one stops working.

## Upstream `exclude` and `prune` audit (`77e550a73bb49dd2967622c5ed11bf7a49603c93`)

Generation is Copier-free since v1.0 (ADR-032). `fetch_snapshot` downloads the tarball for the pinned commit and filters `exclude` + `prune` prior to `tarfile` extraction with `filter="data"`:

- **`exclude`**: `.git`, `.agents/skills/fastapi`, `.agents/skills/sqlmodel`, `.claude/skills/fastapi`, `.claude/skills/sqlmodel` (the `.agents/skills/*` and `.claude/skills/*` entries are dangling symlinks into `.venv/` that `tarfile`'s `filter="data"` rejects).
- **`prune`** (upstream template-repo files omitted from user projects): `.claude/skills`, `.claude/skills/**`, `.claude/**` (the whole upstream `.claude/` directory, so the generated `.claude/skills` symlink starts clean), `.github/latest-changes.yml`, `.github/pr-submit.yml`, `.github/workflows/add-to-project.yml`, `.github/workflows/bump-pre-commit-hooks.yml`, `.github/workflows/create-draft-release.yml`, `.github/workflows/detect-conflicts.yml`, `.github/workflows/guard-dependencies.yml`, `.github/workflows/issue-manager.yml`, `.github/workflows/prepare-release.yml`, `.github/workflows/smokeshow.yml`, `.github/workflows/zizmor.yml`, `CONTRIBUTING.md`, `release-notes.md`, `/README.md`, `img/**`, `scripts/add_latest_release_date.py`, `scripts/prepare_release.py`, `hooks/**` (`hooks/post_gen_project.py` still exists at `77e550a`). User workflows (`deploy.yml`, `deploy-docker-compose.yml`, `playwright.yml`, `pre-commit.yml`, `test-backend.yml`, `test-docker-compose.yml`, `.github/dependabot.yml`, `.github/pr-push.yml`) and upstream's `.gitignore` / tracked `.env` are kept.

`upstream-bump.yml` was disabled on 2026-12-01 during the v1.0 migration and is re-enabled after the `v1.0.0` release.

## Review cadence

- **Quarterly**, and additionally
- **Immediately** when a security advisory is published for a pinned package.

## Checklist per review

1. List current pins: `grep -n '"pin"' src/dev_ready/manifest.json` and note each item's
   id and channel (npm for `react-doctor`).
2. Check the registry for the latest version (`https://registry.npmjs.org/<name>`).
3. If a newer version exists: read its changelog for breaking changes, update the `pin`
   value in `src/dev_ready/manifest.json` (nowhere else), and run the full verification
   suite: `uv sync --dev` → `uv run pytest` → `uv run ruff check .` → `uv run pytest -m network`.
4. Real-run check: one generation into a scratch directory outside the repo; confirm the
   new pin appears in `frontend/package.json` and `.dev-ready.json`; delete the scratch
   directory.
5. Open a PR with a `chore:` Conventional Commit (e.g. `chore: bump react-doctor pin to X.Y.Z`).

### `graphify` (install requirement plus vendored skill)

The `graphify` skill is vendored from `Graphify-Labs/graphify` at the commit of a `graphifyy` PyPI release, and `install_requirement.version` names that release. Bump them together:

1. Find the latest release on `https://pypi.org/pypi/graphifyy/json` and its `vX.Y.Z` tag's commit.
2. Confirm `graphify agents install --project` still writes `graphify/skill-agents.md` and `graphify/skills/agents/references/` to `.agents/skills/graphify/`.
3. Update the `Graphify-Labs/graphify` vendored `commit`, `install_requirement.version`, the `uv tool install graphifyy==X.Y.Z` line in `skills/dev-ready/references/setup.md`, and `THIRD_PARTY_NOTICES.md` in one commit; run `scripts/sync_vendored.py`, then the verification suite.

### `ast-grep` and `prek` (install requirements without a vendored skill)

Both wrapper skills are dev-ready-authored, so only the PyPI version moves.

1. Find the latest release on `https://pypi.org/pypi/ast-grep-cli/json` or `https://pypi.org/pypi/prek/json` and read its changelog.
2. Update `install_requirement.version` in `src/dev_ready/manifest.json`; for `prek`, also the `uv tool install prek==X.Y.Z` line in `skills/dev-ready/references/setup.md`. Templates receive the pin through `{{ast_grep_requirement}}` and `{{prek_requirement}}`.
3. Run the verification suite, then in a generated project: `uvx --from ast-grep-cli==X.Y.Z ast-grep scan` with one test rule, and `prek run --all-files` with `prek.toml` (ruff, Biome, and the Secret Scan hooks).

### `knip` (npm pin)

Follow the checklist above on the npm channel, then run `bun install` and `bun run knip` in `frontend/` of a generated project: the untouched template must stay clean, so adjust `src/dev_ready/templates/tools/knip/knip.json` if a new release flags upstream files.

### Container images (`images`)

`gitleaks` (`ghcr.io/gitleaks/gitleaks`) runs the Secret Scan in `/verify`, `/deploy`, and the `prek` hook; `playwright-mcp` (`mcr.microsoft.com/playwright/mcp`) is the Browser Tool. Each pin is a `vX.Y.Z` tag plus the image index `sha256` digest, and templates receive `repository:tag@digest` through `{{gitleaks_image}}` and `{{playwright_mcp_image}}`.

1. Find the newest release tag (GitHub releases of `gitleaks/gitleaks` and `microsoft/playwright-mcp`) and read its changelog, watching for changed flags: gitleaks `dir`, `git`, `--redact`, `--report-format json`, `--pre-commit --staged`; Playwright MCP `--isolated`, `--ignore-roots`, `--output-dir`, `--headless`.
2. Read the multi-architecture digest with `docker buildx imagetools inspect <repository>:<tag>` (the top-level `Digest:`).
3. Update `tag` and `digest` under `images` in `src/dev_ready/manifest.json`, then run the verification suite.
4. Real-run check in a generated project with the app started (`python3 .agents/start/start_app.py`):
   - `python3 .agents/skills/verify/scripts/verify_app.py` reports `secret_scan` PASS on the fresh project, and FAIL with the value redacted after planting a fake key.
   - `python3 .agents/browser/playwright_mcp.py --pull`, then `--check`, then an MCP session that opens `http://host.docker.internal:8000` and saves a screenshot into `.scratch/evidence/`.
5. Commit with `chore: bump <image> image to vX.Y.Z`.
