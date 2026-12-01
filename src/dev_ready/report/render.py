"""Render the post-generation success report.

Pure function of its arguments — no filesystem access, so it stays valid
even if the caller passes paths that were never actually written (as the
unit tests do). See docs/architecture.md, Module Boundary.
"""

from pathlib import Path

from dev_ready.intent import Answers
from dev_ready.manifest import CATALOG_COMPONENTS, ComponentCatalog, UpstreamPin
from dev_ready.presentation import PresentationStyle, ScreenBlock, ScreenLine, render_screen

__all__ = ["render_report"]

_SUPERUSER_EMAIL = "admin@example.com"
_CREDENTIAL_DISCLOSURE = ScreenBlock(
    heading="First Login:",
    lines=(
        ScreenLine(f"  email:    {_SUPERUSER_EMAIL}"),
        ScreenLine(
            "  password: changethis in .env (local development default; FIRST_SUPERUSER_PASSWORD)"
        ),
        ScreenLine("  app url:  http://localhost:8000 (React frontend served by FastAPI)"),
        ScreenLine("  note:     the superuser is created on first start and is looked up by email,"),
        ScreenLine("            so editing FIRST_SUPERUSER_PASSWORD afterwards has no effect until"),
        ScreenLine("            the database is reset (docker compose down -v)."),
    ),
)


def render_report(
    answers: Answers,
    pin: UpstreamPin,
    written: list[Path],
    catalog: ComponentCatalog | None = None,
    *,
    style: PresentationStyle = PresentationStyle(),
) -> str:
    """Render the full success message `cli.py` prints verbatim after generation."""
    blocks: list[ScreenBlock] = [
        ScreenBlock(
            heading=f"project generated: {answers.project_name}",
            lines=(
                ScreenLine(f"location:  {answers.target_dir}", wrap=False),
                ScreenLine(f"upstream:  {pin.repo}@{pin.commit[:12]} ({pin.ref})"),
            ),
        ),
        _render_next_steps(answers),
    ]
    if catalog is not None:
        blocks.append(_render_selection_block(answers, catalog))
    blocks.extend((_CREDENTIAL_DISCLOSURE, _render_overlay_summary(written)))
    return render_screen(blocks, style=style)


def _render_next_steps(answers: Answers) -> ScreenBlock:
    actions: list[tuple[str, ...]] = []
    if answers.target_dir != Path.cwd():
        actions.append((f"cd {answers.target_dir}",))
    actions.extend(
        (
            (
                "ask your coding agent to run `/setup-project` before the first start",
                "(the superuser is created on that first start)",
            ),
            (
                "docker compose run --rm backend bash scripts/prestart.sh",
                "docker compose watch   (see AGENTS.md for other commands)",
            ),
            ("read AGENTS.md for the full picture",),
        )
    )
    steps: list[ScreenLine] = []
    for number, action in enumerate(actions, start=1):
        steps.append(ScreenLine(f"  {number}. {action[0]}", wrap=False))
        steps.extend(ScreenLine(f"     {continuation}") for continuation in action[1:])
    return ScreenBlock(heading="Next Steps:", lines=tuple(steps))


def _render_overlay_summary(written: list[Path]) -> ScreenBlock:
    counts = {
        "root files": 0,
        "canonical agent content": 0,
        "documentation": 0,
    }
    for path in written:
        if len(path.parts) == 1:
            counts["root files"] += 1
        elif path.parts[0] == ".agents":
            counts["canonical agent content"] += 1
        elif path.parts[0] == "docs":
            counts["documentation"] += 1
    breakdown = "; ".join(f"{label}: {count}" for label, count in counts.items())
    return ScreenBlock(
        heading="Overlay Summary:",
        lines=(
            ScreenLine(f"  overlay files written: {len(written)}"),
            ScreenLine(f"  breakdown: {breakdown}"),
        ),
    )


def _render_selection_block(
    answers: Answers,
    catalog: ComponentCatalog,
) -> ScreenBlock:
    selected_ids = frozenset().union(
        *(answers.items(component) for component in CATALOG_COMPONENTS)
    )
    selected_enhancements = sorted(
        item.id
        for item in catalog.all_items()
        if item.kind == "enhancement" and item.id in selected_ids
    )
    lines = [
        ScreenLine("documentation skeletons: architecture, requirements"),
        ScreenLine("enhancements: " + (", ".join(selected_enhancements) or "(none)")),
        ScreenLine("agents: AGENTS.md, CLAUDE.md, .agents/skills/"),
        ScreenLine("claude skills link: .claude/skills -> ../.agents/skills", wrap=False),
    ]
    return ScreenBlock(
        heading=f"Engineering Flow (required): {answers.selection.development_loop}",
        lines=tuple(lines),
    )
