"""End-to-end test: one real `init` run against the manifest-pinned upstream commit."""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from dev_ready.cli import main

pytestmark = pytest.mark.network
_WINDOWS = sys.platform == "win32"


def _assert_native_skill_link(link: Path, canonical_dir: Path) -> None:
    if _WINDOWS:
        assert link.is_junction(), f"{link} is not a Windows junction"
        assert not link.is_symlink()
        stored = os.readlink(link).removeprefix("\\\\?\\")
        assert Path(stored).resolve() == canonical_dir.resolve()
    else:
        assert link.is_symlink(), f"{link} is not a POSIX symbolic link"
        assert not link.is_junction()
        assert os.readlink(link) == os.path.relpath(canonical_dir, start=link.parent)
    assert link.resolve() == canonical_dir.resolve()
    assert (canonical_dir / "SKILL.md").is_file()
    assert not canonical_dir.is_symlink()
    assert not canonical_dir.is_junction()


def test_init_real_end_to_end(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    target_dir = tmp_path / "my-app"

    exit_code = main(["init", "my-app", "--yes", "--dir", str(target_dir)])

    assert exit_code == 0
    assert (target_dir / "README.md").exists()
    assert (target_dir / "backend").is_dir()

    agents_md = (target_dir / "AGENTS.md").read_text(encoding="utf-8")
    assert "my-app" in agents_md
    assert (target_dir / "CLAUDE.md").read_text(encoding="utf-8") == "@AGENTS.md\n"
    canonical_skill = target_dir / ".agents/skills/implement/SKILL.md"
    claude_link = target_dir / ".claude/skills/implement"
    assert canonical_skill.is_file()
    _assert_native_skill_link(claude_link, canonical_skill.parent)
    assert (target_dir / ".claude/skills/.gitignore").is_file()
    # FR-33 changed the `--yes` Agent Target default from every declared target
    # to `claude` alone: at 57 targets the old default wrote 684 Pointer Stub
    # files. An unselected target gets no directory at all. A second target's
    # own-path projection is covered by the N-1 gate, which selects one by name.
    assert not (target_dir / ".windsurf").exists()

    assert (target_dir / "docs/architecture.md").is_file()
    assert (target_dir / "docs/requirements.md").is_file()
    assert not (target_dir / ".agents/skills/caveman").exists()
    assert not (target_dir / ".mcp.json").exists()
    stamp = json.loads((target_dir / ".dev-ready.json").read_text(encoding="utf-8"))
    assert stamp["stamp_version"] == 6
    assert stamp["flow"] == "mattpocock"
    assert stamp["with"] == []

    captured = capsys.readouterr()
    assert "[1/4] Fetching base template" in captured.err
    assert "[2/4] Applying dev-ready overlay" in captured.err
    assert "[3/4] Verifying generated project" in captured.err
    assert "[4/4] Finalizing project" in captured.err
    assert "[5/4]" not in captured.err
    assert "\x1b" not in captured.err
    assert "\r" not in captured.err
    assert "Next Steps:" in captured.out
    git = shutil.which("git")
    if git is not None:
        subprocess.run(
            [git, "init"],
            cwd=target_dir,
            check=True,
            capture_output=True,
        )
        subprocess.run(
            [git, "add", "-A"],
            cwd=target_dir,
            check=True,
            capture_output=True,
        )
        listed = subprocess.run(
            [git, "diff", "--cached", "--name-only"],
            cwd=target_dir,
            check=True,
            capture_output=True,
            text=True,
        )
        staged = {
            line.replace("\\", "/")
            for line in listed.stdout.splitlines()
            if line.strip()
        }
        implement_copies = [
            path for path in staged if path.endswith("implement/SKILL.md")
        ]
        assert implement_copies == [".agents/skills/implement/SKILL.md"]
        assert ".claude/skills/.gitignore" in staged
        assert ".claude/skills/implement/SKILL.md" not in staged
        assert not any(
            path.startswith(".claude/skills/implement/") for path in staged
        )


def test_init_into_git_initialised_directory_leaves_git_intact(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    git = shutil.which("git")
    if git is None:
        pytest.skip("git is required for the occupied-target acceptance case")
    target_dir = tmp_path / "occupied-app"
    target_dir.mkdir()
    subprocess.run(
        [git, "init"],
        cwd=target_dir,
        check=True,
        capture_output=True,
    )

    assert main(["init", "--yes", "--dir", str(target_dir)]) == 0
    assert (target_dir / ".git").is_dir()
    stamp = json.loads((target_dir / ".dev-ready.json").read_text(encoding="utf-8"))
    assert stamp["project_name"] == "occupied-app"
    capsys.readouterr()


def test_init_applies_project_names_and_fresh_secrets(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    generated_secrets: list[dict[str, str]] = []
    secret_keys = ("SECRET_KEY", "POSTGRES_PASSWORD", "FIRST_SUPERUSER_PASSWORD")
    for name in ("first-app", "second-app"):
        target = tmp_path / name
        assert main(["init", name, "--yes", "--dir", str(target)]) == 0
        capsys.readouterr()
        settings = dict(
            line.split("=", 1)
            for line in (target / ".env").read_text(encoding="utf-8").splitlines()
            if line and not line.startswith("#") and "=" in line
        )
        assert settings["PROJECT_NAME"].strip("\"'") == name
        secrets = {key: settings[key].strip("\"'") for key in secret_keys}
        assert all(value and value != "changethis" for value in secrets.values())
        generated_secrets.append(secrets)

    assert all(
        generated_secrets[0][key] != generated_secrets[1][key] for key in secret_keys
    )
