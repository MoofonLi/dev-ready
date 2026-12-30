#!/usr/bin/env python3
"""Move the vendored pins in manifest.json to each repository's newest commit.

CI/maintainer tooling, not part of the wheel. A pin moves only when the files
dev-ready copies really changed, so a busy repository does not cause empty
updates. The same commit is written to THIRD_PARTY_NOTICES.md. Copying the
files is left to `sync_vendored.py`.

Some changes need a person: a copied path that disappeared, a changed licence,
or a file that became executable or a link. Such a repository keeps its pin and
is reported as held back; the others still move.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT / "scripts"))

from timeout_retry import retry_on_timeout  # noqa: E402

_MANIFEST_PATH = _REPO_ROOT / "src" / "dev_ready" / "manifest.json"
_NOTICES_PATH = _REPO_ROOT / "THIRD_PARTY_NOTICES.md"
_GIT_TIMEOUT = 60
_REGULAR_FILE = "100644"
_LICENSE_PREFIXES = ("license", "licence", "notice", "copying")

# Pins that a person moves (docs/pin-maintenance.md says when).
MANUAL_REPOS = {
    "Graphify-Labs/graphify": "moves by hand with the graphifyy release (docs/pin-maintenance.md)",
    "cloudflare/security-audit-skill": "stays on the small version (docs/pin-maintenance.md)",
    "cursor/plugins": "ships whole, so a person reads each change (docs/pin-maintenance.md)",
    "fastapi/fastapi": "must not be newer than the template's FastAPI (docs/pin-maintenance.md)",
}


@dataclass(frozen=True)
class Decision:
    """What to do with one pin: move it to `commit`, hold it back, or neither."""

    commit: str | None = None
    held: str | None = None


def _git(clone: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", *args], cwd=clone, capture_output=True, text=True, timeout=_GIT_TIMEOUT
    )
    if result.returncode != 0:
        raise RuntimeError(f"git {args[0]} failed: {result.stderr.strip()}")
    return result.stdout


def clone_history(repo: str, target_dir: Path) -> None:
    """Clone the default branch's history and file lists, without file contents."""

    def download() -> None:
        result = subprocess.run(
            [
                "git",
                "clone",
                "--quiet",
                "--filter=blob:none",
                "--no-checkout",
                "--single-branch",
                f"https://github.com/{repo}.git",
                str(target_dir),
            ],
            capture_output=True,
            text=True,
            timeout=_GIT_TIMEOUT,
        )
        if result.returncode != 0:
            raise RuntimeError(f"git clone failed for {repo}: {result.stderr.strip()}")

    retry_on_timeout(repo, target_dir, download)


def _copied_files(clone: Path, commit: str, sources: list[str]) -> dict[str, tuple[str, str]]:
    """Map each copied file at `commit` to its (mode, blob id)."""
    listing = _git(clone, "ls-tree", "-r", "-z", commit, "--", *sources)
    files: dict[str, tuple[str, str]] = {}
    for line in filter(None, listing.split("\0")):
        meta, path = line.split("\t", 1)
        mode, _, blob = meta.split()
        files[path] = (mode, blob)
    return files


def _licenses(files: dict[str, tuple[str, str]]) -> dict[str, str]:
    return {
        path: blob
        for path, (_, blob) in files.items()
        if path.rsplit("/", 1)[-1].lower().startswith(_LICENSE_PREFIXES)
    }


def _special_modes(files: dict[str, tuple[str, str]]) -> dict[str, str]:
    return {path: mode for path, (mode, _) in files.items() if mode != _REGULAR_FILE}


def decide(clone: Path, pinned: str, sources: list[str]) -> Decision:
    """Compare the copied files at `pinned` with the clone's newest commit."""
    newest = _git(clone, "rev-parse", "HEAD").strip()
    before = _copied_files(clone, pinned, sources)
    after = _copied_files(clone, newest, sources)
    if before == after:
        return Decision()
    for source in sources:
        if source not in after and not any(path.startswith(f"{source}/") for path in after):
            return Decision(held=f"`{source}` no longer exists")
    if _licenses(before) != _licenses(after):
        return Decision(held="a licence file changed")
    if _special_modes(before) != _special_modes(after):
        return Decision(held="the executable files or links changed")
    return Decision(commit=newest)


def bump(manifest_path: Path, notices_path: Path) -> tuple[list[str], list[str]]:
    """Move every pin that can move. Returns (moved, held) as Markdown lines."""
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    notices = notices_path.read_text(encoding="utf-8")
    moved: list[str] = []
    held: list[str] = []
    for entry in manifest["vendored"]:
        repo, pinned = entry["repo"], entry["commit"]
        sources = sorted({path["src"] for path in entry["paths"]})
        if not sources:
            continue
        if repo in MANUAL_REPOS:
            print(f"{repo}: {MANUAL_REPOS[repo]}")
            continue
        with tempfile.TemporaryDirectory() as tmp:
            clone = Path(tmp) / "clone"
            clone_history(repo, clone)
            decision = decide(clone, pinned, sources)
        if decision.held:
            held.append(f"- `{repo}`: {decision.held}")
            print(f"{repo}: held back, {decision.held}")
        elif decision.commit:
            recorded = f"Pinned Commit: {pinned}"
            if notices.count(recorded) != 1:
                raise RuntimeError(f"{repo}: THIRD_PARTY_NOTICES.md must name {pinned} once")
            notices = notices.replace(recorded, f"Pinned Commit: {decision.commit}")
            entry["commit"] = decision.commit
            moved.append(
                f"- `{repo}`: https://github.com/{repo}/compare/{pinned}...{decision.commit}"
            )
            print(f"{repo}: {pinned[:12]} -> {decision.commit[:12]}")
        else:
            print(f"{repo}: the copied files did not change")
    if moved:
        manifest_path.write_text(
            json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n"
        )
        notices_path.write_text(notices, encoding="utf-8", newline="\n")
    return moved, held


def _write_github_output(moved: list[str], held: list[str]) -> None:
    output_path = os.environ.get("GITHUB_OUTPUT")
    if not output_path:
        return
    with open(output_path, "a", encoding="utf-8") as handle:
        handle.write(f"changed={'true' if moved else 'false'}\n")
        for name, lines in (("moved", moved), ("held", held)):
            handle.write(f"{name}<<END_OF_LIST\n" + "".join(f"{x}\n" for x in lines))
            handle.write("END_OF_LIST\n")


def main() -> int:
    try:
        moved, held = bump(_MANIFEST_PATH, _NOTICES_PATH)
    except (RuntimeError, OSError, subprocess.TimeoutExpired) as error:
        print(f"vendored bump failed: {error}", file=sys.stderr)
        return 1
    _write_github_output(moved, held)
    print(f"{len(moved)} moved, {len(held)} held back")
    return 0


if __name__ == "__main__":
    sys.exit(main())
