"""Deep, read-only inspection of generated-project structure."""

from __future__ import annotations

import os
from dataclasses import dataclass
from importlib import resources
from importlib.resources.abc import Traversable
from pathlib import Path, PurePosixPath

from dev_ready.catalog_effects import CatalogEffectError
from dev_ready.intent import ProjectSelection
from dev_ready.manifest import CATALOG_COMPONENTS, CatalogItem, ComponentCatalog, ItemPath
from dev_ready.overlay.code_rules import CODE_RULES
from dev_ready.overlay.infrastructure import (
    CANONICAL_SKILLS_ROOT,
    browser_tool_paths,
    feature_package_paths,
    feature_page_paths,
    infrastructure_skill_paths,
    start_script_paths,
)
from dev_ready.overlay.rendering import TEMPLATE_SUFFIX

CLAUDE_SKILL_LINK = Path(".claude", "skills")
BOB_SKILL_LINK = Path(".bob", "skills")
# Every committed relative skill symlink onto Canonical Content (ADR-015, ADR-036).
AGENT_SKILL_LINKS: tuple[Path, ...] = (CLAUDE_SKILL_LINK, BOB_SKILL_LINK)
SKILL_LINK_TARGET = "../.agents/skills"

REQUIRED_UPSTREAM_PATHS: tuple[str, ...] = (
    "backend",
    "frontend",
    "compose.yml",
    "compose.override.yml",
    ".env",
    ".env.example",
    "LICENSE",
)

REQUIRED_OVERLAY_PATHS: tuple[str, ...] = (".dev-ready.json",)

FORBIDDEN_PATHS: tuple[str, ...] = (
    ".git",
    "copier.yml",
    "copier.yaml",
    ".copier",
    ".copier-answers.yml",
    ".pre-commit-config.yaml",
)

_CORE_RULE_FILES = (
    "AGENTS.md",
    "CLAUDE.md",
    "README.md",
)

_CORE_HOOK_FILES = (
    ".agents/hooks/guard.py",
    ".agents/hooks/project-rules.json",
    ".agents/hooks.json",
    ".claude/settings.json",
    ".codex/hooks.json",
    ".bob/settings.json",
)

_CORE_TOOL_FILES = tuple(
    destination.as_posix()
    for _source, destination in (
        *start_script_paths(),
        *browser_tool_paths(),
        *feature_package_paths(),
        *feature_page_paths(),
    )
)


def _core_overlay_files() -> tuple[str, ...]:
    """Every file shipped unconditionally: rules, every packaged file of every
    infrastructure skill (`deploy`, `verify`, `guide`, `second-review`, and the Stack Skills),
    the Agent Guard Hooks, the start script, the Browser Tool, the feature package and
    pages, and the `code-rules` workflow."""
    skill_files = tuple(
        (destination / relative).as_posix()
        for source, destination in infrastructure_skill_paths()
        for relative in _resource_files(
            resources.files("dev_ready").joinpath("templates", *source.parts)
        )
    )
    return (*_CORE_RULE_FILES, *skill_files, *_CORE_HOOK_FILES, *_CORE_TOOL_FILES, CODE_RULES)


@dataclass(frozen=True)
class ProjectExpectation:
    """Structural state expected for a generated project."""

    selection: ProjectSelection
    exact_catalog_selection: bool
    forbid_template_repository_paths: bool

    @classmethod
    def generation(cls, selection: ProjectSelection) -> ProjectExpectation:
        return cls(
            selection=selection,
            exact_catalog_selection=True,
            forbid_template_repository_paths=True,
        )


@dataclass(frozen=True)
class ProjectIssue:
    """One observed mismatch, independent of CLI error/report policy."""

    category: str
    detail: str
    verification_detail: str | None = None

    @property
    def verification_message(self) -> str:
        return self.verification_detail or self.detail


def inspect_project(
    project_dir: Path,
    catalog: ComponentCatalog,
    expectation: ProjectExpectation,
) -> tuple[ProjectIssue, ...]:
    """Return every structural mismatch through one local-filesystem seam."""
    root = project_dir.resolve()
    issues: list[ProjectIssue] = []
    required_development_loop = expectation.selection.development_loop
    if expectation.exact_catalog_selection and not required_development_loop:
        required_development_loop = catalog.default_development_loop
    selected_catalog_assets = _selected_catalog_assets(
        catalog,
        expectation.selection,
        required_development_loop,
    )

    for relative in REQUIRED_UPSTREAM_PATHS:
        target = root / relative
        if not _is_safe(root, target):
            issues.append(_unsafe_path(relative))
        elif not target.exists():
            issues.append(
                ProjectIssue(
                    "missing upstream path",
                    f"required path {relative!r} is missing",
                    f"generated project is missing expected upstream path {relative!r}. "
                    "Likely cause: the upstream layout changed at the manifest-pinned "
                    "commit. Action: file an issue against dev-ready, or do not use this pin.",
                )
            )

    for relative in REQUIRED_OVERLAY_PATHS:
        target = root / relative
        if not _is_safe(root, target):
            issues.append(_unsafe_path(relative))
        elif not target.exists():
            issues.append(
                ProjectIssue(
                    "missing overlay path",
                    f"required path {relative!r} is missing",
                    f"generated project is missing required overlay path {relative!r}. "
                    "Likely cause: an overlay/stamp regression.",
                )
            )

    for _source, destination in infrastructure_skill_paths():
        skill_dir = root / destination
        rel = destination.as_posix()
        if not _is_safe(root, skill_dir):
            issues.append(_unsafe_path(rel))
        elif _contains_symlink(root, destination):
            issues.append(
                ProjectIssue(
                    "invalid overlay directory",
                    f"required directory {rel!r} must not be a symbolic link",
                )
            )
        elif not skill_dir.is_dir():
            issues.append(
                ProjectIssue(
                    "missing overlay directory",
                    f"required directory {rel!r} is missing",
                )
            )

    for relative in _core_overlay_files():
        target = root / relative
        if not _is_safe(root, target):
            issues.append(_unsafe_path(relative))
        elif _contains_symlink(root, Path(relative)) or not target.is_file():
            issues.append(
                ProjectIssue(
                    "missing overlay file",
                    f"required file {relative!r} is missing",
                )
            )
    if not (root / "docs").exists():
        issues.append(
            ProjectIssue(
                "missing overlay directory",
                "documentation directory 'docs/' is missing",
            )
        )
    if expectation.forbid_template_repository_paths:
        for relative in FORBIDDEN_PATHS:
            if (root / relative).exists():
                issues.append(
                    ProjectIssue(
                        "forbidden path present",
                        f"target directory contains forbidden path {relative!r}",
                        f"generated project contains forbidden path {relative!r} — an upstream "
                        "change reintroduced a template-repo leak (.git worktree or copier files). "
                        "Action: file an issue against dev-ready; do not use this pin.",
                    )
                )

    for name in CATALOG_COMPONENTS:
        selected = expectation.selection.items(name)
        for item in catalog.get(name, ()):
            is_development_loop = item.kind == "development-loop"
            expected = item.id in selected or (
                is_development_loop and item.id == required_development_loop
            )
            if expected or expectation.exact_catalog_selection:
                item_group = "development loop" if is_development_loop else name
                _inspect_item_paths(
                    root,
                    item_group,
                    item,
                    expected,
                    issues,
                    selected_catalog_assets,
                )
                _inspect_item_effect(root, item_group, item, expected, issues)

    for link in AGENT_SKILL_LINKS:
        _inspect_skill_link(root, link, issues)

    return tuple(issues)


def _inspect_skill_link(root: Path, link: Path, issues: list[ProjectIssue]) -> None:
    agent = link.parts[0].removeprefix(".")
    path_text = link.as_posix()
    link_path = root / link
    canonical_dir = root.joinpath(*CANONICAL_SKILLS_ROOT)

    if not link_path.is_symlink():
        if link_path.exists():
            issues.append(
                ProjectIssue(
                    f"invalid {agent} skill link",
                    f"path {path_text!r} must be a symbolic link to {SKILL_LINK_TARGET!r}",
                )
            )
            return
        issues.append(
            ProjectIssue(
                f"missing {agent} skill link",
                f"required symlink {path_text!r} is missing",
                f"generated project is missing required symlink {path_text!r} -> "
                f"{SKILL_LINK_TARGET!r}. Run dev-ready inside WSL or enable "
                "Windows Developer Mode.",
            )
        )
        return

    try:
        resolved = link_path.resolve()
        raw_target = os.readlink(link_path)
    except OSError:
        issues.append(
            ProjectIssue(
                f"invalid {agent} skill link",
                f"symlink {path_text!r} is unresolvable",
            )
        )
        return

    if not _is_safe(root, resolved):
        issues.append(_unsafe_path(path_text))
        return

    normalized_target = PurePosixPath(raw_target.replace("\\", "/")).as_posix()
    if normalized_target != SKILL_LINK_TARGET:
        issues.append(
            ProjectIssue(
                f"invalid {agent} skill link",
                f"symlink {path_text!r} points to {raw_target!r} instead of {SKILL_LINK_TARGET!r}",
            )
        )
        return

    if canonical_dir.is_symlink() or not canonical_dir.is_dir() or resolved != canonical_dir.resolve():
        issues.append(
            ProjectIssue(
                f"invalid {agent} skill link",
                f"symlink {path_text!r} must resolve to the '.agents/skills' directory",
            )
        )


def _inspect_item_paths(
    root: Path,
    name: str,
    item: CatalogItem,
    expected: bool,
    issues: list[ProjectIssue],
    selected_catalog_assets: frozenset[Path] = frozenset(),
) -> None:
    for item_path in item.paths:
        target = root / item_path.dest
        if not _is_safe(root, target):
            issues.append(
                ProjectIssue(
                    "security error",
                    f"item {item.id!r} destination {item_path.dest!r} escapes target directory",
                )
            )
            continue
        present = target.exists()
        if present and target.is_symlink():
            issues.append(
                ProjectIssue(
                    "invalid item path",
                    f"selected {name} item {item.id!r} path {item_path.dest!r} must not be a symbolic link",
                )
            )
            continue
        if expected and not present:
            detail = f"selected {name} item {item.id!r} path {item_path.dest!r} is missing"
            verification = (
                f"selected {name} item {item.id!r} is missing its path {item_path.dest!r}"
            )
            issues.append(ProjectIssue("missing item path", detail, verification))
        elif expected:
            source = _item_path_source(item_path)
            if source.is_dir():
                if not target.is_dir():
                    detail = (
                        f"selected {name} item {item.id!r} path {item_path.dest!r} "
                        "must be a directory"
                    )
                    issues.append(ProjectIssue("invalid item path", detail, detail))
                    continue
                for asset in _item_path_assets(item_path):
                    expected_file = root / asset
                    if not _is_safe(root, expected_file) or not expected_file.is_file():
                        detail = (
                            f"selected {name} item {item.id!r} asset "
                            f"{asset.as_posix()!r} is missing"
                        )
                        issues.append(ProjectIssue("missing item asset", detail, detail))
            elif source.is_file() and not target.is_file():
                detail = (
                    f"selected {name} item {item.id!r} asset {item_path.dest!r} is missing"
                )
                issues.append(ProjectIssue("missing item asset", detail, detail))
        elif not expected and present:
            source = _item_path_source(item_path)
            if source.is_dir() and target.is_dir():
                leftover_files = [
                    asset.as_posix()
                    for asset in _item_path_assets(item_path)
                    if (root / asset).exists() and asset not in selected_catalog_assets
                ]
                if leftover_files:
                    detail = (
                        f"unselected {name} item {item.id!r} left path "
                        f"{leftover_files[0]!r} in the output"
                    )
                    issues.append(ProjectIssue("unexpected item path", detail, detail))
            elif Path(item_path.dest) not in selected_catalog_assets:
                detail = (
                    f"unselected {name} item {item.id!r} left path "
                    f"{item_path.dest!r} in the output"
                )
                issues.append(ProjectIssue("unexpected item path", detail, detail))


def _selected_catalog_assets(
    catalog: ComponentCatalog,
    selection: ProjectSelection,
    required_development_loop: str | None,
) -> frozenset[Path]:
    assets: set[Path] = set()
    for name in CATALOG_COMPONENTS:
        selected = selection.items(name)
        for item in catalog.get(name, ()):
            expected = item.id in selected or (
                item.kind == "development-loop"
                and item.id == required_development_loop
            )
            if not expected:
                continue
            for item_path in item.paths:
                assets.update(_item_path_assets(item_path))
    return frozenset(assets)


def _item_path_source(item_path: ItemPath) -> Traversable:
    return resources.files("dev_ready").joinpath(
        "templates", *item_path.src.split("/")
    )


def _item_path_assets(item_path: ItemPath) -> tuple[Path, ...]:
    destination = Path(item_path.dest)
    source = _item_path_source(item_path)
    if source.is_dir():
        return tuple(destination / relative for relative in _resource_files(source))
    return (destination,)


def _resource_files(
    directory: Traversable, prefix: Path = Path()
) -> tuple[Path, ...]:
    files: list[Path] = []
    for entry in sorted(directory.iterdir(), key=lambda item: item.name):
        name = entry.name.removesuffix(TEMPLATE_SUFFIX) if not entry.is_dir() else entry.name
        relative = prefix / name
        if entry.is_dir():
            files.extend(_resource_files(entry, relative))
        elif entry.is_file():
            files.append(relative)
    return tuple(files)


def _inspect_item_effect(
    root: Path,
    name: str,
    item: CatalogItem,
    expected: bool,
    issues: list[ProjectIssue],
) -> None:
    if item.effect is None:
        return
    try:
        present = item.effect.is_present(root)
    except CatalogEffectError as error:
        issues.append(ProjectIssue("invalid inject target", str(error), str(error)))
        return
    if expected and not present:
        detail = (
            f"selected {name} item {item.id!r} is missing its inject effect "
            f"in {item.effect.target}"
        )
        issues.append(ProjectIssue("missing inject effect", detail, detail))
    elif not expected and present:
        detail = (
            f"unselected {name} item {item.id!r} left inject effect in {item.effect.target}"
        )
        issues.append(ProjectIssue("unexpected inject effect", detail, detail))


def _contains_symlink(root: Path, relative: Path) -> bool:
    current = root
    for part in relative.parts:
        current = current / part
        if current.is_symlink():
            return True
    return False


def _is_safe(root: Path, target: Path) -> bool:
    try:
        resolved = target.resolve()
        return resolved == root or root in resolved.parents
    except OSError:
        return False


def _unsafe_path(relative: str) -> ProjectIssue:
    detail = f"unsafe path traversal detected for path {relative!r}"
    return ProjectIssue("security error", detail, detail)
