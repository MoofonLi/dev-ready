"""Shared read-only views of the default catalog for unit tests."""

from __future__ import annotations

from pathlib import PurePosixPath

from dev_ready.manifest import (
    INFRASTRUCTURE_SKILL_NAMES,
    ComponentCatalog,
    load_default_manifest,
)

FLOW_IDS: tuple[str, ...] = ("mattpocock", "superpowers", "addyosmani", "pstack")


def skill_owners(catalog: ComponentCatalog | None = None) -> dict[str, str]:
    """Map every `.agents/skills/<name>` the catalog can ship to its item id."""
    catalog = catalog or load_default_manifest().components
    return {
        PurePosixPath(path.dest).name: item.id
        for item in catalog["skills"]
        for path in item.paths
        if path.dest.startswith(".agents/skills/")
    }


def shipped_skill_ids(catalog: ComponentCatalog | None = None) -> frozenset[str]:
    """Every skill name any selection can ship, including the unconditional
    infrastructure skills (`deploy`, `verify`, `start`, and the Stack Skills)."""
    return frozenset(skill_owners(catalog)) | frozenset(INFRASTRUCTURE_SKILL_NAMES)
