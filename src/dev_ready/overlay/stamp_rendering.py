"""Render the v6 provenance stamp written once on generation."""

import json

from dev_ready import __version__
from dev_ready.intent import Answers
from dev_ready.manifest import UpstreamPin


def render_stamp(answers: Answers, pin: UpstreamPin) -> str:
    """Render the v6 .dev-ready.json provenance record."""
    flow = answers.selection.development_loop
    with_items = sorted(
        (answers.skills_items - {flow})
        | answers.items("mcp")
        | answers.items("docs")
    )
    data = {
        "stamp_version": 6,
        "dev_ready_version": __version__,
        "upstream": {"repo": pin.repo, "commit": pin.commit},
        "project_name": answers.project_name,
        "flow": flow,
        "with": with_items,
    }
    return json.dumps(data, indent=2) + "\n"
