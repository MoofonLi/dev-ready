"""Generation-blocking verification over local project inspection."""

from collections.abc import Collection
import os
from pathlib import Path

from dev_ready.errors import VerificationError
from dev_ready.executable_modes import (
    declared_executable_paths,
    executable_mode_issues,
)
from dev_ready.inspection import (
    CLAUDE_SKILL_LINK,
    CLAUDE_SKILL_LINK_TARGET,
    FORBIDDEN_PATHS,
    REQUIRED_OVERLAY_PATHS,
    REQUIRED_UPSTREAM_PATHS,
    ProjectExpectation,
    inspect_project,
)
from dev_ready.intent import Answers
from dev_ready.manifest import ComponentCatalog, VendoredPin

__all__ = [
    "verify_project",
    "REQUIRED_UPSTREAM_PATHS",
    "REQUIRED_OVERLAY_PATHS",
    "FORBIDDEN_PATHS",
]


def verify_project(
    project_dir: Path,
    answers: Answers,
    catalog: ComponentCatalog,
    vendored: Collection[VendoredPin],
) -> None:
    """Materialize the Claude skills symlink, then verify the staging tree."""
    _ensure_claude_skill_link(project_dir)
    issues = inspect_project(
        project_dir,
        catalog,
        ProjectExpectation.generation(answers.selection),
    )
    if issues:
        raise VerificationError(issues[0].verification_message)
    mode_issues = executable_mode_issues(
        project_dir,
        declared_executable_paths(catalog, answers, vendored),
    )
    if mode_issues:
        raise VerificationError(f"generated project {mode_issues[0]}")


def _ensure_claude_skill_link(project_dir: Path) -> None:
    link_path = project_dir / CLAUDE_SKILL_LINK
    if link_path.is_symlink():
        return
    if link_path.exists():
        raise VerificationError(
            f"generated project cannot create symlink at {CLAUDE_SKILL_LINK.as_posix()}: "
            "path already exists"
        )
    try:
        link_path.parent.mkdir(parents=True, exist_ok=True)
        os.symlink(CLAUDE_SKILL_LINK_TARGET, link_path, target_is_directory=True)
    except OSError as error:
        raise VerificationError(
            f"failed to create symlink at {CLAUDE_SKILL_LINK.as_posix()}: {error}. "
            "Run dev-ready inside WSL or enable Windows Developer Mode."
        ) from error
