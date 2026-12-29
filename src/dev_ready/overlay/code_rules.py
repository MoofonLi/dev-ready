"""Render the `code-rules` workflow with the action versions upstream itself uses (FR-100)."""

import re
from importlib import resources
from pathlib import Path

from dev_ready.errors import VerificationError

CODE_RULES = ".github/workflows/code-rules.yml"
_FROM_UPSTREAM = re.compile(r"(?m)([\w./-]+)(@|: )UPSTREAM$")


def render_code_rules(project_dir: Path) -> bytes:
    """Fill each version in from the upstream workflows in `project_dir`.

    dev-ready's weekly upstream update then keeps them current.
    """
    workflows = sorted((project_dir / ".github" / "workflows").glob("*.yml"))
    upstream = "\n".join(path.read_text(encoding="utf-8") for path in workflows)

    def version(match: re.Match[str]) -> str:
        name = match[1] + match[2]
        found = re.search(rf"(?m)(?<![\w./-]){re.escape(name)}(\S.*?)[ \t]*$", upstream)
        if found is None:
            raise VerificationError(
                f"no upstream workflow uses {match[1]} any more, so {CODE_RULES} has no "
                "version for it. File an issue against dev-ready or check the upstream pin."
            )
        return name + found[1]

    template = resources.files("dev_ready").joinpath("templates", "workflows", "code-rules.yml")
    return _FROM_UPSTREAM.sub(version, template.read_text(encoding="utf-8")).encode("utf-8")
