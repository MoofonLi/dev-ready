"""Hand-off closure: shipped skills only hand off to skills the project ships (FR-69)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from catalog_helpers import FLOW_IDS, skill_owners
from dev_ready.intent import Answers, ProjectSelection
from dev_ready.manifest import (
    BUILTIN_SKILL_NAMES,
    STACK_SKILL_NAMES,
    load_default_manifest,
)
from dev_ready.overlay import build_overlay_content


_ID = r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*"
# Fenced code, including fences indented under a list item.
_FENCED_BLOCK_RE = re.compile(r"^[ \t]*```.*?^[ \t]*```$", flags=re.MULTILINE | re.DOTALL)
# `/skill-id` written as a command in prose (not a path segment, URL, or closing tag).
_SLASH_RE = re.compile(rf"(?<![A-Za-z0-9_./:~<}}-])/({_ID})(?![A-Za-z0-9_./-])")
# `superpowers:skill-id` style namespaced references.
_NAMESPACED_RE = re.compile(rf"\b(?:superpowers|agent-skills|mattpocock):({_ID})")
# `` `skill-id` `` (hyphenated, so `ls` or `bd` stay out) on a line about skills.
_TICKED_RE = re.compile(r"`([a-z][a-z0-9]*(?:-[a-z0-9]+)+)`")
_SKILL_WORD_RE = re.compile(r"\bskills?\b", flags=re.IGNORECASE)

# Mentions the detector finds that are not hand-offs to a skill the project is
# missing. Adding an entry here is a visible decision: say why it is safe.
KNOWN_NON_HANDOFFS: frozenset[str] = frozenset(
    {
        # pstack: model names and the "same as the parent" value for a helper.
        "claude-fable-5-2-high",
        "claude-opus-5-5-xhigh-fast",
        "claude-opus-5-5-high-fast",
        "claude-opus-5-5-medium-fast",
        "claude-opus-5-5-low-fast",
        "gemini-4-neon-xhigh",
        "gemini-4-neon-high",
        "gemini-4-neon-medium",
        "inherit-parent",
        # pstack: playbooks and the helper definition, which ship as files in
        # `poteto-mode/playbooks/` and `.agents/agents/`, not as skills.
        "bug-fix",
        "perf-issue",
        "session-pickup",
        "poteto-agent",
        # pstack: Cursor's own commands and skills, and another Cursor plugin's
        # skills. The Flow Convention says to skip what is missing and say so.
        "add-plugin",
        "plugin",
        "create-skill",
        "visualize",
        "deslop",
        "orchestrate",
        # pstack: the plugin's own name, example skill names, and a status word.
        "pstack",
        "jay-mode",
        "priya-mode",
        "verified-unreachable",
        # improve-codebase-architecture: the `/tmp` fallback temp directory.
        "tmp",
        # using-git-worktrees: a host's own `/worktree` command, if it has one.
        "worktree",
        # planning-and-task-breakdown: the `bd`/beads external issue tracker.
        "beads",
        # addyosmani: `/build`, `/review` are that plugin's own slash commands,
        # and `/loop` is a host command; none of them is a skill.
        "build",
        "review",
        "loop",
        # addyosmani skills outside the curated subset, named as optional
        # companions rather than as the next step.
        "context-engineering",
        "browser-testing-with-devtools",
        # caveman: `/caveman-compress` is named only to exempt it from the
        # style rules; caveman's `ultra`/`wenyan` aliases name unshipped skills
        # too, and FR-16 forbids editing the vendored skill (FR-69).
        "caveman-compress",
        # i-have-adhd: `/login` is a URL route in an example reply.
        "login",
        # superpowers meta-skills referenced for authoring and bootstrapping,
        # not as a step of the flow.
        "writing-skills",
        "using-superpowers",
        # TanStack Stack Skills (ADR-038): `/deferred` is a route path in a
        # react-router example, `redirect()/throw redirect()` is prose, and
        # `getRouteApi('/path')` is a placeholder route in router-core's
        # code-splitting sub-skill; none of them is a skill.
        "deferred",
        "throw",
        "path",
    }
)


def _mentions(text: str) -> set[str]:
    prose = _FENCED_BLOCK_RE.sub("", text)
    found = set(_SLASH_RE.findall(prose)) | set(_NAMESPACED_RE.findall(prose))
    for line in prose.splitlines():
        if _SKILL_WORD_RE.search(line):
            found |= set(_TICKED_RE.findall(line))
    return found


def _skill_name(path: str) -> str:
    """`.agents/skills/<name>/.../SKILL.md` -> `<name>/...` (nested sub-skills keep their parent)."""
    return Path(path).parent.relative_to(".agents/skills").as_posix()


def _project_skills(overlay: dict[str, bytes]) -> dict[str, str]:
    return {
        _skill_name(path): data.decode("utf-8")
        for path, data in overlay.items()
        if path.startswith(".agents/skills/") and path.endswith("/SKILL.md")
    }


def _top_level(name: str) -> str:
    return name.split("/", 1)[0]


@pytest.mark.parametrize("flow_id", FLOW_IDS)
def test_every_shipped_skill_hands_off_only_to_shipped_skills(
    tmp_path: Path, flow_id: str
) -> None:
    catalog = load_default_manifest().components
    optional_skill_items = {
        item.id: item
        for item in catalog["skills"]
        if item.kind != "development-loop"
    }
    selection = ProjectSelection.from_items(
        catalog,
        skills=frozenset({flow_id, *optional_skill_items}),
        docs_items=frozenset(),
    )
    overlay = build_overlay_content(
        Answers("demo-app", tmp_path / flow_id, selection), catalog
    )
    skills = _project_skills(overlay)

    owner = {
        name: item_id
        for name, item_id in skill_owners(catalog).items()
        if item_id in optional_skill_items
    }
    flow_skills = {_top_level(name) for name in skills if _top_level(name) not in owner}
    assert {*BUILTIN_SKILL_NAMES, *STACK_SKILL_NAMES} <= flow_skills

    unresolved: list[str] = []
    for name, text in sorted(skills.items()):
        # A skill may route to its own nested sub-skills (TanStack's
        # `router-core` -> `router-core/data-loading`, ADR-038).
        allowed = set(flow_skills) | {
            nested.rsplit("/", 1)[1]
            for nested in skills
            if "/" in nested and _top_level(nested) == _top_level(name)
        }
        if _top_level(name) in owner:
            allowed |= {
                skill
                for skill, item_id in owner.items()
                if item_id == owner[_top_level(name)]
                # An item's `requires` always ship with it.
                or item_id in optional_skill_items[owner[_top_level(name)]].requires
            }
        for mention in sorted(_mentions(text) - allowed - KNOWN_NON_HANDOFFS):
            unresolved.append(f"{name} -> {mention}")

    assert not unresolved, (
        f"{flow_id}: shipped skills hand off to skills this project lacks: {unresolved}"
    )


def test_detector_finds_the_v1_1_gaps() -> None:
    wayfinder = "UI/logic code via the /prototype skill. Links the prototype."
    interview = "The other skills: `idea-refine` generates variations from an idea."

    assert "prototype" in _mentions(wayfinder)
    assert "idea-refine" in _mentions(interview)
    assert _mentions("```bash\n/static/path\n```\n") == set()
    assert _mentions("1. Run:\n   ```bash\n   docker run -w /repo image\n   ```\n") == set()
