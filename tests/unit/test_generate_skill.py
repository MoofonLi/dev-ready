"""Contract tests for the repository-distributed dev-ready Agent Skill package."""

from __future__ import annotations

import json
import re
import shlex
import tomllib
from pathlib import Path
from typing import Literal, NamedTuple

import pytest

from dev_ready.cli import build_answers, build_parser
from dev_ready.intent import Answers, ProjectSelection
from dev_ready.manifest import load_default_manifest
from dev_ready.overlay import build_overlay_content, render_stamp

REPO_ROOT = Path(__file__).resolve().parents[2]
SKILL_DIR = REPO_ROOT / "skills" / "dev-ready"
SKILL_PATH = SKILL_DIR / "SKILL.md"
REFERENCES_DIR = SKILL_DIR / "references"
FLOWS_REF_PATH = REFERENCES_DIR / "flows.md"
ITEMS_REF_PATH = REFERENCES_DIR / "items.md"
PROJECT_CONTEXT_REF_PATH = REFERENCES_DIR / "project-context.md"
SETUP_REF_PATH = REFERENCES_DIR / "setup.md"
UPDATE_REF_PATH = REFERENCES_DIR / "update.md"
README_PATHS = (REPO_ROOT / "README.md", REPO_ROOT / "README-pypi.md")
ZH_README_PATH = REPO_ROOT / "README.zh-TW.md"
INSTALL_COMMAND = "npx skills add MoofonLi/dev-ready --skill dev-ready"
ISSUES_URL = "https://github.com/MoofonLi/dev-ready/issues"
MANIFEST = load_default_manifest()
CATALOG = MANIFEST.components


def _package_version() -> str:
    data = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    return str(data["project"]["version"])


class RepeatedFlowSurface(NamedTuple):
    path: Path
    flow_id: str
    field: Literal["description", "choose_when"]
    value_index: int | None
    minimum_count: int


REPEATED_FLOW_SURFACES = (
    RepeatedFlowSurface(FLOWS_REF_PATH, "mattpocock", "description", None, 1),
    RepeatedFlowSurface(FLOWS_REF_PATH, "mattpocock", "choose_when", None, 1),
    RepeatedFlowSurface(FLOWS_REF_PATH, "superpowers", "description", None, 1),
    RepeatedFlowSurface(FLOWS_REF_PATH, "superpowers", "choose_when", None, 1),
    RepeatedFlowSurface(FLOWS_REF_PATH, "addyosmani", "description", None, 1),
    RepeatedFlowSurface(FLOWS_REF_PATH, "addyosmani", "choose_when", None, 1),
    RepeatedFlowSurface(README_PATHS[0], "mattpocock", "description", None, 1),
    RepeatedFlowSurface(README_PATHS[0], "mattpocock", "choose_when", None, 1),
    RepeatedFlowSurface(README_PATHS[0], "superpowers", "description", None, 1),
    RepeatedFlowSurface(README_PATHS[0], "superpowers", "choose_when", None, 1),
    RepeatedFlowSurface(README_PATHS[0], "addyosmani", "description", None, 1),
    RepeatedFlowSurface(README_PATHS[0], "addyosmani", "choose_when", None, 1),
    RepeatedFlowSurface(README_PATHS[1], "mattpocock", "description", None, 1),
    RepeatedFlowSurface(README_PATHS[1], "mattpocock", "choose_when", None, 1),
    RepeatedFlowSurface(README_PATHS[1], "superpowers", "description", None, 1),
    RepeatedFlowSurface(README_PATHS[1], "superpowers", "choose_when", None, 1),
    RepeatedFlowSurface(README_PATHS[1], "addyosmani", "description", None, 1),
    RepeatedFlowSurface(README_PATHS[1], "addyosmani", "choose_when", None, 1),
)


def _frontmatter(text: str) -> dict[str, str]:
    opening, body, _rest = text.split("---", 2)
    assert opening == ""
    entries: dict[str, str] = {}
    for line in body.strip().splitlines():
        key, value = line.split(":", 1)
        entries[key.strip()] = value.strip()
    return entries


def _all_skill_files() -> tuple[Path, ...]:
    return (
        SKILL_PATH,
        FLOWS_REF_PATH,
        ITEMS_REF_PATH,
        PROJECT_CONTEXT_REF_PATH,
        SETUP_REF_PATH,
        UPDATE_REF_PATH,
    )


def _init_examples(text: str) -> list[str]:
    return re.findall(
        r"^uvx dev-ready==[^\s]+ init .+$",
        text,
        flags=re.MULTILINE,
    )


def _section(text: str, heading: str, level: int) -> str:
    prefix = "#" * level
    match = re.search(
        rf"^{prefix} {re.escape(heading)}\r?\n"
        rf"(?P<section>.*?)(?=^#{{1,{level}}} |\Z)",
        text,
        flags=re.MULTILINE | re.DOTALL,
    )
    assert match is not None
    return match.group("section")


def test_skill_package_layout_and_line_budget() -> None:
    for path in _all_skill_files():
        assert path.is_file(), f"missing skill package file: {path}"

    skill_text = SKILL_PATH.read_text(encoding="utf-8")
    assert len(skill_text.splitlines()) < 150

    metadata = _frontmatter(skill_text)
    assert metadata.keys() == {"name", "description"}
    assert metadata["name"] == "dev-ready"
    assert "FastAPI" in metadata["description"]
    assert len(metadata["description"]) <= 1024

    ref_files = sorted(p.name for p in REFERENCES_DIR.iterdir() if not p.name.startswith("."))
    assert ref_files == [
        "flows.md",
        "items.md",
        "project-context.md",
        "setup.md",
        "update.md",
    ]


def test_every_uvx_invocation_in_skill_package_is_pinned_to_pyproject_version() -> None:
    expected_version = _package_version()
    expected_token = f"uvx dev-ready=={expected_version}"
    found_any = False

    for path in _all_skill_files():
        text = path.read_text(encoding="utf-8")
        invocations = re.findall(r"uvx\s+dev-ready(?:==[^\s`\"']+)?", text)
        for invocation in invocations:
            found_any = True
            normalized = " ".join(invocation.split())
            assert normalized == expected_token, f"{path}: unpinned or mismatched {invocation!r}"

    assert found_any


def test_skill_examples_parse_cleanly_through_real_cli_parser() -> None:
    combined = "\n".join(p.read_text(encoding="utf-8") for p in _all_skill_files())
    examples = _init_examples(combined)
    assert len(examples) >= 3
    assert any("--with " in command for command in examples)
    assert any("--flow " in command for command in examples)

    expected_pkg = f"dev-ready=={_package_version()}"
    for command in examples:
        tokens = shlex.split(command)
        assert tokens[:2] == ["uvx", expected_pkg]
        args = build_parser().parse_args(tokens[2:])
        build_answers(args, CATALOG)


def test_skill_procedure_covers_all_ten_steps_and_fixed_stack_facts() -> None:
    text = SKILL_PATH.read_text(encoding="utf-8")
    normalized = " ".join(text.split())

    assert "Every dev-ready project uses FastAPI, React, PostgreSQL, and Docker Compose." in normalized
    assert "Every dev-ready project has a frontend." in normalized
    assert "The frontend is React." in normalized

    # Procedure obligations from FR-60(2):
    assert "user's language" in normalized or "developer's language" in normalized
    for tool in ("uv", "Docker", "git"):
        assert tool in text
    assert "never install" in normalized.casefold()
    for must_ask_topic in (
        "security-audit",
        "frontend-design",
        "react-doctor",
        "webapp-testing",
        "references/flows.md",
        "references/items.md",
        "references/project-context.md",
        "references/setup.md",
        "references/update.md",
    ):
        assert must_ask_topic in text
    assert "Project context" in text
    assert "FIRST_SUPERUSER" in text
    assert "git init" in text
    assert "docker compose run --rm backend bash scripts/prestart.sh" in text
    assert "docker compose watch" in text
    assert "new agent session" in normalized.casefold()


@pytest.mark.parametrize("surface", REPEATED_FLOW_SURFACES)
def test_repeated_flow_strings_quote_the_manifest_verbatim(
    surface: RepeatedFlowSurface,
) -> None:
    flow = next(item for item in CATALOG.loops() if item.id == surface.flow_id)
    values = (
        (flow.description,)
        if surface.field == "description"
        else flow.choose_when
    )
    if surface.value_index is not None:
        values = (values[surface.value_index],)
    text = surface.path.read_text(encoding="utf-8")
    for value in values:
        assert text.count(value) >= surface.minimum_count, (*surface, value)


def test_items_reference_matches_manifest_catalog() -> None:
    text = ITEMS_REF_PATH.read_text(encoding="utf-8")
    design_section = _section(text, "design items", 3)
    design_ids = set(re.findall(r"^- `([^`]+)`:", design_section, flags=re.MULTILINE))
    assert design_ids - {"frontend-design"} == {item.id for item in CATALOG["docs"]}
    assert "frontend-design" in design_ids

    skill_section = _section(text, "skill items", 3)
    skill_ids = set(re.findall(r"^- `([^`]+)`:", skill_section, flags=re.MULTILINE))
    assert skill_ids == {
        item.id
        for item in CATALOG["skills"]
        if item.kind != "development-loop" and item.id != "frontend-design"
    }


def test_project_context_reference_forbids_secrets_and_lists_fields() -> None:
    text = PROJECT_CONTEXT_REF_PATH.read_text(encoding="utf-8")
    lower = text.casefold()
    assert "## project context" in lower
    assert "password" in lower
    assert "key" in lower
    assert "never" in lower
    for topic in ("sensitive data", "flow", "design", "language"):
        assert topic in lower


def test_setup_reference_covers_superuser_and_per_flow_setup() -> None:
    text = SETUP_REF_PATH.read_text(encoding="utf-8")
    assert "FIRST_SUPERUSER" in text
    assert "FIRST_SUPERUSER_PASSWORD" in text
    assert "first start" in text.casefold()
    assert "looked up by email" in text.casefold()
    assert "setup-matt-pocock-skills" in text
    assert "superpowers" in text
    assert "addyosmani" in text


def test_update_reference_covers_stamp_v6_git_and_safe_skill_replacement() -> None:
    text = UPDATE_REF_PATH.read_text(encoding="utf-8")
    lower = text.casefold()
    assert ".dev-ready.json" in text
    assert "stamp_version" in text or "version 6" in lower
    assert "refuse" in lower
    assert "git" in lower
    assert ".agents/skills/" in text
    assert "diff" in lower
    assert "never touch" in lower
    assert ".env" in text
    assert "project context" in lower
    assert "dev_ready_version" in text


def test_distribution_skill_is_not_a_catalog_or_generated_overlay_asset(
    tmp_path: Path,
) -> None:
    assert "dev-ready" not in {
        item.id for items in CATALOG.values() for item in items
    }
    answers = Answers(
        project_name="skill-test",
        target_dir=tmp_path / "skill-test",
        selection=ProjectSelection.all(CATALOG),
    )
    content = build_overlay_content(answers, CATALOG)
    assert all("skills/dev-ready" not in path for path in content)

    stamp = json.loads(
        render_stamp(
            answers,
            MANIFEST.upstream["base_template"],
        )
    )
    assert stamp["stamp_version"] == 6
    assert "dev-ready" not in stamp["with"]
    assert stamp["flow"] == "mattpocock"


def test_skills_directory_ships_only_the_distributed_skill() -> None:
    skill_entries = sorted(
        path.name
        for path in (REPO_ROOT / "skills").iterdir()
        if not path.name.startswith(".")
    )
    assert skill_entries == ["dev-ready"]
    assert SKILL_PATH.is_file()


def test_public_readmes_are_skill_first_and_within_budget() -> None:
    absolute_link = re.compile(r"^(?:https?:|mailto:|#)")
    for path in README_PATHS:
        text = path.read_text(encoding="utf-8")
        assert len(text.splitlines()) < 100, path
        assert INSTALL_COMMAND in text, path
        assert ISSUES_URL in text, path
        assert "demo.gif" not in text, path
        assert "dev-ready check" not in text, path
        assert "dev-ready upgrade" not in text, path
        assert "WSL" in text, path

    pypi_text = README_PATHS[1].read_text(encoding="utf-8")
    destinations = [
        dest
        for pair in re.findall(
            r"\[[^\]]*\]\(([^)]+)\)|<((?:https?|mailto):[^>]+)>", pypi_text
        )
        for dest in pair
        if dest
    ]
    assert [d for d in destinations if not absolute_link.match(d)] == []

    zh_text = ZH_README_PATH.read_text(encoding="utf-8")
    assert INSTALL_COMMAND in zh_text
    assert "demo.gif" not in zh_text
    assert "uvx dev-ready upgrade" not in zh_text
    assert "WSL" in zh_text

