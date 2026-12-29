"""Shared generated-project structure builder for verification and inspection tests."""

import os
from importlib import resources
from importlib.resources.abc import Traversable
from pathlib import Path

from dev_ready.inspection import AGENT_SKILL_LINKS, REQUIRED_UPSTREAM_PATHS
from dev_ready.overlay.code_rules import CODE_RULES
from dev_ready.overlay.infrastructure import (
    agent_guard_hook_paths,
    browser_tool_paths,
    feature_package_paths,
    feature_page_paths,
    start_script_paths,
    infrastructure_skill_paths,
)
from dev_ready.intent import ProjectSelection
from dev_ready.manifest import CATALOG_COMPONENTS, ComponentCatalog
from dev_ready.upstream_edits import UPSTREAM_EDITS

_DIRECTORY_ENTRIES = {"backend", "frontend"}


def _materialize_asset(source: Traversable, destination: Path) -> None:
    if source.is_dir():
        destination.mkdir(parents=True, exist_ok=True)
        for entry in source.iterdir():
            _materialize_asset(entry, destination / entry.name.removesuffix(".tmpl"))
        return
    destination.parent.mkdir(parents=True, exist_ok=True)
    content = "{}" if destination.suffix == ".json" else "stub"
    destination.write_text(content, encoding="utf-8")


def write_upstream_workflows(root: Path) -> None:
    """Give a fake upstream the actions whose versions the generator copies."""
    path = root / ".github" / "workflows" / "playwright.yml"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as workflow:
        workflow.write(
            "    - uses: actions/checkout@v7.0.1\n"
            "    - uses: oven-sh/setup-bun@v2.2.0\n"
            "      with:\n"
            "        bun-version: 1.3.12\n"
            "    - uses: actions/setup-python@v7.1.0\n"
            "    - uses: astral-sh/setup-uv@v10.4.0\n"
        )


def write_upstream_edit_targets(root: Path) -> None:
    """Give a fake upstream the lines that the generator replaces."""
    for relative, replacements in UPSTREAM_EDITS.items():
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(f"{old}\n" for old, _ in replacements), encoding="utf-8")
    (root / ".github" / "workflows" / "pre-commit.yml").write_text("name: x\n", encoding="utf-8")
    write_upstream_workflows(root)


def materialize_project_structure(
    root: Path,
    catalog: ComponentCatalog,
    selection: ProjectSelection,
) -> None:
    """Create one structurally valid local project for the given selection."""
    for relative in REQUIRED_UPSTREAM_PATHS:
        path = root / relative
        if relative in _DIRECTORY_ENTRIES:
            path.mkdir(parents=True, exist_ok=True)
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("stub", encoding="utf-8")

    (root / "AGENTS.md").write_text("# Project\n", encoding="utf-8")
    (root / "CLAUDE.md").write_text("@AGENTS.md\n", encoding="utf-8")
    (root / "README.md").write_text("# Readme\n", encoding="utf-8")
    (root / ".dev-ready.json").write_text("{}", encoding="utf-8")

    (root / "docs").mkdir(exist_ok=True)
    for _source, destination in (
        *agent_guard_hook_paths(),
        *start_script_paths(),
        *browser_tool_paths(),
        *feature_package_paths(),
        *feature_page_paths(),
    ):
        (root / destination).parent.mkdir(parents=True, exist_ok=True)
        (root / destination).write_text("{}", encoding="utf-8")
    (root / CODE_RULES).parent.mkdir(parents=True, exist_ok=True)
    (root / CODE_RULES).write_text("name: x\n", encoding="utf-8")
    templates = resources.files("dev_ready").joinpath("templates")
    for source, destination in infrastructure_skill_paths():
        _materialize_asset(templates.joinpath(*source.parts), root / destination)
    (root / ".agents" / "skills" / "deploy" / "SKILL.md").write_text(
        "---\nname: deploy\ndisable-model-invocation: true\n---\n",
        encoding="utf-8",
    )
    (root / ".agents" / "skills" / "verify" / "SKILL.md").write_text(
        "---\nname: verify\n---\n", encoding="utf-8"
    )

    for name in CATALOG_COMPONENTS:
        selected = selection.items(name)
        for item in catalog.get(name, ()):
            if item.id not in selected:
                continue
            for item_path in item.paths:
                source = resources.files("dev_ready").joinpath(
                    "templates", *item_path.src.split("/")
                )
                _materialize_asset(source, root / item_path.dest)
            if item.effect is not None:
                target = root / item.effect.target
                target.parent.mkdir(parents=True, exist_ok=True)
                if not target.exists():
                    target.write_text("{}", encoding="utf-8")
                item.effect.apply(root)

    for link in AGENT_SKILL_LINKS:
        link_path = root / link
        link_path.parent.mkdir(parents=True, exist_ok=True)
        if not link_path.is_symlink():
            os.symlink("../.agents/skills", link_path, target_is_directory=True)
