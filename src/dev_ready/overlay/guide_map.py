"""Render the Guide Skill's project map (ADR-039, FR-83).

The map records what a generated project cannot work out for itself: the chosen
Engineering Flow and its Flow Chain, which steps the user types, the selected
Enhancements with their plain labels, the always-on infrastructure, and where the
flow keeps its specs, tickets, and plans. `.agents/skills/guide/scripts/guide.py`
merges it with the live project.
"""

from __future__ import annotations

import json

from dev_ready.errors import OverlayError
from dev_ready.intent import Answers
from dev_ready.manifest import CATALOG_COMPONENTS, CatalogItem, ComponentCatalog
from dev_ready.manifest.models import STACK_SKILL_NAMES
from dev_ready.overlay.code_rules import CODE_RULES

GUIDE_MAP_VERSION = 1

# Where each flow's own skills write their work, as globs from the project root.
_WORK_LOCATIONS: dict[str, dict[str, list[str]]] = {
    "mattpocock": {
        "specs": [".scratch/*/spec.md"],
        "tickets": [".scratch/*/issues/*.md"],
    },
    "superpowers": {
        "specs": ["docs/superpowers/specs/*.md"],
        "plans": ["docs/superpowers/plans/*.md"],
    },
    "addyosmani": {
        "specs": ["SPEC*.md", "spec/SPEC*.md"],
        "plans": ["tasks/plan.md"],
        "tickets": ["tasks/todo.md"],
    },
    "pstack": {
        "plans": ["docs/plans/*.md"],
    },
}

_FEATURE_MAP = ".agents/skills/verify/scripts/feature_map.py"

_INFRASTRUCTURE: tuple[dict[str, str], ...] = (
    {
        "name": "Start",
        "command": "python3 .agents/start/start_app.py",
        "what": "Starts the app with Docker, names or (with consent) frees busy ports, and proves "
        "it answers; ask the agent to start the app.",
    },
    {
        "name": "Verify",
        "command": "/verify",
        "what": "Checks the running app, tests, migrations, and screenshots before work is "
        "called done.",
    },
    {
        "name": "Guide",
        "command": "/guide",
        "what": "Shows this map, where the work stands, and the next step.",
    },
    {
        "name": "Map of Features",
        "command": f"python3 {_FEATURE_MAP}",
        "path": _FEATURE_MAP,
        "what": "One short page per feature in docs/features/: what it does, where it opens, and "
        "what proves that it works. /verify checks that the pages point at real places.",
    },
    {
        "name": "Second Review",
        "command": "/second-review",
        "what": "A reviewer that did not write the code checks finished work and reports; it "
        "changes nothing.",
    },
    {
        "name": "Deploy",
        "command": "/deploy",
        "what": "Publishes the app after pre-flight checks; only runs when the user types it.",
    },
    {
        "name": "Stack Skills",
        "command": "",
        "what": "Official FastAPI, SQLModel, TanStack Router and Query, and shadcn/ui know-how "
        "the agent reads on its own ("
        + ", ".join(STACK_SKILL_NAMES)
        + ").",
    },
    {
        "name": "Browser Tool",
        "command": "",
        "what": "A real browser the agent drives to look at the app and save screenshots.",
    },
    {
        "name": "Secret Scan",
        "command": "",
        "what": "Looks for passwords and keys in the code during /verify and before every "
        "/deploy push.",
    },
    {
        "name": "Agent Guard Hooks",
        "command": "",
        "what": "Stop risky commands and hand-edits to generated files while the agent works.",
    },
    {
        "name": "Project Guard Rules",
        "command": "",
        "what": "This project's own forbidden patterns in .agents/hooks/project-rules.json.",
    },
    {
        "name": "Code Rules on GitHub",
        "command": "",
        "path": CODE_RULES,
        "what": "Checks the same rules, types, and style on every push to main and every pull "
        f"request ({CODE_RULES}); a red cross stops a merge only with branch protection.",
    },
)


def _chain(loop: CatalogItem) -> list[list[str]]:
    return [[entry] if isinstance(entry, str) else list(entry) for entry in loop.chain]


def _label(item: CatalogItem, component: str) -> str:
    if component == "docs" and item.title:
        return f"Design guide: {item.title}"
    return item.display_name


def render_guide_map(answers: Answers, catalog: ComponentCatalog) -> str:
    """Return the project map as indented JSON (no doubled braces, so it renders)."""
    flow_id = answers.selection.development_loop
    loop = next((item for item in catalog.loops() if item.id == flow_id), None)
    if flow_id and loop is None:
        raise OverlayError(f"development loop {flow_id!r} not found in catalog")
    role_steps = dict(loop.role_bindings) if loop is not None else {}

    enhancements: list[dict[str, object]] = []
    for component in CATALOG_COMPONENTS:
        selected = answers.items(component)
        for item in catalog.get(component, ()):
            if item.id not in selected or item.kind == "development-loop":
                continue
            entry: dict[str, object] = {
                "id": item.id,
                "label": _label(item, component),
                "path": item.paths[0].dest if item.paths else "",
            }
            if item.mount is not None:
                entry["used_in"] = list(role_steps.get(item.mount, ()))
            enhancements.append(entry)

    flow = None
    if loop is not None:
        flow = {
            "id": loop.id,
            "title": loop.display_name,
            "chain": _chain(loop),
            "skills": list(loop.steps),
            "user_types_steps": loop.invocation == "user",
            "work": _WORK_LOCATIONS.get(loop.id, {}),
        }
    data = {
        "guide_map_version": GUIDE_MAP_VERSION,
        "flow": flow,
        "enhancements": enhancements,
        "infrastructure": list(_INFRASTRUCTURE),
    }
    return json.dumps(data, indent=2, ensure_ascii=False)
