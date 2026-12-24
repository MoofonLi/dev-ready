"""Orchestrate fetch, overlay, verification, and destination-aware finalization.

Only `cli` (or this module, which only `cli` calls) sequences `fetch`,
`overlay`, and `verify` — see docs/architecture.md, Dependency Rules.
"""

import json
import os
import re
import shutil
import tempfile
import time
from collections.abc import Callable, Collection
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import TypeVar

from dev_ready.errors import TargetDirectoryError, VerificationError
from dev_ready.fetch import fetch_snapshot
from dev_ready.inspection import AGENT_SKILL_LINKS, REQUIRED_UPSTREAM_PATHS
from dev_ready.intent import Answers
from dev_ready.manifest import ComponentCatalog, UpstreamPin, VendoredPin
from dev_ready.overlay import apply_overlay, build_overlay_content
from dev_ready.verify import verify_project

__all__ = [
    "CleanupWarningEvent",
    "DestinationState",
    "GenerationStage",
    "GenerationEvent",
    "ProgressEvent",
    "ProgressStatus",
    "generate",
    "preflight_generation",
]


class GenerationStage(str, Enum):
    """Stable identities for the four observable generation stages."""

    FETCH = "fetch"
    OVERLAY = "overlay"
    VERIFY = "verify"
    FINALIZE = "finalize"


class ProgressStatus(str, Enum):
    """Lifecycle state of a generation stage."""

    STARTED = "started"
    COMPLETED = "completed"
    FAILED = "failed"


class DestinationKind(str, Enum):
    """State of the destination before staging begins."""

    ABSENT = "absent"
    EMPTY = "empty"
    OCCUPIED = "occupied"


@dataclass(frozen=True, slots=True)
class DestinationState:
    """The destination as initially observed, carried through recovery."""

    kind: DestinationKind
    existing_names: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class ProgressEvent:
    """Typed observational event emitted by :func:`generate`."""

    stage: GenerationStage
    status: ProgressStatus
    elapsed_seconds: float | None = None
    commit: str | None = None


@dataclass(frozen=True, slots=True)
class CleanupWarningEvent:
    """Non-stage warning emitted when temporary staging cannot be removed."""

    path: Path


GenerationEvent = ProgressEvent | CleanupWarningEvent
ProgressCallback = Callable[[GenerationEvent], None]
_Result = TypeVar("_Result")


def preflight_generation(
    answers: Answers, catalog: ComponentCatalog
) -> DestinationState:
    """Fail early for destination collisions known before upstream fetch.

    This projection is deliberately incomplete. Finalize always compares the
    fully assembled staging tree and remains authoritative.
    """
    destination = _classify_destination(answers.target_dir)
    if destination.kind is not DestinationKind.OCCUPIED:
        return destination

    overlay_names = {
        Path(relative).parts[0]
        for relative in (
            *build_overlay_content(answers, catalog),
            ".dev-ready.json",
            *(link.as_posix() for link in AGENT_SKILL_LINKS),
        )
    }
    known_upstream_names = {
        Path(relative).parts[0] for relative in REQUIRED_UPSTREAM_PATHS
    }
    collisions = _colliding_names(
        overlay_names | known_upstream_names,
        destination.existing_names,
        probe_directory=answers.target_dir.parent,
    )
    _raise_for_collisions(answers.target_dir, collisions)
    return destination


def generate(
    answers: Answers,
    pin: UpstreamPin,
    catalog: ComponentCatalog,
    vendored: Collection[VendoredPin],
    progress: ProgressCallback | None = None,
    *,
    clock: Callable[[], float] = time.monotonic,
) -> list[Path]:
    """Fetch the pinned upstream snapshot, apply the overlay, verify the
    result, then move the fully assembled project into `answers.target_dir`
    as the last step.

    Everything is assembled in staging first. An absent or empty destination
    commits with one atomic rename and is unchanged on failure. An occupied
    destination commits with atomic top-level renames and best-effort
    restoration: pre-existing entries are never moved or removed, while any
    generated entries that cannot be restored are reported by name.
    """
    destination = _classify_destination(answers.target_dir)

    staging_root = _create_staging_root(answers.target_dir)
    try:
        project_staging = staging_root / "project"
        _run_stage(
            GenerationStage.FETCH,
            progress,
            clock,
            lambda: _fetch_and_clean(pin, project_staging, answers),
            commit=pin.commit,
        )
        written = _run_stage(
            GenerationStage.OVERLAY,
            progress,
            clock,
            lambda: apply_overlay(
                answers, project_staging, catalog, pin, vendored=vendored
            ),
        )
        _run_stage(
            GenerationStage.VERIFY,
            progress,
            clock,
            lambda: verify_project(
                project_staging,
                answers,
                catalog,
                vendored=vendored,
            ),
        )
        _run_stage(
            GenerationStage.FINALIZE,
            progress,
            clock,
            lambda: _finalize_project(
                project_staging,
                answers.target_dir,
                destination=destination,
            ),
        )

    finally:
        shutil.rmtree(staging_root, ignore_errors=True)
        if staging_root.exists():
            _emit_event(progress, CleanupWarningEvent(staging_root))

    return written


def _run_stage(
    stage: GenerationStage,
    progress: ProgressCallback | None,
    clock: Callable[[], float],
    operation: Callable[[], _Result],
    *,
    commit: str | None = None,
) -> _Result:
    started_at = clock()
    _emit_event(
        progress,
        ProgressEvent(stage=stage, status=ProgressStatus.STARTED, commit=commit),
    )
    try:
        result = operation()
    except BaseException:
        _emit_event(
            progress,
            ProgressEvent(
                stage=stage,
                status=ProgressStatus.FAILED,
                elapsed_seconds=max(0.0, clock() - started_at),
                commit=commit,
            ),
        )
        raise
    _emit_event(
        progress,
        ProgressEvent(
            stage=stage,
            status=ProgressStatus.COMPLETED,
            elapsed_seconds=max(0.0, clock() - started_at),
            commit=commit,
        ),
    )
    return result


def _emit_event(progress: ProgressCallback | None, event: GenerationEvent) -> None:
    if progress is None:
        return
    try:
        progress(event)
    except Exception:
        # Progress is observational and must never affect generation.
        pass


def _fetch_and_clean(pin: UpstreamPin, project_staging: Path, answers: Answers) -> None:
    fetch_snapshot(pin, project_staging)
    _rewrite_project_name(project_staging, answers.project_name)
    _rewrite_compose_identity(project_staging, answers.project_name)


def _rewrite_compose_markers(
    compose_path: Path, replacements: tuple[tuple[str, str], ...]
) -> None:
    """Apply exact marker replacements, failing loudly if upstream drifted."""
    try:
        content = compose_path.read_bytes().decode("utf-8")
    except (OSError, UnicodeDecodeError) as error:
        raise VerificationError(
            f"generated project is missing a readable {compose_path.name} file: {error}"
        ) from error

    missing = [old for old, _ in replacements if old not in content]
    if missing:
        joined = ", ".join(missing)
        raise VerificationError(
            f"generated {compose_path.name} is missing expected identity marker(s): {joined} — "
            "upstream may have renamed or dropped them. File an issue against dev-ready or "
            "check the upstream pin."
        )

    for old, new in replacements:
        content = content.replace(old, new)
    compose_path.write_bytes(content.encode("utf-8"))


def _rewrite_compose_identity(project_staging: Path, project_name: str) -> None:
    """Scope host-shared backend image and Traefik keys to the normalized Project Name."""
    # Replace '.' with '-' so names permitted by validate_project_name stay single Traefik keys.
    compose_prefix = re.sub(r"[^a-z0-9_-]", "-", project_name.lower())
    _rewrite_compose_markers(
        project_staging / "compose.yml",
        (
            ("image: backend:latest", f"image: {compose_prefix}-backend:latest"),
            (
                "traefik.http.routers.backend-http.",
                f"traefik.http.routers.{compose_prefix}-backend-http.",
            ),
            (
                "traefik.http.routers.adminer-http.",
                f"traefik.http.routers.{compose_prefix}-adminer-http.",
            ),
            ("traefik.http.services.backend.", f"traefik.http.services.{compose_prefix}-backend."),
            ("traefik.http.services.adminer.", f"traefik.http.services.{compose_prefix}-adminer."),
        ),
    )
    deploy_compose = project_staging / "compose.deploy.yml"
    if deploy_compose.exists():
        _rewrite_compose_markers(
            deploy_compose,
            (
                (
                    "traefik.http.routers.backend-https.",
                    f"traefik.http.routers.{compose_prefix}-backend-https.",
                ),
                (
                    "traefik.http.routers.adminer-https.",
                    f"traefik.http.routers.{compose_prefix}-adminer-https.",
                ),
            ),
        )


def _rewrite_project_name(project_staging: Path, project_name: str) -> None:
    """Set `PROJECT_NAME` in upstream `.env`, keeping every other byte identical."""
    env_path = project_staging / ".env"
    try:
        original = env_path.read_bytes().decode("utf-8")
    except (OSError, UnicodeDecodeError) as error:
        raise VerificationError(
            f"generated project is missing a readable .env file: {error}"
        ) from error

    encoded_name = json.dumps(project_name)
    rewritten_lines: list[str] = []
    replaced = False
    for line in original.splitlines(keepends=True):
        if line.startswith("PROJECT_NAME="):
            body = line.rstrip("\r\n")
            ending = line[len(body) :]
            rewritten_lines.append(f"PROJECT_NAME={encoded_name}{ending}")
            replaced = True
        else:
            rewritten_lines.append(line)

    if not replaced:
        raise VerificationError(
            "generated .env has no PROJECT_NAME= entry — upstream may have renamed or "
            "dropped it. File an issue against dev-ready or check the upstream pin."
        )

    env_path.write_bytes("".join(rewritten_lines).encode("utf-8"))


def _finalize_project(
    project_staging: Path,
    target_dir: Path,
    *,
    destination: DestinationState,
) -> None:
    _prune_empty_dirs(project_staging)
    _finalize(
        project_staging,
        target_dir,
        destination=destination,
    )


def _classify_destination(target_dir: Path) -> DestinationState:
    if not target_dir.exists():
        return DestinationState(DestinationKind.ABSENT)
    if not target_dir.is_dir():
        raise TargetDirectoryError(
            f"target {target_dir} exists and is not a directory — remove or rename it and retry."
        )
    existing_names = tuple(sorted(entry.name for entry in target_dir.iterdir()))
    if existing_names:
        return DestinationState(DestinationKind.OCCUPIED, existing_names)
    return DestinationState(DestinationKind.EMPTY)


def _create_staging_root(target_dir: Path) -> Path:
    try:
        return Path(
            tempfile.mkdtemp(
                prefix=f".{target_dir.name}.dev-ready-",
                dir=target_dir.parent,
            )
        )
    except OSError as error:
        raise TargetDirectoryError(
            f"failed to create staging beside {target_dir}: {error}"
        ) from error


def _finalize(
    staging_dir: Path, target_dir: Path, *, destination: DestinationState
) -> tuple[str, ...]:
    if destination.kind is DestinationKind.OCCUPIED:
        return _finalize_occupied(staging_dir, target_dir)

    removed_empty_target = False
    try:
        if target_dir.exists():
            if destination.kind is not DestinationKind.EMPTY:
                raise TargetDirectoryError(
                    f"target {target_dir} appeared during generation; refusing to overwrite it."
                )
            if not target_dir.is_dir() or any(target_dir.iterdir()):
                raise TargetDirectoryError(
                    f"target {target_dir} changed during generation; refusing to finalize."
                )
            target_dir.rmdir()
            removed_empty_target = True
        elif destination.kind is DestinationKind.EMPTY:
            raise TargetDirectoryError(
                f"target {target_dir} changed during generation; refusing to finalize."
            )
        staging_dir.rename(target_dir)
    except TargetDirectoryError:
        raise
    except OSError as error:
        if removed_empty_target and not target_dir.exists():
            try:
                target_dir.mkdir()
            except OSError as restore_error:
                raise TargetDirectoryError(
                    f"failed to write generated project into {target_dir}: {error}; "
                    f"also failed to restore the original empty target: {restore_error}"
                ) from error
        raise TargetDirectoryError(
            f"failed to write generated project into {target_dir}: {error}"
        ) from error
    return ()


def _finalize_occupied(staging_dir: Path, target_dir: Path) -> tuple[str, ...]:
    if not target_dir.is_dir():
        raise TargetDirectoryError(
            f"target {target_dir} changed during generation; refusing to finalize."
        )

    staging_entries = tuple(sorted(staging_dir.iterdir(), key=lambda path: path.name))
    target_names = tuple(entry.name for entry in target_dir.iterdir())
    collisions = _colliding_names(
        (entry.name for entry in staging_entries),
        target_names,
        probe_directory=staging_dir,
    )
    _raise_for_collisions(target_dir, collisions)

    moved: list[Path] = []
    try:
        for entry in staging_entries:
            entry.rename(target_dir / entry.name)
            moved.append(entry)
    except OSError as error:
        unrestored = _restore_moved_entries(moved, staging_dir, target_dir)
        if unrestored:
            joined = ", ".join(unrestored)
            raise TargetDirectoryError(
                f"failed to write generated project into {target_dir}: {error}; "
                f"also failed to restore generated entries still in the target: {joined}. "
                "Manual recovery may be required."
            ) from error
        raise TargetDirectoryError(
            f"failed to write generated project into {target_dir}: {error}"
        ) from error
    return tuple(entry.name for entry in staging_entries)


def _restore_moved_entries(
    moved: Collection[Path], staging_dir: Path, target_dir: Path
) -> tuple[str, ...]:
    unrestored: list[str] = []
    for staged_entry in reversed(tuple(moved)):
        target_entry = target_dir / staged_entry.name
        try:
            target_entry.rename(staging_dir / staged_entry.name)
        except OSError:
            if target_entry.exists() or target_entry.is_symlink():
                unrestored.append(staged_entry.name)
    return tuple(sorted(unrestored))


def _colliding_names(
    staged_names: Collection[str],
    target_names: Collection[str],
    *,
    probe_directory: Path,
) -> tuple[str, ...]:
    staged_names = set(staged_names)
    existing_names = set(target_names)
    exact = staged_names & existing_names
    folded_staged = {name.casefold() for name in staged_names}
    folded_existing = {name.casefold() for name in existing_names}
    folded_collisions = folded_staged & folded_existing
    if not folded_collisions:
        return ()
    if folded_collisions == {name.casefold() for name in exact}:
        return tuple(sorted(exact))
    if _filesystem_is_case_sensitive(probe_directory):
        return tuple(sorted(exact))
    return tuple(
        sorted(name for name in existing_names if name.casefold() in folded_staged)
    )


def _raise_for_collisions(target_dir: Path, collisions: Collection[str]) -> None:
    if not collisions:
        return
    joined = ", ".join(collisions)
    raise TargetDirectoryError(
        f"target directory {target_dir} has colliding top-level entries: {joined}. "
        "Move them aside and merge them back after generation."
    )


def _filesystem_is_case_sensitive(directory: Path) -> bool:
    try:
        with tempfile.NamedTemporaryFile(prefix=".dev-ready-case-", dir=directory) as probe:
            probe_path = Path(probe.name)
            alternate = probe_path.with_name(probe_path.name.swapcase())
            return not alternate.exists()
    except OSError as error:
        raise TargetDirectoryError(
            f"failed to probe filesystem case sensitivity beside {directory}: {error}"
        ) from error


def _prune_empty_dirs(root: Path) -> None:
    """Recursively remove empty directories from bottom to top."""
    for dirpath, _, _ in os.walk(root, topdown=False):
        path = Path(dirpath)
        if path == root or path.is_symlink():
            continue
        if not any(path.iterdir()):
            try:
                path.rmdir()
            except OSError:
                pass
