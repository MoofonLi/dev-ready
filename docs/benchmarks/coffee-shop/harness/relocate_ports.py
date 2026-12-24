"""Move a freshly generated dev-ready project off the default host ports.

The benchmark computer runs other projects on ports 8000, 5432, and so on. This
moves only the host side, names the backend image after the project, and hides the
project from any other Traefik, so two projects can never touch each other.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

# Default host port -> offset from the first port of the project's range.
OFFSETS = {8000: 0, 8025: 1, 5432: 2, 1025: 3, 8080: 4, 80: 5, 8090: 6, 9323: 7}
SKIP_DIRS = {".git", "node_modules", ".venv"}
SUFFIXES = {".py", ".md", ".json", ".yml", ".toml", ".ts", ".env", ".sh"}
# Addresses in these files are inside a container, where the ports do not move.
CONTAINER_FILES = {"compose.yml", "compose.deploy.yml"}


def add_key(text: str, service: str, key: str, block: str) -> str:
    """Add a key to a Compose service, unless the setup session already wrote that key."""
    match = re.search(rf"^  {service}:\n((?:(?:    .*)?\n)*)", text, re.MULTILINE)
    if not match or re.search(rf"^    {key}:", match.group(1), re.MULTILINE):
        return text
    return text[: match.start(1)] + block + text[match.start(1) :]


def relocate(project: Path, base: int, label: str) -> None:
    for path in sorted(project.rglob("*")):
        relative = path.relative_to(project)
        if SKIP_DIRS & set(relative.parts) or ".github" in relative.parts:
            continue
        if path.is_symlink() or not path.is_file() or path.name in CONTAINER_FILES:
            continue
        if path.suffix not in SUFFIXES and path.name != ".env":
            continue
        text = before = path.read_text(encoding="utf-8")
        for port, offset in OFFSETS.items():
            new = base + offset
            text = re.sub(
                rf"(localhost|127\.0\.0\.1|host\.docker\.internal):{port}\b", rf"\1:{new}", text
            )
            if path.name == "compose.override.yml":
                text = re.sub(rf'(- "?){port}:(\d+)', rf"\g<1>{new}:\2", text)
        text = text.replace("port_open(5432)", f"port_open({base + OFFSETS[5432]})")
        if path == project / ".env":
            text = text.replace("SMTP_PORT=1025", f"SMTP_PORT={base + OFFSETS[1025]}")
        if path == project / "compose.override.yml":
            text = add_key(text, "proxy", "profiles", '    profiles: ["proxy"]\n')
            for service in ("adminer", "backend"):
                text = add_key(
                    text, service, "labels", "    labels:\n      - traefik.enable=false\n"
                )
        if text != before:
            path.write_text(text, encoding="utf-8")
    compose = project / "compose.yml"
    text = compose.read_text(encoding="utf-8")
    compose.write_text(
        text.replace("image: backend:latest", f"image: {label}-backend:latest"), "utf-8"
    )


def problems(project: Path, base: int, label: str) -> list[str]:
    """Everything in the resolved Compose file that could touch another project."""
    result = subprocess.run(
        ["docker", "compose", "config", "--format", "json"],
        cwd=project,
        capture_output=True,
        text=True,
        check=True,
    )
    config = json.loads(result.stdout)
    found = []
    if not str(config.get("name", "")).startswith(label):
        found.append(f"project name is {config.get('name')}")
    for name, service in config["services"].items():
        for port in service.get("ports", []):
            published = port.get("published")
            if published and not base <= int(published) < base + 10:
                found.append(f"{name} publishes {published}")
        if "build" in service and not service.get("image", label).startswith(label):
            found.append(f"{name} builds shared image {service['image']}")
        labels = service.get("labels") or {}
        if any(key.startswith("traefik.http") for key in labels) and (
            labels.get("traefik.enable") != "false"
        ):
            found.append(f"{name} is visible to other Traefik proxies")
    return found


if __name__ == "__main__":
    target, first, name = Path(sys.argv[1]).resolve(), int(sys.argv[2]), sys.argv[3]
    relocate(target, first, name)
    issues = problems(target, first, name)
    print("\n".join(issues) or "OK: ports, image names, and proxy labels are separate")
    sys.exit(1 if issues else 0)
