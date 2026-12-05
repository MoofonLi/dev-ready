---
name: release
description: Release a new version of dev-ready (MoofonLi/dev-ready) end to end — bump pyproject.toml and the skill's pinned version, write the CHANGELOG entry, verify locally, commit, push, wait for CI, and tag to publish to PyPI.
---

# dev-ready Release Workflow

Ship a dev-ready version from finished `main` to a published PyPI release (ADR-032).

## Git authority

Per ADR-032, a single `"release vX.Y.Z"` instruction from Moofon authorizes this release's full commit, push, and tag sequence without re-asking at each step. If Moofon did not specify the target version `X.Y.Z`, ask once before starting — never guess.

## Version source of truth

- `pyproject.toml` (`project.version`) is the single package version source (`src/dev_ready/__init__.py` reads it via `importlib.metadata`).
- Every `uvx dev-ready==X.Y.Z` invocation in `skills/dev-ready/` (`SKILL.md` and `references/*.md`, plus `"dev_ready_version"` in `references/update.md`) must match `pyproject.toml` (enforced by `tests/unit/test_generate_skill.py`).
- The four versioned plugin manifests (`.claude-plugin/plugin.json`, `.codex-plugin/plugin.json`, `.antigravity-plugin/plugin.json`, `plugin.json`) must match `pyproject.toml` (enforced by `tests/unit/test_generate_skill.py`).
- `release.yml` verifies that the pushed `vX.Y.Z` tag matches `pyproject.toml` before building and publishing to PyPI via Trusted Publishing.

## Steps

### 1. Bump version & update skill pin

1. Confirm `X.Y.Z` is greater than the current `version` in `pyproject.toml`, and confirm you are on a clean `main` branch.
2. Set `version = "X.Y.Z"` in `pyproject.toml`.
3. Update every `uvx dev-ready==...` pin (and the target `"dev_ready_version"` example in `skills/dev-ready/references/update.md`) under `skills/dev-ready/` to `X.Y.Z`.
4. Set `"version": "X.Y.Z"` in all four versioned plugin manifests (ADR-036): `.claude-plugin/plugin.json`, `.codex-plugin/plugin.json`, `.antigravity-plugin/plugin.json`, and `plugin.json`. The marketplace files carry no version.
5. Update the `Current phase` line in `AGENTS.md` if needed.

### 2. Write / finalize the CHANGELOG entry

Ensure `CHANGELOG.md` has a `## [X.Y.Z] — YYYY-MM-DD` section (moving any `## [Unreleased]` items into it) grouped under `### Removed`, `### Changed`, `### Added`, or `### Fixed`, written for users. There is no separate version overview document.

### 3. Verify locally

Run in the repository root — every command must exit `0`:

```bash
uv sync --dev
uv run pytest
uv run ruff check .
uv run pytest -m network
uv run python scripts/sync_vendored.py --check
uv run python scripts/sync_design_references.py --check
uv run python scripts/check_notices_sync.py
```

`uv sync --dev` refreshes `uv.lock` for the new version. If any check fails, stop the release and fix the issue before proceeding — PyPI releases cannot be overwritten.

### 4. Commit, push, and wait for CI

Stage the release files (`pyproject.toml`, `uv.lock`, `skills/dev-ready/`, `.claude-plugin/plugin.json`, `.codex-plugin/plugin.json`, `.antigravity-plugin/plugin.json`, `plugin.json`, `CHANGELOG.md`, and `AGENTS.md` if touched — verify with `git status` first):

```bash
git commit -m "chore(release): vX.Y.Z"
git push origin main
```

Wait for the `CI` workflow on `main` (`gh run watch`) and confirm all three jobs pass:
- `test`
- `vendored-drift`
- `generate-and-verify`

 Note: docs-only path filters in `ci.yml` do not skip `pyproject.toml` / `skills/` changes, so all three jobs run on the release commit. Do **not** tag until CI is green.

### 5. Tag and watch `release.yml`

```bash
git tag vX.Y.Z
git push origin vX.Y.Z
```

Watch the `Release` workflow (`gh run watch`) until PyPI Trusted Publishing and GitHub Release creation succeed. Then smoke-check:

```bash
uvx dev-ready==X.Y.Z --version
```
