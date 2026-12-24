"""One disposable Docker-in-Docker engine per side, and the sandbox around a session.

The session process runs under macOS `sandbox-exec`: it can read its own folder but
no other project, and can reach only its own engine and ports. Every container,
volume, and folder made here is written into a ledger, and only those are removed.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import time
import uuid
from pathlib import Path
from typing import Any

HOME = Path.home()
ENGINE_IMAGE = "docker:28-dind"
BROWSER_IMAGE = (
    "mcr.microsoft.com/playwright/mcp:v0.0.87"
    "@sha256:34a09f5634672531a7955a6a9ae5a4934aa014ec7afc91606c91a8c060d30c14"
)
SIDES = {
    "a": {"original": "site-a", "label": "r2-a", "old_port": 18100, "port": 18300,
          "api": 18320, "check_port": 18340, "check_api": 18321},
    "b": {"original": "site-b", "label": "r2-b", "old_port": 18110, "port": 18310,
          "api": 18330, "check_port": 18350, "check_api": 18331},
}  # fmt: skip

# Inside the engine: forward the side's ports to the site, and let nothing reach the
# computer or any private network. Only public internet addresses stay open.
NETWORK_RULES = """
set -e
sysctl -qw net.ipv4.conf.all.route_localnet=1 net.ipv4.conf.default.route_localnet=1 \
 net.ipv4.conf.eth0.route_localnet=1 net.ipv4.conf.docker0.route_localnet=1
mac=$(getent ahostsv4 host.docker.internal | awk 'NR==1{print $1}')
iptables -t nat -I PREROUTING -i eth0 -p tcp --dport $1:$2 -j DNAT --to-destination 127.0.0.1
iptables -t nat -I PREROUTING -d $mac -p tcp --dport $1:$2 -j DNAT --to-destination 127.0.0.1
for chain in OUTPUT DOCKER-USER; do
  for net in 10.0.0.0/8 172.16.0.0/12 192.168.0.0/16 169.254.0.0/16; do
    iptables -I $chain -o eth0 -d $net -m conntrack --ctstate NEW -p tcp -j DROP
  done
done
ip6tables -I OUTPUT -o eth0 -p tcp -m conntrack --ctstate NEW -j DROP
"""


def host_docker(*args: str, data: str | None = None, check: bool = True) -> str:
    """The owner's engine: used only to run our own engines."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("DOCKER_")}
    done = subprocess.run(["docker", *args], input=data, capture_output=True, text=True, env=env)
    if check and done.returncode:
        raise RuntimeError(f"docker {' '.join(args[:3])}: {done.stderr[-600:]}")
    return done.stdout if done.returncode == 0 else ""


class Ledger:
    """What this benchmark created, so that nothing else is ever removed."""

    def __init__(self, records: Path) -> None:
        self.path = records / "ledger.json"
        self.items: list[dict[str, str]] = (
            json.loads(self.path.read_text()) if self.path.is_file() else []
        )

    def add(self, kind: str, name: str) -> str:
        """Record a new, not yet existing resource and return its owner tag."""
        exists = (
            Path(name).exists()
            if kind == "dir"
            else host_docker(kind, "inspect", name, check=False)
        )
        if exists:
            raise RuntimeError(f"{kind} {name} already exists; refusing to reuse it")
        tag = uuid.uuid4().hex
        self.items.append({"kind": kind, "name": name, "tag": tag})
        self.path.write_text(json.dumps(self.items, indent=1))
        return tag

    def owned(self, kind: str, name: str) -> bool:
        item = next((i for i in self.items if (i["kind"], i["name"]) == (kind, name)), None)
        if item is None:
            return False
        if kind == "dir":
            return True
        where = (
            '{{index .Config.Labels "r2.tag"}}'
            if kind == "container"
            else '{{index .Labels "r2.tag"}}'
        )
        return host_docker(kind, "inspect", "-f", where, name, check=False).strip() == item["tag"]

    def remove(self, kind: str, name: str) -> None:
        exists = (
            Path(name).exists()
            if kind == "dir"
            else host_docker(kind, "inspect", name, check=False)
        )
        if exists:
            if not self.owned(kind, name):
                raise RuntimeError(f"STOP: {kind} {name} is not the one this benchmark created")
            if kind == "dir":
                shutil.rmtree(name)
            else:
                host_docker(
                    *(["rm", "-f", "-v"] if kind == "container" else ["volume", "rm"]), name
                )
        self.items = [i for i in self.items if (i["kind"], i["name"]) != (kind, name)]
        self.path.write_text(json.dumps(self.items, indent=1))


class Engine:
    def __init__(self, ledger: Ledger, name: str, volume: str, folder: Path, mounted: Path,
                 api: int, publish: int, port: int) -> None:  # fmt: skip
        self.ledger, self.name, self.volume = ledger, name, volume
        self.folder, self.mounted = folder, mounted  # host folder, path inside the engine
        self.api, self.publish, self.port = api, publish, port
        self.host = f"tcp://127.0.0.1:{api}"

    def create_volume(self) -> None:
        tag = self.ledger.add("volume", self.volume)
        host_docker("volume", "create", "--label", f"r2.tag={tag}", self.volume)

    def create(self) -> None:
        tag = self.ledger.add("container", self.name)
        host_docker(
            "create", "--privileged", "--name", self.name, "--label", f"r2.tag={tag}",
            "-e", "DOCKER_TLS_CERTDIR=", "-v", f"{self.volume}:/var/lib/docker",
            "-v", f"{self.folder}:{self.mounted}",
            "-p", f"127.0.0.1:{self.api}:2375",
            "-p", f"127.0.0.1:{self.publish}-{self.publish + 9}:{self.port}-{self.port + 9}",
            ENGINE_IMAGE, "--tls=false",
        )  # fmt: skip

    def check_owned(self) -> None:
        for kind, name in (("container", self.name), ("volume", self.volume)):
            if not self.ledger.owned(kind, name):
                raise RuntimeError(f"STOP: {kind} {name} does not match what prepare recorded")

    def docker(
        self, *args: str, check: bool = True, data: str | None = None
    ) -> subprocess.CompletedProcess[str]:
        env = {k: v for k, v in os.environ.items() if not k.startswith(("DOCKER_", "COMPOSE_"))}
        env["DOCKER_HOST"] = self.host
        return subprocess.run(["docker", *args], capture_output=True, text=True, env=env,
                              check=check, input=data)  # fmt: skip

    def start(self) -> None:
        self.check_owned()
        host_docker("start", self.name)
        for _ in range(90):
            if self.docker("version", check=False).returncode == 0:
                break
            time.sleep(1)
        else:
            raise RuntimeError(f"{self.name}: the engine did not answer")
        host_docker("exec", "-i", self.name, "sh", "-s", str(self.port), str(self.port + 9),
                    data=NETWORK_RULES)  # fmt: skip

    def stop(self) -> None:
        self.check_owned()
        host_docker("stop", "-t", "30", self.name)


def transcripts(project: Path) -> Path:
    """Where Claude Code keeps the session files of a project."""
    return HOME / ".claude/projects" / re.sub(r"[^A-Za-z0-9]", "-", str(project))


def put_away(project: Path, records: Path) -> None:
    """Move earlier session files out of reach, so a new session cannot read them."""
    source = transcripts(project)
    if source.is_dir():
        target = records / "transcripts" / f"{project.name}-{uuid.uuid4().hex[:8]}"
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(source), str(target))


def profile(folder: Path, side: dict[str, Any], project: Path) -> str:
    """The sandbox rules for one side's sessions."""
    claude = HOME / ".claude"
    own = [transcripts(project)] + [
        claude / n for n in ("session-env", "shell-snapshots", "sessions", "statsig", "debug",
                             "todos", "cache", "telemetry", "backups")
    ]  # fmt: skip
    tools = [HOME / ".local/share/claude", HOME / ".local/bin", HOME / ".bun/bin",
             HOME / "Library/Keychains", HOME / ".docker/bin"]  # fmt: skip
    literals = {HOME, Path("/Users"), claude, claude / "projects", *folder.parents}
    ports = [side["api"], *range(side["port"], side["port"] + 10)]
    q = json.dumps
    read = "file-read-data file-read*"
    lines = [
        "(version 1)",
        "(allow default)",
        '(deny file-read-data file-write* (subpath "/Users") (subpath "/Volumes")'
        ' (subpath "/private/tmp"))',
        f"(allow {read} file-write* (subpath {q(str(folder))}))",
        f"(deny file-write* (subpath {q(str(folder / 'guardrail'))}))",
        f"(allow {read} " + " ".join(f"(subpath {q(str(p))})" for p in tools) + ")",
        f"(allow {read} " + " ".join(f"(literal {q(str(p))})" for p in literals) + ")",
        f"(allow {read} file-write* " + " ".join(f"(subpath {q(str(p))})" for p in own)
        + f" (regex {q('^' + re.escape(str(HOME)) + '/[.]claude[.]json')}))",
        "(deny network*)",
        '(allow network-outbound (remote tcp "*:443") (remote udp "*:53")'
        ' (literal "/private/var/run/mDNSResponder"))',
        '(deny network-outbound (remote ip "localhost:*"))',
        "(allow network-outbound " + " ".join(f'(remote tcp "localhost:{p}")' for p in ports)
        + f" (subpath {q(str(folder))}))",
        f'(allow network-bind network-inbound (local ip "localhost:*") (subpath {q(str(folder))}))',
        '(deny process-exec (literal "/usr/bin/osascript") (literal "/usr/bin/open")'
        ' (literal "/bin/launchctl"))',
        "(deny appleevent-send)",
    ]  # fmt: skip
    return "\n".join(lines) + "\n"


def session_env(folder: Path, side: dict[str, Any]) -> dict[str, str]:
    """A fresh environment: no API key or other credential of the surrounding shell."""
    path = [HOME / ".local/bin", HOME / ".bun/bin", HOME / ".docker/bin", "/opt/homebrew/bin",
            "/usr/local/bin", "/usr/bin", "/bin", "/usr/sbin", "/sbin"]  # fmt: skip
    return {
        "HOME": str(HOME), "USER": os.environ.get("USER", ""), "LANG": "en_US.UTF-8",
        "SHELL": "/bin/sh", "PATH": ":".join(str(p) for p in path),
        "TMPDIR": str(folder / "tmp"), "CLAUDE_CODE_TMPDIR": str(folder / "tmp"),
        "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1", "DOCKER_HOST": f"tcp://127.0.0.1:{side['api']}",
        "DOCKER_CONFIG": str(folder / "cfg/docker"),
        "GIT_CONFIG_GLOBAL": str(folder / "cfg/gitconfig"), "GIT_CONFIG_NOSYSTEM": "1",
        "UV_CACHE_DIR": str(folder / "tools/uv-cache"),
        "UV_PYTHON_INSTALL_DIR": str(folder / "tools/python"),
        "BUN_INSTALL_CACHE_DIR": str(folder / "tools/bun-cache"),
    }  # fmt: skip


def make_folder(folder: Path, side: dict[str, Any], project: Path) -> None:
    """Everything a sandboxed session needs inside its own side folder."""
    here = Path(__file__).resolve().parent
    for name in ("tmp", "cfg/docker/cli-plugins", "tools", "guardrail"):
        (folder / name).mkdir(parents=True, exist_ok=True)
    for plugin in ("docker-compose", "docker-buildx"):
        link = folder / "cfg/docker/cli-plugins" / plugin
        link.symlink_to((HOME / ".docker/cli-plugins" / plugin).resolve())
    (folder / "cfg/gitconfig").write_text(
        "[user]\n\tname = Shop Owner\n\temail = owner@r2.example.com\n"
    )
    for name in ("fence.py", "shell.py"):
        shutil.copy(here / name, folder / "guardrail" / name)
    (folder / "guardrail/sandbox.sb").write_text(profile(folder, side, project))
