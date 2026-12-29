"""Offline tests: both sync scripts retry a Git download that timed out."""

from __future__ import annotations

import importlib.util
import subprocess
import time
from pathlib import Path
from types import ModuleType

import pytest

_SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"
_COMMIT = "a" * 40


@pytest.fixture(params=["sync_vendored", "sync_design_references"])
def script(request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    spec = importlib.util.spec_from_file_location(request.param, _SCRIPTS / f"{request.param}.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(time, "sleep", lambda seconds: None)
    return module


class _FakeGit:
    """Stand-in for `subprocess.run`: clones make a directory, checkouts can fail."""

    def __init__(self, target: Path, *, timeouts: int = 0, returncode: int = 0) -> None:
        self.target = target
        self.timeouts = timeouts
        self.returncode = returncode
        self.clones = 0
        self.checkouts = 0

    def __call__(self, cmd: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        if "clone" in cmd:
            assert not self.target.exists(), "a retry must start from an empty directory"
            (self.target / ".git").mkdir(parents=True)
            self.clones += 1
        elif "checkout" in cmd:
            self.checkouts += 1
            if self.checkouts <= self.timeouts:
                (self.target / ".git" / "index.lock").touch()
                raise subprocess.TimeoutExpired(cmd, 60)
            return subprocess.CompletedProcess(cmd, self.returncode, stdout="", stderr="bad pin")
        return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")


def test_a_timed_out_download_starts_again_from_a_fresh_clone(
    script: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    target = tmp_path / "cache" / "owner_repo"
    git = _FakeGit(target, timeouts=2)
    monkeypatch.setattr(subprocess, "run", git)

    script.clone_or_fetch("owner/repo", _COMMIT, target)

    assert (git.clones, git.checkouts) == (3, 3)
    assert not (target / ".git" / "index.lock").exists()


def test_a_download_that_always_times_out_fails_after_three_attempts(
    script: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    target = tmp_path / "cache" / "owner_repo"
    git = _FakeGit(target, timeouts=99)
    monkeypatch.setattr(subprocess, "run", git)

    with pytest.raises(RuntimeError, match="owner/repo timed out 3 times"):
        script.clone_or_fetch("owner/repo", _COMMIT, target)

    assert git.checkouts == 3


def test_any_other_git_failure_is_not_retried(
    script: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    target = tmp_path / "cache" / "owner_repo"
    git = _FakeGit(target, returncode=1)
    monkeypatch.setattr(subprocess, "run", git)

    with pytest.raises(RuntimeError, match="git checkout failed"):
        script.clone_or_fetch("owner/repo", _COMMIT, target)

    assert git.checkouts == 1
