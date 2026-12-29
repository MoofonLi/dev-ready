"""Unit tests for scripts/bump_vendored.py: real Git repositories in tmp_path, no network."""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

_SCRIPT_PATH = Path(__file__).resolve().parents[2] / "scripts" / "bump_vendored.py"
_spec = importlib.util.spec_from_file_location("bump_vendored", _SCRIPT_PATH)
assert _spec is not None and _spec.loader is not None
bump_vendored = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = bump_vendored  # dataclasses look the module up
_spec.loader.exec_module(bump_vendored)


class _Upstream:
    """A local Git repository that plays the third-party one."""

    def __init__(self, root: Path) -> None:
        self.root = root
        root.mkdir(parents=True)
        self.git("init", "-q")
        self.write("skills/one/SKILL.md", "first\n")
        self.write("LICENSE", f"MIT, {root.name}\n")  # no two repositories share a commit id
        self.pinned = self.commit()

    def git(self, *args: str) -> str:
        identity = ["-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false"]
        return subprocess.run(
            ["git", *identity, *args], cwd=self.root, capture_output=True, text=True, check=True
        ).stdout.strip()

    def write(self, path: str, text: str) -> None:
        file = self.root / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text, encoding="utf-8")

    def commit(self) -> str:
        self.git("add", "-A")
        self.git("commit", "-qm", "change")
        return self.git("rev-parse", "HEAD")


class _Project:
    """The two files the script rewrites, with one upstream repository per pin."""

    def __init__(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, *repos: str) -> None:
        self.upstreams = {repo: _Upstream(tmp_path / "upstream" / repo) for repo in repos}
        self.manifest = tmp_path / "manifest.json"
        self.notices = tmp_path / "THIRD_PARTY_NOTICES.md"
        pins = [
            {
                "repo": repo,
                "commit": upstream.pinned,
                "license": "MIT",
                "paths": [
                    {"src": "skills/one", "dest": "a/one"},
                    {"src": "LICENSE", "dest": "a/one/LICENSE"},
                ],
            }
            for repo, upstream in self.upstreams.items()
        ]
        data = {"manifest_version": 1, "vendored": pins, "other": "kept"}
        self.manifest.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        self.notices.write_text(
            "".join(f"## {p['repo']}\n\n- Pinned Commit: {p['commit']} (note)\n\n" for p in pins),
            encoding="utf-8",
        )
        monkeypatch.setattr(bump_vendored, "clone_history", self._clone)

    def _clone(self, repo: str, target: Path) -> None:
        source = self.upstreams[repo].root
        subprocess.run(["git", "clone", "-q", "--no-checkout", str(source), str(target)], check=True)

    def bump(self) -> tuple[list[str], list[str]]:
        return bump_vendored.bump(self.manifest, self.notices)

    def commits(self) -> dict[str, str]:
        data = json.loads(self.manifest.read_text(encoding="utf-8"))
        return {pin["repo"]: pin["commit"] for pin in data["vendored"]}


def test_a_changed_skill_moves_the_pin_in_the_manifest_and_the_notices(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project = _Project(tmp_path, monkeypatch, "owner/skills")
    upstream = project.upstreams["owner/skills"]
    upstream.write("skills/one/SKILL.md", "second\n")
    newest = upstream.commit()

    moved, held = project.bump()

    assert project.commits() == {"owner/skills": newest}
    notices = project.notices.read_text(encoding="utf-8")
    assert f"- Pinned Commit: {newest} (note)" in notices
    assert upstream.pinned not in notices
    assert json.loads(project.manifest.read_text(encoding="utf-8"))["other"] == "kept"
    assert len(moved) == 1 and newest in moved[0]
    assert held == []


def test_a_commit_that_leaves_the_copied_files_alone_moves_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project = _Project(tmp_path, monkeypatch, "owner/skills")
    upstream = project.upstreams["owner/skills"]
    upstream.write("website/index.html", "unrelated\n")
    upstream.commit()
    before = project.manifest.read_bytes(), project.notices.read_bytes()

    assert project.bump() == ([], [])
    assert (project.manifest.read_bytes(), project.notices.read_bytes()) == before


def _remove_skill(upstream: _Upstream) -> None:
    upstream.git("mv", "skills/one", "skills/renamed")


def _change_license(upstream: _Upstream) -> None:
    upstream.write("LICENSE", "All rights reserved\n")


def _add_program(upstream: _Upstream) -> None:
    upstream.write("skills/one/run.sh", "#!/bin/sh\n")
    (upstream.root / "skills/one/run.sh").chmod(0o755)


def _add_link(upstream: _Upstream) -> None:
    (upstream.root / "skills/one/secrets").symlink_to("/etc/hosts")


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        (_remove_skill, "`skills/one` no longer exists"),
        (_change_license, "licence file changed"),
        (_add_program, "executable files or links changed"),
        (_add_link, "executable files or links changed"),
    ],
)
def test_a_change_that_needs_a_person_is_held_back_and_the_others_still_move(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, change, reason: str
) -> None:
    project = _Project(tmp_path, monkeypatch, "owner/risky", "owner/skills")
    risky, plain = project.upstreams["owner/risky"], project.upstreams["owner/skills"]
    change(risky)
    risky.commit()
    plain.write("skills/one/SKILL.md", "second\n")
    newest = plain.commit()

    moved, held = project.bump()

    assert project.commits() == {"owner/risky": risky.pinned, "owner/skills": newest}
    assert len(moved) == 1
    assert len(held) == 1 and "owner/risky" in held[0] and reason in held[0]


@pytest.mark.parametrize(
    "repo", ["Graphify-Labs/graphify", "cloudflare/security-audit-skill", "fastapi/fastapi"]
)
def test_a_pin_moved_by_hand_is_left_alone(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, repo: str
) -> None:
    project = _Project(tmp_path, monkeypatch, repo)
    upstream = project.upstreams[repo]
    upstream.write("skills/one/SKILL.md", "second\n")
    upstream.commit()

    assert project.bump() == ([], [])
    assert project.commits() == {repo: upstream.pinned}


def test_main_tells_the_workflow_what_moved_and_what_was_held_back(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project = _Project(tmp_path, monkeypatch, "owner/risky", "owner/skills")
    _change_license(project.upstreams["owner/risky"])
    project.upstreams["owner/risky"].commit()
    project.upstreams["owner/skills"].write("skills/one/SKILL.md", "second\n")
    project.upstreams["owner/skills"].commit()
    output = tmp_path / "output"
    monkeypatch.setenv("GITHUB_OUTPUT", str(output))
    monkeypatch.setattr(bump_vendored, "_MANIFEST_PATH", project.manifest)
    monkeypatch.setattr(bump_vendored, "_NOTICES_PATH", project.notices)

    assert bump_vendored.main() == 0

    text = output.read_text(encoding="utf-8")
    assert text.startswith("changed=true\nmoved<<END_OF_LIST\n- `owner/skills`: ")
    assert "held<<END_OF_LIST\n- `owner/risky`: a licence file changed\nEND_OF_LIST\n" in text


def test_every_shipped_pin_can_be_rewritten() -> None:
    root = _SCRIPT_PATH.parents[1]
    text = (root / "src" / "dev_ready" / "manifest.json").read_text(encoding="utf-8")
    notices = (root / "THIRD_PARTY_NOTICES.md").read_text(encoding="utf-8")
    manifest = json.loads(text)

    assert json.dumps(manifest, indent=2) + "\n" == text
    for pin in manifest["vendored"]:
        assert notices.count(f"Pinned Commit: {pin['commit']}") == 1, pin["repo"]
    assert set(bump_vendored.MANUAL_REPOS) <= {pin["repo"] for pin in manifest["vendored"]}
