"""Unit tests for dev_ready.cli."""

import argparse
import io
import re
from pathlib import Path

import pytest

import dev_ready.cli as cli_module
from dev_ready import __version__
from dev_ready.cli import ProgressRenderer, build_answers, build_parser, main
from dev_ready.errors import (
    FetchError,
    InvalidArgumentsError,
    OverlayError,
    TargetDirectoryError,
    VerificationError,
)
from dev_ready.generate import (
    CleanupWarningEvent,
    GenerationStage,
    ProgressEvent,
    ProgressStatus,
)
from dev_ready.manifest import load_default_manifest
from dev_ready.intent import Answers
from project_factory import write_upstream_edit_targets

CATALOG = load_default_manifest().components
_ANSI_ESCAPE = re.compile(r"\x1b\[[0-9;]*m")


class _TTYBuffer(io.StringIO):
    def isatty(self) -> bool:
        return True


def _init_args(**overrides) -> argparse.Namespace:
    defaults = {
        "project_name": "my-app",
        "yes": False,
        "target_dir": None,
        "flow": None,
        "with_items": None,
    }
    defaults.update(overrides)
    return argparse.Namespace(**defaults)


def test_version_flag(capsys) -> None:
    with pytest.raises(SystemExit) as excinfo:
        main(["--version"])
    assert excinfo.value.code == 0
    assert __version__ in capsys.readouterr().out


def test_no_command_prints_help_and_succeeds(capsys) -> None:
    assert main([]) == 0
    assert "init" in capsys.readouterr().out


def test_unknown_command_exits_2() -> None:
    with pytest.raises(SystemExit) as excinfo:
        main(["frobnicate"])
    assert excinfo.value.code == 2


def test_init_without_name_or_dir_exits_2(capsys) -> None:
    assert main(["init"]) == 2
    assert "project name is required" in capsys.readouterr().err


@pytest.mark.parametrize("pass_yes", [False, True])
def test_init_defaults_name_from_explicit_destination_without_prompts(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    pass_yes: bool,
) -> None:
    target_dir = tmp_path / "app"
    target_dir.mkdir()
    captured: list[Answers] = []

    def _capture_generate(answers: Answers, *args: object, **kwargs: object) -> list[Path]:
        captured.append(answers)
        return []

    monkeypatch.setattr(cli_module, "generate", _capture_generate)
    argv = ["init", "--dir", str(target_dir)]
    if pass_yes:
        argv.append("--yes")

    assert main(argv) == 0
    assert captured[0].project_name == "app"
    assert captured[0].target_dir == target_dir
    assert captured[0].development_loop == "mattpocock"
    assert captured[0].skills_items == frozenset({"mattpocock"})
    assert captured[0].items("docs") == frozenset()


def test_init_explicit_name_beats_destination_default(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    captured: list[Answers] = []
    monkeypatch.setattr(
        cli_module,
        "generate",
        lambda answers, *args, **kwargs: captured.append(answers) or [],
    )

    assert main(["init", "chosen", "--dir", str(tmp_path / "ignored")]) == 0
    assert captured[0].project_name == "chosen"


def test_init_invalid_destination_name_exits_2_non_interactively(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    invalid_target = tmp_path / "My App"
    invalid_target.mkdir()

    assert main(["init", "--dir", str(invalid_target)]) == 2

    error = capsys.readouterr().err
    assert "invalid project name 'My App'" in error
    assert list(invalid_target.iterdir()) == []


def test_init_without_name_requires_an_existing_dir(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    missing = tmp_path / "not-there"

    assert main(["init", "--dir", str(missing)]) == 2

    assert "project name is required" in capsys.readouterr().err
    assert not missing.exists()


def test_init_known_collision_fails_before_generation(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    target_dir = tmp_path / "app"
    (target_dir / ".claude").mkdir(parents=True)
    generated = False

    def _unexpected_generate(*args: object, **kwargs: object) -> list[Path]:
        nonlocal generated
        generated = True
        return []

    monkeypatch.setattr(cli_module, "generate", _unexpected_generate)

    assert main(["init", "--dir", str(target_dir)]) == 4
    assert ".claude" in capsys.readouterr().err
    assert generated is False


@pytest.mark.parametrize("bad_name", ["../etc", "a b", "-app", "app/x", ""])
def test_unsafe_project_names_rejected(bad_name: str) -> None:
    with pytest.raises(InvalidArgumentsError):
        build_answers(_init_args(project_name=bad_name), CATALOG)


def test_init_unsafe_name_exits_2(capsys) -> None:
    assert main(["init", "../etc"]) == 2
    assert "error:" in capsys.readouterr().err


def test_init_success_exits_0_and_prints_summary(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys
) -> None:
    target_dir = tmp_path / "my-app"

    def _fake_generate(answers: Answers, pin, catalog=None, **kwargs) -> list[Path]:
        assert answers.project_name == "my-app"
        return [Path("CLAUDE.md"), Path("AGENTS.md")]

    monkeypatch.setattr(cli_module, "generate", _fake_generate)

    assert main(["init", "my-app", "--dir", str(target_dir)]) == 0
    out = capsys.readouterr().out
    assert "my-app" in out
    assert str(target_dir) in out
    assert "fastapi/full-stack-fastapi-template" in out
    assert "Next Steps" in out


def test_init_coloured_and_no_color_reports_have_the_same_facts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    target_dir = tmp_path / "my-app"
    coloured_output = _TTYBuffer()

    monkeypatch.delenv("NO_COLOR", raising=False)
    monkeypatch.setattr(cli_module, "generate", lambda *args, **kwargs: [])
    monkeypatch.setattr(cli_module.sys, "stdout", coloured_output)

    assert main(["init", "my-app", "--dir", str(target_dir)]) == 0
    coloured = coloured_output.getvalue()

    monkeypatch.setenv("NO_COLOR", "1")
    plain_output = _TTYBuffer()
    monkeypatch.setattr(cli_module.sys, "stdout", plain_output)

    assert main(["init", "my-app", "--dir", str(target_dir)]) == 0
    plain = plain_output.getvalue()

    assert "\x1b" in coloured
    assert "\x1b" not in plain
    assert _ANSI_ESCAPE.sub("", coloured) == plain


def test_init_renders_stable_non_tty_progress_on_stderr_only(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys
) -> None:
    def _fake_generate(answers: Answers, pin, catalog=None, **kwargs) -> list[Path]:
        progress = kwargs["progress"]
        for index, stage in enumerate(GenerationStage, start=1):
            progress(
                ProgressEvent(
                    stage=stage,
                    status=ProgressStatus.STARTED,
                    commit=pin.commit if stage is GenerationStage.FETCH else None,
                )
            )
            progress(
                ProgressEvent(
                    stage=stage,
                    status=ProgressStatus.COMPLETED,
                    elapsed_seconds=index + 0.234,
                    commit=pin.commit if stage is GenerationStage.FETCH else None,
                )
            )
        return [Path("CLAUDE.md")]

    monkeypatch.setattr(cli_module, "generate", _fake_generate)

    assert main(["init", "my-app", "--dir", str(tmp_path / "my-app")]) == 0
    captured = capsys.readouterr()

    assert "[1/4]" not in captured.out
    assert "Next Steps:" in captured.out
    assert "\x1b" not in captured.out
    assert captured.err.splitlines() == [
        f"[1/4] Fetching base template (commit {cli_module.load_default_manifest().upstream['base_template'].commit})…",
        "[1/4] Fetching base template done (1.23s)",
        "[2/4] Applying dev-ready overlay…",
        "[2/4] Applying dev-ready overlay done (2.23s)",
        "[3/4] Verifying generated project…",
        "[3/4] Verifying generated project done (3.23s)",
        "[4/4] Finalizing project…",
        "[4/4] Finalizing project done (4.23s)",
    ]
    assert "\x1b" not in captured.err
    assert "\r" not in captured.err
    assert "%" not in captured.err


def test_tty_progress_animates_active_stage_and_closes_idempotently() -> None:
    stream = _TTYBuffer()
    renderer = ProgressRenderer(stream, is_tty=True, spinner_interval=60.0)

    renderer(
        ProgressEvent(
            stage=GenerationStage.FETCH,
            status=ProgressStatus.STARTED,
            commit="abc123",
        )
    )
    active_output = stream.getvalue()
    renderer(
        ProgressEvent(
            stage=GenerationStage.FETCH,
            status=ProgressStatus.COMPLETED,
            elapsed_seconds=1.5,
            commit="abc123",
        )
    )
    renderer.close()
    renderer.close()

    output = stream.getvalue()
    assert active_output.startswith("\r⠋ [1/4] Fetching base template (commit abc123)…")
    assert "[1/4] Fetching base template done (1.50s)" in output
    assert output.endswith("\n")


@pytest.mark.parametrize("columns", [80, 44])
def test_tty_progress_truncates_active_spinner_to_fit_terminal_width(columns: int) -> None:
    stream = _TTYBuffer()
    commit = "a" * 40
    renderer = ProgressRenderer(stream, is_tty=True, spinner_interval=60.0, columns=columns)

    renderer(
        ProgressEvent(
            stage=GenerationStage.FETCH,
            status=ProgressStatus.STARTED,
            commit=commit,
        )
    )
    active_frame = stream.getvalue().lstrip("\r")
    assert len(active_frame) <= columns - 1
    assert active_frame.endswith("…")

    renderer(
        ProgressEvent(
            stage=GenerationStage.FETCH,
            status=ProgressStatus.COMPLETED,
            elapsed_seconds=1.25,
            commit=commit,
        )
    )
    renderer.close()
    tail = stream.getvalue()[len("\r" + active_frame) :]
    expected_clear = f"\r{' ' * len(active_frame)}\r"
    assert tail.startswith(expected_clear)
    assert "[1/4] Fetching base template done (1.25s)" in tail


def test_tty_progress_emits_no_active_frame_when_terminal_is_one_column_wide() -> None:
    stream = _TTYBuffer()
    renderer = ProgressRenderer(stream, is_tty=True, spinner_interval=60.0, columns=1)

    renderer(
        ProgressEvent(
            stage=GenerationStage.FETCH,
            status=ProgressStatus.STARTED,
            commit="a" * 40,
        )
    )
    assert stream.getvalue() == ""
    renderer(
        ProgressEvent(
            stage=GenerationStage.FETCH,
            status=ProgressStatus.COMPLETED,
            elapsed_seconds=0.5,
            commit="a" * 40,
        )
    )
    renderer.close()
    assert stream.getvalue() == "[1/4] Fetching base template done (0.50s)\n"


def test_progress_renderer_renders_cleanup_warning_outside_stage_count(tmp_path: Path) -> None:
    stream = io.StringIO()
    renderer = ProgressRenderer(stream, is_tty=False)
    staging = tmp_path / ".my-app.dev-ready-abcd"

    renderer(CleanupWarningEvent(staging))

    assert stream.getvalue() == f"warning: failed to remove temp directory {staging}\n"
    assert "[" not in stream.getvalue()


@pytest.mark.parametrize(
    ("stage", "error", "expected_exit_code"),
    [
        (GenerationStage.FETCH, FetchError("network down"), 3),
        (GenerationStage.OVERLAY, OverlayError("collision"), 1),
        (GenerationStage.VERIFY, VerificationError("missing frontend"), 5),
        (GenerationStage.FINALIZE, TargetDirectoryError("target race"), 4),
    ],
)
def test_init_identifies_failed_stage_once_before_typed_error(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    stage: GenerationStage,
    error: Exception,
    expected_exit_code: int,
) -> None:
    def _failing_generate(answers: Answers, pin, catalog=None, **kwargs) -> list[Path]:
        progress = kwargs["progress"]
        progress(ProgressEvent(stage=stage, status=ProgressStatus.STARTED, commit=pin.commit))
        progress(
            ProgressEvent(
                stage=stage,
                status=ProgressStatus.FAILED,
                elapsed_seconds=2.5,
                commit=pin.commit,
            )
        )
        raise error

    monkeypatch.setattr(cli_module, "generate", _failing_generate)

    assert main(["init", "my-app"]) == expected_exit_code
    stderr = capsys.readouterr().err

    assert stderr.count("failed (2.50s)") == 1
    assert stderr.index("failed (2.50s)") < stderr.index("error:")


@pytest.mark.parametrize("error", [RuntimeError("boom"), KeyboardInterrupt(), SystemExit(143)])
def test_init_closes_progress_on_unexpected_interrupt_and_termination(
    monkeypatch: pytest.MonkeyPatch, error: BaseException
) -> None:
    closed: list[ProgressRenderer] = []
    original_close = ProgressRenderer.close

    def _recording_close(renderer: ProgressRenderer) -> None:
        closed.append(renderer)
        original_close(renderer)

    def _failing_generate(answers: Answers, pin, catalog=None, **kwargs) -> list[Path]:
        progress = kwargs["progress"]
        progress(
            ProgressEvent(
                stage=GenerationStage.FETCH,
                status=ProgressStatus.STARTED,
                commit=pin.commit,
            )
        )
        raise error

    monkeypatch.setattr(ProgressRenderer, "close", _recording_close)
    monkeypatch.setattr(cli_module, "generate", _failing_generate)

    with pytest.raises(type(error)):
        main(["init", "my-app"])

    assert len(closed) == 1


def test_init_without_flags_generates_default_set_only(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys
) -> None:
    captured: list[Answers] = []
    monkeypatch.setattr(
        cli_module,
        "generate",
        lambda answers, pin, *args, **kwargs: captured.append(answers) or [Path("CLAUDE.md")],
    )

    assert main(["init", "my-app", "--dir", str(tmp_path / "my-app")]) == 0

    out = capsys.readouterr().out
    assert captured[0].skills_items == frozenset({"mattpocock"})
    assert captured[0].items("docs") == frozenset()
    assert "caveman" not in out
    assert "mcp" not in out


@pytest.mark.parametrize(
    ("error", "expected_exit_code"),
    [
        (TargetDirectoryError("exists"), 4),
        (FetchError("timeout"), 3),
        (VerificationError("bad"), 5),
        (OverlayError("boom"), 1),
    ],
)
def test_init_maps_generate_errors_to_exit_codes(
    monkeypatch: pytest.MonkeyPatch,
    capsys,
    error: Exception,
    expected_exit_code: int,
) -> None:
    def _raising_generate(answers: Answers, pin, catalog=None, **kwargs) -> list[Path]:
        raise error

    monkeypatch.setattr(cli_module, "generate", _raising_generate)

    assert main(["init", "my-app"]) == expected_exit_code
    assert "error:" in capsys.readouterr().err


def test_init_flags_reach_generate_via_answers(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    captured: dict[str, Answers] = {}

    def _capturing_generate(answers: Answers, pin, catalog=None, **kwargs) -> list[Path]:
        captured["answers"] = answers
        return []

    monkeypatch.setattr(cli_module, "generate", _capturing_generate)

    target_dir = tmp_path / "out"
    assert (
        main(
            [
                "init",
                "my-app",
                "--dir",
                str(target_dir),
                "--flow",
                "superpowers",
                "--with",
                "security-audit,design-stripe",
            ]
        )
        == 0
    )

    answers = captured["answers"]
    assert answers.project_name == "my-app"
    assert answers.target_dir == target_dir
    assert answers.development_loop == "superpowers"
    assert answers.skills_items == frozenset(
        {"superpowers", "security-audit", "frontend-design"}
    )
    assert answers.items("docs") == frozenset({"design-stripe"})


def test_build_answers_defaults() -> None:
    answers = build_answers(_init_args(), CATALOG)
    assert answers.project_name == "my-app"
    assert answers.target_dir == Path.cwd() / "my-app"
    assert answers.include_skills is True
    assert answers.include_docs is False
    assert answers.skills_items == frozenset({"mattpocock"})
    assert answers.items("docs") == frozenset()


def test_yes_flags_are_accepted_as_a_no_op(tmp_path: Path) -> None:
    plain = build_answers(
        build_parser().parse_args(["init", "my-app", "--dir", str(tmp_path / "out")]),
        CATALOG,
    )
    with_yes = build_answers(
        build_parser().parse_args(["init", "my-app", "--dir", str(tmp_path / "out"), "--yes"]),
        CATALOG,
    )
    with_short_y = build_answers(
        build_parser().parse_args(["init", "my-app", "--dir", str(tmp_path / "out"), "-y"]),
        CATALOG,
    )
    assert plain == with_yes == with_short_y


def test_init_parser_resolves_explicit_target_at_the_cli_boundary(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    args = build_parser().parse_args(["init", "my-app", "--dir", "."])

    assert isinstance(args.target_dir, Path)
    assert args.target_dir == tmp_path.resolve()


def test_parser_accepts_only_v1_init_flags() -> None:
    parser = build_parser()
    args = parser.parse_args(
        [
            "init",
            "my-app",
            "-y",
            "--dir",
            "x",
            "--flow",
            "superpowers",
            "--with",
            "security-audit,design-stripe",
        ]
    )
    assert args.command == "init"
    assert args.yes is True
    assert args.target_dir == Path("x").resolve()
    assert args.flow == "superpowers"
    assert args.with_items == "security-audit,design-stripe"

    subparsers_action = next(
        action
        for action in parser._actions
        if isinstance(getattr(action, "choices", None), dict) and "init" in action.choices
    )
    help_text = subparsers_action.choices["init"].format_help()
    for flag in ("--dir", "--flow", "--with", "--yes"):
        assert flag in help_text
    assert "no-op" in help_text.casefold()
    for removed in ("--categories", "--dev", "--security", "--quality", "--design", "--token-optimize", "--agents", "--development-loop"):
        assert removed not in help_text


def test_init_help_names_dot_as_an_explicit_dir_value(
    capsys: pytest.CaptureFixture[str],
) -> None:
    with pytest.raises(SystemExit) as excinfo:
        main(["init", "--help"])
    assert excinfo.value.code == 0
    help_text = " ".join(capsys.readouterr().out.split())
    assert "--dir ." in help_text
    assert "Engineering Flow" in help_text


@pytest.mark.parametrize(
    "removed_flag",
    [
        "--categories",
        "--dev",
        "--security",
        "--quality",
        "--design",
        "--token-optimize",
        "--agents",
        "--development-loop",
        "--skills",
        "--no-skills",
        "--mcp",
        "--no-mcp",
        "--docs",
        "--no-docs",
        "--no-handoff",
        "--no-agents",
    ],
)
@pytest.mark.parametrize("with_equals", [False, True])
def test_removed_selection_flags_exit_2_before_generation(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    removed_flag: str,
    with_equals: bool,
) -> None:
    def _unexpected_generate(*args: object, **kwargs: object) -> list[Path]:
        raise AssertionError("generate must not run for a removed selection flag")

    monkeypatch.setattr(cli_module, "generate", _unexpected_generate)
    arg = f"{removed_flag}=value" if with_equals else removed_flag

    assert main(["init", "my-app", arg]) == 2
    error = capsys.readouterr().err
    assert removed_flag in error
    assert "removed in dev-ready 1.0" in error
    assert "npx skills add MoofonLi/dev-ready --skill dev-ready" in error


@pytest.mark.parametrize(
    "removed_command",
    [
        ["check"],
        ["check", "."],
        ["check", "--json"],
        ["upgrade"],
        ["upgrade", "--dry-run"],
    ],
)
def test_removed_lifecycle_commands_exit_2_with_reinstall_guidance(
    removed_command: list[str],
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert main(removed_command) == 2
    error = capsys.readouterr().err
    assert removed_command[0] in error
    assert "removed in dev-ready 1.0" in error
    assert "npx skills add MoofonLi/dev-ready --skill dev-ready" in error


@pytest.mark.parametrize("flow", ["mattpocock", "superpowers", "addyosmani", "pstack"])
def test_selectable_flow_flag(
    flow: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    captured: list[Answers] = []
    monkeypatch.setattr(
        cli_module,
        "generate",
        lambda answers, *args, **kwargs: captured.append(answers) or [],
    )

    assert main(["init", "my-app", "--flow", flow]) == 0
    assert captured[0].development_loop == flow


@pytest.mark.parametrize(
    ("arguments", "expected"),
    [
        (("--flow", "spec-loop"), "renamed to 'mattpocock'"),
        (
            ("--flow", "nonesuch"),
            "unknown Engineering Flow id 'nonesuch'; valid ids: ['addyosmani', 'mattpocock', 'pstack', 'superpowers']",
        ),
    ],
)
def test_flow_selection_failures_are_mutually_distinguishable(
    arguments: tuple[str, str],
    expected: str,
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert main(["init", "my-app", *arguments]) == 2
    error = capsys.readouterr().err
    assert expected in error


@pytest.mark.parametrize(
    "bad_with",
    [
        "",
        "   ",
        "react-doctor,",
        ",react-doctor",
        "security-audit,,design-stripe",
        "all",
        "none",
        "mattpocock",
        "tdd",
        "project-orientation",
        "code-memory",
        "headroom",
        "webapp-testing",
        "bogus",
    ],
)
def test_with_flag_rejects_invalid_and_empty_ids_listing_valid_ids(
    bad_with: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["init", "my-app", "--with", bad_with]) == 2
    error = capsys.readouterr().err
    assert "security-audit" in error
    assert "react-doctor" in error
    assert "design-stripe" in error


def test_with_flag_selects_across_skills_and_docs() -> None:
    args = build_parser().parse_args(
        ["init", "my-app", "--with", "security-audit,frontend-design,design-stripe"]
    )
    answers = build_answers(args, CATALOG)

    assert answers.development_loop == "mattpocock"
    assert answers.skills_items == frozenset(
        {"mattpocock", "security-audit", "frontend-design"}
    )
    assert answers.items("docs") == frozenset({"design-stripe"})


@pytest.mark.parametrize(
    ("command", "patch_name", "error", "expected_exit_code"),
    [
        (
            ["init", "my-app"],
            "generate",
            TargetDirectoryError(
                "target directory my-app has colliding top-level entries: .claude."
            ),
            4,
        ),
        (
            ["init", "my-app"],
            "generate",
            VerificationError(
                "failed to create symlink at .claude/skills: "
                "[Errno 1] Operation not permitted. Run dev-ready inside WSL or enable "
                "Windows Developer Mode."
            ),
            5,
        ),
    ],
)
def test_cli_maps_symlink_and_collision_failures_without_a_new_exit_code(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    command: list[str],
    patch_name: str,
    error: Exception,
    expected_exit_code: int,
) -> None:
    def _raise(*args: object, **kwargs: object) -> object:
        raise error

    monkeypatch.setattr(cli_module, patch_name, _raise)

    assert main(command) == expected_exit_code
    assert "error:" in capsys.readouterr().err


def test_init_generates_into_a_non_ascii_folder_with_an_explicit_ascii_name(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import dev_ready.generate as generate_module
    from dev_ready.inspection import REQUIRED_UPSTREAM_PATHS

    def _fake_fetch(_pin: object, dest: Path) -> Path:
        dest.mkdir(parents=True)
        write_upstream_edit_targets(dest)
        for relative in REQUIRED_UPSTREAM_PATHS:
            path = dest / relative
            if relative in {"backend", "frontend"}:
                path.mkdir(exist_ok=True)
            elif relative == ".env":
                path.write_text('PROJECT_NAME="Full Stack FastAPI Project"\n', encoding="utf-8")
            elif relative == "compose.yml":
                path.write_text(
                    "services:\n"
                    "  adminer:\n"
                    "    labels:\n"
                    "      - traefik.http.routers.adminer-http.entrypoints=http\n"
                    "      - traefik.http.services.adminer.loadbalancer.server.port=8080\n"
                    "  backend:\n"
                    "    image: backend:latest\n"
                    "    labels:\n"
                    "      - traefik.http.routers.backend-http.entrypoints=http\n"
                    "      - traefik.http.services.backend.loadbalancer.server.port=8000\n",
                    encoding="utf-8",
                )
            elif not path.exists():
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("stub", encoding="utf-8")
        return dest

    monkeypatch.setattr(generate_module, "fetch_snapshot", _fake_fetch)
    project_folder = tmp_path / "測試devReady"

    assert main(["init", "demo-app", "--dir", str(project_folder)]) == 0

    assert [entry.name for entry in tmp_path.iterdir()] == ["測試devReady"]
    env = (project_folder / ".env").read_text(encoding="utf-8")
    assert 'PROJECT_NAME="demo-app"' in env.splitlines()
    assert (project_folder / ".agents" / "skills" / "deploy" / "SKILL.md").is_file()
