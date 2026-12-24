"""Make one side's copy: new names, ports, and history, its own environment and engine."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
from collections.abc import Callable
from pathlib import Path
from typing import Any

from engine import (
    BROWSER_IMAGE,
    SIDES,
    Engine,
    Ledger,
    make_folder,
    sandbox_file,
    session_env,
)
from sites import SITES, Site

ORIGINALS = Path("~/dev-ready-bench/runs").expanduser()
REBUILT = (".venv", "node_modules", "frontend/node_modules", ".scratch")
CACHES = {"__pycache__", ".ruff_cache", ".mypy_cache", ".pytest_cache", ".ty_cache", "htmlcov"}


def relabeler(side: str, project: Path) -> Callable[[bytes], bytes]:
    info = SIDES[side]
    original = str(ORIGINALS / info["original"] / info["original"])

    def change(data: bytes) -> bytes:
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            return data
        text = text.replace(original, str(project)).replace(info["original"], info["label"])
        for offset in range(10):
            old, new = info["old_port"] + offset, info["port"] + offset
            text = re.sub(rf"(?<![A-Za-z0-9]){old}(?![A-Za-z0-9])", str(new), text)
        return text.encode("utf-8")

    return change


def relabel_files(project: Path, change: Callable[[bytes], bytes]) -> None:
    for path in project.rglob("*"):
        if ".git" in path.relative_to(project).parts:
            continue
        if path.is_symlink():
            target = os.readlink(path)
            new = change(target.encode()).decode()
            if new != target:
                path.unlink()
                path.symlink_to(new)
        elif path.is_file():
            data = path.read_bytes()
            if change(data) != data:
                path.write_bytes(change(data))


def rewrite_history(project: Path, change: Callable[[bytes], bytes]) -> None:
    """Every commit, message, and file version gets the new names. Old objects are deleted."""

    def git(*args: str, data: bytes | None = None, **env: str) -> bytes:
        return subprocess.run(
            ["git", "-c", "core.hooksPath=/dev/null", *args], cwd=project, input=data,
            capture_output=True, check=True, env={**os.environ, **env},
        ).stdout  # fmt: skip

    mapping: dict[str, str] = {}
    with tempfile.TemporaryDirectory() as scratch:
        index = {"GIT_INDEX_FILE": str(Path(scratch) / "index")}
        for old in git("rev-list", "--reverse", "--topo-order", "--all").decode().split():
            git("read-tree", old, **index)
            for entry in git("ls-files", "-s", "-z", **index).split(b"\0"):
                if not entry:
                    continue
                meta, path = entry.split(b"\t", 1)
                mode, blob, _ = meta.decode().split()
                if mode == "160000":
                    continue
                data = git("cat-file", "blob", blob)
                if change(data) != data:
                    new = git("hash-object", "-w", "--stdin", data=change(data)).decode().strip()
                    info = f"{mode} {new}\t".encode() + path + b"\0"
                    git("update-index", "-z", "--index-info", data=info, **index)
            tree = git("write-tree", **index).decode().strip()
            raw = git("cat-file", "commit", old)
            head, message = raw.split(b"\n\n", 1)
            parents = re.findall(rb"^parent (\w+)", head, re.M)
            fields = git("show", "-s", "--format=%an%x00%ae%x00%ad%x00%cn%x00%ce%x00%cd", old)
            names = ["AUTHOR_NAME", "AUTHOR_EMAIL", "AUTHOR_DATE",
                     "COMMITTER_NAME", "COMMITTER_EMAIL", "COMMITTER_DATE"]  # fmt: skip
            env = {f"GIT_{n}": v for n, v in zip(names, fields.decode().rstrip("\n").split("\0"))}
            args = [a for p in parents for a in ("-p", mapping[p.decode()])]
            mapping[old] = (
                git("commit-tree", tree, *args, data=change(message), **env).decode().strip()
            )
    for line in git("for-each-ref", "--format=%(refname) %(objectname)").decode().splitlines():
        ref, target = line.split()
        if target in mapping:
            git("update-ref", ref, mapping[target])
        else:
            git("update-ref", "-d", ref)
    git("read-tree", "HEAD")
    for leftover in ("logs", "ORIG_HEAD", "FETCH_HEAD", "COMMIT_EDITMSG"):
        path = project / ".git" / leftover
        if path.is_dir():
            shutil.rmtree(path)
        else:
            path.unlink(missing_ok=True)
    git("gc", "--quiet", "--prune=now")


def old_names(side: str, project: Path) -> list[str]:
    """Anything left that still names the original: files, environments, or Git objects."""
    info = SIDES[side]
    needles = [info["original"].encode(), str(ORIGINALS).encode()]
    found = []
    for path in project.rglob("*"):
        if ".git" in path.relative_to(project).parts:
            continue
        if path.is_symlink():
            data = os.readlink(path).encode()
        elif path.is_file():
            data = path.read_bytes()
        else:
            continue
        # Downloaded packages may contain the words by chance; the folder path may not.
        third_party = {"node_modules", "site-packages"} & set(path.parts)
        if any(n in data for n in (needles[1:] if third_party else needles)):
            found.append(str(path.relative_to(project)))
    listing = subprocess.run(
        ["git", "cat-file", "--batch-all-objects", "--batch"], cwd=project,
        capture_output=True, check=True,
    ).stdout  # fmt: skip
    found += [f"git objects contain {n.decode()}" for n in needles if n in listing]
    return found


def rebuild(folder: Path, project: Path, side: str) -> None:
    """Fresh host environments, installed inside the sandbox."""
    commands = []
    if (project / "uv.lock").is_file():
        commands.append(["uv", "sync", "--frozen", "--all-packages"])
    if (project / "bun.lock").is_file():
        commands.append(["bun", "install", "--frozen-lockfile"])
    for command in commands:
        rules = sandbox_file(folder, SIDES[side], 0)
        sandboxed = ["sandbox-exec", "-f", str(rules), *command]
        done = subprocess.run(
            sandboxed, cwd=project, env=session_env(folder, SIDES[side], 0),
            capture_output=True, text=True,
        )  # fmt: skip
        if done.returncode:
            raise RuntimeError(f"{' '.join(command)} failed:\n{done.stderr[-1500:]}")


def compose_config(site: Site) -> dict[str, Any]:
    return json.loads(site.compose("config", "--format", "json").stdout)


def resource_names(config: dict[str, Any]) -> dict[str, Any]:
    project = config["name"]
    return {
        "project": project,
        "volumes": sorted(v["name"] for v in (config.get("volumes") or {}).values()),
        "networks": sorted(v["name"] for v in (config.get("networks") or {}).values()),
        "containers": sorted(
            s.get("container_name") or f"{project}-{name}-1"
            for name, s in config["services"].items()
        ),
    }


def outside_paths(config: dict[str, Any], project: Path) -> list[str]:
    """Build contexts and bind mounts must stay in the project folder."""
    paths = []
    for service in config["services"].values():
        paths.append((service.get("build") or {}).get("context"))
        paths += [v.get("source") for v in service.get("volumes", []) if v.get("type") == "bind"]
    return [
        p for p in paths
        if p and p != "/var/run/docker.sock" and not Path(p).resolve().is_relative_to(project)
    ]  # fmt: skip


def check_names(site: Site, records: Path, label: str) -> None:
    """Before any start or stop: the resolved names must be exactly the recorded ones."""
    recorded = json.loads((records / f"{label}-resources.json").read_text())
    config = compose_config(site)
    now, outside = resource_names(config), outside_paths(config, site.project)
    if now != recorded["inner"] or outside:
        raise RuntimeError(
            f"STOP {label}: names differ from prepare. recorded={recorded['inner']} now={now} "
            f"outside the folder={outside}"
        )


def live_engine(ledger: Ledger, folder: Path, side: str) -> Engine:
    info = SIDES[side]
    project = folder / info["label"]
    return Engine(ledger, f"{info['label']}-engine", f"{info['label']}-engine-data", project,
                  project, info["api"], info["port"], info["port"])  # fmt: skip


def make_side(
    work: Path, records: Path, ledger: Ledger, side: str, guard: bytes
) -> tuple[Engine, Site]:
    info = SIDES[side]
    label = info["label"]
    folder = work / label
    project = folder / label
    ledger.add("dir", str(folder))
    folder.mkdir(parents=True)
    original = ORIGINALS / info["original"] / info["original"]
    # -c makes an APFS clone: quick, and writes never reach the original.
    subprocess.run(["cp", "-Rc", str(original), str(project)], check=True)
    for name in REBUILT:
        shutil.rmtree(project / name, ignore_errors=True)
    for cache in [p for p in project.rglob("*") if p.name in CACHES]:
        shutil.rmtree(cache, ignore_errors=True)  # caches remember the old folder
    (project / "backend/.coverage").unlink(missing_ok=True)
    change = relabeler(side, project)
    relabel_files(project, change)
    rewrite_history(project, change)
    if side == "b":
        (project / ".agents/hooks/guard.py").write_bytes(guard)
    make_folder(folder)
    rebuild(folder, project, side)
    left = old_names(side, project)
    if left:
        raise RuntimeError(f"{label} still names the original: {left[:10]}")

    engine = live_engine(ledger, folder, side)
    engine.create_volume()
    engine.create()
    engine.start()
    engine.docker("pull", "-q", BROWSER_IMAGE)
    site = SITES[side](project, info["port"], engine.host)
    config = compose_config(site)
    names = {"engine": {"container": engine.name, "volume": engine.volume},
             "inner": resource_names(config)}  # fmt: skip
    wrong = [n for key in ("volumes", "networks", "containers") for n in names["inner"][key]
             if not n.startswith(label)]  # fmt: skip
    if names["inner"]["project"] != label or wrong or outside_paths(config, project):
        raise RuntimeError(f"{label} is not isolated: {names['inner']}")
    (records / f"{label}-resources.json").write_text(json.dumps(names, indent=1))
    return engine, site
