"""Offline structure and drift guards for four-language README sets (ADR-033, FR-62)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from dev_ready.intent import Answers, ProjectSelection
from dev_ready.manifest import load_default_manifest
from dev_ready.overlay import build_overlay_content

REPO_ROOT = Path(__file__).resolve().parents[2]
GITHUB_BLOB_BASE = "https://github.com/MoofonLi/dev-ready/blob/main"
FLOW_IDS: tuple[str, ...] = ("mattpocock", "superpowers", "addyosmani", "pstack")
EXPECTED_SITUATIONS: tuple[str, ...] = (
    "Small, clear change",
    "Feature you can finish in one conversation",
    "Feature that needs several conversations",
    "Huge or still-unclear goal",
    "Something is broken or slow",
    "Going live for the first time",
    "Every later release",
    "Not sure where to start",
)
_SLASH_SKILL_RE = re.compile(r"(?<![A-Za-z0-9_./:-])/([a-z0-9]+(?:-[a-z0-9]+)*)")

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


def _extract_markdown_table(text: str) -> str:
    lines = [
        line.strip()
        for line in _strip_fenced_blocks(text).splitlines()
        if line.strip().startswith("|")
    ]
    assert lines, "no markdown table found"
    return "\n".join(lines)


def _parse_situation_rows(table_text: str) -> list[tuple[str, str, str]]:
    lines = table_text.splitlines()
    assert len(lines) >= 3, "table must have header, separator, and rows"
    headers = [cell.strip() for cell in lines[0].strip("|").split("|")]
    assert headers == ["Situation", "Suggested skills", "Why"]
    rows: list[tuple[str, str, str]] = []
    for line in lines[2:]:
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        assert len(cells) == 3, f"expected 3 columns, got {len(cells)}: {line!r}"
        rows.append((cells[0], cells[1], cells[2]))
    return rows


@pytest.mark.parametrize("flow_id", FLOW_IDS)
def test_flow_guide_set_satisfies_four_language_structure(flow_id: str) -> None:
    assert_translation_set_structure(
        REPO_ROOT / "docs" / "flows" / flow_id,
        rel_dir=f"docs/flows/{flow_id}",
    )


def test_english_flow_guides_share_eight_situations_and_name_only_shipped_skills(
    tmp_path: Path,
) -> None:
    catalog = load_default_manifest().components
    finishing_step: dict[str, str] = {
        "superpowers": "/finishing-a-development-branch",
        "addyosmani": "/shipping-and-launch",
    }

    for flow_id in FLOW_IDS:
        guide_path = REPO_ROOT / "docs" / "flows" / flow_id / "README.md"
        guide_text = guide_path.read_text(encoding="utf-8")
        table_text = _extract_markdown_table(guide_text)
        rows = _parse_situation_rows(table_text)

        assert [row[0] for row in rows] == list(EXPECTED_SITUATIONS), flow_id

        # Rows 6 and 7 use /deploy (and finishing step in model-driven flows)
        for deploy_row_idx in (5, 6):
            suggested = rows[deploy_row_idx][1]
            assert "/deploy" in suggested, (flow_id, deploy_row_idx, suggested)
            if flow_id in finishing_step:
                assert finishing_step[flow_id] in suggested, (
                    flow_id,
                    deploy_row_idx,
                    suggested,
                )

        # Verification Evidence (ADR-037): every guide names /verify and its evidence.
        assert "/verify" in guide_text, flow_id
        assert ".scratch/evidence/" in guide_text, flow_id

        # Row 8 tells user to ask their agent, referencing project README
        row8_combined = f"{rows[7][1]} {rows[7][2]}".casefold()
        assert "agent" in row8_combined and "readme" in row8_combined, (flow_id, rows[7])

        selection = ProjectSelection.from_items(
            catalog,
            skills=frozenset({flow_id}),
            docs_items=frozenset(),
        )
        overlay = build_overlay_content(
            Answers("demo-app", tmp_path / flow_id, selection),
            catalog,
        )
        generated_skills = {
            Path(path).parent.name
            for path in overlay
            if path.startswith(".agents/skills/") and path.endswith("/SKILL.md")
        }

        body_without_switcher = guide_text.replace(
            expected_switcher_line(f"docs/flows/{flow_id}", ""), "", 1
        )
        named_skills = set(_SLASH_SKILL_RE.findall(body_without_switcher))
        assert named_skills, f"{flow_id} Flow Guide names no /skill-id entries"
        unknown = sorted(named_skills - generated_skills)
        assert not unknown, (
            f"{flow_id} Flow Guide names skills absent from project: {unknown}"
        )


@pytest.mark.parametrize("flow_id", FLOW_IDS)
def test_generated_readme_flow_section_matches_english_flow_guide(
    tmp_path: Path, flow_id: str
) -> None:
    catalog = load_default_manifest().components
    selection = ProjectSelection.from_items(
        catalog,
        skills=frozenset({flow_id}),
        docs_items=frozenset(),
    )
    overlay = build_overlay_content(
        Answers("demo-app", tmp_path / flow_id, selection),
        catalog,
    )
    generated_readme = overlay["README.md"].decode("utf-8")
    guide_text = (
        REPO_ROOT / "docs" / "flows" / flow_id / "README.md"
    ).read_text(encoding="utf-8")

    assert _extract_markdown_table(generated_readme) == _extract_markdown_table(
        guide_text
    )

    # Single source check: body after switcher in docs/flows/<id>/README.md equals
    # body after H2 heading in src/dev_ready/templates/flows/<id>/readme.md
    switcher = expected_switcher_line(f"docs/flows/{flow_id}", "")
    guide_body = guide_text.split(switcher, 1)[1].strip()
    template_text = (
        REPO_ROOT / "src" / "dev_ready" / "templates" / "flows" / flow_id / "readme.md"
    ).read_text(encoding="utf-8")
    template_body = template_text.split("\n\n", 1)[1].strip()
    assert guide_body == template_body
    assert template_body in generated_readme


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


@pytest.mark.parametrize("suffix", ["", ".fr", ".zh-CN", ".zh-TW"])
def test_mattpocock_flow_guides_teach_every_v1_5_flow_skill(suffix: str) -> None:
    """ADR-038: `/implement-spec`, `/handoff`, and `/wizard` are discoverable in every language."""
    guide = (REPO_ROOT / "docs" / "flows" / "mattpocock" / f"README{suffix}.md").read_text(
        encoding="utf-8"
    )
    for command in ("/implement", "/implement-spec", "/handoff", "/wizard", "/wait-what", "/verify"):
        assert command in guide, (suffix, command)
    assert "/implement-spec`" in guide.split("/verify`", 1)[0], suffix
