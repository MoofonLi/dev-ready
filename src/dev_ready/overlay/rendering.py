"""Render overlay templates from a resolved project selection."""

from dataclasses import dataclass
from importlib import resources
from importlib.resources.abc import Traversable
from pathlib import Path

from dev_ready import __version__
from dev_ready.errors import OverlayError
from dev_ready.intent import Answers
from dev_ready.manifest import CATALOG_COMPONENTS, CatalogItem, ComponentCatalog
from dev_ready.overlay.guide_map import render_guide_map
from dev_ready.overlay.infrastructure import CANONICAL_SKILLS_ROOT

TEMPLATE_SUFFIX = ".tmpl"
_DOCUMENTATION_ROOT = "docs"

_ARCHITECTURE_OWNERSHIP = (
    "Keep this architecture document current as module boundaries and "
    "dependency rules change."
)
_DOCUMENTATION_GUIDANCE = """## Owner's judgement and architecture

`docs/requirements.md` holds the owner's goals, principles, and requirements; only the owner's own words go in, through `project-goals` (what counts as done), `design-principles` (which working option to take; save a lasting rule the owner states, in the same turn), and `empirical-research` (a costly, unproven assumption). Read `docs/architecture.md` before structural changes; it records the system overview, module boundaries, and dependency rules."""

_FLOW_README_PATHS: dict[str, str] = {
    "mattpocock": "flows/mattpocock/readme.md",
    "superpowers": "flows/superpowers/readme.md",
    "addyosmani": "flows/addyosmani/readme.md",
}


@dataclass(frozen=True)
class _AuthoredFlowGuidance:
    convention: str


@dataclass(frozen=True)
class _FlowGuidance:
    rules: str
    readme: str


_EMPTY_FLOW_GUIDANCE = _FlowGuidance(rules="", readme="")


def _render_chain_entry(entry: str | tuple[str, ...]) -> str:
    if isinstance(entry, str):
        return f"`{entry}`"
    return f"({' or '.join(f'`{opt}`' for opt in entry)})"


def render_chain_sentence(loop: CatalogItem) -> str:
    """Render the Flow Chain sentence from the loop's declared chain and invocation."""
    chain_str = " → ".join(_render_chain_entry(e) for e in loop.chain)
    if loop.invocation == "user":
        invocation_str = "Every step is user-invoked."
    elif loop.invocation == "model":
        invocation_str = "Every step is model-invoked."
    else:
        invocation_str = ""
    if invocation_str:
        return f"The default Flow Chain is {chain_str}. {invocation_str}"
    return f"The default Flow Chain is {chain_str}."


def render_flow_rules(loop: CatalogItem, guidance: _AuthoredFlowGuidance) -> str:
    """Render the full ## Engineering Flow section for AGENTS.md."""
    chain_sentence = render_chain_sentence(loop)
    if guidance.convention:
        return f"## Engineering Flow\n\n{chain_sentence}\n\n{guidance.convention}"
    return f"## Engineering Flow\n\n{chain_sentence}"


def _read_authored_prose(relative: str | None) -> str:
    if relative is None:
        return ""
    source = resources.files("dev_ready").joinpath("templates", *relative.split("/"))
    if not source.is_file():
        raise OverlayError(f"overlay asset missing: {relative}")
    try:
        return source.read_text(encoding="utf-8").rstrip("\n")
    except OSError as error:
        raise OverlayError(f"failed to read overlay asset for {relative}: {error}") from error


def _selected_flow_guidance(
    answers: Answers, catalog: ComponentCatalog
) -> _FlowGuidance:
    flow_id = answers.selection.development_loop
    if not flow_id:
        return _EMPTY_FLOW_GUIDANCE
    loop = next((item for item in catalog.loops() if item.id == flow_id), None)
    if loop is None:
        raise OverlayError(f"development loop {flow_id!r} not found in catalog")

    guidance = _AuthoredFlowGuidance(
        convention=_read_authored_prose(loop.convention),
    )
    rules = render_flow_rules(loop, guidance)
    readme = _read_authored_prose(_FLOW_README_PATHS.get(loop.id))
    return _FlowGuidance(rules=rules, readme=readme)


def _issue_tracker_configuration() -> str:
    return """# Issue tracker: local Markdown

Specs and tickets for this repository live as local Markdown files under `.scratch/`.

- Use one directory per feature: `.scratch/<feature-slug>/`.
- Publish the spec as `.scratch/<feature-slug>/spec.md`.
- Publish one tracer-bullet ticket per file under `.scratch/<feature-slug>/issues/`.
- Number tickets from `01`, record blocking edges, and use `Status: ready-for-agent` when approved.

When a skill says to publish to or fetch from the issue tracker, use these local files."""


def template_values(
    answers: Answers, catalog: ComponentCatalog
) -> dict[str, str]:
    """Return every supported template token for one resolved selection."""
    flow_guidance = _selected_flow_guidance(answers, catalog)
    readme_snippet = f"\n\n{flow_guidance.readme}" if flow_guidance.readme else ""
    values = {
        "project_name": answers.project_name,
        "dev_ready_version": __version__,
        "engineering_flow_guidance": flow_guidance.rules,
        "engineering_flow_readme": readme_snippet,
        "documentation_guidance": _DOCUMENTATION_GUIDANCE,
        "architecture_ownership": _ARCHITECTURE_OWNERSHIP,
        "issue_tracker_configuration": _issue_tracker_configuration(),
        "guide_project_map": render_guide_map(answers, catalog),
    }
    # Pinned container images (ADR-039): `{{gitleaks_image}}`, `{{playwright_mcp_image}}`.
    for image_id, image in catalog.images.items():
        values[f"{image_id.replace('-', '_')}_image"] = image.reference
    # Exact pins of programs items run (ADR-039): `{{ast_grep_requirement}}` is
    # `ast-grep-cli==<version>`, `{{prek_requirement}}` is `prek==<version>`.
    for items in catalog.values():
        for item in items:
            if item.install_requirement is not None:
                requirement = item.install_requirement
                values[f"{item.id.replace('-', '_')}_requirement"] = (
                    f"{requirement.package}=={requirement.version}"
                )
    return values


def render_asset(
    source: Traversable,
    dest_rel: Path,
    answers: Answers | str,
    catalog: ComponentCatalog | None = None,
) -> bytes:
    """Render one package asset without writing it."""
    if not source.is_file():
        raise OverlayError(f"overlay asset missing: {source}")
    try:
        if source.name.endswith(TEMPLATE_SUFFIX):
            rendered = source.read_text(encoding="utf-8")
            if isinstance(answers, Answers):
                if catalog is None:
                    raise OverlayError("catalog is required to render project templates")
                values = template_values(answers, catalog)
            else:
                values = {"project_name": answers}
            for name, value in values.items():
                rendered = rendered.replace(f"{{{{{name}}}}}", value)
            if "{{" in rendered or "}}" in rendered:
                raise OverlayError(f"unresolved template marker left in {dest_rel}")
            result = rendered.encode("utf-8")
        else:
            result = source.read_bytes()
    except OSError as error:
        raise OverlayError(f"failed to read overlay asset for {dest_rel}: {error}") from error
    return result


def inject_mounted_enhancements(
    content: dict[str, bytes], answers: Answers, catalog: ComponentCatalog
) -> None:
    """Append selected Enhancement guidance to its mounted loop skill."""
    mounted = mounted_enhancements(answers, catalog)
    for mounted_path, items in mounted.items():
        if mounted_path not in content:
            raise OverlayError(
                f"mounted development-loop skill is missing: {mounted_path}"
            )
        documentation_ids = catalog.item_ids("docs")
        per_item_entries = [
            f"- **{item.id}** — {item.description} See `{item.paths[0].dest}`."
            for item in items
            if item.id not in documentation_ids
        ]
        documentation_items = tuple(
            item for item in items if item.id in documentation_ids
        )
        if documentation_items:
            identifiers = ", ".join(f"`{item.id}`" for item in documentation_items)
            per_item_entries.append(
                f"- **Documentation references** — {identifiers}. "
                f"See `{_DOCUMENTATION_ROOT}/`."
            )
        design_references = tuple(
            item for item in documentation_items if item.id.startswith("design-")
        )
        if design_references and any(item.id == "frontend-design" for item in items):
            # ADR-036: a Design Reference supplies the tokens; frontend-design the craft.
            reference_paths = ", ".join(
                f"`{item.paths[0].dest}`" for item in design_references
            )
            per_item_entries.append(
                "- **Design pairing** — Apply `frontend-design`'s UI methodology "
                f"(layout, visual hierarchy, spacing) using {reference_paths} as the "
                "brand reference for colours, typography, and tokens."
            )
        entries = "\n".join(per_item_entries)
        block = (
            "<!-- dev-ready:mounted-enhancements:start -->\n"
            "## Mounted enhancements\n\n"
            "When running this skill, also apply the enhancements selected for this project.\n\n"
            f"{entries}\n"
            "<!-- dev-ready:mounted-enhancements:end -->\n"
        ).encode("utf-8")
        content[mounted_path] = content[mounted_path].rstrip(b"\r\n") + b"\n\n" + block


def mounted_enhancements(
    answers: Answers, catalog: ComponentCatalog
) -> dict[str, tuple[CatalogItem, ...]]:
    """Group selected mounted Enhancements by canonical loop-skill path."""
    selected_loop_id = answers.development_loop
    loop = next(
        (candidate for candidate in catalog.loops() if candidate.id == selected_loop_id),
        None,
    )
    if loop is None and selected_loop_id:
        raise OverlayError(
            f"development loop {selected_loop_id!r} not found in catalog"
        )
    roles = loop.roles if loop is not None else {}

    mounted_items = tuple(
        item
        for component in CATALOG_COMPONENTS
        for item in catalog.get(component, ())
        if item.mount is not None and item.id in answers.items(component)
    )

    step_items: dict[str, list[CatalogItem]] = {}
    for item in mounted_items:
        if item.mount is not None:
            for step in roles.get(item.mount, ()):
                step_items.setdefault(step, []).append(item)

    return {
        Path(*CANONICAL_SKILLS_ROOT, step, "SKILL.md").as_posix(): tuple(
            sorted(items, key=lambda candidate: candidate.id)
        )
        for step, items in sorted(step_items.items())
    }
