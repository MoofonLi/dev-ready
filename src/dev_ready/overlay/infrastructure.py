"""Resolve infrastructure files implied by generation."""

from pathlib import Path

CANONICAL_SKILLS_ROOT: tuple[str, ...] = (".agents", "skills")

_DOCUMENTATION_SCAFFOLD_PATHS = (
    (Path("docs", "architecture.md.tmpl"), Path("docs", "architecture.md")),
    (Path("docs", "requirements.md.tmpl"), Path("docs", "requirements.md")),
)
_SKILL_INFRASTRUCTURE_PATHS = (
    (
        Path("skills", "setup-project"),
        Path(*CANONICAL_SKILLS_ROOT, "setup-project"),
    ),
)


def documentation_scaffold_paths() -> tuple[tuple[Path, Path], ...]:
    """Return the unconditional documentation scaffold paths."""
    return _DOCUMENTATION_SCAFFOLD_PATHS


def skill_infrastructure_paths() -> tuple[tuple[Path, Path], ...]:
    """Return unconditional canonical skills."""
    return _SKILL_INFRASTRUCTURE_PATHS
