"""Repository hygiene tests for FR-61 (v1.0 simplification)."""

from __future__ import annotations

import os
import re
import tomllib
from pathlib import Path

import dev_ready

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_version_comes_from_package_metadata_only() -> None:
    pyproject = tomllib.loads(
        (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    )
    assert dev_ready.__version__ == pyproject["project"]["version"]

    init_source = (REPO_ROOT / "src" / "dev_ready" / "__init__.py").read_text(
        encoding="utf-8"
    )
    assert "importlib.metadata" in init_source
    assert not re.search(r'^__version__\s*=\s*["\']', init_source, flags=re.MULTILINE)


def test_runtime_dependencies_are_rich_only() -> None:
    pyproject_text = (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    pyproject = tomllib.loads(pyproject_text)
    deps = pyproject["project"]["dependencies"]
    assert len(deps) == 1
    assert deps[0].startswith("rich")
    assert "copier" not in pyproject_text.casefold()
    assert "questionary" not in pyproject_text.casefold()
    assert "prompt-toolkit" not in pyproject_text.casefold()

    lock_text = (REPO_ROOT / "uv.lock").read_text(encoding="utf-8")
    assert 'name = "copier"' not in lock_text
    assert 'name = "questionary"' not in lock_text


def test_repo_process_skills_and_claude_symlink() -> None:
    skills_dir = REPO_ROOT / ".agents" / "skills"
    kept = sorted(
        entry.name for entry in skills_dir.iterdir() if not entry.name.startswith(".")
    )
    assert kept == [
        "code-review",
        "domain-modeling",
        "grill-with-docs",
        "grilling",
        "implement",
        "release",
        "tdd",
        "to-spec",
    ]
    assert list(skills_dir.rglob("openai.yaml")) == []

    claude_skills = REPO_ROOT / ".claude" / "skills"
    assert claude_skills.is_symlink()
    assert os.readlink(claude_skills) == "../.agents/skills"
    assert claude_skills.resolve() == skills_dir.resolve()


def test_docs_layout_and_roadmap_budget() -> None:
    docs_dir = REPO_ROOT / "docs"
    roadmap = docs_dir / "roadmap.md"
    assert roadmap.is_file()
    assert len(roadmap.read_text(encoding="utf-8").splitlines()) < 60

    assert (docs_dir / "archive" / "version-plan.md").is_file()
    assert (docs_dir / "archive" / "requirements.md").is_file()
    for retired in (
        "version_overview",
        "handoff",
        "temp",
        "catalog-candidates.md",
        "assets",
        "version-plan.md",
    ):
        assert not (docs_dir / retired).exists(), f"retired path still exists: {retired}"


def test_pyproject_readme_is_readme_md_and_pypi_copy_is_absent() -> None:
    pyproject = tomllib.loads(
        (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    )
    assert pyproject["project"]["readme"] == "README.md"
    assert not (REPO_ROOT / "README-pypi.md").exists()


def test_ci_workflow_keeps_exactly_three_jobs() -> None:
    ci_text = (REPO_ROOT / ".github" / "workflows" / "ci.yml").read_text(
        encoding="utf-8"
    )
    jobs_block = ci_text.split("\njobs:\n", 1)[1]
    job_names = re.findall(r"^  ([a-z0-9-]+):\s*$", jobs_block, flags=re.MULTILINE)
    assert job_names == ["test", "vendored-drift", "generate-and-verify"]
