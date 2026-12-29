"""Unit tests for dev_ready.verify (no network, filesystem confined to tmp_path)."""

from pathlib import Path
import os
import shutil
import stat

import pytest

from dev_ready.errors import VerificationError
from dev_ready.verify import (
    FORBIDDEN_PATHS,
    REQUIRED_UPSTREAM_PATHS,
    verify_project as _verify_project,
)


from dev_ready.manifest import load_default_manifest
from dev_ready.overlay import apply_overlay
from dev_ready.intent import Answers, ProjectSelection
from project_factory import materialize_project_structure, write_upstream_workflows

CATALOG = load_default_manifest().components
MANIFEST = load_default_manifest()
PIN = MANIFEST.upstream["base_template"]


def verify_project(*args: object, **kwargs: object) -> None:
    """Call the production seam with the test manifest's required metadata."""
    if len(args) < 4:
        kwargs.setdefault("vendored", MANIFEST.vendored)
    _verify_project(*args, **kwargs)  # type: ignore[arg-type]


def _answers(
    tmp_path: Path,
    *,
    skills_items: frozenset[str] = frozenset({"security-audit"}),
) -> Answers:
    return Answers(
        project_name="my-app",
        target_dir=tmp_path / "my-app",
        selection=ProjectSelection.from_items(
            CATALOG,
            skills=skills_items,
        ),
    )


def _make_complete_project(root: Path, answers: Answers | None = None) -> None:
    ans = answers or _answers(root)
    materialize_project_structure(root, CATALOG, ans.selection)


def test_verify_passes_when_all_required_paths_present(tmp_path: Path) -> None:
    ans = _answers(tmp_path)
    _make_complete_project(tmp_path, ans)
    verify_project(tmp_path, ans, CATALOG)  # must not raise


@pytest.mark.parametrize("missing_path", REQUIRED_UPSTREAM_PATHS)
def test_verify_raises_when_one_required_path_is_missing(
    tmp_path: Path, missing_path: str
) -> None:
    ans = _answers(tmp_path)
    _make_complete_project(tmp_path, ans)
    target = tmp_path / missing_path
    if target.is_dir():
        shutil.rmtree(target)
    else:
        target.unlink()

    with pytest.raises(VerificationError) as excinfo:
        verify_project(tmp_path, ans, CATALOG)

    message = str(excinfo.value)
    assert missing_path in message


def test_verify_error_message_contains_actionable_guidance(tmp_path: Path) -> None:
    # Empty project dir: the first path in REQUIRED_UPSTREAM_PATHS is missing.
    tmp_path_missing = tmp_path / "empty"
    tmp_path_missing.mkdir()

    ans = _answers(tmp_path)
    with pytest.raises(VerificationError) as excinfo:
        verify_project(tmp_path_missing, ans, CATALOG)

    message = str(excinfo.value)
    assert "upstream layout changed" in message
    assert "file an issue" in message


@pytest.mark.parametrize("forbidden_path", FORBIDDEN_PATHS)
def test_verify_raises_when_forbidden_path_is_present(
    tmp_path: Path, forbidden_path: str
) -> None:
    ans = _answers(tmp_path)
    _make_complete_project(tmp_path, ans)
    target = tmp_path / forbidden_path
    if forbidden_path in (".git", ".copier"):
        target.mkdir(parents=True, exist_ok=True)
    else:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("stub", encoding="utf-8")

    with pytest.raises(VerificationError) as excinfo:
        verify_project(tmp_path, ans, CATALOG)

    message = str(excinfo.value)
    assert forbidden_path in message
    assert "file an issue" in message


def test_verify_raises_when_stamp_file_is_missing(tmp_path: Path) -> None:
    ans = _answers(tmp_path)
    _make_complete_project(tmp_path, ans)
    (tmp_path / ".dev-ready.json").unlink()

    with pytest.raises(VerificationError, match="missing required overlay path '.dev-ready.json'"):
        verify_project(tmp_path, ans, CATALOG)


def test_verify_raises_when_selected_item_path_is_missing(tmp_path: Path) -> None:
    ans = _answers(tmp_path, skills_items=frozenset({"security-audit"}))
    _make_complete_project(tmp_path, ans)
    shutil.rmtree(tmp_path / ".agents" / "skills" / "security-audit")

    with pytest.raises(VerificationError, match="selected skills item 'security-audit' is missing"):
        verify_project(tmp_path, ans, CATALOG)


def test_verify_rejects_a_real_occupant_at_claude_skills_link_path(tmp_path: Path) -> None:
    ans = _answers(tmp_path, skills_items=frozenset({"security-audit"}))
    _make_complete_project(tmp_path, ans)
    link = tmp_path / ".claude" / "skills"
    if link.is_symlink():
        link.unlink()
    elif link.exists():
        shutil.rmtree(link)
    link.write_text("not a link\n", encoding="utf-8")

    with pytest.raises(VerificationError, match=r"\.claude/skills"):
        verify_project(tmp_path, ans, CATALOG)


def test_verify_creates_claude_skills_symlink_and_checks_wsl_guidance_on_failure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    ans = _answers(tmp_path, skills_items=frozenset({"security-audit"}))
    _make_generated_project(tmp_path, ans)
    link = tmp_path / ".claude" / "skills"
    assert not link.exists() and not link.is_symlink()

    def _fail_symlink(*args: object, **kwargs: object) -> None:
        raise OSError(1, "Operation not permitted")

    monkeypatch.setattr(os, "symlink", _fail_symlink)
    with pytest.raises(VerificationError) as excinfo:
        verify_project(tmp_path, ans, CATALOG)
    message = str(excinfo.value)
    assert ".claude/skills" in message
    assert "WSL" in message
    assert "Windows Developer Mode" in message

    monkeypatch.undo()
    verify_project(tmp_path, ans, CATALOG)
    assert link.is_symlink()
    assert os.readlink(link) == "../.agents/skills"
    assert link.resolve() == (tmp_path / ".agents" / "skills").resolve()


def test_verify_rejects_claude_skills_symlink_pointing_elsewhere(tmp_path: Path) -> None:
    ans = _answers(tmp_path, skills_items=frozenset({"security-audit"}))
    _make_complete_project(tmp_path, ans)
    link = tmp_path / ".claude" / "skills"
    link.unlink()
    (tmp_path / "elsewhere").mkdir()
    os.symlink("../elsewhere", link, target_is_directory=True)

    with pytest.raises(VerificationError, match=r"\.claude/skills"):
        verify_project(tmp_path, ans, CATALOG)


def test_verify_creates_the_bob_skills_symlink(tmp_path: Path) -> None:
    ans = _answers(tmp_path, skills_items=frozenset({"security-audit"}))
    _make_generated_project(tmp_path, ans)
    link = tmp_path / ".bob" / "skills"
    assert not link.exists() and not link.is_symlink()

    verify_project(tmp_path, ans, CATALOG)

    assert link.is_symlink()
    assert os.readlink(link) == "../.agents/skills"
    assert (link / "security-audit" / "SKILL.md").is_file()


def test_verify_rejects_bob_skills_symlink_pointing_elsewhere(tmp_path: Path) -> None:
    ans = _answers(tmp_path, skills_items=frozenset({"security-audit"}))
    _make_complete_project(tmp_path, ans)
    link = tmp_path / ".bob" / "skills"
    link.unlink()
    (tmp_path / "elsewhere").mkdir()
    os.symlink("../elsewhere", link, target_is_directory=True)

    with pytest.raises(VerificationError, match=r"\.bob/skills"):
        verify_project(tmp_path, ans, CATALOG)


def test_verify_rejects_missing_canonical_rules(tmp_path: Path) -> None:
    ans = _answers(tmp_path)
    _make_complete_project(tmp_path, ans)
    (tmp_path / "AGENTS.md").unlink()

    with pytest.raises(VerificationError, match="required file 'AGENTS.md' is missing"):
        verify_project(tmp_path, ans, CATALOG)


@pytest.mark.parametrize(
    "overlay_file",
    [
        ".agents/hooks/project-rules.json",
        ".agents/skills/verify/SKILL.md",
        ".agents/skills/verify/scripts/verify_app.py",
        ".agents/skills/verify/scripts/test_site.py",
        ".agents/start/start_app.py",
        ".agents/skills/guide/SKILL.md",
        ".agents/skills/second-review/SKILL.md",
        ".agents/skills/guide/scripts/guide.py",
        ".agents/skills/guide/project-map.json",
        ".agents/browser/playwright_mcp.py",
        ".mcp.json",
        ".codex/config.toml",
        ".agents/mcp_config.json",
        ".bob/mcp.json",
    ],
)
def test_verify_requires_v1_4_overlay_files(tmp_path: Path, overlay_file: str) -> None:
    ans = _answers(tmp_path)
    _make_complete_project(tmp_path, ans)
    verify_project(tmp_path, ans, CATALOG)
    (tmp_path / overlay_file).unlink()

    with pytest.raises(VerificationError, match=overlay_file):
        verify_project(tmp_path, ans, CATALOG)


@pytest.mark.parametrize(
    "stack_file",
    [
        ".agents/skills/fastapi/SKILL.md",
        ".agents/skills/fastapi/references/dependencies.md",
        ".agents/skills/sqlmodel/LICENSE",
        ".agents/skills/shadcn/LICENSE.md",
        ".agents/skills/shadcn/assets/shadcn.png",
        ".agents/skills/router-core/data-loading/SKILL.md",
        ".agents/skills/react-router/SKILL.md",
        ".agents/skills/router-query/SKILL.md",
    ],
)
def test_verify_requires_every_stack_skill_file(tmp_path: Path, stack_file: str) -> None:
    """ADR-038: Stack Skills are unconditional; a missing file fails generation."""
    ans = _answers(tmp_path, skills_items=frozenset())
    _make_complete_project(tmp_path, ans)
    verify_project(tmp_path, ans, CATALOG)
    (tmp_path / stack_file).unlink()

    with pytest.raises(VerificationError, match=f"required file '{stack_file}' is missing"):
        verify_project(tmp_path, ans, CATALOG)


def test_verify_rejects_a_symlinked_stack_skill_file(tmp_path: Path) -> None:
    """Upstream's dangling `.venv` skill links must never stand in for a Stack Skill."""
    ans = _answers(tmp_path, skills_items=frozenset())
    _make_complete_project(tmp_path, ans)
    skill = tmp_path / ".agents" / "skills" / "sqlmodel" / "SKILL.md"
    real = tmp_path / "sqlmodel-SKILL.md"
    skill.replace(real)
    skill.symlink_to(real)

    with pytest.raises(VerificationError, match="sqlmodel/SKILL.md"):
        verify_project(tmp_path, ans, CATALOG)


def test_verify_rejects_a_symlinked_stack_skill_directory(tmp_path: Path) -> None:
    """Directory symlinks (like upstream's `.venv` links) must also be rejected."""
    ans = _answers(tmp_path, skills_items=frozenset())
    _make_complete_project(tmp_path, ans)
    skill_dir = tmp_path / ".agents" / "skills" / "sqlmodel"
    real_dir = tmp_path / "real-sqlmodel"
    skill_dir.replace(real_dir)
    skill_dir.symlink_to(real_dir, target_is_directory=True)

    with pytest.raises(VerificationError, match=r"\.agents/skills/sqlmodel"):
        verify_project(tmp_path, ans, CATALOG)


def test_verify_requires_claude_md_unconditionally(tmp_path: Path) -> None:
    ans = _answers(tmp_path, skills_items=frozenset())
    _make_complete_project(tmp_path, ans)
    verify_project(tmp_path, ans, CATALOG)
    (tmp_path / "CLAUDE.md").unlink()

    with pytest.raises(VerificationError, match="CLAUDE.md"):
        verify_project(tmp_path, ans, CATALOG)


def test_verify_selection_matrix_all_on(tmp_path: Path) -> None:
    ans = _answers(
        tmp_path,
        skills_items=frozenset({"security-audit", "react-doctor"}),
    )
    _make_complete_project(tmp_path, ans)
    verify_project(tmp_path, ans, CATALOG)  # must not raise


def test_verify_selection_matrix_all_off(tmp_path: Path) -> None:
    ans = _answers(tmp_path, skills_items=frozenset())
    _make_complete_project(tmp_path, ans)
    verify_project(tmp_path, ans, CATALOG)  # must not raise


def test_verify_selection_matrix_mixed_and_negative(tmp_path: Path) -> None:
    ans = _answers(
        tmp_path,
        skills_items=frozenset({"react-doctor"}),
    )
    _make_complete_project(tmp_path, ans)
    verify_project(tmp_path, ans, CATALOG)  # passes

    # Missing react-doctor devDependency while selected -> raises
    (tmp_path / "frontend" / "package.json").write_text("{}", encoding="utf-8")
    with pytest.raises(VerificationError, match="selected skills item 'react-doctor' is missing its inject effect"):
        verify_project(tmp_path, ans, CATALOG)


def test_verify_rejects_missing_selected_spec_loop_configuration(tmp_path: Path) -> None:
    ans = _answers(tmp_path, skills_items=frozenset({"mattpocock"}))
    _make_complete_project(tmp_path, ans)
    shutil.rmtree(tmp_path / "docs" / "agents")

    with pytest.raises(
        VerificationError,
        match="selected development loop item 'mattpocock' is missing",
    ):
        verify_project(tmp_path, ans, CATALOG)


def test_verify_rejects_a_project_record_missing_the_mandatory_loop(
    tmp_path: Path,
) -> None:
    selection = ProjectSelection.empty()
    materialize_project_structure(tmp_path, CATALOG, selection)
    answers = Answers("my-app", tmp_path, selection)

    with pytest.raises(
        VerificationError,
        match="development loop item 'mattpocock'.*missing",
    ):
        verify_project(tmp_path, answers, CATALOG)


def _make_generated_project(root: Path, answers: Answers) -> None:
    for relative in REQUIRED_UPSTREAM_PATHS:
        path = root / relative
        if relative in {"backend", "frontend"}:
            path.mkdir(parents=True, exist_ok=True)
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("upstream", encoding="utf-8")
    write_upstream_workflows(root)
    apply_overlay(answers, root, CATALOG, PIN, MANIFEST.vendored)


def test_verify_detects_a_missing_nested_spec_loop_asset(tmp_path: Path) -> None:
    ans = _answers(tmp_path, skills_items=frozenset({"mattpocock"}))
    _make_generated_project(tmp_path, ans)
    (tmp_path / ".agents" / "skills" / "domain-modeling" / "ADR-FORMAT.md").unlink()

    with pytest.raises(
        VerificationError,
        match="selected development loop item 'mattpocock'.*ADR-FORMAT.md.*missing",
    ):
        verify_project(tmp_path, ans, CATALOG)


def test_verify_detects_a_missing_declared_executable_mode(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import dev_ready.executable_modes as executable_module

    ans = _answers(
        tmp_path,
        skills_items=frozenset({"superpowers"}),
    )
    _make_generated_project(tmp_path, ans)
    script = (
        tmp_path
        / ".agents"
        / "skills"
        / "subagent-driven-development"
        / "scripts"
        / "task-brief"
    )
    real_stat = Path.stat

    def posix_mode_stat(path: Path, *args: object, **kwargs: object) -> os.stat_result:
        result = real_stat(path, *args, **kwargs)
        values = list(result)
        values[0] = (
            result.st_mode & ~stat.S_IXUSR
            if path == script
            else result.st_mode | stat.S_IXUSR
        )
        return os.stat_result(values)

    monkeypatch.setattr(Path, "stat", posix_mode_stat)
    monkeypatch.setattr(executable_module.sys, "platform", "linux")

    with pytest.raises(VerificationError, match="task-brief.*not executable"):
        verify_project(
            tmp_path,
            ans,
            CATALOG,
            vendored=MANIFEST.vendored,
        )


def test_verify_rejects_a_partial_loop_for_a_malformed_empty_selection(
    tmp_path: Path,
) -> None:
    selection = ProjectSelection.empty()
    ans = Answers("my-app", tmp_path, selection)
    _make_complete_project(tmp_path, ans)
    leaked = tmp_path / ".agents" / "skills" / "to-spec"
    leaked.mkdir(parents=True)
    (leaked / "SKILL.md").write_text("leaked", encoding="utf-8")

    with pytest.raises(
        VerificationError,
        match="development loop item 'mattpocock'.*missing",
    ):
        verify_project(tmp_path, ans, CATALOG)


