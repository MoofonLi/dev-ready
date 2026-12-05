"""Behavior tests for the canonical generation-intent seam."""

from dataclasses import replace
import importlib
from pathlib import Path

import pytest

from dev_ready.errors import InvalidArgumentsError
from dev_ready.manifest import (
    CatalogItem,
    ComponentCatalog,
    DefaultSet,
    ItemPath,
    load_default_manifest,
)
from dev_ready.intent import Answers, ProjectSelection

CATALOG = load_default_manifest().components


def _catalog_with_second_loop() -> ComponentCatalog:
    current = next(
        item for item in CATALOG["skills"] if item.kind == "development-loop"
    )
    alternate = replace(
        current,
        id="alternate-loop",
        steps=("alternate-step",),
        paths=(
            ItemPath(
                src="claude/skills/alternate-loop",
                dest=".agents/skills/alternate-loop",
            ),
        ),
    )
    components = dict(CATALOG)
    components["skills"] = (*CATALOG["skills"], alternate)
    return ComponentCatalog(
        components,
        CATALOG.default_set,
    )


def test_handoff_is_not_a_generation_selection_axis() -> None:
    selection = ProjectSelection.all(CATALOG)

    with pytest.raises(ValueError, match="unknown selection"):
        selection.includes("handoff")
    assert not hasattr(selection, "handoff")


def test_default_set_is_the_loop_without_optional_items() -> None:
    selection = ProjectSelection.default_set(CATALOG)

    assert selection.development_loop == "mattpocock"
    assert selection.items("skills") == frozenset({"mattpocock"})
    assert selection.items("docs") == frozenset()
    assert selection.includes("docs") is False
    assert not hasattr(selection, "docs")
    assert not hasattr(selection, "categories")
    assert not hasattr(selection, "mcp")
    assert not hasattr(selection, "agent_targets")


def test_default_set_requires_declared_default_set() -> None:
    catalog = ComponentCatalog(dict(CATALOG), default_set=None)

    with pytest.raises(InvalidArgumentsError, match="Default Set"):
        ProjectSelection.default_set(catalog)


def test_second_loop_is_a_data_addition_with_one_resolved_default() -> None:
    catalog = _catalog_with_second_loop()

    default_selection = ProjectSelection.default_set(catalog)
    all_selection = ProjectSelection.all(catalog)
    alternate_selection = ProjectSelection.from_items(
        catalog,
        skills=frozenset({"alternate-loop"}),
    )

    for selection in (default_selection, all_selection):
        assert selection.development_loop == "mattpocock"
        assert "alternate-loop" not in selection.items("skills")

    assert alternate_selection.development_loop == "alternate-loop"
    assert "mattpocock" not in alternate_selection.items("skills")


def test_explicit_whole_catalog_selection_still_includes_every_enhancement() -> None:
    selection_default = ProjectSelection.all(CATALOG)
    expected_mattpocock = frozenset(
        item.id
        for item in CATALOG["skills"]
        if item.kind != "development-loop" or item.id == "mattpocock"
    )
    assert selection_default.items("skills") == expected_mattpocock
    assert selection_default.items("docs") == frozenset(item.id for item in CATALOG["docs"])
    assert selection_default.development_loop == "mattpocock"

    selection_superpowers = ProjectSelection.all(CATALOG, development_loop="superpowers")
    expected_superpowers = frozenset(
        item.id
        for item in CATALOG["skills"]
        if item.kind != "development-loop" or item.id == "superpowers"
    )
    assert selection_superpowers.items("skills") == expected_superpowers
    assert selection_superpowers.development_loop == "superpowers"


def test_from_items_rejects_unknown_development_loop() -> None:
    with pytest.raises(InvalidArgumentsError, match="unknown Engineering Flow"):
        ProjectSelection.from_items(CATALOG, development_loop="unknown-loop")


def test_answers_rejects_invalid_project_name_at_its_interface() -> None:
    with pytest.raises(InvalidArgumentsError, match="invalid project name"):
        Answers(
            project_name="../evil",
            target_dir=Path("evil"),
            selection=ProjectSelection.default_set(CATALOG),
        )


def test_canonical_selection_rejects_unknown_catalog_items() -> None:
    with pytest.raises(InvalidArgumentsError, match="unknown skills item"):
        ProjectSelection.from_items(CATALOG, skills=frozenset({"nonexistent-skill"}))

    with pytest.raises(InvalidArgumentsError, match="unknown docs item"):
        ProjectSelection.from_items(CATALOG, docs_items=frozenset({"nonexistent-doc"}))


def _dependency_catalog() -> ComponentCatalog:
    def item(item_id: str, *requires: str) -> CatalogItem:
        return CatalogItem(
            id=item_id,
            description=item_id,
            mode="builtin",
            license="MIT",
            paths=(ItemPath(src=item_id, dest=item_id),),
            requires=requires,
        )

    return ComponentCatalog(
        {
            "skills": (
                item("review"),
                item("tdd", "review"),
                item("mattpocock", "tdd"),
                item("standalone"),
                item("frontend-design"),
            ),
            "docs": (item("design-ibm", "frontend-design"),),
        },
        default_set=DefaultSet(development_loop="mattpocock"),
    )


def test_selection_resolves_transitive_requirements() -> None:
    selection = ProjectSelection.from_items(
        _dependency_catalog(), skills=frozenset({"mattpocock"})
    )

    assert selection.skills == frozenset({"mattpocock", "tdd", "review"})


def test_selection_resolves_requirements_across_components() -> None:
    selection = ProjectSelection.from_items(
        _dependency_catalog(), docs_items=frozenset({"design-ibm"})
    )

    assert selection.docs_items == frozenset({"design-ibm"})
    assert "frontend-design" in selection.skills


def test_real_catalog_pairs_design_reference_with_frontend_design() -> None:
    selection = ProjectSelection.from_items(CATALOG, docs_items=frozenset({"design-ibm"}))

    assert selection.docs_items == frozenset({"design-ibm"})
    assert "frontend-design" in selection.skills


def test_project_selection_does_not_parse_flags() -> None:
    assert not hasattr(ProjectSelection, "from_flags")
    assert not hasattr(ProjectSelection, "from_recorded_items")
    assert not hasattr(ProjectSelection, "agent_targets_from_flag")


def test_prompts_package_is_removed() -> None:
    with pytest.raises(ModuleNotFoundError):
        importlib.import_module("dev_ready.prompts")
    src = Path(__file__).resolve().parents[2] / "src" / "dev_ready"
    for py_file in src.rglob("*.py"):
        text = py_file.read_text(encoding="utf-8")
        assert "dev_ready.prompts" not in text, str(py_file)
