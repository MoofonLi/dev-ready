"""Contract tests for the repository-distributed dev-ready Agent Skill package."""

from __future__ import annotations

import json
import re
import shlex
import subprocess
import sys
import tomllib
from pathlib import Path
from typing import Literal, NamedTuple

import pytest

from catalog_helpers import FLOW_IDS, shipped_skill_ids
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
ENVIRONMENT_REF_PATH = REFERENCES_DIR / "environment.md"
ENVIRONMENT_CHECK_PATH = SKILL_DIR / "scripts" / "environment_check.sh"
README_PATH = REPO_ROOT / "README.md"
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
    RepeatedFlowSurface(FLOWS_REF_PATH, "pstack", "description", None, 1),
    RepeatedFlowSurface(FLOWS_REF_PATH, "pstack", "choose_when", None, 1),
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
        ENVIRONMENT_REF_PATH,
        ENVIRONMENT_CHECK_PATH,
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
        "environment.md",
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


def test_skill_procedure_covers_all_eleven_steps_and_fixed_stack_facts() -> None:
    text = SKILL_PATH.read_text(encoding="utf-8")
    normalized = " ".join(text.split())

    assert "Every dev-ready project uses FastAPI, React, PostgreSQL, and Docker Compose." in normalized
    assert "Every dev-ready project has a frontend." in normalized
    assert "The frontend is React." in normalized

    # Procedure obligations from FR-60(2):
    assert "Conversation Language" in text
    for tool in ("uv", "Docker", "git"):
        assert tool in text
    assert "never install" in normalized.casefold()
    for must_ask_topic in (
        "references/flows.md",
        "references/items.md",
        "references/project-context.md",
        "references/setup.md",
        "references/update.md",
        "references/environment.md",
    ):
        assert must_ask_topic in text
    assert "Project context" in text
    assert "Deployment Route" in text
    assert "FastAPI Cloud" in text
    assert "undecided" in normalized.casefold()
    assert "FIRST_SUPERUSER" in text
    assert "git init" in text
    assert "python3 .agents/start/start_app.py" in text
    assert "/start" not in text.replace(".agents/start/", "")
    assert "prestart" not in text
    assert "docker compose watch" not in text
    assert re.findall(r"^(\d+)\. \*\*", _section(text, "Create mode procedure", 2), re.M) == [
        str(n) for n in range(1, 12)
    ]
    assert "new agent session" in normalized.casefold()
    assert "/deploy" in text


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


def test_flows_reference_compares_flows_plainly_and_recommends_mattpocock() -> None:
    text = FLOWS_REF_PATH.read_text(encoding="utf-8")
    comparison = _section(text, "Comparison", 2)

    for flow in CATALOG.loops():
        assert flow.display_name in comparison
        for clause in flow.choose_when:
            assert clause in comparison
    named = {
        name
        for name in re.findall(r"`([^`]+)`", comparison)
        if name in shipped_skill_ids(CATALOG)
    }
    assert not named, f"comparison names skill ids: {sorted(named)}"
    assert comparison.rstrip().endswith("If you are unsure, choose `mattpocock`.")
    assert "own words" in text
    assert "verbatim `choose_when`" not in text
    assert "Do not read this section aloud." in _section(text, "Reference", 2)


@pytest.mark.parametrize("flow_id", FLOW_IDS)
def test_flows_reference_teaches_how_to_start_with_four_flow_guide_links(
    flow_id: str,
) -> None:
    how_to_start = _section(
        FLOWS_REF_PATH.read_text(encoding="utf-8"), "How to start", 2
    )
    block = _section(how_to_start, f"`{flow_id}`", 3)
    prose = " ".join(
        line for line in block.splitlines() if line and not line.startswith("- ")
    )
    sentences = [s for s in re.split(r"(?<=[.!?])\s+", prose.strip()) if s]
    assert 3 <= len(sentences) <= 5, sentences
    commands = set(re.findall(r"`/([a-z0-9-]+)`", prose))
    assert commands, f"{flow_id} How to start names no command to type"
    assert commands <= shipped_skill_ids(CATALOG)
    links = re.findall(r"<(https://[^>]+)>", block)
    base = f"https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/{flow_id}/README"
    assert links == [
        f"{base}.md",
        f"{base}.fr.md",
        f"{base}.zh-CN.md",
        f"{base}.zh-TW.md",
    ]
    for link in links:
        assert (REPO_ROOT / link.split("/blob/main/", 1)[1]).is_file()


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
    for topic in ("sensitive data", "flow", "design", "deployment route", "language"):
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
    assert "deploy.yml" in text
    assert "consent" in text.casefold()
    assert "/deploy" in text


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


def test_setup_never_brings_a_chosen_password_into_git() -> None:
    text = SETUP_REF_PATH.read_text(encoding="utf-8")
    assert "Git ignores `.env`" in text
    assert "tracked `.env`" not in text
    assert "never write a chosen value there" in text  # .env.example
    assert "git ls-files --cached .env" in text


def test_update_points_out_a_tracked_settings_file_and_only_offers_the_steps() -> None:
    text = UPDATE_REF_PATH.read_text(encoding="utf-8")
    step = text.split("**Point out a tracked `.env`.**", 1)[1].split("\n9. ", 1)[0]
    assert "one plain sentence" in step
    assert "only with consent" in step
    for part in ("git rm --cached .env", "`/.env` to `.gitignore`", "cp .env.example .env"):
        assert part in step
    assert "the old ones stay in the history" in step
    # A customised address or key in the old `.env` must not reach the tracked example.
    assert "Copy `<temp_dir>/fresh/.env.example`" in step
    assert "If the user declines" in step and "Git still tracks that file" in step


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
    for suffix in ("", ".fr", ".zh-CN", ".zh-TW"):
        path = REPO_ROOT / f"README{suffix}.md"
        text = path.read_text(encoding="utf-8")
        assert len(text.splitlines()) < 120, path
        assert INSTALL_COMMAND in text, path
        assert ISSUES_URL in text, path
        assert "demo.gif" not in text, path
        assert "dev-ready check" not in text, path
        assert "dev-ready upgrade" not in text, path
        assert "WSL" in text, path

    en_text = README_PATH.read_text(encoding="utf-8")
    for flow in CATALOG.loops():
        for clause in flow.choose_when:
            assert clause not in en_text, (
                f"README.md must not render verbatim choose_when: {clause!r}"
            )



FOUR_LANGUAGES = ("English", "繁體中文", "简体中文", "Français")
MUST_ASK_ORDER = (
    "Conversation Language",
    "What, for whom, and sensitive data",
    "Project Folder",
    "How much to steer",
    "Coding tools",
    "Look and design language",
    "Scenario Bundle",
    "Deployment Route",
)


def _skill_text() -> str:
    return SKILL_PATH.read_text(encoding="utf-8")


def _procedure_step(number: int) -> str:
    match = re.search(
        rf"^{number}\. (?P<step>.*?)(?=^{number + 1}\. |\Z)",
        _section(_skill_text(), "Create mode procedure", 2),
        flags=re.MULTILINE | re.DOTALL,
    )
    assert match is not None, f"procedure step {number} missing"
    return " ".join(match.group("step").split())


def test_conversation_language_rule_comes_before_the_procedure() -> None:
    text = _skill_text()
    rule = _section(text, "Conversation Language", 2)
    assert text.index("## Conversation Language") < text.index("## Create mode procedure")
    for language in FOUR_LANGUAGES:
        assert language in rule
    assert "another language" in rule
    normalized = " ".join(rule.split())
    assert "before anything else" in normalized.casefold()
    for kind in ("explanations", "errors", "summaries", "hand-off"):
        assert kind in normalized
    assert "until the user changes it" in normalized
    assert _procedure_step(1).startswith("**Ask the Conversation Language.**")


def test_old_language_inference_wording_is_gone() -> None:
    normalized = " ".join(_skill_text().split()).casefold()
    assert "do not ask which language" not in normalized
    assert "match the language of the user's request naturally" not in normalized


def test_interview_style_rules_bind_every_must_ask() -> None:
    style = " ".join(_section(_skill_text(), "Interview style", 2).split())
    assert "One question per message" in style
    assert "recommended answer" in style
    assert "consequence" in style
    assert "Never name a skill id, item id, flag, or file during the interview" in style
    assert "step 4" in style
    assert "Never re-ask" in style


def test_choice_pickers_follow_the_interview_style() -> None:
    style = " ".join(_section(_skill_text(), "Interview style", 2).split())
    assert "nor the company or tool behind an item" in style
    assert "choice picker" in style
    assert "everyday words in the Conversation Language" in style
    assert "one Must-Ask in each picker" in style
    assert "never as a list of items to tick" in style


def test_pickers_never_replace_open_questions() -> None:
    style = " ".join(_section(_skill_text(), "Interview style", 2).split())
    assert "in plain text instead of a picker" in style
    assert "Never skip or merge a Must-Ask to fit a picker" in style


def test_product_question_is_asked_for_every_new_project() -> None:
    scenario = _must_ask("What, for whom, and sensitive data", "Project Folder")
    assert "Ask it in every new project" in scenario
    assert "does not answer it" in scenario


def test_look_question_names_example_products() -> None:
    look = _must_ask("Look and design language", "Scenario Bundle")
    assert "three examples" in look
    assert "when the user asks" in look


def test_scenario_bundle_describes_every_helper() -> None:
    bundle = _must_ask("Scenario Bundle", "Deployment Route")
    assert "never list names alone" in bundle
    assert "list every other helper" in bundle
    assert "so the user can add any of them" in bundle


def test_every_skill_item_carries_a_plain_label() -> None:
    skill_section = _section(ITEMS_REF_PATH.read_text(encoding="utf-8"), "skill items", 3)
    entries = re.findall(r"^- `([^`]+)`: (.*)$", skill_section, flags=re.MULTILINE)
    assert entries
    for item_id, body in entries:
        assert re.match(r"\*\*[^*`]+\.\*\* ", body), item_id


def test_must_asks_follow_fr_72_order_and_name_no_ids() -> None:
    must_asks = _section(_skill_text(), "Must-Asks", 2)
    labels = re.findall(r"^\d+\. \*\*([^*]+)\*\*", must_asks, flags=re.MULTILINE)
    assert tuple(labels) == MUST_ASK_ORDER

    item_ids = {
        item.id for component in CATALOG.values() for item in component
    } | shipped_skill_ids(CATALOG)
    named = {
        name for name in re.findall(r"`([^`]+)`", must_asks) if name in item_ids
    }
    assert not named, f"Must-Asks name ids: {sorted(named)}"
    assert "--" not in must_asks


def _must_ask(label: str, next_label: str | None) -> str:
    must_asks = " ".join(_section(_skill_text(), "Must-Asks", 2).split())
    body = must_asks.split(f"**{label}**", 1)[1]
    return body.split(f"**{next_label}**", 1)[0] if next_label else body


def test_product_scenario_question_folds_in_sensitive_data() -> None:
    scenario = _must_ask("What, for whom, and sensitive data", "Project Folder")
    assert "one question" in scenario
    for topic in ("building", "who", "logins", "payments", "personal data"):
        assert topic in scenario


def test_tools_question_sets_up_the_second_review_not_an_agent_count() -> None:
    """FR-89: ask which tools the user has, never how many agents to run."""
    tools = _must_ask("Coding tools", "Look and design language")
    assert "Name the tool you are running in" in tools
    for tool in ("Claude", "Codex", "Antigravity"):
        assert tool in tools
    assert "Never ask how many agents" in tools
    assert "Never suggest buying or installing" in tools
    assert "one builds and" in tools and "checks" in tools
    assert "not tested" in tools
    assert "supported tools in the generated `AGENTS.md`" in tools
    facts = " ".join(_section(_skill_text(), "Fixed project facts", 2).split())
    assert "never limits which tools" in facts


def test_review_setup_is_recorded_and_explained_at_hand_off() -> None:
    context = " ".join(PROJECT_CONTEXT_REF_PATH.read_text(encoding="utf-8").split())
    assert "**Review setup**: <tool> builds, <tool> reviews" in context
    assert "/second-review" in _procedure_step(11)
    assert "Review setup" in _procedure_step(6) or "review setup" in _procedure_step(6)
    update = " ".join(UPDATE_REF_PATH.read_text(encoding="utf-8").split())
    assert "built-in `second-review` skill" in update
    assert "**Review setup**" in update and "only with consent" in update


@pytest.mark.parametrize(
    ("suffix", "count"),
    [("", "eight short questions"), (".fr", "huit questions courtes"),
     (".zh-CN", "八个简短的问题"), (".zh-TW", "八個簡短的問題")],
)
def test_readmes_count_the_must_asks_and_name_the_second_review(suffix: str, count: str) -> None:
    assert len(MUST_ASK_ORDER) == 8
    text = (REPO_ROOT / f"README{suffix}.md").read_text(encoding="utf-8")
    assert count in text
    assert "`/second-review`" in text


def test_look_question_pairs_a_named_product_look_with_polished_craft() -> None:
    look = _must_ask("Look and design language", "Scenario Bundle")
    assert "plain and standard" in look
    assert "distinctive and polished" in look
    assert "references/items.md" in look
    assert "automatically" in look and "design guide" in look
    assert "Recommended: distinctive and polished." in look


def test_look_question_also_settles_movement() -> None:
    look = _must_ask("Look and design language", "Scenario Bundle")
    for level in ("calm", "some movement", "lively"):
        assert level in look, level
    assert "same question" in look
    assert "internal tools" in look and "customers see" in look
    items = " ".join(ITEMS_REF_PATH.read_text(encoding="utf-8").split())
    assert "Look and design language (Must-Ask 6)" in items
    assert "Scenario Bundle (Must-Ask 7)" in items
    assert "leave it out for calm" in items
    context = PROJECT_CONTEXT_REF_PATH.read_text(encoding="utf-8")
    assert "<calm | some movement | lively>" in context


def test_scenario_bundle_is_one_consequence_first_message() -> None:
    bundle = _must_ask("Scenario Bundle", "Deployment Route")
    assert "one" in bundle and "message" in bundle
    assert "question 2" in bundle
    assert "To get" in bundle and "I recommend attaching" in bundle
    assert "add or drop" in bundle
    # Recommended by default:
    assert "health checks" in bundle and "real browser" in bundle
    assert "brief" in bundle and "skim" in bundle
    assert "do not conflict" in bundle
    # Security joins when the app handles sensitive data; accounts ship by default.
    assert "security check" in bundle
    assert "logins, payments, or personal data" in bundle
    assert "user accounts" in bundle
    # The code map is a brief parenthetical, off by default.
    assert "(" in bundle and "code map" in bundle
    assert "one small extra program" in bundle
    assert "off" in bundle and "unless the user asks" in bundle
    # Never one by one, and future items join the bundle.
    assert "Never ask optional helpers one by one" in bundle
    assert "joins this bundle" in bundle


def test_old_per_skill_must_asks_are_gone() -> None:
    must_asks = _section(_skill_text(), "Must-Asks", 2)
    for label in ("Sensitive data**", "React quality tooling", "Reply skills", "Code map**"):
        assert label not in must_asks


def test_fixed_facts_name_the_skill_link_and_the_guard_hooks() -> None:
    facts = " ".join(_section(_skill_text(), "Fixed project facts", 2).split())
    assert ".claude/skills -> ../.agents/skills" in facts
    assert "Agent Guard Hooks" in facts
    for agent in ("Claude", "Codex", "Antigravity"):
        assert agent in facts


def test_items_reference_maps_the_scenario_bundle_and_design_pairing() -> None:
    text = " ".join(ITEMS_REF_PATH.read_text(encoding="utf-8").split())
    assert "Scenario Bundle" in text
    assert "automatically adds `frontend-design`" in text
    assert "one question" not in text


def test_project_folder_rules_are_present() -> None:
    folder = " ".join(_section(_skill_text(), "Project Folder", 2).split())
    assert "absolute path" in folder
    assert "--dir" in folder
    assert "[A-Za-z0-9][A-Za-z0-9_-]*" in folder
    assert "PROJECT_NAME" in folder and "explicitly" in folder
    assert "one sentence" in folder
    assert "parent directory exists" in folder
    assert "can write" in folder
    assert "Occupied Target" in folder
    assert "stop" in folder.casefold()
    assert "how to grant access" in folder
    assert "Never generate elsewhere" in folder
    assert "never move or copy" in folder
    assert "Project Folder" in _procedure_step(4)


def test_skill_stops_in_a_sandbox_and_points_to_the_code_tab() -> None:
    where = " ".join(_section(_skill_text(), "Where dev-ready runs", 2).split())
    assert "user's own computer" in where
    assert "Right after the Conversation Language" in where
    assert "Cowork" in where and "**Code** tab" in where
    assert "Never ask the user to run checks for you" in where
    assert "never create anything" in where


def test_project_folder_check_leaves_nothing_behind() -> None:
    folder = " ".join(_section(_skill_text(), "Project Folder", 2).split())
    assert "Check without creating anything" in folder
    assert "empty Project Folder itself" in folder
    assert "Never create test files or links anywhere else" in folder


@pytest.mark.parametrize("suffix", ["", ".fr", ".zh-CN", ".zh-TW"])
def test_readmes_send_claude_desktop_users_to_the_code_tab(suffix: str) -> None:
    quick_start = (REPO_ROOT / f"README{suffix}.md").read_text(encoding="utf-8").split("## ")[1]
    assert "**Code**" in quick_start
    assert "Cowork" in quick_start


def test_project_folder_recommends_ascii_because_docker_cannot_build_elsewhere() -> None:
    folder = " ".join(_section(_skill_text(), "Project Folder", 2).split())
    assert "Recommend a folder name in ASCII" in folder
    assert "Docker cannot build" in folder
    assert "any part of the absolute path" in folder
    assert "warn" in folder and "before generating" in folder
    must_asks = " ".join(_section(_skill_text(), "Must-Asks", 2).split())
    project_folder_ask = must_asks.split("**Project Folder**", 1)[1].split(
        "**How much to steer**", 1
    )[0]
    assert "English letters" in project_folder_ask


def test_hand_off_teaches_the_flow_and_the_reply_skills() -> None:
    step = _procedure_step(11)
    assert "How to start" in step
    assert "references/flows.md" in step
    assert "Flow Guide" in step and "matches the Conversation Language" in step
    assert "English" in step
    assert "/caveman" in step and "/i-have-adhd" in step
    assert '"normal mode"' in step
    assert "do not conflict" in step
    assert "/graphify ." in step
    assert "Codex" in step and "/hooks" in step


def test_every_graphify_install_matches_the_manifest_pin() -> None:
    graphify = next(item for item in CATALOG["skills"] if item.id == "graphify")
    requirement = graphify.install_requirement
    assert requirement is not None
    expected = f"uv tool install {requirement.package}=={requirement.version}"

    found = []
    for path in _all_skill_files():
        found += re.findall(r"uv tool install graphifyy==[^\s`\"']+", path.read_text(encoding="utf-8"))
    assert found
    assert set(found) == {expected}
    setup = " ".join(SETUP_REF_PATH.read_text(encoding="utf-8").split())
    assert "consent" in setup.split(expected, 1)[0].rsplit("##", 1)[-1]
    assert "/graphify ." in setup


# FR-70 — four-ecosystem Plugin Distribution (ADR-036)

VERSIONED_PLUGIN_MANIFESTS = (
    ".claude-plugin/plugin.json",
    ".codex-plugin/plugin.json",
    ".antigravity-plugin/plugin.json",
    "plugin.json",
)
MARKETPLACE_FILES = (
    ".claude-plugin/marketplace.json",
    ".agents/plugins/marketplace.json",
    ".bob-plugin/marketplace.json",
)
FORBIDDEN_ROOT_PLUGIN_ENTRIES = (
    "agents",
    "commands",
    "hooks",
    "rules",
    "bin",
    "monitors",
    ".mcp.json",
    "mcp.json",
    "mcp_config.json",
    "hooks.json",
    ".lsp.json",
    "settings.json",
)
REPO_URL = "https://github.com/MoofonLi/dev-ready"


def _plugin_json(relative: str) -> dict:
    path = REPO_ROOT / relative
    assert path.is_file(), f"missing plugin file: {relative}"
    data = json.loads(path.read_text(encoding="utf-8"))
    assert isinstance(data, dict)
    return data


def _all_versions(value: object) -> list[str]:
    found: list[str] = []
    if isinstance(value, dict):
        for key, inner in value.items():
            if key == "version":
                found.append(inner)
            else:
                found += _all_versions(inner)
    elif isinstance(value, list):
        for inner in value:
            found += _all_versions(inner)
    return found


@pytest.mark.parametrize("relative", VERSIONED_PLUGIN_MANIFESTS + MARKETPLACE_FILES)
def test_plugin_files_name_dev_ready_and_share_the_package_version(relative: str) -> None:
    data = _plugin_json(relative)
    assert data["name"] == "dev-ready"
    for version in _all_versions(data):
        assert version == _package_version(), relative
    if relative in VERSIONED_PLUGIN_MANIFESTS:
        assert data["version"] == _package_version()
        assert data["description"]
        assert data["author"] == {"name": "Moofon Li"}
        assert data["homepage"] == REPO_URL
        assert data["repository"] == REPO_URL


def test_claude_plugin_and_marketplace_point_at_the_single_skill() -> None:
    plugin = _plugin_json(".claude-plugin/plugin.json")
    assert plugin["skills"] == ["./skills/dev-ready"]
    marketplace = _plugin_json(".claude-plugin/marketplace.json")
    assert marketplace["owner"] == {"name": "Moofon Li"}
    (entry,) = marketplace["plugins"]
    assert entry["name"] == "dev-ready"
    assert entry["source"] == "./"
    assert entry["skills"] == ["./skills/dev-ready"]


def test_codex_plugin_and_marketplace_resolve_against_the_repository_root() -> None:
    plugin = _plugin_json(".codex-plugin/plugin.json")
    assert plugin["skills"] == "./skills/"
    marketplace = _plugin_json(".agents/plugins/marketplace.json")
    assert marketplace["interface"]["displayName"] == "dev-ready"
    (entry,) = marketplace["plugins"]
    assert entry["name"] == "dev-ready"
    assert entry["source"] == {"source": "local", "path": "./"}


def test_antigravity_manifest_uses_only_documented_fields() -> None:
    plugin = _plugin_json(".antigravity-plugin/plugin.json")
    assert set(plugin) == {
        "name",
        "displayName",
        "version",
        "description",
        "author",
        "homepage",
        "repository",
        "suggestedPrompts",
    }
    assert plugin["displayName"] == "dev-ready"
    assert len(plugin["suggestedPrompts"]) == 3
    assert all(isinstance(p, str) and p for p in plugin["suggestedPrompts"])


def test_bob_agent_plugins_manifest_and_bazaar_marketplace() -> None:
    plugin = _plugin_json("plugin.json")
    assert plugin["$schema"] == "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"
    assert plugin["license"] == "MIT"
    assert plugin["keywords"]
    assert plugin["extensions"]["com.ibm.bob"]["category"] == "productivity"
    marketplace = _plugin_json(".bob-plugin/marketplace.json")
    assert marketplace["description"]
    assert marketplace["owner"] == {"name": "Moofon Li"}
    (entry,) = marketplace["plugins"]
    assert entry["name"] == "dev-ready"
    assert entry["source"] == "./"


def test_shared_plugin_metadata_is_identical_across_antigravity_and_bob() -> None:
    antigravity = _plugin_json(".antigravity-plugin/plugin.json")
    bob = _plugin_json("plugin.json")
    for key in ("name", "version", "description", "author", "homepage", "repository"):
        assert antigravity[key] == bob[key], key


def test_repository_root_carries_no_stray_plugin_components() -> None:
    for name in FORBIDDEN_ROOT_PLUGIN_ENTRIES:
        assert not (REPO_ROOT / name).exists(), f"stray plugin component at root: {name}"


def test_release_skill_bumps_and_stages_every_versioned_plugin_manifest() -> None:
    text = (REPO_ROOT / ".agents" / "skills" / "release" / "SKILL.md").read_text(encoding="utf-8")
    bump = _section(text, "1. Bump version & update skill pin", 3)
    stage = _section(text, "4. Commit, push, and wait for CI", 3)
    for relative in VERSIONED_PLUGIN_MANIFESTS:
        assert f"`{relative}`" in bump, relative
        assert f"`{relative}`" in stage, relative


PLUGIN_INSTALL_LINES = (
    "/plugin marketplace add MoofonLi/dev-ready",
    "/plugin install dev-ready@dev-ready",
    "codex plugin marketplace add MoofonLi/dev-ready",
    "agy plugin install https://github.com/MoofonLi/dev-ready",
)


@pytest.mark.parametrize("suffix", ["", ".fr", ".zh-CN", ".zh-TW"])
def test_readmes_document_both_install_channels_and_their_updates(suffix: str) -> None:
    text = (REPO_ROOT / f"README{suffix}.md").read_text(encoding="utf-8")
    quick_start = text.split("## ")[1]
    assert INSTALL_COMMAND in quick_start
    for line in PLUGIN_INSTALL_LINES:
        assert line in quick_start, (suffix, line)
    for agent in ("Claude Desktop", "Claude Code", "Codex", "Antigravity"):
        assert agent in quick_start, (suffix, agent)
    assert "MoofonLi/dev-ready" in quick_start
    assert "npx skills update dev-ready" in text
    assert "/plugin marketplace update dev-ready" in text
    assert ".agents/hooks/guard.py" in text


@pytest.mark.parametrize(
    "path",
    [
        *(f"README{suffix}.md" for suffix in ("", ".fr", ".zh-CN", ".zh-TW")),
        "src/dev_ready/templates/readme/README.md.tmpl",
        "src/dev_ready/templates/skills/guide/scripts/guide.py",
        "skills/dev-ready/SKILL.md",
        *(
            f"skills/dev-ready/references/{name}.md"
            for name in ("environment", "flows", "items", "project-context", "setup")
        ),
    ],
)
def test_readmes_and_interview_never_mention_ibm_bob(path: str) -> None:
    """IBM Bob keeps working in generated projects, but is not advertised."""
    text = (REPO_ROOT / path).read_text(encoding="utf-8")
    assert not re.search(r"\bbob\b", text, re.IGNORECASE)


def test_scenario_bundle_builds_in_real_browser_verification() -> None:
    bundle = _must_ask("Scenario Bundle", "Deployment Route")
    recommend = bundle.split("Recommend by default:", 1)[1].split(" - ", 1)[0]
    assert "real browser" not in recommend
    assert "always built in" in bundle
    assert "never extras to pick" in bundle
    assert "leaked passwords and keys" in bundle


def test_fixed_facts_and_hand_off_name_verify_and_project_guard_rules() -> None:
    facts = " ".join(_section(_skill_text(), "Fixed project facts", 2).split())
    assert "`verify` skill" in facts
    assert "Verification Evidence" in facts
    assert "`.agents/hooks/project-rules.json`" in facts
    assert "/verify" in _procedure_step(11)
    assert "webapp-testing" not in _skill_text()


def test_webapp_testing_is_removed_and_browsing_is_the_built_in_browser_tool() -> None:
    assert "webapp-testing" not in CATALOG.item_ids("skills")
    text = " ".join(ITEMS_REF_PATH.read_text(encoding="utf-8").split())
    assert "webapp-testing" not in text
    assert "Browser Tool" in text


def test_update_mode_delivers_verify_and_never_overwrites_project_rules() -> None:
    text = " ".join(UPDATE_REF_PATH.read_text(encoding="utf-8").split())
    assert ".agents/skills/verify/" in text
    assert "`.agents/hooks/project-rules.json`, `.gitleaksignore`, and `.ast-grep/rules/`" in text
    assert "never overwrite them" in text
    assert "Never add `.agents/hooks/` to a project that lacks it" in text


def test_update_mode_delivers_guide_the_start_script_and_the_browser_tool() -> None:
    text = " ".join(UPDATE_REF_PATH.read_text(encoding="utf-8").split())
    assert "built-in `guide` skill" in text
    assert "project-map.json" in text
    for path in (
        ".agents/start/start_app.py",
        ".agents/browser/playwright_mcp.py",
        ".mcp.json",
        ".codex/config.toml",
        ".agents/mcp_config.json",
        ".bob/mcp.json",
    ):
        assert f"`{path}`" in text, path
    assert "webapp-testing" in text and "no longer offers" in text


def test_generation_skill_states_the_unconditional_stack_skills() -> None:
    """ADR-038: Stack Skills ship in every project; the interview never offers them."""
    skill = SKILL_PATH.read_text(encoding="utf-8")
    facts = skill.split("## Fixed project facts", 1)[1].split("\n## ", 1)[0]
    assert "official Stack Skills" in facts
    for framework in ("FastAPI", "SQLModel", "shadcn/ui", "TanStack Router"):
        assert framework in facts
    items = ITEMS_REF_PATH.read_text(encoding="utf-8")
    for name in ("sqlmodel", "router-core", "react-router", "router-query"):
        assert f"`{name}`" not in items


def test_flows_and_update_references_cover_the_v1_5_mattpocock_skills() -> None:
    flows = FLOWS_REF_PATH.read_text(encoding="utf-8")
    how_to_start = flows.split("### `mattpocock`", 1)[1].split("\n### ", 1)[0]
    for command in ("/implement", "/implement-spec", "/handoff", "/wizard"):
        assert command in how_to_start
    reference = flows.split("## Reference", 1)[1]
    assert "(`implement` or `implement-spec`)" in reference
    assert "`wizard`, and `handoff`" in reference

    update = UPDATE_REF_PATH.read_text(encoding="utf-8")
    for name in ("fastapi", "sqlmodel", "shadcn", "router-core", "react-router", "router-query"):
        assert f"`{name}`" in update
    for name in ("wizard", "implement-spec", "handoff"):
        assert f"`{name}`" in update
    assert "GLOSSARY.md" in update


def test_tool_backed_enhancements_are_offered_with_their_pins_and_consent() -> None:
    items = {item.id: item for item in CATALOG["skills"]}
    prek = items["prek"].install_requirement
    setup = " ".join(SETUP_REF_PATH.read_text(encoding="utf-8").split())
    text = " ".join(ITEMS_REF_PATH.read_text(encoding="utf-8").split())

    assert f"uv tool install {prek.package}=={prek.version}" in setup
    assert "prek install" in setup
    assert "https://bun.sh" in setup and "consent" in setup.split("https://bun.sh", 1)[0]
    for label in ("**Find leftover code.**", "**Structural code rules.**", "**Checks on every commit.**"):
        assert label in text, label
    knip = text.split("- `knip`:", 1)[1].split(" - `", 1)[0]
    assert "Part of the Scenario Bundle's default recommendation" in knip
    for listed_only in ("ast-grep", "prek"):
        entry = text.split(f"- `{listed_only}`:", 1)[1].split(" - `", 1)[0]
        assert "default recommendation" not in entry, listed_only


# FR-82 — deterministic onboarding (ADR-039)


def test_environment_check_runs_before_the_interview() -> None:
    step = _procedure_step(2)
    assert "sh scripts/environment_check.sh" in step
    assert "references/environment.md" in step
    for tool in ("`uv`", "`git`", "`python3`", "Docker"):
        assert tool in step
    assert "ask before each install" in step
    assert "open an installed Docker Desktop" in step
    assert "re-run the check" in step
    assert "Never install anything silently" in step
    assert ENVIRONMENT_CHECK_PATH.is_file()
    assert ENVIRONMENT_CHECK_PATH.stat().st_mode & 0o111, "Environment Check is not executable"


def test_environment_reference_installs_only_with_consent() -> None:
    text = " ".join(ENVIRONMENT_REF_PATH.read_text(encoding="utf-8").split())
    assert "sh scripts/environment_check.sh" in text
    for key in ("os", "uv", "git", "python3", "docker", "docker_running", "docker_compose",
                "docker_desktop_app", "host_app"):
        assert f"`{key}" in text, key
    assert "ask before each install" in text
    assert "Install only after an explicit yes" in text
    assert "Never ask for the password" in text
    assert "curl -LsSf https://astral.sh/uv/install.sh | sh" in text
    assert "xcode-select --install" in text
    assert "open -a Docker" in text
    assert "<https://docs.docker.com/desktop/setup/install/mac-install/>" in text
    assert "<https://docs.docker.com/engine/install/>" in text
    assert "run the Environment Check again" in text
    assert "WSL" in text


FLOW_RECOMMENDATION_ORDER = (
    ("still fuzzy or this is the user's first project", "the Matt Pocock flow"),
    ("Real customers, payments, or going live soon", "Addy Osmani's flow"),
    ("Large multi-part work the user wants the agent to drive", "Superpowers"),
    (
        "The user knows exactly what they want and asks to see every change proven, "
        "or already works in Cursor",
        "Lauren Tan's flow",
    ),
    ("otherwise", "the Matt Pocock flow"),
)


def test_flow_recommendation_follows_fixed_rules_first_match_wins() -> None:
    ask = _must_ask("How much to steer", "Look and design language")
    assert "first match wins" in ask
    assert "question 2" in ask
    assert "one everyday sentence" in ask
    position = 0
    for signal, flow in FLOW_RECOMMENDATION_ORDER:
        rule = f"{signal} → {flow}"
        found = ask.casefold().find(rule.casefold(), position)
        assert found >= 0, rule
        position = found + len(rule)

    reference = " ".join(_section(FLOWS_REF_PATH.read_text(encoding="utf-8"), "Reference", 2).split())
    assert "first match wins" in reference
    rules = re.findall(r"\d\. ([^→]+) → `([a-z]+)`", reference)
    assert [flow for _signal, flow in rules] == [
        "mattpocock", "addyosmani", "superpowers", "pstack", "mattpocock"
    ]
    assert CATALOG.default_set is not None
    assert CATALOG.default_set.development_loop == "mattpocock"


def test_start_offer_follows_git_setup_and_names_the_starting_template() -> None:
    step = _procedure_step(10)
    assert step.startswith("**Offer to start the app.**")
    assert "Ask once" in step
    assert "python3 .agents/start/start_app.py" in step
    assert "exit `3`" in step and "name each holder" in step
    assert "--stop-conflicting <project>" in step and "only after the user agrees" in step
    assert "never stop a program outside Docker" in step
    assert "still the starting template" in step
    assert "ask the agent to start the app any time" in step
    assert "git init" in _procedure_step(9)

    setup = " ".join(SETUP_REF_PATH.read_text(encoding="utf-8").split())
    assert "python3 .agents/start/start_app.py" in setup
    assert "/start" not in setup.replace(".agents/start/", "")
    assert "still the starting template" in setup
    assert "prestart" not in setup.split("## 4.", 1)[1]
    assert "docker compose watch" not in setup


def test_hand_off_presents_the_guide_map_in_three_groups() -> None:
    step = _procedure_step(11)
    assert "python3 .agents/skills/guide/scripts/guide.py" in step
    assert '"you type", "the agent uses", and "always on"' in step
    for command in ("`/verify`", "`/guide`", "`/deploy`"):
        assert command in step
    assert "asking the agent to start the app runs the start script" in step
    assert "flow's steps in order" in step


def test_session_launch_is_offered_only_on_macos_claude_desktop() -> None:
    step = _procedure_step(11)
    assert "Only when the Environment Check reported `os=macos` and `host_app=claude-desktop`" in step
    assert 'open "claude://code/new?folder=<percent-encoded absolute Project Folder>' in step
    assert "&q=<percent-encoded first prompt>" in step
    assert "Otherwise, or if the user declines" in step
    assert "new agent session" in step


def test_session_launch_link_builder_percent_encodes_folder_and_prompt() -> None:
    setup = SETUP_REF_PATH.read_text(encoding="utf-8")
    match = re.search(r"python3 -c '([^']+)' \"<target_dir>\" \"<first prompt>\"", setup)
    assert match is not None
    result = subprocess.run(
        [sys.executable, "-c", match.group(1), "/Users/me/Desktop/bakery shop", "/grill-with-docs 一間麵包店 & café"],
        capture_output=True,
        text=True,
        check=True,
    )
    assert result.stdout.strip() == (
        "claude://code/new?folder=%2FUsers%2Fme%2FDesktop%2Fbakery%20shop"
        "&q=%2Fgrill-with-docs%20%E4%B8%80%E9%96%93%E9%BA%B5%E5%8C%85%E5%BA%97%20%26%20caf%C3%A9"
    )


@pytest.mark.parametrize("flow_id", FLOW_IDS)
def test_each_flow_has_a_first_prompt_for_the_session_launch(flow_id: str) -> None:
    how_to_start = _section(FLOWS_REF_PATH.read_text(encoding="utf-8"), "How to start", 2)
    block = _section(how_to_start, f"`{flow_id}`", 3)
    (first_prompt,) = re.findall(r"^- \*\*First prompt:\*\* (.+)$", block, flags=re.MULTILINE)
    assert "the user's own description" in first_prompt
    commands = re.findall(r"`/([a-z0-9-]+)`", first_prompt)
    typed = {"mattpocock": ["grill-with-docs"], "pstack": ["poteto-mode"]}
    assert commands == typed.get(flow_id, [])


def test_fixed_facts_name_start_script_guide_browser_tool_and_secret_scan() -> None:
    facts = " ".join(_section(_skill_text(), "Fixed project facts", 2).split())
    assert "`start` skill" not in facts
    for fact in ("start script (`.agents/start/start_app.py`", "`guide` skill", "Browser Tool", "Secret Scan"):
        assert fact in facts


def test_scenario_bundle_recommends_the_leftover_code_finder() -> None:
    bundle = _must_ask("Scenario Bundle", "Deployment Route")
    recommend = bundle.split("Recommend by default:", 1)[1].split(" - ", 1)[0]
    assert "leftover code" in recommend


def test_update_mode_switches_on_nothing_that_was_not_asked() -> None:
    text = " ".join(UPDATE_REF_PATH.read_text(encoding="utf-8").split())
    offer = text.split("9. **Offer the rules", 1)[1].split("10. **Update", 1)[0]
    for switch in ("comments", "hidden_failures", "feature_map"):
        assert f'`"{switch}": true`' in offer, switch
    assert "set only the switches the user said yes to" in offer
    assert "Never switch on `structure` or `max_file_lines` and never move code" in offer
    assert "max_file_lines\": 400" not in text
    assert "starter copy without its `built_in` block" in text


def test_update_mode_writes_the_map_from_the_users_own_app() -> None:
    text = " ".join(UPDATE_REF_PATH.read_text(encoding="utf-8").split())
    assert "Never copy the fresh project's own pages" in text
    assert "Never overwrite a page that exists" in text
    checked = text.index("feature_map.py --check --preview")
    assert checked < text.index('`"feature_map": true`')


def test_update_mode_offers_the_shorter_agents_md_without_losing_the_users_lines() -> None:
    text = " ".join(UPDATE_REF_PATH.read_text(encoding="utf-8").split())
    assert "Name every line the user added or changed themselves" in text
    assert "Offer the shorter text only when this project has those skills" in text
    assert "the line on feature folders unless the project has `structure` on" in text
    assert "whose `code-rules.yml` differs from what it can run" in text


def _overlap_section() -> str:
    text = ITEMS_REF_PATH.read_text(encoding="utf-8")
    return _section(text, "Overlap with the chosen flow", 3)


def test_a_flow_the_user_names_is_always_honoured() -> None:
    ask = _must_ask("How much to steer", "Look and design language")
    assert "compare the four flows" in ask
    assert "a flow the user names is always the answer" in ask
    assert "grants no extra permission" in ask


def test_scenario_bundle_says_first_what_the_flow_already_covers() -> None:
    bundle = _must_ask("Scenario Bundle", "Deployment Route")
    covers = bundle.index("say in one or two sentences what the chosen flow already covers")
    assert covers < bundle.index("Recommend by default:")
    assert "in the Conversation Language" in bundle
    assert "Never recommend a helper that repeats what the flow covers" in bundle
    assert "how it differs" in bundle
    assert "A helper the user asks for is always included" in bundle
    assert "Overlap with the chosen flow" in bundle


def test_every_optional_helper_has_one_verdict_for_pstack() -> None:
    """Equivalent, complementary, or on request: decided by what the helper does."""
    overlap = _overlap_section()
    rows = re.findall(r"^\| `([a-z-]+)` \| ([^|]+) \| ([^|]+) \| ([^|]+) \|$", overlap, flags=re.MULTILINE)
    verdicts = {item: verdict.strip() for item, _covers, verdict, _say in rows}
    optional = {
        item.id for item in CATALOG["skills"] if item.kind != "development-loop"
    }
    assert set(verdicts) == optional
    assert len(rows) == len(optional)
    assert {item for item, verdict in verdicts.items() if verdict == "skip"} == {
        "caveman", "i-have-adhd",
    }
    assert {item for item, verdict in verdicts.items() if verdict == "recommend"} == {
        "react-doctor", "knip", "security-audit",
    }
    assert {item for item, verdict in verdicts.items() if verdict == "from the look question"} == {
        "frontend-design", "motion-ui",
    }
    assert {item for item, verdict in verdicts.items() if verdict == "only when asked"} == {
        "graphify", "ast-grep", "prek",
    }
    assert all(say.strip() for *_rest, say in rows)


def test_overlap_rules_keep_requests_other_flows_and_built_in_checks() -> None:
    overlap = " ".join(_overlap_section().split())
    assert "A helper the user asks for is always included, also one marked skip" in overlap
    assert "For the other three flows, the default recommendation stays as it is" in overlap
    assert "Never drop a built-in check because the flow has a similar skill" in overlap
    assert "Never ask an extra question about it" in overlap


def test_a_requested_repeat_still_reaches_a_pstack_project() -> None:
    args = build_parser().parse_args(
        ["init", "demo", "--flow", "pstack", "--with", "caveman,i-have-adhd,graphify"]
    )
    content = build_overlay_content(build_answers(args, CATALOG), CATALOG)
    for item in ("caveman", "i-have-adhd", "graphify", "bro", "ketchup"):
        assert f".agents/skills/{item}/SKILL.md" in content


def test_setup_explains_what_pstack_needs_and_changes_nothing_by_itself() -> None:
    setup = " ".join(_section(SETUP_REF_PATH.read_text(encoding="utf-8"),
                              "2. Selected Engineering Flow setup (Step 8)", 2).split())
    pstack = setup.split("- **`pstack`**", 1)[1]
    assert "`/setup-pstack`" in pstack
    assert "every project on this computer" in pstack
    assert "only with explicit consent" in pstack
    assert ".agents/agents/" in pstack and "`cursor-team-kit`" in pstack
    assert "Never switch on" in pstack and ".agents/automations/" in pstack
    assert "no extra setup" in pstack


def test_update_mode_refreshes_the_files_pstack_keeps_beside_its_skills() -> None:
    text = " ".join(UPDATE_REF_PATH.read_text(encoding="utf-8").split())
    pstack = next(item for item in CATALOG.loops() if item.id == "pstack")
    beside = [path.dest for path in pstack.paths if not path.dest.startswith(".agents/skills/")]
    assert len(beside) == 9
    for dest in beside:
        assert f"`{dest}`" in text or f"`{dest}/`" in text, dest
    assert "executable" in text
    assert "Never change the project's flow" in text


def test_hand_off_explains_the_reply_skills_of_pstack() -> None:
    step = _procedure_step(11)
    assert "`/bro`" in step and "`/ketchup`" in step


def test_project_context_can_record_every_flow() -> None:
    assert "`<" + "|".join(FLOW_IDS) + ">`" in PROJECT_CONTEXT_REF_PATH.read_text(encoding="utf-8")


def test_pstack_filters_both_lists_and_keeps_only_the_requested_repeat() -> None:
    bundle = _must_ask("Scenario Bundle", "Deployment Route")
    defaults = bundle.split("Recommend by default:", 1)[1].split("\n", 1)[0]
    assert "only for the other three flows" in defaults
    assert "exclude helpers marked skip" in bundle.split("list every other helper", 1)[1]
    for chosen, other in (("caveman", "i-have-adhd"), ("i-have-adhd", "caveman")):
        args = build_parser().parse_args(["init", "demo", "--flow", "pstack", "--with", chosen])
        content = build_overlay_content(build_answers(args, CATALOG), CATALOG)
        assert f".agents/skills/{chosen}/SKILL.md" in content
        assert f".agents/skills/{other}/SKILL.md" not in content


def test_pstack_explains_host_limits_before_selection_and_maps_claude_agents() -> None:
    ask = _must_ask("How much to steer", "Coding tools")
    assert "does not configure" in ask and "in Cursor" in ask
    assert "model selection" in ask
    setup = SETUP_REF_PATH.read_text(encoding="utf-8")
    assert "project-local names" in setup
    assert "model and effort" in setup and "Cursor slug" in setup


def test_both_handoffs_match_the_installed_helpers_and_host() -> None:
    reference = SETUP_REF_PATH.read_text(encoding="utf-8").split("## 4.", 1)[1]
    for handoff in (_procedure_step(11), reference):
        assert "Mention only installed reply helpers" in handoff
        assert "If only one is installed, explain just that one" in handoff
        assert "built into this project" in handoff
        assert "Cursor" in handoff and "skipped" in handoff
    assert "when the browser is available" in _must_ask("Scenario Bundle", "Deployment Route")
