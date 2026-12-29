"""Retry a Git download that timed out (maintainer tooling, shared by the sync scripts)."""

from __future__ import annotations

import shutil
import subprocess
import sys
import time
from collections.abc import Callable
from pathlib import Path

MAX_ATTEMPTS = 3
RETRY_DELAY_SECONDS = 5


def retry_on_timeout(repo: str, target_dir: Path, download: Callable[[], None]) -> None:
    """Run `download`, starting again from an empty `target_dir` when it times out.

    Only `subprocess.TimeoutExpired` is retried; every other error is raised at
    once, so a wrong pin or real drift still fails immediately. An interrupted
    Git command can leave a lock or a half-written clone, hence the removal.
    Raises `RuntimeError` when every attempt timed out.
    """
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            download()
            return
        except subprocess.TimeoutExpired as error:
            print(
                f"{repo}: download timed out after {error.timeout:g}s "
                f"(attempt {attempt} of {MAX_ATTEMPTS})",
                file=sys.stderr,
            )
            if attempt == MAX_ATTEMPTS:
                raise RuntimeError(
                    f"download of {repo} timed out {MAX_ATTEMPTS} times"
                ) from error
        # Let the killed command's child processes exit before removing their files.
        time.sleep(RETRY_DELAY_SECONDS)
        if target_dir.exists():
            shutil.rmtree(target_dir)
