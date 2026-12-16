"""Behavior tests for the shared project-inspection seam."""

from dataclasses import replace
import os
from pathlib import Path
import shutil

import pytest

from dev_ready.inspection import ProjectExpectation, inspect_project
from dev_ready.manifest import ComponentCatalog, ItemPath, load_default_manifest
from dev_ready.intent import ProjectSelection
from project_factory import materialize_project_structure


MANIFEST = load_default_manifest()
CATALOG = MANIFEST.components


@pytest.mark.parametrize("forbidden_path", [".git", "copier.yml", ".pre-commit-config.yaml"])
def test_forbidden_paths_apply_to_generation(
    tmp_path: Path, forbidden_path: str
) -> None:
    path = tmp_path / forbidden_path
    if path.suffix:
        path.write_text("user-owned\n", encoding="utf-8")
    else:
        path.mkdir()

    generation_issues = inspect_project(
        tmp_path,
        CATALOG,
        ProjectExpectation.generation(ProjectSelection.empty()),
    )

    assert any(
        issue.category == "forbidden path present" and forbidden_path in issue.detail
        for issue in generation_issues
    )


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


def test_generation_inspection_aggregates_shared_structural_facts(tmp_path: Path) -> None:
    issues = inspect_project(
        tmp_path,
        CATALOG,
        ProjectExpectation.generation(ProjectSelection.empty()),
    )

    categories = {issue.category for issue in issues}
    assert "missing upstream path" in categories
    assert "missing overlay path" in categories
    assert "missing overlay file" in categories


def test_generation_inspection_requires_documentation_infrastructure(
    tmp_path: Path,
) -> None:
    selection = ProjectSelection.from_items(CATALOG, docs_items=frozenset())
    materialize_project_structure(tmp_path, CATALOG, selection)
    shutil.rmtree(tmp_path / "docs")

    issues = inspect_project(
        tmp_path,
        CATALOG,
        ProjectExpectation.generation(selection),
    )

    assert any(
        issue.category == "missing overlay directory"
        and "documentation directory 'docs/' is missing" in issue.detail
        for issue in issues
    )


def test_generation_inspection_rejects_unselected_catalog_paths(tmp_path: Path) -> None:
    leaked = tmp_path / ".agents" / "skills" / "security-audit" / "SKILL.md"
    leaked.parent.mkdir(parents=True)
    leaked.write_text("leak", encoding="utf-8")

    issues = inspect_project(
        tmp_path,
        CATALOG,
        ProjectExpectation.generation(ProjectSelection.empty()),
    )

    assert any(
        issue.category == "unexpected item path" and "security-audit" in issue.detail
        for issue in issues
    )


def test_generation_inspection_requires_the_development_loop_as_structure(
    tmp_path: Path,
) -> None:
    selection = ProjectSelection.empty()
    materialize_project_structure(tmp_path, CATALOG, selection)

    issues = inspect_project(
        tmp_path,
        CATALOG,
        ProjectExpectation.generation(selection),
    )

    assert any(
        issue.category == "missing item path"
        and "development loop item 'mattpocock'" in issue.detail
        for issue in issues
    )


def test_generation_inspection_requires_only_the_resolved_loop(tmp_path: Path) -> None:
    catalog = _catalog_with_second_loop()
    selection = ProjectSelection.default_set(catalog)
    materialize_project_structure(tmp_path, catalog, selection)

    issues = inspect_project(
        tmp_path,
        catalog,
        ProjectExpectation.generation(selection),
    )

    assert not any("alternate-loop" in issue.detail for issue in issues)


def test_generation_inspection_allows_selected_flow_to_own_a_shared_destination(
    tmp_path: Path,
) -> None:
    selection = ProjectSelection.from_items(
        CATALOG,
        skills=frozenset({"superpowers"}),
    )
    materialize_project_structure(tmp_path, CATALOG, selection)

    issues = inspect_project(
        tmp_path,
        CATALOG,
        ProjectExpectation.generation(selection),
    )

    assert not any(
        issue.category == "unexpected item path"
        and "addyosmani" in issue.detail
        and ".agents/skills/test-driven-development" in issue.detail
        for issue in issues
    )


def test_generation_inspection_rejects_unselected_assets_inside_a_shared_destination(
    tmp_path: Path,
) -> None:
    selection = ProjectSelection.from_items(
        CATALOG,
        skills=frozenset({"addyosmani"}),
    )
    materialize_project_structure(tmp_path, CATALOG, selection)
    stale_asset = (
        tmp_path
        / ".agents"
        / "skills"
        / "test-driven-development"
        / "writing-good-tests.md"
    )
    stale_asset.write_text("stale Superpowers asset\n", encoding="utf-8")

    issues = inspect_project(
        tmp_path,
        CATALOG,
        ProjectExpectation.generation(selection),
    )

    assert any(
        issue.category == "unexpected item path"
        and "superpowers" in issue.detail
        and "writing-good-tests.md" in issue.detail
        for issue in issues
    )


def test_inspection_reports_malformed_effect_target_as_a_fact(tmp_path: Path) -> None:
    target = tmp_path / "frontend" / "package.json"
    target.parent.mkdir(parents=True)
    target.write_text("[]", encoding="utf-8")
    selection = ProjectSelection.from_items(
        CATALOG,
        skills=frozenset({"react-doctor"}),
    )

    issues = inspect_project(
        tmp_path,
        CATALOG,
        ProjectExpectation.generation(selection),
    )

    assert any(
        issue.category == "invalid inject target" and "JSON object" in issue.detail
        for issue in issues
    )


def test_inspection_strips_template_suffix_from_catalog_assets(tmp_path: Path) -> None:
    selection = ProjectSelection.from_items(
        CATALOG,
        skills=frozenset({"mattpocock"}),
    )

    # Fake generation of mattpocock asset without .tmpl suffix (rendered destination path)
    asset_dir = tmp_path / "docs" / "agents"
    asset_dir.mkdir(parents=True)
    (asset_dir / "issue-tracker.md").write_text("tracker", encoding="utf-8")
    (asset_dir / "triage-labels.md").write_text("labels", encoding="utf-8")
    (asset_dir / "domain.md").write_text("domain", encoding="utf-8")

    issues = inspect_project(
        tmp_path,
        CATALOG,
        ProjectExpectation.generation(selection),
    )

    # Should not report missing asset issue-tracker.md.tmpl
    assert not any("issue-tracker.md.tmpl" in issue.detail for issue in issues)


def test_inspection_requires_the_selected_design_reference(tmp_path: Path) -> None:
    selection = ProjectSelection.from_items(
        CATALOG,
        docs_items=frozenset({"design-stripe"}),
    )

    issues = inspect_project(
        tmp_path,
        CATALOG,
        ProjectExpectation.generation(selection),
    )

    assert any(
        issue.category == "missing item path"
        and "docs item 'design-stripe'" in issue.detail
        for issue in issues
    )


def test_inspection_requires_claude_md_and_relative_claude_skills_symlink(
    tmp_path: Path,
) -> None:
    selection = ProjectSelection.from_items(
        CATALOG,
        skills=frozenset({"security-audit"}),
    )
    materialize_project_structure(tmp_path, CATALOG, selection)
    assert inspect_project(
        tmp_path,
        CATALOG,
        ProjectExpectation.generation(selection),
    ) == ()

    (tmp_path / "CLAUDE.md").unlink()
    (tmp_path / ".agents" / "skills" / "deploy" / "SKILL.md").unlink()
    (tmp_path / ".claude" / "skills").unlink()
    issues = inspect_project(
        tmp_path,
        CATALOG,
        ProjectExpectation.generation(selection),
    )
    assert any("CLAUDE.md" in issue.detail for issue in issues)
    assert any(".agents/skills/deploy/SKILL.md" in issue.detail for issue in issues)
    missing_link_issues = [
        issue for issue in issues if ".claude/skills" in issue.verification_message
    ]
    assert missing_link_issues
    assert "WSL" in missing_link_issues[0].verification_message
    assert "Windows Developer Mode" in missing_link_issues[0].verification_message


@pytest.mark.parametrize(
    "hook_file",
    [
        ".agents/hooks/guard.py",
        ".agents/hooks/project-rules.json",
        ".agents/hooks.json",
        ".claude/settings.json",
        ".codex/hooks.json",
        ".bob/settings.json",
    ],
)
def test_inspection_requires_every_agent_guard_hook_file(
    tmp_path: Path, hook_file: str
) -> None:
    selection = ProjectSelection.from_items(CATALOG, skills=frozenset({"security-audit"}))
    materialize_project_structure(tmp_path, CATALOG, selection)
    (tmp_path / hook_file).unlink()

    issues = inspect_project(tmp_path, CATALOG, ProjectExpectation.generation(selection))

    assert any(hook_file in issue.detail for issue in issues)


def test_inspection_requires_the_bob_skills_link(tmp_path: Path) -> None:
    selection = ProjectSelection.from_items(CATALOG, skills=frozenset({"security-audit"}))
    materialize_project_structure(tmp_path, CATALOG, selection)
    (tmp_path / ".bob" / "skills").unlink()

    issues = inspect_project(tmp_path, CATALOG, ProjectExpectation.generation(selection))

    missing = [issue for issue in issues if ".bob/skills" in issue.verification_message]
    assert missing
    assert "WSL" in missing[0].verification_message


def test_inspection_rejects_wrong_or_escaping_claude_skills_link(
    tmp_path: Path,
) -> None:
    selection = ProjectSelection.from_items(
        CATALOG,
        skills=frozenset({"security-audit"}),
    )
    materialize_project_structure(tmp_path, CATALOG, selection)
    link = tmp_path / ".claude" / "skills"
    link.unlink()
    outside = tmp_path.parent / "outside-dir"
    outside.mkdir(exist_ok=True)
    os.symlink(outside, link, target_is_directory=True)

    issues = inspect_project(
        tmp_path,
        CATALOG,
        ProjectExpectation.generation(selection),
    )
    assert any(
        issue.category == "security error" and ".claude/skills" in issue.detail
        for issue in issues
    )

    link.unlink()
    os.symlink(".agents/skills", link, target_is_directory=True)
    issues = inspect_project(
        tmp_path,
        CATALOG,
        ProjectExpectation.generation(selection),
    )
    assert any(".claude/skills" in issue.detail for issue in issues)


def test_inspection_requires_every_unconditional_stack_skill_directory(
    tmp_path: Path,
) -> None:
    selection = ProjectSelection.empty()
    materialize_project_structure(tmp_path, CATALOG, selection)
    shutil.rmtree(tmp_path / ".agents" / "skills" / "sqlmodel")

    issues = inspect_project(
        tmp_path,
        CATALOG,
        ProjectExpectation.generation(selection),
    )

    assert any(
        issue.category == "missing overlay directory"
        and ".agents/skills/sqlmodel" in issue.detail
        for issue in issues
    )


def test_inspection_rejects_symlinked_stack_skill_directory_and_subdirectory(
    tmp_path: Path,
) -> None:
    selection = ProjectSelection.empty()
    materialize_project_structure(tmp_path, CATALOG, selection)

    skill_dir = tmp_path / ".agents" / "skills" / "sqlmodel"
    real_dir = tmp_path / "real-sqlmodel"
    skill_dir.replace(real_dir)
    os.symlink(real_dir, skill_dir, target_is_directory=True)

    refs_dir = tmp_path / ".agents" / "skills" / "fastapi" / "references"
    real_refs = tmp_path / "real-refs"
    refs_dir.replace(real_refs)
    os.symlink(real_refs, refs_dir, target_is_directory=True)

    issues = inspect_project(
        tmp_path,
        CATALOG,
        ProjectExpectation.generation(selection),
    )

    assert any(
        issue.category == "invalid overlay directory"
        and ".agents/skills/sqlmodel" in issue.detail
        for issue in issues
    )
    assert any(
        ".agents/skills/fastapi/references/" in issue.detail
        for issue in issues
    )


def test_inspection_rejects_escaping_stack_skill_directory_symlink(
    tmp_path: Path,
) -> None:
    project = tmp_path / "project"
    project.mkdir()
    selection = ProjectSelection.empty()
    materialize_project_structure(project, CATALOG, selection)

    skill_dir = project / ".agents" / "skills" / "sqlmodel"
    outside = tmp_path / "outside-sqlmodel"
    skill_dir.replace(outside)
    os.symlink(outside, skill_dir, target_is_directory=True)

    issues = inspect_project(
        project,
        CATALOG,
        ProjectExpectation.generation(selection),
    )

    assert any(
        issue.category == "security error"
        and ".agents/skills/sqlmodel" in issue.detail
        for issue in issues
    )
