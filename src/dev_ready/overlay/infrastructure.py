"""Resolve infrastructure files implied by generation."""

from pathlib import Path

from dev_ready.manifest.models import BUILTIN_SKILL_NAMES, STACK_SKILL_NAMES

CANONICAL_SKILLS_ROOT: tuple[str, ...] = (".agents", "skills")

_INFRASTRUCTURE_SKILL_PATHS = (
    # Authored skills: `deploy` (ADR-034), the Verify Skill (ADR-037), and the
    # Start Skill (ADR-039).
    *(
        (Path("skills", name), Path(*CANONICAL_SKILLS_ROOT, name))
        for name in BUILTIN_SKILL_NAMES
    ),
    # Stack Skills (ADR-038): official framework skills vendored byte-identical
    # under `claude/skills/` by manifest `vendored` pins.
    *(
        (Path("claude", "skills", name), Path(*CANONICAL_SKILLS_ROOT, name))
        for name in STACK_SKILL_NAMES
    ),
)

# Agent Guard Hooks (ADR-036): one shared script, one thin config per agent.
_AGENT_GUARD_HOOK_PATHS = (
    (Path("hooks", "guard.py"), Path(".agents", "hooks", "guard.py")),
    (Path("hooks", "antigravity-hooks.json"), Path(".agents", "hooks.json")),
    (Path("hooks", "claude-settings.json"), Path(".claude", "settings.json")),
    (Path("hooks", "codex-hooks.json"), Path(".codex", "hooks.json")),
    (Path("hooks", "bob-settings.json"), Path(".bob", "settings.json")),
    # Project Guard Rules (ADR-037): user-owned; Update Mode never overwrites it.
    (Path("hooks", "project-rules.json"), Path(".agents", "hooks", "project-rules.json")),
)

_DOCUMENTATION_SCAFFOLD_PATHS = (
    (Path("docs", "architecture.md.tmpl"), Path("docs", "architecture.md")),
    (Path("docs", "requirements.md.tmpl"), Path("docs", "requirements.md")),
)


def infrastructure_skill_paths() -> tuple[tuple[Path, Path], ...]:
    """Return unconditional canonical skill paths shipped in every project."""
    return _INFRASTRUCTURE_SKILL_PATHS


def agent_guard_hook_paths() -> tuple[tuple[Path, Path], ...]:
    """Return the Agent Guard Hook script and per-agent configs shipped in every project."""
    return _AGENT_GUARD_HOOK_PATHS


def documentation_scaffold_paths() -> tuple[tuple[Path, Path], ...]:
    """Return the unconditional documentation scaffold paths."""
    return _DOCUMENTATION_SCAFFOLD_PATHS
