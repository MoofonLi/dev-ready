"""Download and safely extract a pinned upstream GitHub tarball (ADR-032)."""

from __future__ import annotations

import fnmatch
import http.client
import io
import shutil
import tarfile
import tempfile
import urllib.error
import urllib.request
from pathlib import Path, PurePosixPath

from dev_ready.errors import FetchError, TargetDirectoryError
from dev_ready.manifest import UpstreamPin

_DOWNLOAD_TIMEOUT_SECONDS = 60.0


def fetch_snapshot(pin: UpstreamPin, dest: Path) -> Path:
    """Download the tarball for `pin`, extract it beside `dest`, and rename it there.

    The extraction directory is created in `dest`'s parent so the final step is a
    same-filesystem rename, never a cross-filesystem copy. Uses standard-library
    HTTP and `tarfile` extraction (`filter="data"`),
    stripping the single top-level directory and filtering `pin.exclude` +
    `pin.prune` entries prior to extraction so dangling upstream symlinks do not
    trip `filter="data"`.
    """
    _validate_target_dir(dest)
    url = f"https://codeload.github.com/{pin.repo}/tar.gz/{pin.commit}"
    archive_bytes = _download_tarball(url)

    staging_dir = _make_extraction_dir(dest)
    try:
        _extract_tarball(
            archive_bytes,
            staging_dir,
            patterns=pin.exclude + pin.prune,
            source_url=url,
        )
        _finalize(staging_dir, dest)
    finally:
        shutil.rmtree(staging_dir, ignore_errors=True)

    return dest


def _make_extraction_dir(dest: Path) -> Path:
    try:
        return Path(tempfile.mkdtemp(prefix=f".{dest.name}.extract-", dir=dest.parent))
    except OSError as error:
        raise FetchError(
            f"failed to create an extraction directory beside {dest}: {error}"
        ) from error


def _download_tarball(url: str) -> bytes:
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "dev-ready-fetch"},
    )
    try:
        with urllib.request.urlopen(  # noqa: S310
            request, timeout=_DOWNLOAD_TIMEOUT_SECONDS
        ) as response:
            return response.read()
    except (
        urllib.error.HTTPError,
        urllib.error.URLError,
        http.client.HTTPException,
        TimeoutError,
        OSError,
    ) as error:
        raise FetchError(f"failed to download upstream tarball from {url}: {error}") from error


def _extract_tarball(
    archive_bytes: bytes,
    staging_dir: Path,
    *,
    patterns: tuple[str, ...],
    source_url: str,
) -> None:
    try:
        with tarfile.open(fileobj=io.BytesIO(archive_bytes), mode="r:gz") as tf:
            members = [
                member
                for member in tf.getmembers()
                if member.type not in (tarfile.XGLTYPE, tarfile.XHDTYPE)
            ]
            if not members:
                raise FetchError(
                    f"failed to extract upstream tarball from {source_url}: archive is empty"
                )
            top_dir = _single_top_dir(members, source_url=source_url)
            kept_members = _filter_and_strip_members(
                members, top_dir=top_dir, patterns=patterns, source_url=source_url
            )
            tf.extractall(staging_dir, members=kept_members, filter="data")
    except FetchError:
        raise
    except (tarfile.TarError, EOFError, OSError) as error:
        raise FetchError(
            f"failed to extract upstream tarball from {source_url}: {error}"
        ) from error


def _single_top_dir(members: list[tarfile.TarInfo], *, source_url: str) -> str:
    roots: set[str] = set()
    has_nested = False
    for member in members:
        raw = member.name.rstrip("/")
        if not raw or raw.startswith(("/", "\\")):
            raise FetchError(
                f"unsafe member path in tarball from {source_url}: {member.name!r}"
            )
        parts = PurePosixPath(raw).parts
        if any(part == ".." for part in parts):
            raise FetchError(
                f"unsafe traversal path in tarball from {source_url}: {member.name!r}"
            )
        roots.add(parts[0])
        if len(parts) > 1:
            has_nested = True
    if len(roots) != 1 or not has_nested:
        raise FetchError(
            f"tarball from {source_url} must contain a single top-level directory"
        )
    return next(iter(roots))


def _filter_and_strip_members(
    members: list[tarfile.TarInfo],
    *,
    top_dir: str,
    patterns: tuple[str, ...],
    source_url: str,
) -> list[tarfile.TarInfo]:
    kept: list[tarfile.TarInfo] = []
    prefix = f"{top_dir}/"
    for member in members:
        raw = member.name.rstrip("/")
        if raw == top_dir:
            continue
        if not raw.startswith(prefix):
            raise FetchError(
                f"unexpected member outside top directory in {source_url}: {member.name!r}"
            )
        rel = raw[len(prefix) :]
        if not rel or rel.startswith("/") or ".." in PurePosixPath(rel).parts:
            raise FetchError(
                f"unsafe member path in tarball from {source_url}: {member.name!r}"
            )
        if _matches_any(rel, patterns):
            continue
        if member.islnk() and member.linkname.startswith(prefix):
            stripped_link = member.linkname[len(prefix) :]
            if _matches_any(stripped_link, patterns):
                raise FetchError(
                    f"hardlink targets excluded path in {source_url}: {member.name!r}"
                )
            kept.append(member.replace(name=rel, linkname=stripped_link))
        else:
            kept.append(member.replace(name=rel))
    return kept


def _matches_any(rel: str, patterns: tuple[str, ...]) -> bool:
    return any(_matches_pattern(rel, pattern) for pattern in patterns)


def _matches_pattern(rel: str, pattern: str) -> bool:
    anchored = pattern.startswith("/")
    clean = pattern.lstrip("/")
    if clean.endswith("/**"):
        base = clean[:-3].rstrip("/")
        return rel == base or rel.startswith(f"{base}/")
    if rel == clean or rel.startswith(f"{clean}/"):
        return True
    if not anchored and "/" not in clean:
        name = PurePosixPath(rel).name
        if fnmatch.fnmatchcase(name, clean):
            return True
    return fnmatch.fnmatchcase(rel, clean)


def _validate_target_dir(dest: Path) -> None:
    if not dest.exists():
        return
    if not dest.is_dir():
        raise TargetDirectoryError(
            f"target {dest} exists and is not a directory — remove or rename it and retry."
        )
    if any(dest.iterdir()):
        raise TargetDirectoryError(
            f"target directory {dest} is not empty — remove or rename it and retry."
        )


def _finalize(staging_dir: Path, dest: Path) -> None:
    try:
        if dest.exists():
            dest.rmdir()
        staging_dir.rename(dest)
    except OSError as error:
        raise FetchError(
            f"failed to move extracted snapshot into {dest}: {error}"
        ) from error
