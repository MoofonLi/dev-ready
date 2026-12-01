"""Generation Intent: resolved name, destination, catalog selection, Agent Targets."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from dev_ready.errors import InvalidArgumentsError
from dev_ready.manifest.models import ComponentCatalog

_PROJECT_NAME_PATTERN = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9._-]*$")
_DEFAULT_AGENT_TARGETS = frozenset({"claude"})


def validate_project_name(project_name: str) -> None:
    """Validate the project name once at the generation-intent seam."""
    if not _PROJECT_NAME_PATTERN.fullmatch(project_name):
        raise InvalidArgumentsError(
            f"invalid project name {project_name!r}: use letters, digits, '.', '_', '-',"
            " starting with a letter or digit"
        )


@dataclass(frozen=True, init=False)
class ProjectSelection:
    """Canonical catalog and optional-content selection."""

    skills: frozenset[str] = frozenset()
    docs_items: frozenset[str] = frozenset()
    development_loop: str = ""
    agent_targets: frozenset[str] = frozenset()

    @classmethod
    def _create(
        cls,
        *,
        skills: frozenset[str],
        docs_items: frozenset[str],
        development_loop: str,
        agent_targets: frozenset[str],
    ) -> ProjectSelection:
        selection = object.__new__(cls)
        object.__setattr__(selection, "skills", skills)
        object.__setattr__(selection, "docs_items", docs_items)
        object.__setattr__(selection, "development_loop", development_loop)
        object.__setattr__(selection, "agent_targets", agent_targets)
        return selection

    @classmethod
    def optional_only(cls) -> ProjectSelection:
        """Return unresolved fallback intent for callers that have no catalog."""
        return cls._create(
            skills=frozenset(),
            docs_items=frozenset(),
            development_loop="",
            agent_targets=frozenset({"claude"}),
        )

    @classmethod
    def default_agent_targets(cls, catalog: ComponentCatalog) -> frozenset[str]:
        """Return the validated default Agent Target selection."""
        return _DEFAULT_AGENT_TARGETS & catalog.agent_target_ids

    @classmethod
    def empty(cls) -> ProjectSelection:
        """Return empty intent for structural inspection and verification tests."""
        return cls._create(
            skills=frozenset(),
            docs_items=frozenset(),
            development_loop="",
            agent_targets=frozenset(),
        )

    @classmethod
    def from_items(
        cls,
        catalog: ComponentCatalog,
        *,
        skills: frozenset[str] = frozenset(),
        docs_items: frozenset[str] = frozenset(),
        development_loop: str | None = None,
        agent_targets: frozenset[str] | None = None,
        require_development_loop: bool = True,
    ) -> ProjectSelection:
        """Build validated selection intent from item and flow ids."""
        resolved_skills = skills
        if development_loop is not None:
            loop_ids = catalog.development_loop_ids
            if development_loop not in loop_ids:
                raise InvalidArgumentsError(
                    f"unknown Engineering Flow id {development_loop!r}; valid ids: {sorted(loop_ids)!r}"
                )
            resolved_skills = resolved_skills | frozenset({development_loop})

        _validate_items("skills", resolved_skills, catalog)
        _validate_items("docs", docs_items, catalog)
        resolved_targets = (
            catalog.agent_target_ids if agent_targets is None else agent_targets
        )
        _validate_agent_targets(resolved_targets, catalog)
        resolved_skills, resolved_loop = _resolve_development_loop(
            catalog,
            resolved_skills,
            required=require_development_loop,
        )
        resolved_skills = _resolve_requirements("skills", resolved_skills, catalog)
        resolved_docs = _resolve_requirements("docs", docs_items, catalog)
        return cls._create(
            skills=resolved_skills,
            docs_items=resolved_docs,
            development_loop=resolved_loop,
            agent_targets=resolved_targets,
        )

    @classmethod
    def all(
        cls,
        catalog: ComponentCatalog,
        *,
        development_loop: str | None = None,
    ) -> ProjectSelection:
        chosen_loop = (
            development_loop
            if development_loop is not None
            else catalog.default_development_loop
        )
        return cls.from_items(
            catalog,
            skills=frozenset(
                item.id
                for item in catalog.get("skills", ())
                if item.kind != "development-loop" or item.id == chosen_loop
            ),
            docs_items=catalog.item_ids("docs"),
            agent_targets=catalog.agent_target_ids,
        )

    @classmethod
    def default_set(cls, catalog: ComponentCatalog) -> ProjectSelection:
        """Resolve the manifest-declared default selection."""
        default_set = catalog.default_set
        if default_set is None:
            raise InvalidArgumentsError("catalog does not declare a Default Set")
        return cls.from_items(
            catalog,
            skills=frozenset({default_set.development_loop}),
            docs_items=frozenset(),
            agent_targets=cls.default_agent_targets(catalog),
        )

    def items(self, name: str) -> frozenset[str]:
        if name == "skills":
            return self.skills
        if name == "docs":
            return self.docs_items
        raise ValueError(f"unknown selection {name!r}")

    def includes(self, name: str) -> bool:
        return bool(self.items(name))


def _validate_items(
    name: str,
    selected: frozenset[str],
    catalog: ComponentCatalog,
) -> None:
    valid = catalog.item_ids(name)
    unknown = sorted(selected - valid)
    if unknown:
        raise InvalidArgumentsError(
            f"unknown {name} item ids: {unknown!r}; valid ids: {sorted(valid)!r}"
        )


def _resolve_development_loop(
    catalog: ComponentCatalog,
    selected_skills: frozenset[str],
    *,
    required: bool,
) -> tuple[frozenset[str], str]:
    loop_ids = catalog.development_loop_ids
    if not loop_ids:
        return selected_skills, ""
    selected_loops = frozenset(loop_ids) & selected_skills
    if len(selected_loops) > 1:
        raise InvalidArgumentsError(
            f"select exactly one development loop from {sorted(loop_ids)!r}"
        )
    if selected_loops:
        development_loop = next(iter(selected_loops))
    elif not required:
        return selected_skills, ""
    elif len(loop_ids) == 1:
        development_loop = loop_ids[0]
    else:
        development_loop = catalog.default_development_loop
        if development_loop not in loop_ids:
            raise InvalidArgumentsError(
                f"select exactly one development loop from {sorted(loop_ids)!r}"
            )
    return selected_skills | frozenset({development_loop}), development_loop


def _validate_agent_targets(
    selected: frozenset[str],
    catalog: ComponentCatalog,
) -> None:
    valid = catalog.agent_target_ids
    standard_agents = frozenset(catalog.standard_compliant_agents)
    for target in sorted(selected):
        if target in standard_agents:
            raise InvalidArgumentsError(
                f"Agent Target {target!r} reads standard '.agents/skills/' directly, "
                "needs no Agent Target, and is already supported."
            )
    unknown = sorted(selected - valid)
    if unknown:
        raise InvalidArgumentsError(
            f"unknown agent target ids: {unknown!r}"
        )


def _resolve_requirements(
    name: str,
    selected: frozenset[str],
    catalog: ComponentCatalog,
) -> frozenset[str]:
    item_by_id = {item.id: item for item in catalog.get(name, ())}
    resolved = set(selected)
    pending = sorted(selected)
    while pending:
        item_id = pending.pop(0)
        for required_id in item_by_id[item_id].requires:
            if required_id not in resolved:
                resolved.add(required_id)
                pending.append(required_id)
    return frozenset(resolved)


@dataclass(frozen=True)
class Answers:
    """Complete generation intent behind one invariant-preserving interface."""

    project_name: str
    target_dir: Path
    selection: ProjectSelection = field(default_factory=ProjectSelection.optional_only)
    assume_yes: bool = False

    def __post_init__(self) -> None:
        validate_project_name(self.project_name)

    def items(self, name: str) -> frozenset[str]:
        return self.selection.items(name)

    def includes(self, name: str) -> bool:
        return self.selection.includes(name)

    @property
    def skills_items(self) -> frozenset[str]:
        return self.items("skills")

    @property
    def include_skills(self) -> bool:
        return self.includes("skills")

    @property
    def include_docs(self) -> bool:
        return self.includes("docs")

    @property
    def development_loop(self) -> str:
        return self.selection.development_loop

    @property
    def agent_targets(self) -> frozenset[str]:
        return self.selection.agent_targets
