"""Unit tests for dev_ready.overlay (no network, filesystem confined to tmp_path)."""

from importlib import resources
from pathlib import Path
import re
from dataclasses import replace

import pytest

import json
import tomllib

from catalog_helpers import FLOW_IDS
from dev_ready import __version__
from dev_ready.errors import InvalidArgumentsError, OverlayError
from dev_ready.manifest import (
    INFRASTRUCTURE_SKILL_NAMES,
    CatalogItem,
    ComponentCatalog,
    ItemPath,
    UpstreamPin,
    load_default_manifest,
)
from dev_ready.overlay import (
    apply_overlay as _apply_overlay,
    build_overlay_content,
    render_stamp,
)
from dev_ready.intent import Answers, ProjectSelection
from project_factory import write_upstream_workflows

MANIFEST = load_default_manifest()
CATALOG = MANIFEST.components
PIN = UpstreamPin(
    repo="fastapi/full-stack-fastapi-template",
    ref="master",
    commit="4cd0d9e51aebd1af6f82d91ad0df4c9e41f4dea2",
    license="MIT",
)


def apply_overlay(*args: object, **kwargs: object) -> list[Path]:
    """Call the production seam with the test manifest's required metadata."""
    if len(args) < 5:
        kwargs.setdefault("vendored", MANIFEST.vendored)
    write_upstream_workflows(args[1])  # type: ignore[arg-type]
    return _apply_overlay(*args, **kwargs)  # type: ignore[arg-type]


def _answers(
    tmp_path: Path,
    *,
    project_name: str = "my-app",
    include_skills: bool = True,
    include_docs: bool = True,
    skills_items: frozenset[str] = frozenset({"security-audit"}),
    docs_items: frozenset[str] = frozenset({"design-stripe", "design-linear"}),
) -> Answers:
    return Answers(
        project_name=project_name,
        target_dir=tmp_path / "my-app",
        selection=ProjectSelection.from_items(
            CATALOG,
            skills=skills_items if include_skills else frozenset(),
            docs_items=docs_items if include_docs else frozenset(),
        ),
    )


def _selection_case(
    selection_name: str,
    *,
    mixed_skills: frozenset[str],
) -> ProjectSelection:
    if selection_name == "everything":
        return ProjectSelection.all(CATALOG)
    if selection_name == "nothing":
        return ProjectSelection.empty()
    assert selection_name == "mixed"
    return ProjectSelection.from_items(
        CATALOG,
        skills=mixed_skills,
    )



def test_happy_path_writes_every_component_with_substitution(tmp_path: Path) -> None:
    project_dir = tmp_path / "project"
    project_dir.mkdir()

    written = apply_overlay(_answers(tmp_path), project_dir, CATALOG, PIN)



    assert (project_dir / "AGENTS.md").exists()
    assert (project_dir / "CLAUDE.md").exists()
    assert (project_dir / "README.md").exists()
    assert (project_dir / ".agents" / "skills" / "security-audit" / "SKILL.md").exists()
    assert not (project_dir / ".claude" / "skills" / ".gitignore").exists()
    assert not (project_dir / ".windsurf").exists()
    assert not (project_dir / ".claude" / "skills" / "security-audit" / "SKILL.md").exists()
    assert (project_dir / ".mcp.json").is_file()
    assert (project_dir / "docs" / "architecture.md").exists()
    assert (project_dir / "docs" / "requirements.md").exists()
    assert not (project_dir / "docs" / "handoffs").exists()

    for path in written:
        assert not path.is_absolute()
        assert (project_dir / path).exists()
        assert not str(path).endswith(".tmpl")

    claude_md = (project_dir / "CLAUDE.md").read_text(encoding="utf-8")
    assert claude_md == "@AGENTS.md\n"
    agents_md = (project_dir / "AGENTS.md").read_text(encoding="utf-8")
    assert "my-app" in agents_md
    assert "{{" not in agents_md
    assert "Handoff Protocol" not in agents_md

    architecture = (project_dir / "docs" / "architecture.md").read_text(encoding="utf-8")
    assert "my-app" in architecture
    assert "{{" not in architecture

    readme = (project_dir / "README.md").read_text(encoding="utf-8")
    assert "`AGENTS.md`" in readme
    assert "`CLAUDE.md` — guidance" not in readme


def test_default_set_tree_contains_structure_and_no_enhancements(tmp_path: Path) -> None:
    project_dir = tmp_path / "default-set"
    project_dir.mkdir()
    answers = Answers(
        "my-app",
        project_dir,
        ProjectSelection.default_set(CATALOG),
    )

    apply_overlay(answers, project_dir, CATALOG, PIN)

    assert (project_dir / ".agents" / "skills" / "implement" / "SKILL.md").is_file()
    assert (project_dir / "docs" / "architecture.md").is_file()
    assert (project_dir / "docs" / "requirements.md").is_file()
    assert not (project_dir / ".agents" / "skills" / "security-audit").exists()
    assert (project_dir / ".mcp.json").is_file()
    assert not (project_dir / "docs" / "design-stripe.md").exists()
    assert not (project_dir / "docs" / "design-linear.md").exists()

    generated_text = "\n".join(
        path.read_text(encoding="utf-8")
        for path in project_dir.rglob("*")
        if path.is_file() and path.suffix in {".md", ".json", ".yaml"}
    )
    assert "setup-matt-pocock-skills" in generated_text


def test_overlay_still_rejects_a_genuine_duplicate_destination(tmp_path: Path) -> None:
    colliding = CatalogItem(
        id="collision",
        description="Destination collides with overlay README.md.",
        mode="builtin",
        license="MIT",
        paths=(ItemPath(src="readme/README.md.tmpl", dest="README.md"),),
    )
    catalog = ComponentCatalog(
        {
            "skills": (*CATALOG["skills"], colliding),
            "docs": CATALOG["docs"],
        },
        CATALOG.default_set,
        images=CATALOG.images,
    )
    selection = ProjectSelection.from_items(
        catalog,
        skills=frozenset({"mattpocock", "collision"}),
    )

    with pytest.raises(OverlayError, match="overlay destination collision: README.md"):
        build_overlay_content(Answers("my-app", tmp_path / "project", selection), catalog)


def test_setup_skill_arrives_through_the_mandatory_development_loop(
    tmp_path: Path,
) -> None:
    project_dir = tmp_path / "setup-selected"
    project_dir.mkdir()
    selection = ProjectSelection.default_set(CATALOG)

    apply_overlay(Answers("my-app", project_dir, selection), project_dir, CATALOG, PIN)

    assert (
        project_dir
        / ".agents"
        / "skills"
        / "setup-matt-pocock-skills"
        / "SKILL.md"
    ).is_file()
    assert (project_dir / "docs" / "agents" / "issue-tracker.md").is_file()
    assert (project_dir / "docs" / "agents" / "domain.md").is_file()
    code_review = (
        project_dir / ".agents" / "skills" / "code-review" / "SKILL.md"
    ).read_text(encoding="utf-8")
    assert "run `/setup-matt-pocock-skills`" in code_review


@pytest.mark.parametrize("selection_name", ["everything", "nothing", "mixed"])
def test_no_selection_writes_handoff_protocol_paths(
    tmp_path: Path, selection_name: str
) -> None:
    selection = _selection_case(
        selection_name,
        mixed_skills=frozenset({"mattpocock"}),
    )

    project_dir = tmp_path / selection_name
    (project_dir / "frontend").mkdir(parents=True)
    (project_dir / "frontend" / "package.json").write_text(
        json.dumps({"scripts": {}, "devDependencies": {}}), encoding="utf-8"
    )
    answers = Answers("my-app", project_dir, selection)

    apply_overlay(answers, project_dir, CATALOG, PIN)

    generated_paths = {
        path.relative_to(project_dir) for path in project_dir.rglob("*")
    }
    assert all(path.parts[:2] != ("docs", "handoffs") for path in generated_paths)


@pytest.mark.parametrize("selection_name", ["everything", "nothing", "mixed"])
def test_no_selection_writes_project_orientation_skill(
    tmp_path: Path, selection_name: str
) -> None:
    selection = _selection_case(
        selection_name,
        mixed_skills=frozenset({"security-audit"}),
    )

    project_dir = tmp_path / selection_name
    (project_dir / "frontend").mkdir(parents=True)
    (project_dir / "frontend" / "package.json").write_text(
        json.dumps({"scripts": {}, "devDependencies": {}}), encoding="utf-8"
    )
    answers = Answers("my-app", project_dir, selection)

    apply_overlay(answers, project_dir, CATALOG, PIN)

    generated_paths = {
        path.relative_to(project_dir) for path in project_dir.rglob("*")
    }
    assert all("project-orientation" not in path.parts for path in generated_paths)


@pytest.mark.parametrize("selection_name", ["everything", "nothing", "mixed"])
def test_overlay_never_writes_setup_project_skill(
    tmp_path: Path, selection_name: str
) -> None:
    selection = _selection_case(
        selection_name,
        mixed_skills=frozenset({"security-audit"}),
    )
    content = build_overlay_content(
        Answers("my-app", tmp_path / selection_name, selection), CATALOG
    )

    assert all("setup-project" not in path for path in content)


def test_apply_overlay_writes_v6_stamp_without_inventory(tmp_path: Path) -> None:
    project_dir = tmp_path / "project"
    project_dir.mkdir()
    apply_overlay(_answers(tmp_path), project_dir, CATALOG, PIN)

    stamp = json.loads((project_dir / ".dev-ready.json").read_text(encoding="utf-8"))
    assert stamp == {
        "stamp_version": 6,
        "dev_ready_version": __version__,
        "upstream": {"repo": PIN.repo, "commit": PIN.commit},
        "project_name": "my-app",
        "flow": "mattpocock",
        "with": ["design-linear", "design-stripe", "frontend-design", "security-audit"],
    }


def test_overlay_writes_no_agent_target_skill_md(tmp_path: Path) -> None:
    content = build_overlay_content(_answers(tmp_path), CATALOG)

    agent_skill_md = [
        path
        for path in content
        if path.endswith("/SKILL.md") and not path.startswith(".agents/skills/")
    ]
    assert agent_skill_md == []
    assert ".claude/skills/.gitignore" not in content
    assert content["CLAUDE.md"] == b"@AGENTS.md\n"


def test_agents_md_contains_changing_configuration_rule_provenance_and_project_context(
    tmp_path: Path,
) -> None:
    content = build_overlay_content(_answers(tmp_path), CATALOG)
    agents_md = content["AGENTS.md"].decode("utf-8")

    assert "## Changing configuration" in agents_md
    changing = agents_md.split("## Changing configuration\n", 1)[1].split("\n## ", 1)[0]
    assert ".env" in changing
    assert "FASTAPI_ENV=development" in changing
    assert "first start" in changing
    assert "looked up by email" in changing
    assert "has no effect unless the database is reset" in changing
    assert "Never set `ENABLE_PRIVATE_ROUTES`" in changing
    assert "Mailpit" in changing
    assert "deployment.md" in changing
    assert "deployment-docker-compose.md" in changing
    assert "When you change project configuration" not in agents_md
    standards = agents_md.split("## Standards Source\n", 1)[1].split("\n## ", 1)[0]
    assert "**Guardrail Ratchet**" in standards
    assert "`## Project context`" in standards
    assert "`.agents/skills/<name>/`" in standards
    assert "`.agents/hooks/project-rules.json`" in standards
    assert "`/verify`" in standards
    assert "**Verification Evidence.**" in standards
    assert "**When something is broken**, read that section of the `verify` skill before changing" in standards
    assert "Only look at the owner's site" in standards
    assert (
        f"Generated by dev-ready {__version__}. Every file is yours to edit. "
        "To pull newer dev-ready skills, ask your agent to run the dev-ready "
        "skill's update mode; there is no `dev-ready upgrade` command."
    ) in agents_md

    tail = agents_md.split("## Project context\n", 1)[1].strip()
    assert tail != ""
    assert "\n## " not in tail
    assert "dev-ready skill" in tail
    assert len(tail.splitlines()) == 1


def test_readme_includes_deployment_configuration_pointer_and_keeps_mattpocock_docs(
    tmp_path: Path,
) -> None:
    manifest = load_default_manifest()
    content = build_overlay_content(_answers(tmp_path), manifest.components)

    assert "docs/agents/mattpocock.md" not in content
    assert "docs/agents/issue-tracker.md" in content
    assert "docs/agents/triage-labels.md" in content
    assert "docs/agents/domain.md" in content

    readme = content["README.md"].decode("utf-8")
    assert "## Deployment configuration" in readme
    assert "SMTP_HOST" in readme
    assert "SENTRY_DSN" in readme
    assert "Mailpit" in readme
    assert "deployment.md" in readme
    assert "deployment-docker-compose.md" in readme
    assert "{{" not in readme
    assert "}}" not in readme


@pytest.mark.parametrize(
    ("flag", "missing_path", "sibling_paths"),
    [
        (
            "include_skills",
            Path(".agents") / "skills" / "security-audit" / "SKILL.md",
            [Path("docs") / "design-stripe.md", Path("docs") / "architecture.md"],
        ),
        (
            "include_docs",
            Path("docs") / "design-stripe.md",
            [
                Path(".agents") / "skills" / "security-audit" / "SKILL.md",
                Path("CLAUDE.md"),
                Path("docs") / "architecture.md",
            ],
        ),
    ],
)
def test_component_flag_skips_exactly_its_component(
    tmp_path: Path, flag: str, missing_path: Path, sibling_paths: list[Path]
) -> None:
    project_dir = tmp_path / "project"
    project_dir.mkdir()

    apply_overlay(_answers(tmp_path, **{flag: False}), project_dir, CATALOG, PIN)

    assert (project_dir / "CLAUDE.md").exists()
    assert not (project_dir / missing_path).exists()
    for sibling in sibling_paths:
        assert (project_dir / sibling).exists()


def test_mandatory_loop_is_present_with_all_enhancements_disabled(tmp_path: Path) -> None:
    project_dir = tmp_path / "project"
    project_dir.mkdir()

    written = apply_overlay(
        _answers(tmp_path, include_skills=False, include_docs=False),
        project_dir,
        CATALOG,
        PIN,
    )

    assert Path(".agents/skills/implement/SKILL.md") in written
    assert (project_dir / "AGENTS.md").exists()
    assert (project_dir / "CLAUDE.md").exists()
    assert (project_dir / "README.md").exists()
    assert (project_dir / ".dev-ready.json").exists()
    assert not (project_dir / ".claude" / "skills" / ".gitignore").exists()
    assert not (project_dir / ".claude" / "skills" / "implement" / "SKILL.md").exists()
    assert (project_dir / ".agents" / "skills" / "implement" / "SKILL.md").is_file()
    assert (project_dir / ".mcp.json").is_file()
    assert (project_dir / "docs" / "architecture.md").is_file()
    assert (project_dir / "docs" / "requirements.md").is_file()
    assert "docs/architecture.md" in (project_dir / "AGENTS.md").read_text(
        encoding="utf-8"
    )


@pytest.mark.parametrize("include_docs", [False, True])
def test_mandatory_engineering_flow_renders_independently_of_documentation_items(
    tmp_path: Path,
    include_docs: bool,
) -> None:
    project_dir = tmp_path / "project"
    project_dir.mkdir()
    answers = _answers(
        tmp_path,
        skills_items=frozenset(),
        include_docs=include_docs,
    )

    apply_overlay(answers, project_dir, CATALOG, PIN)

    claude_md = (project_dir / "CLAUDE.md").read_text(encoding="utf-8")
    assert claude_md == "@AGENTS.md\n"
    agents_md = (project_dir / "AGENTS.md").read_text(encoding="utf-8")
    assert not (project_dir / "docs" / "handoffs").exists()
    assert (project_dir / ".agents" / "skills" / "to-spec" / "SKILL.md").is_file()
    assert not (project_dir / ".claude" / "skills" / ".gitignore").exists()
    assert not (project_dir / ".claude" / "skills" / "to-spec" / "SKILL.md").exists()
    assert (project_dir / "docs" / "agents" / "issue-tracker.md").is_file()
    assert (project_dir / "docs" / "architecture.md").is_file()
    assert (project_dir / "docs" / "requirements.md").is_file()
    assert "## Handoff Protocol" not in agents_md
    assert "## Engineering Flow" in agents_md
    assert "docs/architecture.md" in agents_md
    assert "## Process-v2 role mapping" not in agents_md

    tracker = (project_dir / "docs" / "agents" / "issue-tracker.md").read_text(
        encoding="utf-8"
    )
    assert "docs/specs/" not in tracker
    assert "docs/handoffs/" not in tracker
    assert ".scratch/" in tracker

    architecture = (project_dir / "docs" / "architecture.md").read_text(
        encoding="utf-8"
    )
    for heading in ("## System Overview", "## Module Boundary", "## Dependency Rules"):
        assert heading in architecture
    assert "`tech_lead`" not in architecture

    assert "{{" not in agents_md


def test_flow_without_extras_renders_chain_sentence_only(
    tmp_path: Path,
) -> None:
    loop = next(item for item in CATALOG.loops() if item.id == "mattpocock")
    fixture_loop = replace(
        loop,
        id="fixture-flow",
        convention=None,
    )
    catalog = ComponentCatalog(
        {
            component: tuple(
                fixture_loop if item.id == loop.id else item
                for item in CATALOG.get(component, ())
            )
            for component in CATALOG
        },
        replace(CATALOG.default_set, development_loop="fixture-flow"),
        CATALOG.announced_loops,
        images=CATALOG.images,
    )
    selection = ProjectSelection.from_items(
        catalog,
        skills=frozenset({"fixture-flow"}),
    )

    content = build_overlay_content(
        Answers("my-app", tmp_path / "project", selection), catalog
    )
    agents_md = content["AGENTS.md"].decode("utf-8")
    guidance = agents_md.split("## Engineering Flow\n", 1)[1].split(
        "\n\n## Architecture documentation", 1
    )[0]
    assert guidance == (
        "\nThe default Flow Chain is `grill-with-docs` → "
        "`to-spec` → `to-tickets` → (`implement` or `implement-spec`) → "
        "`improve-codebase-architecture`. Every step is user-invoked."
    )
    assert "docs/agents/convention.md" not in content


def test_engineering_flow_guidance_states_the_exact_chain_and_skip_rule(
    tmp_path: Path,
) -> None:
    content = build_overlay_content(_answers(tmp_path), CATALOG)
    agents_md = content["AGENTS.md"].decode("utf-8")

    guidance = agents_md.split("## Engineering Flow\n", 1)[1].split(
        "\n\n## Architecture documentation", 1
    )[0]
    assert guidance == (
        "\nThe default Flow Chain is `grill-with-docs` → "
        "`to-spec` → `to-tickets` → (`implement` or `implement-spec`) → "
        "`improve-codebase-architecture`. Every step is user-invoked.\n\n"
        "Start at `implement` when the change adds no "
        "behaviour a user can observe — a rename, a formatting fix, a dependency "
        "bump, or a test for behaviour that already works. Start at "
        "`grill-with-docs` for everything else. "
        "A step may reach for `tdd`, `code-review`, `diagnosing-bugs`, "
        "`codebase-design`, or `domain-modeling` as a tool; those tools are not "
        "additional chain entries. `implement` and `implement-spec` both end with "
        "`/verify` and its "
        "Verification Evidence whenever the change is observable.\n\nTracker and domain "
        "conventions are in `docs/agents/issue-tracker.md`, "
        "`docs/agents/triage-labels.md`, and `docs/agents/domain.md`. Follow those "
        "files when a skill asks where to publish specs or tickets; domain "
        "terminology is created lazily when a real term is resolved."
    )
    assert all(
        b"## Spec Loop" not in data
        for data in content.values()
    )


def test_selected_flow_folds_its_human_explainer_into_readme(
    tmp_path: Path,
) -> None:
    selected = build_overlay_content(_answers(tmp_path), CATALOG)
    unselected = build_overlay_content(
        Answers("my-app", tmp_path / "empty", ProjectSelection.empty()), CATALOG
    )

    assert "docs/agents/mattpocock.md" not in selected
    readme = selected["README.md"].decode("utf-8")
    unselected_readme = unselected["README.md"].decode("utf-8")
    assert "Matt Pocock Engineering Flow" in readme
    assert "Matt Pocock Engineering Flow" not in unselected_readme
    for step in (
        "/grill-with-docs",
        "/to-spec",
        "/to-tickets",
        "/implement",
        "/improve-codebase-architecture",
        "/deploy",
    ):
        assert step in readme
    assert "setup-project" not in readme
    assert "| Situation | Suggested skills | Why |" in readme
    assert "Small, clear change" in readme


def test_superpowers_flow_overlay_generation(tmp_path: Path) -> None:
    selection = ProjectSelection.all(CATALOG, development_loop="superpowers")
    answers = Answers("my-superpowers-app", tmp_path / "superpowers", selection)
    content = build_overlay_content(answers, CATALOG)

    assert "docs/agents/superpowers.md" not in content
    assert "docs/agents/mattpocock.md" not in content

    readme = content["README.md"].decode("utf-8")
    assert "Superpowers Engineering Flow" in readme
    assert "/subagent-driven-development" in readme
    assert "/executing-plans" in readme
    assert "| Situation | Suggested skills | Why |" in readme
    assert "setup-project" not in readme

    agents_md = content["AGENTS.md"].decode("utf-8")
    assert (
        "The default Flow Chain is `brainstorming` → `writing-plans` → "
        "`using-git-worktrees` → (`subagent-driven-development` or `executing-plans`) → "
        "`test-driven-development` → `requesting-code-review` → `finishing-a-development-branch`. "
        "Every step is model-invoked."
    ) in agents_md
    assert "Plans live under `docs/superpowers/plans/` and design documents live under `docs/superpowers/specs/`." in agents_md
    assert "keep anything else and name it in the final message" in agents_md
    requesting_review = content[
        ".agents/skills/requesting-code-review/SKILL.md"
    ].decode("utf-8")
    receiving_review = content[
        ".agents/skills/receiving-code-review/SKILL.md"
    ].decode("utf-8")
    assert "## Mounted enhancements" in requesting_review
    assert "## Mounted enhancements" not in receiving_review

    assert ".gitignore" not in content
    assert "docs/agents/convention.md" not in content
    assert "docs/agents/setup.md" not in content


def test_addyosmani_flow_overlay_generation(tmp_path: Path) -> None:
    selection = ProjectSelection.from_items(
        CATALOG,
        skills=frozenset({"addyosmani"}),
        docs_items=frozenset(),
    )
    content = build_overlay_content(
        Answers("my-addyosmani-app", tmp_path / "addyosmani", selection), CATALOG
    )

    expected_skills = {
        "api-and-interface-design",
        "ci-cd-and-automation",
        "code-review-and-quality",
        "code-simplification",
        "debugging-and-error-recovery",
        "deprecation-and-migration",
        "documentation-and-adrs",
        "doubt-driven-development",
        "frontend-ui-engineering",
        "git-workflow-and-versioning",
        "incremental-implementation",
        "idea-refine",
        "interview-me",
        "observability-and-instrumentation",
        "performance-optimization",
        "planning-and-task-breakdown",
        "security-and-hardening",
        "shipping-and-launch",
        "source-driven-development",
        "spec-driven-development",
        "test-driven-development",
        *INFRASTRUCTURE_SKILL_NAMES,
    }
    generated_skills = {
        Path(path).parts[2]
        for path in content
        if path.startswith(".agents/skills/") and path.endswith("/SKILL.md")
    }
    assert generated_skills == expected_skills
    assert "addyosmani-test-driven-development" not in generated_skills
    assert "docs/agents/addyosmani.md" not in content
    assert "docs/agents/mattpocock.md" not in content
    assert "docs/agents/superpowers.md" not in content

    agents_md = content["AGENTS.md"].decode("utf-8")
    assert (
        "The default Flow Chain is `spec-driven-development` → "
        "`planning-and-task-breakdown` → `incremental-implementation` → "
        "`test-driven-development` → `code-review-and-quality` → "
        "`shipping-and-launch`. Every step is model-invoked."
    ) in agents_md
    assert "tasks/plan.md" in agents_md
    assert "tasks/todo.md" in agents_md

    readme = content["README.md"].decode("utf-8")
    assert "Addy Osmani Engineering Flow" in readme
    assert "| Situation | Suggested skills | Why |" in readme
    assert "/spec-driven-development" in readme
    assert "/shipping-and-launch" in readme
    assert "setup-project" not in readme



def test_readme_is_about_the_project_not_the_template(tmp_path: Path) -> None:
    project_dir = tmp_path / "project"
    project_dir.mkdir()

    apply_overlay(_answers(tmp_path), project_dir, CATALOG, PIN)

    readme = (project_dir / "README.md").read_text(encoding="utf-8")
    assert "my-app" in readme
    assert "{{" not in readme
    assert "MoofonLi/dev-ready" in readme
    assert "img/" not in readme


def _bare_answers(tmp_path: Path) -> Answers:
    """A selection that takes nothing optional at all."""
    return _answers(
        tmp_path,
        include_skills=False,
        include_docs=False,
    )


def test_overlay_does_not_overwrite_upstream_gitignore(tmp_path: Path) -> None:
    project_dir = tmp_path / "project"
    project_dir.mkdir()

    written = apply_overlay(_bare_answers(tmp_path), project_dir, CATALOG, PIN)

    assert Path(".gitignore") not in written
    assert not (project_dir / ".gitignore").exists()
    stamp = json.loads((project_dir / ".dev-ready.json").read_text(encoding="utf-8"))
    assert "inventory" not in stamp


def test_readme_names_the_superuser_login_and_the_first_start_rule(
    tmp_path: Path,
) -> None:
    """FR-38: the report scrolls away; the README is what survives the session."""
    project_dir = tmp_path / "project"
    project_dir.mkdir()

    apply_overlay(_bare_answers(tmp_path), project_dir, CATALOG, PIN)

    readme = (project_dir / "README.md").read_text(encoding="utf-8")
    assert "admin@example.com" in readme
    assert "FIRST_SUPERUSER_PASSWORD" in readme
    assert "`.env`" in readme
    assert "first start" in readme
    assert "reset" in readme


def test_readme_names_the_password_key_but_never_a_value(tmp_path: Path) -> None:
    project_dir = tmp_path / "project"
    project_dir.mkdir()

    apply_overlay(_bare_answers(tmp_path), project_dir, CATALOG, PIN)

    readme = (project_dir / "README.md").read_text(encoding="utf-8")
    assert "FIRST_SUPERUSER_PASSWORD=" not in readme
    assert "SECRET_KEY" not in readme
    assert "POSTGRES_PASSWORD" not in readme


def test_collision_on_existing_readme_raises_overlay_error(tmp_path: Path) -> None:
    project_dir = tmp_path / "project"
    project_dir.mkdir()
    (project_dir / "README.md").write_text("pre-existing", encoding="utf-8")

    with pytest.raises(OverlayError, match="README.md"):
        apply_overlay(_answers(tmp_path), project_dir, CATALOG, PIN)

    assert (project_dir / "README.md").read_text(encoding="utf-8") == "pre-existing"


def test_collision_on_existing_claude_md_raises_overlay_error(tmp_path: Path) -> None:
    project_dir = tmp_path / "project"
    project_dir.mkdir()
    (project_dir / "CLAUDE.md").write_text("pre-existing", encoding="utf-8")

    with pytest.raises(OverlayError, match="CLAUDE.md"):
        apply_overlay(_answers(tmp_path), project_dir, CATALOG, PIN)

    # the pre-existing file must not have been overwritten
    assert (project_dir / "CLAUDE.md").read_text(encoding="utf-8") == "pre-existing"
    # nothing from other components should have been written either
    assert not (project_dir / "docs" / "design-stripe.md").exists()


def test_collision_on_nested_asset_raises_overlay_error(tmp_path: Path) -> None:
    project_dir = tmp_path / "project"
    (project_dir / "docs").mkdir(parents=True)
    (project_dir / "docs" / "architecture.md").write_text("pre-existing", encoding="utf-8")

    with pytest.raises(OverlayError, match="architecture.md"):
        apply_overlay(_answers(tmp_path), project_dir, CATALOG, PIN)


@pytest.mark.parametrize(
    "bad_name",
    ["../etc", "a b", "-app", "app/x", ""],
)
def test_invalid_project_name_is_rejected_before_overlay(tmp_path: Path, bad_name: str) -> None:
    with pytest.raises(InvalidArgumentsError, match="invalid project name"):
        _answers(tmp_path, project_name=bad_name)


def test_leftover_template_marker_raises_overlay_error(tmp_path: Path) -> None:
    """Exercises the real substitution + leftover-marker guard in _render_asset."""
    import dev_ready.overlay as overlay_module

    source = tmp_path / "asset.txt.tmpl"
    source.write_text("hello {{project_name}}, also {{unresolved}}", encoding="utf-8")
    with pytest.raises(OverlayError, match="template marker"):
        overlay_module._render_asset(source, Path("out.txt"), "my-app")


class _MissingAssetTraversable:
    """Minimal Traversable stub simulating a broken install: nothing exists."""

    def joinpath(self, *_parts: str) -> "_MissingAssetTraversable":
        return self

    def is_file(self) -> bool:
        return False

    def is_dir(self) -> bool:
        return False


def test_missing_overlay_asset_raises_overlay_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Simulates a corrupt/broken install where packaged template assets are absent."""
    import dev_ready.overlay as overlay_module

    monkeypatch.setattr(
        overlay_module.resources, "files", lambda _package: _MissingAssetTraversable()
    )
    project_dir = tmp_path / "project"
    project_dir.mkdir()

    with pytest.raises(OverlayError, match="overlay asset missing"):
        apply_overlay(_answers(tmp_path), project_dir, CATALOG, PIN)


def test_render_stamp_structure(tmp_path: Path) -> None:
    ans = _answers(
        tmp_path,
        skills_items=frozenset({"security-audit", "react-doctor"}),
    )
    stamp_text = render_stamp(ans, PIN)
    assert stamp_text.endswith("\n")
    data = json.loads(stamp_text)
    assert data == {
        "stamp_version": 6,
        "dev_ready_version": __version__,
        "upstream": {"repo": PIN.repo, "commit": PIN.commit},
        "project_name": "my-app",
        "flow": "mattpocock",
        "with": [
            "design-linear",
            "design-stripe",
            "frontend-design",
            "react-doctor",
            "security-audit",
        ],
    }


def test_asset_read_via_importlib_resources() -> None:
    """Prove templates are accessed as package data, not repo-root paths."""
    from importlib import resources

    resource = resources.files("dev_ready").joinpath("templates", "rules", "AGENTS.md.tmpl")
    assert resource.is_file()
    content = resource.read_text(encoding="utf-8")
    assert "{{project_name}}" in content


def test_react_doctor_skill_copy(tmp_path: Path) -> None:
    project_dir = tmp_path / "project"
    project_dir.mkdir()
    (project_dir / "frontend").mkdir()
    (project_dir / "frontend" / "package.json").write_text("{}", encoding="utf-8")
    apply_overlay(
        _answers(tmp_path, skills_items=frozenset({"react-doctor"})),
        project_dir,
        CATALOG,
        PIN,
    )
    skill_path = project_dir / ".agents" / "skills" / "react-doctor" / "SKILL.md"
    assert skill_path.exists()
    content = skill_path.read_text(encoding="utf-8")
    assert "react-doctor" in content
    assert "bun run doctor" in content
    assert "npm" not in content


def test_selected_mount_appends_derived_guidance_to_the_loop_skill(
    tmp_path: Path,
) -> None:
    content = build_overlay_content(
        _answers(
            tmp_path,
            skills_items=frozenset({"react-doctor"}),
            include_docs=False,
        ),
        CATALOG,
    )

    code_review = content[".agents/skills/code-review/SKILL.md"].decode("utf-8")
    assert code_review.endswith(
        "\n\n<!-- dev-ready:mounted-enhancements:start -->\n"
        "## Mounted enhancements\n\n"
        "When running this skill, also apply the enhancements selected for this project.\n\n"
        "- **react-doctor** — Wrapper skill teaching the agent when to run "
        "react-doctor on the frontend and how to act on its findings. "
        "See `.agents/skills/react-doctor`.\n"
        "<!-- dev-ready:mounted-enhancements:end -->\n"
    )


def test_review_mount_lists_both_selected_enhancements_in_identifier_order(
    tmp_path: Path,
) -> None:
    content = build_overlay_content(
        _answers(
            tmp_path,
            skills_items=frozenset({"react-doctor", "security-audit"}),
            include_docs=False,
        ),
        CATALOG,
    )

    code_review = content[".agents/skills/code-review/SKILL.md"].decode("utf-8")
    assert code_review.count("<!-- dev-ready:mounted-enhancements:start -->") == 1
    assert code_review.count("<!-- dev-ready:mounted-enhancements:end -->") == 1
    react_entry = (
        "- **react-doctor** — Wrapper skill teaching the agent when to run "
        "react-doctor on the frontend and how to act on its findings. "
        "See `.agents/skills/react-doctor`."
    )
    security_entry = (
        "- **security-audit** — Multi-phase security auditing skill for "
        "vulnerability scanning and risk assessment. "
        "See `.agents/skills/security-audit`."
    )
    assert react_entry in code_review
    assert security_entry in code_review
    assert code_review.index(react_entry) < code_review.index(security_entry)


def test_document_mount_collapses_selected_references_to_one_directory_line(
    tmp_path: Path,
) -> None:
    content = build_overlay_content(
        _answers(
            tmp_path,
            skills_items=frozenset(),
            docs_items=frozenset({"design-stripe", "design-linear"}),
        ),
        CATALOG,
    )

    implement = content[".agents/skills/implement/SKILL.md"].decode("utf-8")
    documentation_entry = (
        "- **Documentation references** — `design-linear`, `design-stripe`. "
        "See `docs/`."
    )
    assert documentation_entry in implement
    assert implement.count("\n- **Documentation references**") == 1
    assert "See `docs/design-linear.md`." not in implement
    assert "See `docs/design-stripe.md`." not in implement


def test_mattpocock_build_mounts_reach_both_implementation_entry_points(
    tmp_path: Path,
) -> None:
    """ADR-038: `roles.build` forks across `implement` and `implement-spec`."""
    content = build_overlay_content(
        _answers(
            tmp_path,
            skills_items=frozenset({"frontend-design"}),
            docs_items=frozenset({"design-stripe"}),
        ),
        CATALOG,
    )

    for step in ("implement", "implement-spec"):
        skill = content[f".agents/skills/{step}/SKILL.md"].decode("utf-8")
        assert skill.count("## Mounted enhancements") == 1, step
        assert "- **frontend-design** — " in skill, step
        assert "- **Documentation references** — `design-stripe`. " in skill, step
        assert (
            "- **Design pairing** — Apply `frontend-design`'s UI methodology "
            "(layout, visual hierarchy, spacing) using `docs/design-stripe.md`"
        ) in skill, step
    for unmounted in ("wizard", "handoff"):
        skill = content[f".agents/skills/{unmounted}/SKILL.md"].decode("utf-8")
        assert "## Mounted enhancements" not in skill


def test_mixed_mount_keeps_skill_guidance_before_collapsed_documentation(
    tmp_path: Path,
) -> None:
    content = build_overlay_content(
        _answers(
            tmp_path,
            skills_items=frozenset({"frontend-design"}),
            docs_items=frozenset({"design-stripe", "design-linear"}),
        ),
        CATALOG,
    )

    implement = content[".agents/skills/implement/SKILL.md"].decode("utf-8")
    skill_entry = (
        "- **frontend-design** — Methodology skill for how to build high-quality "
        "frontend UI — layout, spacing, visual hierarchy, and interaction polish. "
        "Distinct from the awesome-design-md DESIGN.md reference templates in the "
        "docs component (which show what good design systems like Stripe and Linear "
        "look like): this is the how-to process, those are the what-good-looks-like "
        "references. Vendored from anthropics/skills (Apache-2.0). "
        "See `.agents/skills/frontend-design`."
    )
    documentation_entry = (
        "- **Documentation references** — `design-linear`, `design-stripe`. "
        "See `docs/`."
    )
    assert skill_entry in implement
    assert documentation_entry in implement
    assert implement.index(skill_entry) < implement.index(documentation_entry)
    pairing_entry = (
        "- **Design pairing** — Apply `frontend-design`'s UI methodology "
        "(layout, visual hierarchy, spacing) using `docs/design-linear.md`, "
        "`docs/design-stripe.md` as the brand reference for colours, typography, "
        "and tokens."
    )
    assert pairing_entry in implement
    assert implement.index(documentation_entry) < implement.index(pairing_entry)


def test_design_reference_alone_still_renders_paired_guidance(tmp_path: Path) -> None:
    answers = Answers(
        "my-app",
        tmp_path / "my-app",
        ProjectSelection.from_items(CATALOG, docs_items=frozenset({"design-ibm"})),
    )
    implement = build_overlay_content(answers, CATALOG)[
        ".agents/skills/implement/SKILL.md"
    ].decode("utf-8")

    assert "- **frontend-design** —" in implement
    assert (
        "- **Design pairing** — Apply `frontend-design`'s UI methodology "
        "(layout, visual hierarchy, spacing) using `docs/design-ibm.md` as the brand "
        "reference for colours, typography, and tokens."
    ) in implement


def test_frontend_design_alone_renders_no_pairing_line(tmp_path: Path) -> None:
    content = build_overlay_content(
        _answers(
            tmp_path,
            skills_items=frozenset({"frontend-design"}),
            include_docs=False,
        ),
        CATALOG,
    )

    assert "Design pairing" not in content[".agents/skills/implement/SKILL.md"].decode(
        "utf-8"
    )


def test_webapp_testing_is_gone_and_the_browser_tool_ships_instead(tmp_path: Path) -> None:
    every_extra = frozenset(
        item.id for item in CATALOG["skills"] if item.kind != "development-loop"
    )
    content = build_overlay_content(
        _answers(tmp_path, skills_items=every_extra, include_docs=False), CATALOG
    )

    assert "webapp-testing" not in CATALOG.item_ids("skills")
    assert not any("webapp-testing" in path for path in content)
    assert "mounted-enhancements" not in content[".agents/skills/tdd/SKILL.md"].decode("utf-8")
    for path in (
        ".agents/browser/playwright_mcp.py",
        ".mcp.json",
        ".codex/config.toml",
        ".agents/mcp_config.json",
        ".bob/mcp.json",
    ):
        assert path in content, path


def test_unmounted_enhancements_do_not_change_loop_skills(tmp_path: Path) -> None:
    from dev_ready.manifest.models import CatalogItem, ItemPath

    unmounted = CatalogItem(
        id="unmounted-helper",
        description="Skill without a mount role.",
        mode="builtin",
        license="MIT",
        kind="skill",
        mount=None,
        paths=(ItemPath(src="claude/skills/security-audit", dest=".agents/skills/unmounted-helper"),),
    )
    custom_catalog = ComponentCatalog(
        {
            "skills": (*CATALOG["skills"], unmounted),
            "docs": CATALOG["docs"],
        },
        CATALOG.default_set,
        images=CATALOG.images,
    )
    baseline = build_overlay_content(
        Answers(
            "my-app",
            tmp_path / "project",
            ProjectSelection.from_items(
                custom_catalog,
                skills=frozenset(),
                docs_items=frozenset(),
                ),
        ),
        custom_catalog,
    )
    selected = build_overlay_content(
        Answers(
            "my-app",
            tmp_path / "project",
            ProjectSelection.from_items(
                custom_catalog,
                skills=frozenset({"unmounted-helper"}),
                docs_items=frozenset(),
                ),
        ),
        custom_catalog,
    )
    loop = next(item for item in custom_catalog.loops() if item.id == "mattpocock")
    loop_skill_paths = {
        f"{item_path.dest}/SKILL.md"
        for item_path in loop.paths
        if item_path.dest.startswith(".agents/skills/")
    }

    assert {path: selected[path] for path in loop_skill_paths} == {
        path: baseline[path] for path in loop_skill_paths
    }


def test_default_set_leaves_every_loop_skill_byte_identical_to_its_template(
    tmp_path: Path,
) -> None:
    from importlib import resources

    answers = Answers(
        "my-app",
        tmp_path / "project",
        ProjectSelection.default_set(CATALOG),
    )

    content = build_overlay_content(answers, CATALOG)
    templates_root = resources.files("dev_ready").joinpath("templates")
    loop = next(item for item in CATALOG.loops() if item.id == "mattpocock")
    template_bytes = {
        f"{item_path.dest}/SKILL.md": templates_root.joinpath(
            *item_path.src.split("/"), "SKILL.md"
        ).read_bytes()
        for item_path in loop.paths
        if item_path.dest.startswith(".agents/skills/")
    }

    assert {path: content[path] for path in template_bytes} == template_bytes


def test_mounted_guidance_is_deterministic_and_does_not_write_pointer_stubs(
    tmp_path: Path,
) -> None:
    answers = _answers(
        tmp_path,
        skills_items=frozenset({"react-doctor"}),
        include_docs=False,
    )

    first = build_overlay_content(answers, CATALOG)
    second = build_overlay_content(answers, CATALOG)

    assert first == second
    assert ".claude/skills/code-review/SKILL.md" not in first
    assert ".claude/skills/.gitignore" not in first
    assert first["CLAUDE.md"] == b"@AGENTS.md\n"


def test_mounted_skill_is_written_and_stamp_omits_inventory(tmp_path: Path) -> None:
    project_dir = tmp_path / "project"
    (project_dir / "frontend").mkdir(parents=True)
    (project_dir / "frontend" / "package.json").write_text(
        json.dumps({"scripts": {}, "devDependencies": {}}),
        encoding="utf-8",
    )

    apply_overlay(
        _answers(
            tmp_path,
            skills_items=frozenset({"react-doctor"}),
            include_docs=False,
        ),
        project_dir,
        CATALOG,
        PIN,
    )

    stamp = json.loads((project_dir / ".dev-ready.json").read_text(encoding="utf-8"))
    mounted_path = project_dir / ".agents/skills/code-review/SKILL.md"
    assert "react-doctor" in mounted_path.read_text(encoding="utf-8")
    assert "inventory" not in stamp
    assert stamp["with"] == ["react-doctor"]


def test_npm_dev_dependency_injection_happy_path(tmp_path: Path) -> None:
    project_dir = tmp_path / "project"
    project_dir.mkdir()
    pkg_json_path = project_dir / "frontend" / "package.json"
    pkg_json_path.parent.mkdir()
    pkg_json_path.write_text(
        json.dumps({
            "name": "frontend",
            "scripts": {"dev": "vite", "build": "tsc && vite build"},
            "devDependencies": {"typescript": "^5.0.0"},
        }),
        encoding="utf-8",
    )

    apply_overlay(
        _answers(tmp_path, skills_items=frozenset({"react-doctor"})),
        project_dir,
        CATALOG,
        PIN,
    )

    data = json.loads(pkg_json_path.read_text(encoding="utf-8"))
    assert data["name"] == "frontend"
    assert data["scripts"]["dev"] == "vite"
    assert data["scripts"]["build"] == "tsc && vite build"
    assert data["scripts"]["doctor"] == "react-doctor"
    assert data["devDependencies"]["typescript"] == "^5.0.0"
    assert data["devDependencies"]["react-doctor"] == "0.8.1"


def test_npm_dev_dependency_missing_target_raises_overlay_error(tmp_path: Path) -> None:
    project_dir = tmp_path / "project"
    project_dir.mkdir()
    with pytest.raises(OverlayError, match="is missing"):
        apply_overlay(
            _answers(tmp_path, skills_items=frozenset({"react-doctor"})),
            project_dir,
            CATALOG,
            PIN,
        )


def test_npm_dev_dependency_unparseable_target_raises_overlay_error(tmp_path: Path) -> None:
    project_dir = tmp_path / "project"
    project_dir.mkdir()
    pkg_json_path = project_dir / "frontend" / "package.json"
    pkg_json_path.parent.mkdir()
    pkg_json_path.write_text("{ not json", encoding="utf-8")

    with pytest.raises(OverlayError, match="failed to parse"):
        apply_overlay(
            _answers(tmp_path, skills_items=frozenset({"react-doctor"})),
            project_dir,
            CATALOG,
            PIN,
        )


def test_render_stamp_excludes_flow_from_with(tmp_path: Path) -> None:
    answers = Answers(
        project_name="my-app",
        target_dir=tmp_path / "my-app",
        selection=ProjectSelection.default_set(CATALOG),
    )
    raw = render_stamp(answers, PIN)
    data = json.loads(raw)
    assert data["stamp_version"] == 6
    assert data["flow"] == "mattpocock"
    assert data["with"] == []


def test_apply_overlay_writes_vendored_skills_and_docs(tmp_path: Path) -> None:
    manifest = load_default_manifest()
    project_dir = tmp_path / "project"
    project_dir.mkdir()

    selected_items = frozenset(
        {
            "security-audit",
            "frontend-design",
        }
    )
    expected_skill_dirs = selected_items | {
        "tdd",
        "diagnosing-bugs",
        "code-review",
        "setup-matt-pocock-skills",
    }
    answers = _answers(tmp_path, skills_items=selected_items, include_docs=True)

    written = apply_overlay(answers, project_dir, manifest.components, PIN, manifest.vendored)

    for skill in expected_skill_dirs:
        assert (project_dir / ".agents" / "skills" / skill / "SKILL.md").exists()
        assert not (project_dir / ".claude" / "skills" / skill / "SKILL.md").exists()

    assert (project_dir / "docs" / "design-stripe.md").exists()
    assert (project_dir / "docs" / "design-linear.md").exists()
    assert Path(".claude/skills/.gitignore") not in written
    assert Path("docs/design-stripe.md") in written


@pytest.mark.parametrize(
    ("selected", "absent"),
    [
        ("design-stripe", "design-linear"),
        ("design-linear", "design-stripe"),
    ],
)
def test_either_design_reference_can_be_selected_alone(
    tmp_path: Path,
    selected: str,
    absent: str,
) -> None:
    project_dir = tmp_path / "project"
    project_dir.mkdir()
    answers = _answers(
        tmp_path,
        docs_items=frozenset({selected}),
    )

    apply_overlay(answers, project_dir, CATALOG, PIN)

    assert (project_dir / "docs" / f"{selected}.md").is_file()
    assert not (project_dir / "docs" / f"{absent}.md").exists()


def test_every_derived_design_reference_is_available_to_the_overlay(tmp_path: Path) -> None:
    manifest = load_default_manifest()
    design_ids = manifest.components.item_ids("docs")
    answers = _answers(
        tmp_path,
        skills_items=frozenset(),
        docs_items=design_ids,
    )

    content = build_overlay_content(answers, manifest.components)

    assert len(design_ids) == 74
    assert "docs/design-vercel.md" in content
    assert "docs/design-revolut.md" in content
    implement = content[".agents/skills/implement/SKILL.md"].decode("utf-8")
    documentation_line = next(
        line for line in implement.splitlines() if line.startswith("- **Documentation references**")
    )
    assert len(documentation_line.encode("utf-8")) == 1354


def test_design_reference_notice_is_written_once_only_when_its_source_is_selected(
    tmp_path: Path,
) -> None:
    from importlib import resources

    manifest = load_default_manifest()
    design_ids = manifest.components.item_ids("docs")
    selected_answers = _answers(
        tmp_path,
        skills_items=frozenset(),
        docs_items=design_ids,
    )
    selected = build_overlay_content(selected_answers, manifest.components)
    deselected = build_overlay_content(
        _answers(
            tmp_path,
            skills_items=frozenset(),
            docs_items=frozenset(),
        ),
        manifest.components,
    )
    notice_path = "docs/design-md-LICENSE.md"

    assert list(selected).count(notice_path) == 1
    assert selected[notice_path] == (
        resources.files("dev_ready")
        .joinpath("templates", "docs", "design-md-LICENSE.md")
        .read_bytes()
    )
    assert notice_path not in deselected

    project_dir = tmp_path / "project"
    project_dir.mkdir()
    apply_overlay(
        selected_answers,
        project_dir,
        manifest.components,
        PIN,
        manifest.vendored,
    )
    assert (project_dir / notice_path).read_bytes() == selected[notice_path]


def test_one_design_reference_carries_its_source_notice(tmp_path: Path) -> None:
    manifest = load_default_manifest()
    content = build_overlay_content(
        _answers(
            tmp_path,
            skills_items=frozenset(),
            docs_items=frozenset({"design-vercel"}),
        ),
        manifest.components,
    )

    assert "docs/design-md-LICENSE.md" in content


def test_apply_overlay_deselected_vendored_skills_are_absent(tmp_path: Path) -> None:
    manifest = load_default_manifest()
    project_dir = tmp_path / "project"
    project_dir.mkdir()

    # Leave all vendored skills deselected.
    answers = _answers(tmp_path, skills_items=frozenset())

    written = apply_overlay(answers, project_dir, manifest.components, PIN, manifest.vendored)

    optional_vendored_skills = {
        "security-audit",
        "frontend-design",
    }
    for skill in optional_vendored_skills:
        assert not (project_dir / ".claude" / "skills" / skill).exists()
        assert Path(f".claude/skills/{skill}/SKILL.md") not in written
    for skill in {"tdd", "diagnosing-bugs", "code-review"}:
        assert (project_dir / ".agents" / "skills" / skill / "SKILL.md").is_file()
        assert not (project_dir / ".claude" / "skills" / skill / "SKILL.md").exists()
    assert Path(".claude/skills/.gitignore") not in written


def test_lean_selection_carries_the_notice_in_every_engineering_flow_skill(
    tmp_path: Path,
) -> None:
    from importlib import resources

    manifest = load_default_manifest()
    content = build_overlay_content(
        _answers(
            tmp_path,
            skills_items=frozenset(),
            include_docs=False,
        ),
        manifest.components,
    )
    flow_skills = (
        "tdd",
        "diagnosing-bugs",
        "code-review",
        "grill-with-docs",
        "grilling",
        "domain-modeling",
        "to-spec",
        "to-tickets",
        "implement",
        "improve-codebase-architecture",
        "codebase-design",
        "setup-matt-pocock-skills",
        "wayfinder",
        "research",
    )

    for skill in flow_skills:
        notice = content[f".agents/skills/{skill}/LICENSE"]
        assert notice == (
            resources.files("dev_ready")
            .joinpath("templates", "claude", "skills", skill, "LICENSE")
            .read_bytes()
        )


def test_wayfinder_and_research_ship_only_with_mattpocock_and_not_ask_matt(
    tmp_path: Path,
) -> None:
    for flow_id in ("mattpocock", "superpowers", "addyosmani"):
        selection = ProjectSelection.from_items(
            CATALOG,
            skills=frozenset({flow_id}),
            docs_items=frozenset(),
        )
        content = build_overlay_content(
            Answers("my-app", tmp_path / flow_id, selection), CATALOG
        )
        if flow_id == "mattpocock":
            assert ".agents/skills/wayfinder/SKILL.md" in content
            assert ".agents/skills/research/SKILL.md" in content
        else:
            assert ".agents/skills/wayfinder/SKILL.md" not in content
            assert ".agents/skills/research/SKILL.md" not in content
        assert ".agents/skills/ask-matt/SKILL.md" not in content


@pytest.mark.parametrize(
    ("skill", "owner"), [("prototype", "mattpocock"), ("idea-refine", "addyosmani")]
)
def test_flow_gap_fill_skills_ship_only_with_their_flow(
    tmp_path: Path, skill: str, owner: str
) -> None:
    for flow_id in FLOW_IDS:
        selection = ProjectSelection.from_items(
            CATALOG,
            skills=frozenset({flow_id}),
            docs_items=frozenset(),
        )
        content = build_overlay_content(
            Answers("my-app", tmp_path / flow_id, selection), CATALOG
        )
        shipped = f".agents/skills/{skill}/SKILL.md" in content
        assert shipped == (flow_id == owner), (skill, flow_id)
        if shipped:
            assert f".agents/skills/{skill}/LICENSE" in content


@pytest.mark.parametrize("flow_id", ["mattpocock", "superpowers", "addyosmani", "pstack"])
def test_start_script_ships_in_every_flow_and_every_first_start_points_to_it(
    tmp_path: Path, flow_id: str
) -> None:
    """FR-81 (amended): a plain start script, not a skill, owns the first start."""
    selection = ProjectSelection.from_items(
        CATALOG, skills=frozenset({flow_id}), docs_items=frozenset()
    )
    content = build_overlay_content(
        Answers("my-app", tmp_path / flow_id, selection), CATALOG
    )
    assert ".agents/start/start_app.py" in content
    assert not any(path.startswith(".agents/skills/start/") for path in content)

    for document in (
        "AGENTS.md",
        "README.md",
        ".agents/skills/verify/SKILL.md",
        ".agents/skills/verify/scripts/verify_app.py",
    ):
        text = content[document].decode("utf-8")
        assert ".agents/start/start_app.py" in text, document
        assert "/start" not in text.replace(".agents/start/", ""), document
        assert "First start:" not in text, document
    assert "docker compose run --rm backend" not in content["README.md"].decode("utf-8")


@pytest.mark.parametrize("flow_id", ["mattpocock", "superpowers", "addyosmani", "pstack"])
def test_every_flow_sends_the_browser_suite_to_the_test_site(
    tmp_path: Path, flow_id: str
) -> None:
    """FR-96/97/98: no authored text may point record-changing work at the owner's site."""
    selection = ProjectSelection.from_items(
        CATALOG, skills=frozenset({flow_id}), docs_items=frozenset()
    )
    content = build_overlay_content(Answers("my-app", tmp_path / flow_id, selection), CATALOG)
    script = ".agents/skills/verify/scripts/test_site.py"
    assert content[script] == (
        resources.files("dev_ready")
        .joinpath("templates", "skills", "verify", "scripts", "test_site.py")
        .read_bytes()
    )

    agents = content["AGENTS.md"].decode("utf-8")
    verify = content[".agents/skills/verify/SKILL.md"].decode("utf-8")
    deploy = content[".agents/skills/deploy/SKILL.md"].decode("utf-8")
    review = content[".agents/skills/second-review/SKILL.md"].decode("utf-8")
    for text in (agents, verify, deploy):
        assert "test_site.py" in text
    assert "test_site.py start" in verify
    assert "--only live_health,alembic_migrations" in verify
    assert "Test Site" in agents
    assert "Test Site" in review

    for path, data in content.items():
        if path.endswith(".md"):
            text = data.decode("utf-8")
            assert "PLAYWRIGHT_BASE_URL=http://localhost:8000" not in text, path
        if path.startswith((".agents/skills/verify/", ".agents/skills/deploy/", "AGENTS", "README")):
            # Taken out before the release: no text may still promise it.
            for gone in ("--copy-data", "--changed", "app_e2e", "app_test"):
                assert gone not in data.decode("utf-8"), (path, gone)


def test_generated_rules_for_accounts_tests_and_the_settings_file(tmp_path: Path) -> None:
    content = build_overlay_content(_answers(tmp_path), CATALOG)
    agents = content["AGENTS.md"].decode("utf-8")
    deploy = content[".agents/skills/deploy/SKILL.md"].decode("utf-8")
    verify = content[".agents/skills/verify/SKILL.md"].decode("utf-8")

    assert "Anyone can sign up by default" in agents
    assert "staff pages and routes need their own permission check" in agents
    assert "needs Docker, not the running app" in agents
    assert "it opens a route that creates accounts without signing in" in agents
    # Untracking `.env` alone breaks fresh clones: update mode does all of it together.
    assert "git rm --cached" not in deploy
    assert "asking dev-ready to update the project" in deploy
    # Update mode refreshes this skill in projects that still track the file.
    assert "Git ignores" not in verify


def test_no_generated_text_calls_the_settings_file_tracked(tmp_path: Path) -> None:
    content = build_overlay_content(_answers(tmp_path), CATALOG)

    for path in ("AGENTS.md", "README.md"):
        text = content[path].decode("utf-8")
        assert not re.search(r"`\.env` is tracked|tracked `\.env`", text), path
        assert re.search(r"Git ignores it", text), path
        assert "`.env.example` is tracked" in text, path


@pytest.mark.parametrize("flow_id", ["mattpocock", "superpowers", "addyosmani", "pstack"])
def test_deploy_skill_ships_in_every_flow_and_disables_model_invocation(
    tmp_path: Path, flow_id: str
) -> None:
    selection = ProjectSelection.from_items(
        CATALOG,
        skills=frozenset({flow_id}),
        docs_items=frozenset(),
    )
    content = build_overlay_content(
        Answers("my-app", tmp_path / flow_id, selection), CATALOG
    )
    assert ".agents/skills/deploy/SKILL.md" in content
    deploy_text = content[".agents/skills/deploy/SKILL.md"].decode("utf-8")

    assert deploy_text.startswith("---\n")
    frontmatter = deploy_text.split("---\n", 2)[1].splitlines()
    assert "name: deploy" in frontmatter
    assert "disable-model-invocation: true" in frontmatter
    assert "my-app" not in deploy_text

    lower = deploy_text.casefold()
    assert "project context" in lower
    assert "fastapi cloud" in lower
    assert "docker compose" in lower
    assert "gh secret set" in deploy_text
    assert "gh variable set" in deploy_text
    assert "changethis" in deploy_text
    assert "/api/v1/utils/health-check/" in deploy_text
    assert "vyyyy.mm.dd" in lower
    assert "changelog" in lower
    assert "vercel" in lower
    assert "architecture" in lower


def test_secret_scan_runs_the_pinned_gitleaks_image_in_verify_and_before_any_deploy_push(
    tmp_path: Path,
) -> None:
    image = load_default_manifest().images["gitleaks"].reference
    content = build_overlay_content(_answers(tmp_path), CATALOG)
    runner = content[".agents/skills/verify/scripts/verify_app.py"].decode("utf-8")
    deploy = content[".agents/skills/deploy/SKILL.md"].decode("utf-8")
    verify = content[".agents/skills/verify/SKILL.md"].decode("utf-8")

    assert f'GITLEAKS_IMAGE = "{image}"' in runner
    assert "{{" not in runner and "{{" not in deploy
    assert "| `secret_scan` |" in verify
    assert ".gitleaksignore" in verify

    preflight = deploy.split("## 3. Pre-Flight Checks", 1)[1].split("## 4.", 1)[0]
    scan = preflight.index(f"{image} git . --redact --no-banner --verbose")
    assert scan < preflight.index("gh pr create")
    assert scan < preflight.index("push `HEAD`")
    for needle in ("rotate", ".gitleaksignore", "Never push unscanned", "Docker is not running"):
        assert needle in preflight, needle


def test_tool_backed_enhancements_ship_their_pinned_configuration(tmp_path: Path) -> None:
    manifest = load_default_manifest()
    items = {item.id: item for item in manifest.components["skills"]}
    content = build_overlay_content(
        _answers(tmp_path, skills_items=frozenset({"knip", "ast-grep", "prek"})), CATALOG
    )
    text = {
        path: data.decode("utf-8")
        for path, data in content.items()
        if not path.endswith((".png", ".jpg", ".gif", ".ico", ".webp"))
    }

    knip = json.loads(text["frontend/knip.json"])
    assert "src/client/**" in knip["ignore"]
    assert "sgconfig.yml" in text and ".ast-grep/rules/README.md" in text
    ast_grep = items["ast-grep"].install_requirement
    assert f"uvx --from {ast_grep.package}=={ast_grep.version} ast-grep scan" in text[
        ".agents/skills/ast-grep/SKILL.md"
    ]
    prek = items["prek"].install_requirement
    assert f"uv tool install {prek.package}=={prek.version}" in text[".agents/skills/prek/SKILL.md"]
    hooks = tomllib.loads(text["prek.toml"])["repos"][0]["hooks"]
    assert [hook["id"] for hook in hooks] == ["ruff", "ruff-format", "biome", "secret-scan"]
    assert manifest.images["gitleaks"].reference in hooks[-1]["entry"]
    for path in (".agents/skills/ast-grep/SKILL.md", ".agents/skills/prek/SKILL.md", "prek.toml"):
        assert "{{" not in text[path], path
    assert ".pre-commit-config.yaml" not in content

    review = text[".agents/skills/code-review/SKILL.md"]
    assert "See `.agents/skills/knip`." in review
    assert "See `.agents/skills/ast-grep`." in review


def test_knip_injects_its_pinned_package_and_script(tmp_path: Path) -> None:
    manifest = load_default_manifest()
    project_dir = tmp_path / "project"
    (project_dir / "frontend").mkdir(parents=True)
    (project_dir / "frontend" / "package.json").write_text(
        '{"name": "frontend", "scripts": {}, "devDependencies": {}}', encoding="utf-8"
    )
    answers = _answers(tmp_path, skills_items=frozenset({"knip"}))

    apply_overlay(answers, project_dir, manifest.components, PIN, manifest.vendored)

    package = json.loads((project_dir / "frontend" / "package.json").read_text(encoding="utf-8"))
    knip = next(item for item in manifest.components["skills"] if item.id == "knip")
    assert package["devDependencies"]["knip"] == knip.pin
    assert package["scripts"]["knip"] == "knip"


@pytest.mark.parametrize("skill", ["security-audit"])
def test_optional_mit_skill_notice_follows_its_selection(
    tmp_path: Path,
    skill: str,
) -> None:
    from importlib import resources

    manifest = load_default_manifest()
    selected = build_overlay_content(
        _answers(
            tmp_path,
            skills_items=frozenset({skill}),
            include_docs=False,
        ),
        manifest.components,
    )
    deselected = build_overlay_content(
        _answers(
            tmp_path,
            skills_items=frozenset(),
            include_docs=False,
        ),
        manifest.components,
    )
    notice_path = f".agents/skills/{skill}/LICENSE"

    assert selected[notice_path] == (
        resources.files("dev_ready")
        .joinpath("templates", "claude", "skills", skill, "LICENSE")
        .read_bytes()
    )
    assert notice_path not in deselected


def test_mit_skill_notices_are_written_alongside_selected_skills(tmp_path: Path) -> None:
    manifest = load_default_manifest()
    project_dir = tmp_path / "project"
    project_dir.mkdir()
    answers = _answers(
        tmp_path,
        skills_items=frozenset({"security-audit"}),
        include_docs=False,
    )

    apply_overlay(answers, project_dir, manifest.components, PIN, manifest.vendored)

    for notice_path in (
        ".agents/skills/security-audit/LICENSE",
        ".agents/skills/implement/LICENSE",
    ):
        assert (project_dir / notice_path).is_file()


def test_apply_overlay_mixed_vendored_skills_selection(tmp_path: Path) -> None:
    manifest = load_default_manifest()
    project_dir = tmp_path / "project"
    project_dir.mkdir()

    # Mixed selection: security-audit selected, remaining vendored skills deselected
    selected = frozenset({"security-audit"})
    answers = _answers(tmp_path, skills_items=selected)

    written = apply_overlay(answers, project_dir, manifest.components, PIN, manifest.vendored)

    assert (project_dir / ".agents" / "skills" / "security-audit" / "SKILL.md").exists()
    assert not (project_dir / ".claude" / "skills" / "security-audit" / "SKILL.md").exists()
    assert Path(".claude/skills/.gitignore") not in written

    deselected_vendored = {
        "frontend-design",
    }
    for skill in deselected_vendored:
        assert not (project_dir / ".claude" / "skills" / skill).exists()
        assert Path(f".claude/skills/{skill}/SKILL.md") not in written


def test_anthropics_skills_selection_and_license_propagation(tmp_path: Path) -> None:
    manifest = load_default_manifest()
    project_dir = tmp_path / "project"
    project_dir.mkdir()

    answers = _answers(
        tmp_path,
        skills_items=frozenset({"frontend-design"}),
    )

    written = apply_overlay(answers, project_dir, manifest.components, PIN, manifest.vendored)

    expected_files = [
        ".agents/skills/frontend-design/SKILL.md",
        ".agents/skills/frontend-design/LICENSE.txt",
    ]

    for rel_path in expected_files:
        full_path = project_dir / rel_path
        assert full_path.exists(), f"Expected {rel_path} to exist"
        assert full_path.stat().st_size > 0, f"Expected {rel_path} to be non-empty"
        assert Path(rel_path) in written


def test_anthropics_skills_deselected_not_written(tmp_path: Path) -> None:
    manifest = load_default_manifest()
    project_dir = tmp_path / "project"
    project_dir.mkdir()

    answers = _answers(tmp_path, skills_items=frozenset({"security-audit"}))

    apply_overlay(answers, project_dir, manifest.components, PIN, manifest.vendored)

    assert not (project_dir / ".claude" / "skills" / "frontend-design").exists()


def test_render_stamp_records_selected_optional_skills_and_docs(tmp_path: Path) -> None:
    answers = _answers(tmp_path, skills_items=frozenset({"react-doctor"}))
    raw = render_stamp(answers, PIN)
    data = json.loads(raw)
    assert data["stamp_version"] == 6
    assert data["flow"] == "mattpocock"
    assert "react-doctor" in data["with"]


def test_claude_md_contains_karpathy_guardrails(tmp_path: Path) -> None:
    project_dir = tmp_path / "proj"
    project_dir.mkdir()
    apply_overlay(_answers(tmp_path), project_dir, CATALOG, PIN)

    claude_md = (project_dir / "AGENTS.md").read_text(encoding="utf-8")
    # Attribution (Security-reviewed wording): MIT + README basis + upstream repo.
    assert "multica-ai/andrej-karpathy-skills" in claude_md
    assert "(MIT, per its README)" in claude_md
    # A representative guardrail line is folded in.
    assert "Simplicity first" in claude_md
    assert "Fix the cause with the smallest change" in claude_md
    assert "{{" not in claude_md


def test_generated_agents_md_describes_stack_commands_and_standards_source(
    tmp_path: Path,
) -> None:
    answers = Answers(
        "my-app",
        tmp_path / "project",
        ProjectSelection.empty(),
    )

    agents_md = build_overlay_content(answers, CATALOG)["AGENTS.md"].decode("utf-8")

    for fact in (
        "Tailwind CSS",
        "shadcn/ui",
        "TanStack Query",
        "TanStack Router",
        "TanStack Table",
        "react-hook-form",
        "zod",
        "Alembic",
        "pytest",
        "coverage",
        "ruff check",
        "ruff format",
        "mypy",
        "ty",
        "Playwright",
        "biome",
        "tsc",
        "Bun",
        "90%",
        "Standards Source",
        "generated frontend API client",
        "generated route tree",
        "Alembic migration",
        "backend tests mirror",
        "needs Docker, not the running app",
    ):
        assert fact in agents_md

    for command in (
        "python3 .agents/start/start_app.py",
        "docker compose watch",
        "docker compose down",
        "cd backend && uv run fastapi dev app/main.py",
        "python3 .agents/skills/verify/scripts/verify_app.py --only backend_checks",
        "cd backend && bash scripts/lint.sh",
        "cd backend && bash scripts/format.sh",
        "bash scripts/generate-client.sh",
        "bun install",
        "cd frontend && bun run dev",
        "python3 .agents/skills/verify/scripts/test_site.py test",
        "cd frontend && bunx biome check ./",
        "cd frontend && bunx tsc -p tsconfig.build.json",
        "cd frontend && bunx biome format --write ./",
    ):
        assert command in agents_md

    stack_and_commands = agents_md.split("## Repo layout", 1)[0]
    assert not re.search(
        r"\b(?:Python|Bun|Node|React|TypeScript|Vite|FastAPI)\s+v?\d",
        stack_and_commands,
    )
    assert "frontend && npm install" not in agents_md
    assert "frontend && npm run dev" not in agents_md
    assert "biome check --write --unsafe" not in agents_md
    assert "pre-commit run" not in agents_md


def test_standalone_engineering_flow_is_complete_and_role_neutral(tmp_path: Path) -> None:
    project_dir = tmp_path / "project"
    project_dir.mkdir()
    answers = _answers(
        tmp_path,
        skills_items=frozenset({"mattpocock"}),
        include_docs=False,
    )

    apply_overlay(answers, project_dir, CATALOG, PIN)

    for skill_name in (
        "grill-with-docs",
        "grilling",
        "domain-modeling",
        "to-spec",
        "to-tickets",
        "implement",
        "improve-codebase-architecture",
        "codebase-design",
        "tdd",
        "diagnosing-bugs",
        "code-review",
    ):
        assert (project_dir / ".agents" / "skills" / skill_name / "SKILL.md").is_file()
        assert not (project_dir / ".claude" / "skills" / skill_name / "SKILL.md").exists()
    assert not (project_dir / ".claude" / "skills" / ".gitignore").exists()
    assert (project_dir / "docs" / "agents" / "issue-tracker.md").is_file()
    assert (project_dir / "docs" / "agents" / "domain.md").is_file()
    assert not (project_dir / "GLOSSARY.md").exists()
    assert not (project_dir / "CONTEXT.md").exists()

    claude_md = (project_dir / "AGENTS.md").read_text(encoding="utf-8")
    assert "## Engineering Flow" in claude_md
    assert "`to-tickets` → (`implement` or `implement-spec`) → `improve-codebase-architecture`" in claude_md
    assert "docs/agents/issue-tracker.md" in claude_md
    assert "Handoff Protocol" not in claude_md
    assert "tech_lead" not in claude_md


def test_declining_every_enhancement_keeps_bundle_configuration_and_guidance(
    tmp_path: Path,
) -> None:
    project_dir = tmp_path / "project"
    project_dir.mkdir()
    answers = _answers(
        tmp_path,
        include_skills=False,
        include_docs=False,
    )

    apply_overlay(answers, project_dir, CATALOG, PIN)

    assert (project_dir / "docs" / "agents" / "issue-tracker.md").is_file()
    claude_md = (project_dir / "AGENTS.md").read_text(encoding="utf-8")
    assert "Engineering Flow" in claude_md
    assert "Handoff Protocol" not in claude_md


def test_engineering_flow_stamp_records_the_resolved_flow_and_empty_with(
    tmp_path: Path,
) -> None:
    project_dir = tmp_path / "project"
    project_dir.mkdir()
    answers = _answers(
        tmp_path,
        skills_items=frozenset({"mattpocock"}),
        include_docs=False,
    )

    apply_overlay(answers, project_dir, CATALOG, PIN, load_default_manifest().vendored)

    stamp = json.loads((project_dir / ".dev-ready.json").read_text(encoding="utf-8"))
    assert stamp == {
        "stamp_version": 6,
        "dev_ready_version": __version__,
        "upstream": {"repo": PIN.repo, "commit": PIN.commit},
        "project_name": "my-app",
        "flow": "mattpocock",
        "with": [],
    }
    assert (project_dir / ".agents/skills/domain-modeling/ADR-FORMAT.md").is_file()
    assert (project_dir / "docs/agents/issue-tracker.md").is_file()
    assert (project_dir / "docs/architecture.md").is_file()
    assert (project_dir / "docs/requirements.md").is_file()
    assert not (project_dir / "GLOSSARY.md").exists()
    assert not (project_dir / "CONTEXT.md").exists()


def test_role_resolving_to_multiple_steps_writes_guidance_to_all_of_them(
    tmp_path: Path,
) -> None:
    from dev_ready.manifest.models import CatalogItem, ItemPath

    custom_loop = CatalogItem(
        id="multi-step-flow",
        kind="development-loop",
        title="Multi-step Flow",
        description="Flow with multi-step roles.",
        mode="builtin",
        license="MIT",
        steps=("step-build-1", "step-build-2", "step-test", "step-review"),
        paths=(
            ItemPath(src="claude/skills/implement", dest=".agents/skills/step-build-1"),
            ItemPath(src="claude/skills/implement", dest=".agents/skills/step-build-2"),
            ItemPath(src="claude/skills/tdd", dest=".agents/skills/step-test"),
            ItemPath(src="claude/skills/code-review", dest=".agents/skills/step-review"),
        ),
        role_bindings=(
            ("build", ("step-build-1", "step-build-2")),
            ("test", ("step-test",)),
            ("review", ("step-review",)),
        ),
    )
    custom_catalog = ComponentCatalog(
        {
            "skills": (custom_loop, *[item for item in CATALOG["skills"] if item.kind != "development-loop"]),
            "docs": CATALOG["docs"],
        },
        replace(CATALOG.default_set, development_loop="multi-step-flow"),
    )
    answers = Answers(
        project_name="my-app",
        target_dir=tmp_path / "project",
        selection=ProjectSelection.from_items(
            custom_catalog,
            skills=frozenset({"multi-step-flow", "frontend-design"}),
        ),
    )
    from dev_ready.overlay.rendering import mounted_enhancements

    grouped = mounted_enhancements(answers, custom_catalog)
    assert ".agents/skills/step-build-1/SKILL.md" in grouped
    assert ".agents/skills/step-build-2/SKILL.md" in grouped
    assert [item.id for item in grouped[".agents/skills/step-build-1/SKILL.md"]] == ["frontend-design"]
    assert [item.id for item in grouped[".agents/skills/step-build-2/SKILL.md"]] == ["frontend-design"]


def test_mounted_enhancements_rejects_selected_flow_missing_from_catalog() -> None:
    from dev_ready.overlay.rendering import mounted_enhancements

    answers = Answers(
        project_name="my-app",
        target_dir=Path("project"),
        selection=ProjectSelection.from_items(
            CATALOG,
            skills=frozenset({"superpowers", "frontend-design"}),
        ),
    )
    incomplete_catalog = ComponentCatalog(
        {
            component: tuple(item for item in items if item.id != "superpowers")
            for component, items in CATALOG.items()
        },
        CATALOG.default_set,
    )

    with pytest.raises(
        OverlayError,
        match="development loop 'superpowers' not found in catalog",
    ):
        mounted_enhancements(answers, incomplete_catalog)


def test_apply_overlay_marks_declared_executable_files(tmp_path: Path) -> None:
    import stat
    import sys
    manifest = load_default_manifest()
    project_dir = tmp_path / "project"
    project_dir.mkdir()
    answers = Answers(
        project_name="my-app",
        target_dir=project_dir,
        selection=ProjectSelection.from_items(
            manifest.components,
            skills=frozenset({"superpowers"}),
        ),
    )

    apply_overlay(
        answers,
        project_dir,
        manifest.components,
        PIN,
        manifest.vendored,
    )

    if sys.platform != "win32":
        run_file = (
            project_dir
            / ".agents"
            / "skills"
            / "subagent-driven-development"
            / "scripts"
            / "task-brief"
        )
        plain_file = run_file.parent.parent / "SKILL.md"
        assert (run_file.stat().st_mode & stat.S_IXUSR) != 0
        assert (plain_file.stat().st_mode & stat.S_IXUSR) == 0


def test_apply_overlay_chmod_failure_raises_overlay_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    manifest = load_default_manifest()
    project_dir = tmp_path / "project"
    project_dir.mkdir()
    answers = Answers(
        project_name="my-app",
        target_dir=project_dir,
        selection=ProjectSelection.from_items(
            manifest.components,
            skills=frozenset({"superpowers"}),
        ),
    )

    def failing_chmod(path: Path, mode: int) -> None:
        raise OSError("Permission denied test")

    monkeypatch.setattr(Path, "chmod", failing_chmod)

    with pytest.raises(OverlayError, match="failed to set permissions on"):
        apply_overlay(
            answers,
            project_dir,
            manifest.components,
            PIN,
            manifest.vendored,
        )


def test_render_chain_sentence_user_invoked_linear() -> None:
    from dev_ready.manifest.models import CatalogItem
    from dev_ready.overlay.rendering import render_chain_sentence

    loop = CatalogItem(
        id="mattpocock",
        kind="development-loop",
        description="Matt Pocock loop.",
        mode="builtin",
        license="MIT",
        invocation="user",
        chain=(
            "grill-with-docs",
            "to-spec",
            "to-tickets",
            "implement",
            "improve-codebase-architecture",
        ),
    )
    sentence = render_chain_sentence(loop)
    assert sentence == (
        "The default Flow Chain is `grill-with-docs` → `to-spec` → `to-tickets` → `implement` → `improve-codebase-architecture`. Every step is user-invoked."
    )


def test_render_chain_sentence_model_invoked_with_choice() -> None:
    from dev_ready.manifest.models import CatalogItem
    from dev_ready.overlay.rendering import render_chain_sentence

    loop = CatalogItem(
        id="superpowers",
        kind="development-loop",
        description="Superpowers loop.",
        mode="vendor",
        license="MIT",
        invocation="model",
        chain=(
            "brainstorming",
            "writing-plans",
            "using-git-worktrees",
            ("subagent-driven-development", "executing-plans"),
            "test-driven-development",
            "requesting-code-review",
            "finishing-a-development-branch",
        ),
    )
    sentence = render_chain_sentence(loop)
    assert sentence == (
        "The default Flow Chain is `brainstorming` → `writing-plans` → `using-git-worktrees` → (`subagent-driven-development` or `executing-plans`) → `test-driven-development` → `requesting-code-review` → `finishing-a-development-branch`. Every step is model-invoked."
    )


def test_declared_convention_with_missing_asset_is_overlay_error(
    tmp_path: Path,
) -> None:
    loop = next(item for item in CATALOG.loops() if item.id == "mattpocock")
    fixture_loop = replace(
        loop,
        id="fixture-flow",
        convention="flows/missing/convention.md",
    )
    catalog = ComponentCatalog(
        {
            component: tuple(
                fixture_loop if item.id == loop.id else item
                for item in CATALOG.get(component, ())
            )
            for component in CATALOG
        },
        replace(CATALOG.default_set, development_loop="fixture-flow"),
        CATALOG.announced_loops,
        images=CATALOG.images,
    )
    selection = ProjectSelection.from_items(
        catalog,
        skills=frozenset({"fixture-flow"}),
    )

    with pytest.raises(OverlayError, match="overlay asset missing"):
        build_overlay_content(
            Answers("my-app", tmp_path / "project", selection), catalog
        )


def test_selected_loop_missing_from_catalog_is_overlay_error() -> None:
    answers = Answers(
        project_name="my-app",
        target_dir=Path("project"),
        selection=ProjectSelection.from_items(
            CATALOG,
            skills=frozenset({"superpowers"}),
        ),
    )
    incomplete_catalog = ComponentCatalog(
        {
            component: tuple(item for item in items if item.id != "superpowers")
            for component, items in CATALOG.items()
        },
        CATALOG.default_set,
    )

    with pytest.raises(
        OverlayError,
        match="development loop 'superpowers' not found in catalog",
    ):
        build_overlay_content(answers, incomplete_catalog)


def test_generated_agents_md_preserves_mattpocock_user_invoked_claim() -> None:
    answers = Answers(
        project_name="my-app",
        target_dir=Path("project"),
        selection=ProjectSelection.from_items(
            CATALOG,
            skills=frozenset({"mattpocock"}),
        ),
    )
    content = build_overlay_content(answers, CATALOG)
    agents_md = content["AGENTS.md"].decode("utf-8")
    assert "The default Flow Chain is `grill-with-docs` → `to-spec` → `to-tickets` → (`implement` or `implement-spec`) → `improve-codebase-architecture`. Every step is user-invoked." in agents_md
    assert "A step may reach for `tdd`, `code-review`, `diagnosing-bugs`, `codebase-design`, or `domain-modeling` as a tool" in agents_md


_OPTIONAL_REPLY_AND_MAP_SKILLS = ("caveman", "i-have-adhd", "graphify")


@pytest.mark.parametrize("flow_id", FLOW_IDS)
def test_reply_skills_and_code_map_ship_only_when_selected(
    tmp_path: Path, flow_id: str
) -> None:
    bare = build_overlay_content(
        Answers(
            "my-app",
            tmp_path / "bare",
            ProjectSelection.from_items(
                CATALOG, skills=frozenset({flow_id}), docs_items=frozenset()
            ),
        ),
        CATALOG,
    )
    selected = build_overlay_content(
        Answers(
            "my-app",
            tmp_path / "selected",
            ProjectSelection.from_items(
                CATALOG,
                skills=frozenset({flow_id, *_OPTIONAL_REPLY_AND_MAP_SKILLS}),
                docs_items=frozenset(),
            ),
        ),
        CATALOG,
    )

    for skill in _OPTIONAL_REPLY_AND_MAP_SKILLS:
        assert not any(path.startswith(f".agents/skills/{skill}/") for path in bare)
        assert f".agents/skills/{skill}/SKILL.md" in selected
        assert f".agents/skills/{skill}/LICENSE" in selected
    for apache_skill in ("caveman", "graphify"):
        assert f".agents/skills/{apache_skill}/NOTICE" in selected
    assert ".agents/skills/graphify/references/query.md" in selected
    assert selected[".agents/skills/graphify/SKILL.md"] == (
        resources.files("dev_ready")
        .joinpath("templates", "claude", "skills", "graphify", "SKILL.md")
        .read_bytes()
    )


def _logical_blocks(text: str) -> list[str]:
    """Join wrapped lines within each paragraph or list item for the 600-char limit (FR-104)."""
    blocks: list[str] = []
    current: list[str] = []
    in_fence = False
    for raw in text.splitlines():
        line = raw.strip()
        if line.startswith("```"):
            if current:
                blocks.append(" ".join(current))
                current = []
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if not line:
            if current:
                blocks.append(" ".join(current))
                current = []
            continue
        if line.startswith("#") or re.match(r"^(?:[-*+]|\d+\.)\s+", line):
            if current:
                blocks.append(" ".join(current))
            current = [line]
        else:
            current.append(line)
    if current:
        blocks.append(" ".join(current))
    return blocks


@pytest.mark.parametrize("flow_id", FLOW_IDS)
def test_agents_md_fixed_part_stays_within_its_size_for_every_flow(tmp_path: Path, flow_id: str) -> None:
    optional_skills = {item.id for item in CATALOG["skills"] if item.kind != "development-loop"}
    docs = {item.id for item in CATALOG.get("docs", ())}
    for docs_items in (frozenset(), frozenset(docs)):
        for skills in (frozenset({flow_id}), frozenset({flow_id, *optional_skills})):
            selection = ProjectSelection.from_items(CATALOG, skills=skills, docs_items=docs_items)
            content = build_overlay_content(Answers("my-app", tmp_path / "x", selection), CATALOG)
            agents_md = content["AGENTS.md"].decode("utf-8")
            fixed = agents_md.split("## Project context\n", 1)[0]
            case = (flow_id, sorted(skills), sorted(docs_items))
            # Every session reads all of it, so the limit counts characters, not lines (FR-104).
            assert len(fixed) <= 7000, (len(fixed), case)
            assert not [block for block in _logical_blocks(fixed) if len(block) > 600], case
            assert "/verify" in agents_md
            assert "Guardrail Ratchet" in agents_md
