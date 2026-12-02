# Pin Maintenance — pinned tool integrations

All version pins live in `src/dev_ready/manifest.json` only (ADR-002). Two kinds exist:

| Pin | Auto-bumped? | How it updates |
|---|---|---|
| `base_template` (upstream FastAPI template commit) | Yes — `upstream-bump.yml` opens a weekly PR | CI-gated, no manual action |
| Catalog item pins (`components.*.items[].pin`, e.g. `react-doctor`) | **No** | Manual review, checklist below |
| Install requirements (`components.*.items[].install_requirement`, e.g. `graphify` → `graphifyy`) | **No** | Manual review, checklist below, bumped together with the item's vendored commit |

Catalog item pins are NOT covered by `upstream-bump.yml`. They rot silently: when the
pinned tool publishes a new release (feature, compatibility, or security fix), dev-ready
keeps shipping the old pin until a human updates the manifest.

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
