"""Resolve infrastructure files implied by generation."""

from pathlib import Path

from dev_ready.manifest.models import BUILTIN_SKILL_NAMES, STACK_SKILL_NAMES

CANONICAL_SKILLS_ROOT: tuple[str, ...] = (".agents", "skills")

_INFRASTRUCTURE_SKILL_PATHS = (
    # Authored skills: `deploy` (ADR-034), the Verify Skill (ADR-037), the Guide
    # Skill (ADR-039), and the Second Review Skill (ADR-040).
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

# Start script (ADR-039): a plain script, not a skill, that starts the app and
# proves it answers; AGENTS.md and the Generation Skill point agents to it.
_START_SCRIPT_PATHS = (
    (Path("start", "start_app.py"), Path(".agents", "start", "start_app.py")),
)

# Browser Tool (ADR-039): one launcher for the pinned Playwright MCP image and
# one project-scoped MCP configuration per agent.
_BROWSER_TOOL_PATHS = (
    (Path("browser", "playwright_mcp.py.tmpl"), Path(".agents", "browser", "playwright_mcp.py")),
    (Path("browser", "claude-mcp.json"), Path(".mcp.json")),
    (Path("browser", "codex-config.toml"), Path(".codex", "config.toml")),
    (Path("browser", "antigravity-mcp.json"), Path(".agents", "mcp_config.json")),
    (Path("browser", "bob-mcp.json"), Path(".bob", "mcp.json")),
)

# A place for every feature (FR-101): the package that new features go into, the function
# that shows their tables to Alembic, and its test.
_FEATURE_PACKAGE_PATHS = tuple(
    (Path("backend", *parts), Path("backend", *parts))
    for parts in (
        ("app", "features", "__init__.py"),
        ("tests", "features", "__init__.py"),
        ("tests", "features", "test_load_models.py"),
    )
)

# The map of features (FR-103): a page for each thing the template already does.
_FEATURE_PAGE_PATHS = tuple(
    (Path("docs", "features", name), Path("docs", "features", name))
    for name in ("accounts.md", "items.md")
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


def start_script_paths() -> tuple[tuple[Path, Path], ...]:
    """Return the start script shipped in every project."""
    return _START_SCRIPT_PATHS


def browser_tool_paths() -> tuple[tuple[Path, Path], ...]:
    """Return the Browser Tool launcher and per-agent MCP configs shipped in every project."""
    return _BROWSER_TOOL_PATHS


def feature_package_paths() -> tuple[tuple[Path, Path], ...]:
    """Return the backend files that give every new feature its place."""
    return _FEATURE_PACKAGE_PATHS


def feature_page_paths() -> tuple[tuple[Path, Path], ...]:
    """Return the pages of the features that come with the template."""
    return _FEATURE_PAGE_PATHS


def documentation_scaffold_paths() -> tuple[tuple[Path, Path], ...]:
    """Return the unconditional documentation scaffold paths."""
    return _DOCUMENTATION_SCAFFOLD_PATHS
