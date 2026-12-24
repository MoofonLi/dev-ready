"""Time the plugin install for Claude Code and the creation of a project.

Every run starts from nothing: an empty Claude Code settings folder, and for project
creation also an empty uv download cache. Your own settings are never touched.

    python3 docs/benchmarks/install_timing.py
"""

from __future__ import annotations

import json
import os
import statistics
import subprocess
import tempfile
import time
from pathlib import Path

RUNS = 5
CREATE = ["uvx", "dev-ready==1.7.1", "init", "my-app"]


def timed(command: list[str], folder: Path, **variables: str) -> float:
    env = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE", "ORCA"))}
    started = time.perf_counter()
    subprocess.run(command, cwd=folder, env={**env, **variables}, check=True, capture_output=True)
    return time.perf_counter() - started


def one_run() -> dict[str, float]:
    with tempfile.TemporaryDirectory(prefix="install-timing-") as temporary:
        root = Path(temporary).resolve()
        for name in ("claude", "first", "again"):
            (root / name).mkdir()
        config = {"CLAUDE_CONFIG_DIR": str(root / "claude")}
        cache = {"UV_CACHE_DIR": str(root / "uv-cache")}
        plugin = ["claude", "plugin"]
        return {
            "add": timed([*plugin, "marketplace", "add", "MoofonLi/dev-ready"], root, **config),
            "install": timed([*plugin, "install", "dev-ready@dev-ready"], root, **config),
            "create_first": timed(CREATE, root / "first", **cache),
            "create_again": timed(CREATE, root / "again", **cache),
        }


def main() -> None:
    runs = []
    for number in range(1, RUNS + 1):
        run = one_run()
        run["plugin_total"] = run["add"] + run["install"]
        runs.append(run)
        print(number, json.dumps({name: round(value, 2) for name, value in run.items()}))
    for name in runs[0]:
        values = [run[name] for run in runs]
        low, middle, high = min(values), statistics.median(values), max(values)
        print(f"{name:13} median {middle:5.1f} s   range {low:.1f} to {high:.1f} s")


if __name__ == "__main__":
    main()
