"""Offline structure and drift guards for four-language README sets (ADR-033, FR-62)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
GITHUB_BLOB_BASE = "https://github.com/MoofonLi/dev-ready/blob/main"

LANGUAGES: tuple[tuple[str, str], ...] = (
    ("", "English"),
    (".fr", "Français"),
    (".zh-CN", "简体中文"),
    (".zh-TW", "繁體中文"),
)

_FENCED_BLOCK_RE = re.compile(r"^```[^\n]*\n.*?^```$", flags=re.MULTILINE | re.DOTALL)
_HEADING_RE = re.compile(r"^(#{1,6})\s+.+$", flags=re.MULTILINE)
_MARKDOWN_LINK_RE = re.compile(
    r"!?\[[^\]]*\]\(([^)\s]+)\)|<((?:https?|mailto):[^>]+)>"
)
_FLOW_GUIDE_EN_URL_RE = re.compile(
    r"^(https://github\.com/MoofonLi/dev-ready/blob/main/docs/flows/[a-z0-9-]+/README)\.md$"
)


def _strip_fenced_blocks(text: str) -> str:
    return _FENCED_BLOCK_RE.sub("", text)


def _fenced_blocks(text: str) -> list[str]:
    return _FENCED_BLOCK_RE.findall(text)


def _heading_levels(text: str) -> list[int]:
    return [len(m.group(1)) for m in _HEADING_RE.finditer(_strip_fenced_blocks(text))]


def _links(text: str) -> list[str]:
    cleaned = _strip_fenced_blocks(text)
    return [
        target
        for pair in _MARKDOWN_LINK_RE.findall(cleaned)
        for target in pair
        if target
    ]


def expected_switcher_line(rel_dir: str, current_suffix: str) -> str:
    prefix = f"{GITHUB_BLOB_BASE}/{rel_dir}/" if rel_dir else f"{GITHUB_BLOB_BASE}/"
    parts: list[str] = []
    for suffix, label in LANGUAGES:
        if suffix == current_suffix:
            parts.append(f"**{label}**")
        else:
            parts.append(f"[{label}]({prefix}README{suffix}.md)")
    return " | ".join(parts)


def _localize_flow_guide_target(url: str, suffix: str) -> str:
    if not suffix:
        return url
    match = _FLOW_GUIDE_EN_URL_RE.match(url)
    if match is None:
        return url
    return f"{match.group(1)}{suffix}.md"


def assert_translation_set_structure(
    directory: Path,
    *,
    rel_dir: str,
    localize_flow_guide_links: bool = False,
) -> None:
    """Assert ADR-033 structure invariants across all four language files in `directory`."""
    texts: dict[str, str] = {}
    for suffix, _label in LANGUAGES:
        path = directory / f"README{suffix}.md"
        assert path.is_file(), f"missing translation file: {path}"
        texts[suffix] = path.read_text(encoding="utf-8")

    for suffix, _label in LANGUAGES:
        expected_switcher = expected_switcher_line(rel_dir, suffix)
        non_empty_lines = [line.strip() for line in texts[suffix].splitlines() if line.strip()]
        # First line after title (# ...) and optional badge lines ([![...)
        idx = 0
        assert non_empty_lines, f"README{suffix}.md is empty"
        assert non_empty_lines[0].startswith("# "), (
            f"README{suffix}.md must open with an H1 title"
        )
        idx = 1
        while idx < len(non_empty_lines) and non_empty_lines[idx].startswith("[!["):
            idx += 1
        assert idx < len(non_empty_lines), f"README{suffix}.md is missing switcher line"
        assert non_empty_lines[idx] == expected_switcher, (
            f"README{suffix}.md switcher mismatch:\n"
            f"  expected: {expected_switcher}\n"
            f"  got:      {non_empty_lines[idx]}"
        )

        for target in _links(texts[suffix]):
            assert target.startswith("https://"), (
                f"README{suffix}.md contains non-absolute link: {target!r}"
            )

    en_headings = _heading_levels(texts[""])
    en_blocks = _fenced_blocks(texts[""])
    en_body_without_switcher = texts[""].replace(expected_switcher_line(rel_dir, ""), "", 1)
    en_targets = _links(en_body_without_switcher)

    for suffix, _label in LANGUAGES[1:]:
        assert _heading_levels(texts[suffix]) == en_headings, (
            f"README{suffix}.md heading structure drifted from README.md"
        )
        assert _fenced_blocks(texts[suffix]) == en_blocks, (
            f"README{suffix}.md fenced code blocks drifted from README.md"
        )
        body_without_switcher = texts[suffix].replace(
            expected_switcher_line(rel_dir, suffix), "", 1
        )
        expected_targets = [
            _localize_flow_guide_target(url, suffix)
            if localize_flow_guide_links
            else url
            for url in en_targets
        ]
        assert _links(body_without_switcher) == expected_targets, (
            f"README{suffix}.md link targets drifted from README.md"
        )


def test_root_readme_set_satisfies_four_language_structure() -> None:
    assert_translation_set_structure(
        REPO_ROOT,
        rel_dir="",
        localize_flow_guide_links=True,
    )


def test_root_readme_follows_v1_1_user_journey_contract() -> None:
    en_text = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    headings = re.findall(r"^## (.+)$", _strip_fenced_blocks(en_text), flags=re.MULTILINE)
    assert headings == [
        "Quick start",
        "What the skill does for you",
        "What you get",
        "Engineering Flows",
        "Keeping skills up to date",
        "Requirements",
        "Advanced: use the CLI directly",
        "Contributing and license",
    ]
    assert "npx skills add MoofonLi/dev-ready --skill dev-ready" in en_text
    assert "http://localhost:8000" in en_text
    assert "uvx dev-ready init my-app" in en_text
    # No markdown tables (switcher line is the only line with pipes)
    switcher = expected_switcher_line("", "")
    for line in _strip_fenced_blocks(en_text).splitlines():
        if line.strip() == switcher:
            continue
        assert not line.lstrip().startswith("|"), f"unexpected table row in README.md: {line!r}"
    # Quote in Quick start in each README's own language (blockquote line starting with `> `)
    for suffix, _label in LANGUAGES:
        text = (REPO_ROOT / f"README{suffix}.md").read_text(encoding="utf-8")
        assert re.search(r"^\s*>\s+\S+", _strip_fenced_blocks(text), flags=re.MULTILINE), (
            f"README{suffix}.md Quick start must include a blockquote example prompt"
        )


def test_structure_guard_catches_heading_code_and_link_drift(tmp_path: Path) -> None:
    base_switcher = {s: expected_switcher_line("", s) for s, _ in LANGUAGES}
    for suffix, _ in LANGUAGES:
        (tmp_path / f"README{suffix}.md").write_text(
            f"# Title\n\n{base_switcher[suffix]}\n\n## Section\n\n"
            f"See [doc](https://github.com/MoofonLi/dev-ready/blob/main/LICENSE).\n\n"
            f"```bash\nuvx dev-ready init my-app\n```\n",
            encoding="utf-8",
        )
    assert_translation_set_structure(tmp_path, rel_dir="")

    # Relative link fails
    (tmp_path / "README.fr.md").write_text(
        f"# Title\n\n{base_switcher['.fr']}\n\n## Section\n\n"
        f"See [doc](LICENSE).\n\n```bash\nuvx dev-ready init my-app\n```\n",
        encoding="utf-8",
    )
    with pytest.raises(AssertionError, match="non-absolute link"):
        assert_translation_set_structure(tmp_path, rel_dir="")

    # Code block drift fails
    (tmp_path / "README.fr.md").write_text(
        f"# Title\n\n{base_switcher['.fr']}\n\n## Section\n\n"
        f"See [doc](https://github.com/MoofonLi/dev-ready/blob/main/LICENSE).\n\n"
        f"```bash\nuvx dev-ready init autre-app\n```\n",
        encoding="utf-8",
    )
    with pytest.raises(AssertionError, match="fenced code blocks drifted"):
        assert_translation_set_structure(tmp_path, rel_dir="")

    # Heading count drift fails
    (tmp_path / "README.fr.md").write_text(
        f"# Title\n\n{base_switcher['.fr']}\n\n## Section\n\n### Extra\n\n"
        f"See [doc](https://github.com/MoofonLi/dev-ready/blob/main/LICENSE).\n\n"
        f"```bash\nuvx dev-ready init my-app\n```\n",
        encoding="utf-8",
    )
    with pytest.raises(AssertionError, match="heading structure drifted"):
        assert_translation_set_structure(tmp_path, rel_dir="")
