"""The ADR index in docs/architecture.md stays aligned with docs/decisions/."""

from __future__ import annotations

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
ARCHITECTURE = REPO_ROOT / "docs" / "architecture.md"
DECISIONS = REPO_ROOT / "docs" / "decisions"

_INDEX_ROW = re.compile(
    r"^\| \[ADR-\d+\]\((decisions/[^)]+)\) \|",
    re.MULTILINE,
)
_ARCHIVED_NUMBERS = {
    "004",
    "005",
    "007",
    "014",
    "017",
    "019",
    "025",
    "026",
    "027",
    "028",
}


def indexed_decision_files(architecture_text: str) -> list[str]:
    return _INDEX_ROW.findall(architecture_text)


def decision_record_names(decisions_dir: Path) -> set[str]:
    active = {path.name for path in decisions_dir.glob("adr-*.md")}
    archive_dir = decisions_dir / "archive"
    archived = (
        {path.name for path in archive_dir.glob("adr-*.md")}
        if archive_dir.is_dir()
        else set()
    )
    return active | archived


def missing_from_index(architecture_text: str, decisions_dir: Path) -> list[str]:
    indexed = {Path(link).name for link in indexed_decision_files(architecture_text)}
    return sorted(decision_record_names(decisions_dir) - indexed)


def missing_index_targets(architecture_text: str, docs_dir: Path) -> list[str]:
    return [
        link
        for link in indexed_decision_files(architecture_text)
        if not (docs_dir / link).is_file()
    ]


def test_every_decision_record_has_an_index_row() -> None:
    missing = missing_from_index(ARCHITECTURE.read_text(encoding="utf-8"), DECISIONS)
    assert missing == [], f"decision records missing from the ADR index: {missing}"


def test_every_index_row_links_a_file_that_exists() -> None:
    missing = missing_index_targets(
        ARCHITECTURE.read_text(encoding="utf-8"), REPO_ROOT / "docs"
    )
    assert missing == [], f"ADR index rows link missing files: {missing}"


def test_superseded_adrs_live_in_decisions_archive() -> None:
    archive_dir = DECISIONS / "archive"
    assert archive_dir.is_dir()
    archived_nums = {
        path.name.split("-")[1] for path in archive_dir.glob("adr-*.md")
    }
    active_nums = {
        path.name.split("-")[1] for path in DECISIONS.glob("adr-*.md")
    }
    assert archived_nums == _ARCHIVED_NUMBERS
    assert archived_nums.isdisjoint(active_nums)


def test_a_row_that_links_a_missing_file_is_reported(tmp_path: Path) -> None:
    table = (
        "| ADR | Title | Status |\n"
        "|---|---|---|\n"
        "| [ADR-001](decisions/adr-001-example.md) | Example | Accepted |\n"
        "| [ADR-099](decisions/adr-099-missing.md) | Missing | Accepted |\n"
    )
    (tmp_path / "decisions").mkdir()
    (tmp_path / "decisions" / "adr-001-example.md").write_text("# ADR-001\n")
    assert missing_index_targets(table, tmp_path) == ["decisions/adr-099-missing.md"]
