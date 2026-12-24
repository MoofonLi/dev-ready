"""CLI entry point. Wiring only — no generation logic lives here.

Responsibilities (see docs/architecture.md, Module Boundary):
- argument parsing and command dispatch (docs/cli-spec.md)
- mapping typed exceptions to exit codes and messages
"""

import argparse
import shutil
import sys
import threading
from pathlib import Path
from typing import TextIO

from dev_ready import __version__
from dev_ready.errors import DevReadyError, InvalidArgumentsError
from dev_ready.generate import (
    CleanupWarningEvent,
    GenerationEvent,
    GenerationStage,
    ProgressEvent,
    ProgressStatus,
    generate,
    preflight_generation,
)
from dev_ready.intent import Answers, ProjectSelection, validate_project_name
from dev_ready.manifest import CATALOG_COMPONENTS, ComponentCatalog, load_default_manifest
from dev_ready.presentation import detect_presentation_style
from dev_ready.report import render_report

_STAGE_POSITION = {
    GenerationStage.FETCH: 1,
    GenerationStage.OVERLAY: 2,
    GenerationStage.VERIFY: 3,
    GenerationStage.FINALIZE: 4,
}

_REMOVED_SELECTION_FLAGS = frozenset(
    {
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
    }
)
_RETIRED_FLOW_ALIAS = "spec-loop"


def _resolved_path(value: str) -> Path:
    """Resolve a CLI path without requiring the destination to exist."""
    return Path(value).resolve()


class ProgressRenderer:
    """Render generation progress at the terminal boundary."""

    _FRAMES = ("⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏")

    def __init__(
        self,
        stream: TextIO,
        *,
        is_tty: bool | None = None,
        spinner_interval: float = 0.08,
        columns: int | None = None,
    ) -> None:
        self._stream = stream
        self._is_tty = stream.isatty() if is_tty is None else is_tty
        self._spinner_interval = spinner_interval
        self._columns = columns
        self._closed = False
        self._write_lock = threading.Lock()
        self._spinner_stop: threading.Event | None = None
        self._spinner_thread: threading.Thread | None = None
        self._rendered_width = 0

    def __call__(self, event: GenerationEvent) -> None:
        if self._closed:
            return
        if isinstance(event, CleanupWarningEvent):
            self._stop_spinner()
            self._write(f"warning: failed to remove temp directory {event.path}\n")
            return
        position = _STAGE_POSITION[event.stage]
        description = self._description(event)
        if event.status is ProgressStatus.STARTED:
            text = f"[{position}/4] {description}…"
            if self._is_tty:
                self._start_spinner(text)
            else:
                self._write(f"{text}\n")
            return
        self._stop_spinner()
        outcome = "done" if event.status is ProgressStatus.COMPLETED else "failed"
        elapsed = max(0.0, event.elapsed_seconds or 0.0)
        self._write(f"[{position}/4] {description} {outcome} ({elapsed:.2f}s)\n")

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        self._stop_spinner()

    def _fit_spinner_frame(self, glyph: str, text: str) -> str:
        width = (
            shutil.get_terminal_size(fallback=(80, 24)).columns
            if self._columns is None
            else self._columns
        )
        max_chars = max(0, width - 1)
        if max_chars == 0:
            return ""
        if max_chars == 1:
            return glyph
        max_text = max_chars - 2
        rendered = text if len(text) <= max_text else text[: max_text - 1] + "…"
        return f"{glyph} {rendered}"

    def _start_spinner(self, text: str) -> None:
        self._stop_spinner()
        stop = threading.Event()
        self._spinner_stop = stop
        first_frame = self._fit_spinner_frame(self._FRAMES[0], text)
        self._rendered_width = len(first_frame)
        if first_frame:
            self._write(f"\r{first_frame}")

        def _animate() -> None:
            frame_index = 1
            while not stop.wait(self._spinner_interval):
                frame = self._fit_spinner_frame(self._FRAMES[frame_index], text)
                if frame:
                    self._write(f"\r{frame}")
                frame_index = (frame_index + 1) % len(self._FRAMES)

        thread = threading.Thread(target=_animate, name="dev-ready-progress", daemon=True)
        self._spinner_thread = thread
        thread.start()

    def _stop_spinner(self) -> None:
        stop = self._spinner_stop
        thread = self._spinner_thread
        rendered_width = self._rendered_width
        self._spinner_stop = None
        self._spinner_thread = None
        self._rendered_width = 0
        if stop is None:
            return
        stop.set()
        if thread is not None:
            thread.join(timeout=0.2)
        if rendered_width:
            self._write(f"\r{' ' * rendered_width}\r")

    def _description(self, event: ProgressEvent) -> str:
        if event.stage is GenerationStage.FETCH:
            if event.status is ProgressStatus.STARTED:
                return f"Fetching base template (commit {event.commit})"
            return "Fetching base template"
        return {
            GenerationStage.OVERLAY: "Applying dev-ready overlay",
            GenerationStage.VERIFY: "Verifying generated project",
            GenerationStage.FINALIZE: "Finalizing project",
        }[event.stage]

    def _write(self, text: str) -> None:
        try:
            with self._write_lock:
                self._stream.write(text)
                self._stream.flush()
        except Exception:
            # Rendering is observational and must not affect generation.
            pass


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="dev-ready",
        description="Scaffold AI-development-ready FastAPI projects.",
    )
    parser.add_argument(
        "--version", action="version", version=f"dev-ready {__version__}"
    )
    subparsers = parser.add_subparsers(dest="command")

    init_parser = subparsers.add_parser("init", help="Generate a new project")
    init_parser.add_argument(
        "project_name", nargs="?", help="Name of the project to generate"
    )
    init_parser.add_argument(
        "--dir",
        dest="target_dir",
        type=_resolved_path,
        default=None,
        help="Target directory (default: ./PROJECT_NAME; use --dir . for current directory)",
    )
    init_parser.add_argument(
        "--flow",
        dest="flow",
        metavar="ID",
        default=None,
        help="Mandatory Engineering Flow id (defaults to the manifest Default Set).",
    )
    init_parser.add_argument(
        "--with",
        dest="with_items",
        metavar="IDS",
        default=None,
        help="Comma-separated optional catalog item ids.",
    )
    init_parser.add_argument(
        "-y",
        "--yes",
        action="store_true",
        help="Accepted as a no-op for compatibility; init is non-interactive.",
    )
    return parser


def _resolve_target(args: argparse.Namespace) -> tuple[str, Path]:
    project_name: str | None = args.project_name
    target_dir: Path | None = args.target_dir
    if project_name is None:
        if target_dir is None:
            raise InvalidArgumentsError(
                "project name is required (pass PROJECT_NAME or --dir PATH)"
            )
        if not target_dir.is_dir():
            raise InvalidArgumentsError(
                f"project name is required when --dir does not name an existing "
                f"directory ({target_dir})"
            )
        project_name = target_dir.name
        validate_project_name(project_name)
        return project_name, target_dir
    validate_project_name(project_name)
    resolved_dir = target_dir if target_dir is not None else Path.cwd() / project_name
    return project_name, resolved_dir


def _resolve_flow(raw_flow: str | None, catalog: ComponentCatalog) -> str:
    if raw_flow is None:
        default_flow = catalog.default_development_loop
        if not default_flow:
            raise InvalidArgumentsError("catalog does not declare a Default Set")
        return default_flow
    if raw_flow == _RETIRED_FLOW_ALIAS:
        raise InvalidArgumentsError(
            "Engineering Flow id 'spec-loop' was renamed to 'mattpocock'"
        )
    valid = catalog.development_loop_ids
    if raw_flow not in valid:
        raise InvalidArgumentsError(
            f"unknown Engineering Flow id {raw_flow!r}; valid ids: {sorted(valid)!r}"
        )
    return raw_flow


def _resolve_with_items(
    raw_with: str | None,
    catalog: ComponentCatalog,
) -> dict[str, frozenset[str]]:
    by_component: dict[str, set[str]] = {comp: set() for comp in CATALOG_COMPONENTS}
    if raw_with is None:
        return {comp: frozenset() for comp in CATALOG_COMPONENTS}

    optional_component = {
        item.id: component
        for component in CATALOG_COMPONENTS
        for item in catalog.get(component, ())
        if item.kind != "development-loop"
    }
    valid_ids = sorted(optional_component)
    tokens = [part.strip() for part in raw_with.split(",")]
    if any(not token for token in tokens):
        raise InvalidArgumentsError(
            f"empty item id in --with; valid ids: {valid_ids!r}"
        )
    unknown = sorted(set(tokens) - set(optional_component))
    if unknown:
        raise InvalidArgumentsError(
            f"unknown --with item ids: {unknown!r}; valid ids: {valid_ids!r}"
        )
    for token in tokens:
        by_component[optional_component[token]].add(token)
    return {comp: frozenset(ids) for comp, ids in by_component.items()}


def build_answers(args: argparse.Namespace, catalog: ComponentCatalog) -> Answers:
    """Turn parsed CLI flags into validated generation Answers."""
    project_name, target_dir = _resolve_target(args)
    raw_flow = getattr(args, "flow", None)
    raw_with = getattr(args, "with_items", None)

    if raw_flow is None and raw_with is None:
        selection = ProjectSelection.default_set(catalog)
    else:
        flow = _resolve_flow(raw_flow, catalog)
        selected = _resolve_with_items(raw_with, catalog)
        selection = ProjectSelection.from_items(
            catalog,
            skills=selected["skills"] | frozenset({flow}),
            docs_items=selected["docs"],
        )

    return Answers(
        project_name=project_name,
        target_dir=target_dir,
        selection=selection,
    )


def _run_init(args: argparse.Namespace) -> int:
    manifest = load_default_manifest()
    pin = manifest.upstream["base_template"]
    presentation_style = detect_presentation_style(sys.stdout)
    answers = build_answers(args, manifest.components)

    preflight_generation(answers, manifest.components)

    progress = ProgressRenderer(sys.stderr)
    try:
        written = generate(
            answers,
            pin,
            manifest.components,
            vendored=manifest.vendored,
            progress=progress,
        )
    finally:
        progress.close()
    print(
        render_report(
            answers,
            pin,
            written,
            manifest.components,
            style=presentation_style,
        )
    )
    return 0


def _reject_removed_commands(argv: list[str]) -> None:
    if argv and argv[0] in {"check", "upgrade"}:
        cmd = argv[0]
        raise InvalidArgumentsError(
            f"'{cmd}' was removed in dev-ready 1.0; reinstall the skill with: "
            "npx skills add MoofonLi/dev-ready --skill dev-ready"
        )


def _reject_removed_selection_flags(argv: list[str]) -> None:
    for argument in argv:
        if argument == "--":
            break
        flag = argument.partition("=")[0]
        if flag in _REMOVED_SELECTION_FLAGS:
            raise InvalidArgumentsError(
                f"{flag} was removed in dev-ready 1.0; reinstall the skill with: "
                "npx skills add MoofonLi/dev-ready --skill dev-ready"
            )


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    resolved_argv = sys.argv[1:] if argv is None else argv
    try:
        _reject_removed_commands(resolved_argv)
        _reject_removed_selection_flags(resolved_argv)
        args = parser.parse_args(resolved_argv)
        if args.command is None:
            parser.print_help()
            return 0
        if args.command == "init":
            return _run_init(args)
        raise InvalidArgumentsError(f"unknown command: {args.command}")
    except DevReadyError as error:
        print(f"error: {error}", file=sys.stderr)
        return error.exit_code
