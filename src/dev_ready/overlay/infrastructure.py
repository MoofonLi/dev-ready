"""Resolve infrastructure files implied by generation."""

from pathlib import Path

CANONICAL_SKILLS_ROOT: tuple[str, ...] = (".agents", "skills")

_INFRASTRUCTURE_SKILL_PATHS = (
    (Path("skills", "deploy"), Path(".agents", "skills", "deploy")),
)

_DOCUMENTATION_SCAFFOLD_PATHS = (
    (Path("docs", "architecture.md.tmpl"), Path("docs", "architecture.md")),
    (Path("docs", "requirements.md.tmpl"), Path("docs", "requirements.md")),
)


def infrastructure_skill_paths() -> tuple[tuple[Path, Path], ...]:
    """Return unconditional canonical skill paths shipped in every project."""
    return _INFRASTRUCTURE_SKILL_PATHS


def documentation_scaffold_paths() -> tuple[tuple[Path, Path], ...]:
    """Return the unconditional documentation scaffold paths."""
    return _DOCUMENTATION_SCAFFOLD_PATHS
