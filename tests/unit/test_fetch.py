"""Unit tests for dev_ready.fetch (no network; fixture tarballs built in memory/tmp_path)."""

from __future__ import annotations

import http.client
import io
import shutil
import tarfile
import tempfile
import urllib.error
from pathlib import Path

import pytest

import dev_ready.fetch.snapshot as snapshot_module
from dev_ready.errors import FetchError, TargetDirectoryError
from dev_ready.fetch import fetch_snapshot
from dev_ready.manifest import UpstreamPin

PIN = UpstreamPin(
    repo="fastapi/full-stack-fastapi-template",
    ref="master",
    commit="77e550a73bb49dd2967622c5ed11bf7a49603c93",
    license="MIT",
    exclude=(
        ".git",
        ".agents/skills/fastapi",
        ".agents/skills/sqlmodel",
        ".claude/skills/fastapi",
        ".claude/skills/sqlmodel",
    ),
)


@pytest.fixture(autouse=True)
def _isolated_tempdir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Force tempfile.mkdtemp() to land inside tmp_path so leak checks are deterministic."""
    temp_root = tmp_path / "_systmp"
    temp_root.mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(temp_root))
    return temp_root


def _build_tarball(
    entries: dict[str, bytes | str | tuple[str, str]],
    *,
    prefix: str = "full-stack-fastapi-template-77e550a73bb49dd2967622c5ed11bf7a49603c93",
) -> bytes:
    """Build a GitHub-shaped `.tar.gz` archive containing files, dirs, or symlinks."""
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tf:
        if prefix:
            top = tarfile.TarInfo(name=prefix)
            top.type = tarfile.DIRTYPE
            top.mode = 0o755
            tf.addfile(top)
        for rel, spec in entries.items():
            full_name = f"{prefix}/{rel}" if prefix else rel
            if isinstance(spec, tuple) and spec[0] == "symlink":
                info = tarfile.TarInfo(name=full_name)
                info.type = tarfile.SYMTYPE
                info.linkname = spec[1]
                tf.addfile(info)
            elif spec == "dir":
                info = tarfile.TarInfo(name=full_name)
                info.type = tarfile.DIRTYPE
                info.mode = 0o755
                tf.addfile(info)
            else:
                raw = spec.encode("utf-8") if isinstance(spec, str) else spec
                info = tarfile.TarInfo(name=full_name)
                info.size = len(raw)
                info.mode = 0o644
                tf.addfile(info, io.BytesIO(raw))
    return buf.getvalue()


class _FakeResponse:
    def __init__(self, payload: bytes) -> None:
        self._stream = io.BytesIO(payload)

    def __enter__(self) -> "_FakeResponse":
        return self

    def __exit__(self, *exc_info: object) -> bool:
        return False

    def read(self, size: int = -1) -> bytes:
        return self._stream.read(size)


def _patch_tarball_download(
    monkeypatch: pytest.MonkeyPatch,
    payload: bytes,
    recorded: dict[str, object] | None = None,
) -> None:
    def _fake_urlopen(request: object, timeout: float | None = None) -> _FakeResponse:
        if recorded is not None:
            url = getattr(request, "full_url", str(request))
            recorded["url"] = url
            recorded["timeout"] = timeout
        return _FakeResponse(payload)

    monkeypatch.setattr(snapshot_module.urllib.request, "urlopen", _fake_urlopen)


def test_fetch_downloads_pinned_tarball_and_strips_single_top_dir(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    payload = _build_tarball(
        {
            "README.md": "upstream root readme",
            "backend/README.md": "backend readme",
            "backend/main.py": "print('ok')\n",
            ".gitignore": ".venv/\n",
        }
    )
    recorded: dict[str, object] = {}
    _patch_tarball_download(monkeypatch, payload, recorded)
    monkeypatch.setattr(shutil, "which", lambda _name: None)
    dest = tmp_path / "snapshot"

    result = fetch_snapshot(PIN, dest)

    assert result == dest
    assert (
        recorded["url"]
        == f"https://codeload.github.com/{PIN.repo}/tar.gz/{PIN.commit}"
    )
    assert isinstance(recorded["timeout"], (int, float)) and recorded["timeout"] > 0
    assert (dest / "README.md").read_text(encoding="utf-8") == "upstream root readme"
    assert (dest / "backend" / "README.md").read_text(encoding="utf-8") == "backend readme"
    assert (dest / ".gitignore").read_text(encoding="utf-8") == ".venv/\n"


def test_fetch_applies_exclude_and_prune_before_extraction(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    payload = _build_tarball(
        {
            "README.md": "root readme to prune",
            "backend/README.md": "backend readme kept",
            "CONTRIBUTING.md": "prune me",
            "img/architecture.png": b"\x89PNG",
            ".github/workflows/test-backend.yml": "name: test\n",
            ".github/workflows/issue-manager.yml": "name: issue\n",
            ".claude/skills/fastapi": ("symlink", "../../.venv/lib/fastapi"),
            ".claude/skills/library-skills/SKILL.md": "prune upstream claude",
            ".agents/skills/fastapi": ("symlink", "../../.venv/lib/fastapi"),
            ".agents/skills/library-skills/SKILL.md": "keep agents skill",
            "hooks/post_gen_project.py": "dead hook",
            ".env": 'PROJECT_NAME="Full Stack FastAPI Project"\n',
        }
    )
    _patch_tarball_download(monkeypatch, payload)
    pin = UpstreamPin(
        repo=PIN.repo,
        ref=PIN.ref,
        commit=PIN.commit,
        license=PIN.license,
        exclude=(".git", ".agents/skills/fastapi", ".claude/skills/fastapi"),
        prune=(
            "/README.md",
            "CONTRIBUTING.md",
            "img/**",
            ".claude/**",
            ".github/workflows/issue-manager.yml",
            "hooks/**",
        ),
    )
    dest = tmp_path / "snapshot"

    fetch_snapshot(pin, dest)

    assert not (dest / "README.md").exists()
    assert (dest / "backend" / "README.md").read_text(encoding="utf-8") == "backend readme kept"
    assert not (dest / "CONTRIBUTING.md").exists()
    assert not (dest / "img").exists()
    assert not (dest / ".claude").exists()
    assert not (dest / "hooks").exists()
    assert not (dest / ".github" / "workflows" / "issue-manager.yml").exists()
    assert (dest / ".github" / "workflows" / "test-backend.yml").is_file()
    assert not (dest / ".agents" / "skills" / "fastapi").is_symlink()
    assert (dest / ".agents" / "skills" / "library-skills" / "SKILL.md").is_file()


@pytest.mark.parametrize(
    "bad_member",
    [
        "../outside.txt",
        "subdir/../../outside.txt",
        "/etc/passwd",
    ],
)
def test_fetch_rejects_path_traversal_members(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, _isolated_tempdir: Path, bad_member: str
) -> None:
    payload = _build_tarball(
        {bad_member: "pwned"},
        prefix="topdir",
    )
    _patch_tarball_download(monkeypatch, payload)
    dest = tmp_path / "snapshot"

    with pytest.raises(FetchError):
        fetch_snapshot(PIN, dest)

    assert not dest.exists()
    assert not (tmp_path / "outside.txt").exists()
    assert list(_isolated_tempdir.iterdir()) == []


def test_fetch_rejects_symlink_escaping_destination(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, _isolated_tempdir: Path
) -> None:
    payload = _build_tarball(
        {"escape": ("symlink", "/etc/passwd")},
        prefix="topdir",
    )
    _patch_tarball_download(monkeypatch, payload)
    bare_pin = UpstreamPin(
        repo=PIN.repo, ref=PIN.ref, commit=PIN.commit, license=PIN.license
    )
    dest = tmp_path / "snapshot"

    with pytest.raises(FetchError):
        fetch_snapshot(bare_pin, dest)

    assert not dest.exists()
    assert list(_isolated_tempdir.iterdir()) == []


def test_fetch_rejects_archive_without_single_top_level_directory(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, _isolated_tempdir: Path
) -> None:
    payload = _build_tarball({"file.txt": "bare root"}, prefix="")
    _patch_tarball_download(monkeypatch, payload)
    dest = tmp_path / "snapshot"

    with pytest.raises(FetchError):
        fetch_snapshot(PIN, dest)

    assert not dest.exists()
    assert list(_isolated_tempdir.iterdir()) == []


def test_fetch_rejects_multiple_top_level_entries(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, _isolated_tempdir: Path
) -> None:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tf:
        for name in ("dir-a/a.txt", "dir-b/b.txt"):
            info = tarfile.TarInfo(name=name)
            info.size = 2
            tf.addfile(info, io.BytesIO(b"hi"))
    _patch_tarball_download(monkeypatch, buf.getvalue())
    dest = tmp_path / "snapshot"

    with pytest.raises(FetchError):
        fetch_snapshot(PIN, dest)

    assert not dest.exists()
    assert list(_isolated_tempdir.iterdir()) == []


@pytest.mark.parametrize(
    "raised",
    [
        urllib.error.HTTPError("https://example.invalid", 404, "Not Found", None, None),
        urllib.error.URLError("offline"),
        OSError("connection reset"),
    ],
)
def test_network_failure_raises_fetch_error_naming_url_and_leaves_dest_untouched(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    _isolated_tempdir: Path,
    raised: Exception,
) -> None:
    def _fail(*args: object, **kwargs: object) -> object:
        raise raised

    monkeypatch.setattr(snapshot_module.urllib.request, "urlopen", _fail)
    dest = tmp_path / "snapshot"

    with pytest.raises(FetchError) as excinfo:
        fetch_snapshot(PIN, dest)

    expected_url = f"https://codeload.github.com/{PIN.repo}/tar.gz/{PIN.commit}"
    assert expected_url in str(excinfo.value)
    assert not dest.exists()
    assert list(_isolated_tempdir.iterdir()) == []


def test_corrupt_tarball_raises_fetch_error_naming_url(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, _isolated_tempdir: Path
) -> None:
    _patch_tarball_download(monkeypatch, b"not a valid gzip archive")
    dest = tmp_path / "snapshot"

    with pytest.raises(FetchError) as excinfo:
        fetch_snapshot(PIN, dest)

    expected_url = f"https://codeload.github.com/{PIN.repo}/tar.gz/{PIN.commit}"
    assert expected_url in str(excinfo.value)
    assert not dest.exists()
    assert list(_isolated_tempdir.iterdir()) == []


def test_success_leaves_no_leaked_temp_dirs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, _isolated_tempdir: Path
) -> None:
    _patch_tarball_download(monkeypatch, _build_tarball({"README.md": "ok"}))

    fetch_snapshot(PIN, tmp_path / "snapshot")

    assert list(_isolated_tempdir.iterdir()) == []


def test_rejects_dest_that_is_a_file(tmp_path: Path) -> None:
    dest = tmp_path / "snapshot"
    dest.write_text("i am a file", encoding="utf-8")

    with pytest.raises(TargetDirectoryError):
        fetch_snapshot(PIN, dest)

    assert dest.read_text(encoding="utf-8") == "i am a file"


def test_rejects_non_empty_dest_dir(tmp_path: Path) -> None:
    dest = tmp_path / "snapshot"
    dest.mkdir()
    (dest / "existing.txt").write_text("keep me", encoding="utf-8")

    with pytest.raises(TargetDirectoryError):
        fetch_snapshot(PIN, dest)

    assert (dest / "existing.txt").read_text(encoding="utf-8") == "keep me"


def test_finalize_failure_maps_to_fetch_error_and_cleans_temp(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, _isolated_tempdir: Path
) -> None:
    _patch_tarball_download(monkeypatch, _build_tarball({"README.md": "ok"}))
    parent = tmp_path / "parent"
    parent.mkdir()
    dest = parent / "snapshot"
    original_rename = Path.rename

    def _failing_rename(self: Path, target: Path) -> Path:
        if Path(target) == dest:
            raise OSError("rename chaos")
        return original_rename(self, target)

    monkeypatch.setattr(Path, "rename", _failing_rename)

    with pytest.raises(FetchError):
        fetch_snapshot(PIN, dest)

    assert not dest.exists()
    assert list(parent.iterdir()) == []
    assert list(_isolated_tempdir.iterdir()) == []


def test_extraction_happens_beside_dest_not_in_system_temp(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, _isolated_tempdir: Path
) -> None:
    """The final move must be a same-filesystem rename, never a cross-device copy."""
    _patch_tarball_download(monkeypatch, _build_tarball({"README.md": "ok"}))
    parent = tmp_path / "parent"
    parent.mkdir()
    dest = parent / "snapshot"
    renamed_from: list[Path] = []
    original_rename = Path.rename

    def _recording_rename(self: Path, target: Path) -> Path:
        if Path(target) == dest:
            renamed_from.append(self)
        return original_rename(self, target)

    monkeypatch.setattr(Path, "rename", _recording_rename)

    fetch_snapshot(PIN, dest)

    assert [path.parent for path in renamed_from] == [parent]
    assert (dest / "README.md").read_text() == "ok"
    assert sorted(entry.name for entry in parent.iterdir()) == ["snapshot"]
    assert list(_isolated_tempdir.iterdir()) == []


def test_a_download_cut_off_mid_transfer_is_a_fetch_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    class _CutOff(_FakeResponse):
        def read(self, size: int = -1) -> bytes:
            raise http.client.IncompleteRead(b"partial", 57706)

    monkeypatch.setattr(
        snapshot_module.urllib.request, "urlopen", lambda *_a, **_k: _CutOff(b"")
    )

    with pytest.raises(FetchError, match="failed to download upstream tarball"):
        fetch_snapshot(PIN, tmp_path / "snapshot")
