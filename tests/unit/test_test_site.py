"""Black-box seam for the generated Test Site script (FR-96).

Renders the overlay into ``tmp_path`` and runs
``.agents/skills/verify/scripts/test_site.py`` against a stub ``docker`` that keeps
the state of containers, networks, and images in a JSON file, so every test can compare
what exists before and after. No Docker, no network beyond ``127.0.0.1``.
"""

from __future__ import annotations

import ast
import json
import os
import re
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest

from dev_ready.intent import Answers, ProjectSelection
from dev_ready.manifest import load_default_manifest
from dev_ready.overlay import build_overlay_content

CATALOG = load_default_manifest().components
SCRIPT = Path(".agents", "skills", "verify", "scripts", "test_site.py")
LABEL = "dev-ready.test-site"
SECRET = "s3cret-pa55"
pytestmark = pytest.mark.skipif(sys.platform == "win32", reason="stub tools need POSIX")

DOCKER_STUB = r'''
import json, os, re, subprocess, sys, time
from pathlib import Path

home = Path(os.environ["STUB_HOME"])
state_file = home / "state.json"
args = sys.argv[1:]
line = " ".join(args)
with open(home / "calls.log", "a") as log:
    log.write("docker " + line + "\n")
state = json.loads(state_file.read_text())


def save():
    fresh = home / f"state.{os.getpid()}"
    fresh.write_text(json.dumps(state))
    fresh.replace(state_file)


def leave(code=0, out="", err=""):
    if out:
        print(out)
    if err:
        print(err, file=sys.stderr)
    sys.exit(code)


for needle in state.get("fail", []):
    if needle in line:
        leave(1, err="stub failure " + needle + " " + state["secret"])
for needle, seconds in state.get("slow", {}).items():
    if needle in line:
        (home / "slow").write_text(needle)
        time.sleep(seconds)

containers, networks, images = state["containers"], state["networks"], state["images"]
kinds = {"ps": containers, "network": networks, "images": images}

if args[:1] == ["info"]:
    leave(0 if state["daemon"] else 1, state.get("engine", "Docker Desktop"))
if args[:3] == ["network", "inspect", "bridge"]:
    leave(0, state.get("gateway", ""))
if args[0] in kinds and "--filter" in args:
    mark = re.search(r"label=dev-ready.test-site=(\S+)", line).group(1)
    leave(0, "\n".join(name for name, box in kinds[args[0]].items() if box.get("mark") == mark))
if args[:2] == ["image", "inspect"]:
    leave(0 if args[2] in images else 1)
if args[:1] == ["rm"] or args[:2] in (["network", "rm"], ["image", "rm"]):
    pool = {"rm": containers, "network": networks, "image": images}[args[0]]
    for name in [word for word in args[1:] if word != "rm" and not word.startswith("-")]:
        box = pool.pop(name)
        if box.get("pid"):
            try:
                os.kill(box["pid"], 9)
            except OSError:
                pass
    save()
    leave()
if args[:1] == ["inspect"]:
    box = containers[args[-1]]
    leave(0, f"{box['exit']} " + ("running" if box["running"] else "exited"))
if args[:1] == ["wait"]:
    leave(0, str(containers[args[1]]["exit"]))
if args[:1] == ["logs"]:
    leave(0, containers[args[-1]]["log"] + " " + state["secret"])
if args[:2] == ["compose", "config"]:
    leave(0, json.dumps(state["config"]))

if args[:1] == ["compose"] and "-f - " in line:  # the Test Site's own Compose project, on stdin
    file = json.loads(sys.stdin.read())
    verb, *words = args[args.index("-") + 1 :]
    # Which project Compose acts on: `-p`, then the settings it finds, then the file's own name.
    found = dict(state.get("dotenv", {})) if "--env-file" not in args else {}
    found.update({key: value for key, value in os.environ.items() if key.startswith("COMPOSE_")})
    project = args[args.index("-p") + 1] if "-p" in args else found.get("COMPOSE_PROJECT_NAME")
    project = state.get("resolves_to") or project or file["name"]
    if verb == "config":
        leave(0, json.dumps({"name": project}))
    with open(home / "derived.jsonl", "a") as log:
        log.write(json.dumps({"verb": verb, "words": words, "file": file}) + "\n")
    if verb == "build":
        for service in file["services"].values():
            if "build" in service:
                images[service["image"]] = {"mark": service["build"]["labels"]["dev-ready.test-site"]}
        save()
        leave(0, "#1 building")
    networks[project + "_default"] = {
        "mark": file["networks"]["default"]["labels"]["dev-ready.test-site"]
    }
    for name in [word for word in words if not word.startswith("-")]:
        service = file["services"][name]
        box = {"mark": service["labels"]["dev-ready.test-site"], "running": True, "exit": 0, "log": ""}
        if name == "backend":
            code = state.get("backend_exit", 0)
            box.update(exit=code, running=not code, log=state.get("log", "Traceback: boom"))
            if not code and "prestart.sh" in service["entrypoint"][2]:
                server = subprocess.Popen(
                    [sys.executable, str(home / "server.py"), str(service["ports"][0]["published"])],
                    start_new_session=True,
                    stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                )
                box["pid"] = server.pid
        if name == "playwright":
            box.update(exit=state.get("browser_exit", 0), log="3 passed")
        containers[f"{project}-{name}-1"] = box
    save()
    leave()
leave(1, err="unexpected docker call: " + line)
'''

SERVER = r'''
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"true")
    def log_message(self, *args):
        pass

HTTPServer(("127.0.0.1", int(sys.argv[1])), Handler).serve_forever()
'''

BUNX = r'''
import json, os, sys, time, urllib.request
from pathlib import Path
home = Path(os.environ["STUB_HOME"])
keys = ("PLAYWRIGHT_BASE_URL", "VITE_API_URL", "MAILPIT_HOST", "PLAYWRIGHT_HTML_OPEN",
        "DATABASE_URL", "PGDATABASE")
(home / "bunx.json").write_text(json.dumps({
    "args": sys.argv[1:], "cwd": os.getcwd(), "env": {key: os.environ.get(key) for key in keys},
    "answer": urllib.request.urlopen(os.environ["PLAYWRIGHT_BASE_URL"] + "/").read().decode(),
    "state": json.loads((home / "state.json").read_text()),
}))
print("Running 3 tests with", os.environ["STUB_SECRET"], flush=True)
time.sleep(float(os.environ.get("BUNX_SLEEP", "0")))
sys.exit(int(os.environ.get("BUNX_EXIT", "0")))
'''


def _config() -> dict:
    url = f"postgresql://postgres:{SECRET}@db:5432/app"
    return {
        "name": "shop",
        "services": {
            "backend": {
                "image": "shop-backend:latest",
                "build": {
                    "context": "/x",
                    "dockerfile": "backend/Dockerfile",
                    "tags": ["shop-backend:stable"],
                },
                "develop": {"watch": []},
                "command": ["fastapi", "dev", "--host", "0.0.0.0"],
                "entrypoint": None,
                "container_name": "shop-api",
                "restart": "always",
                "depends_on": {"db": {"condition": "service_healthy"}},
                "environment": {
                    "DATABASE_URL": url,
                    "REPORTS_URL": url.replace("postgresql", "postgresql+asyncpg") + "?sslmode=disable",
                    "SMTP_HOST": "smtp.real.example",
                    "SMTP_PORT": "587",
                    "SMTP_USER": "real",
                    "SMTP_PASSWORD": SECRET,
                    "FASTAPI_ENV": "development",
                    "SENTRY_DSN": None,
                },
                "labels": {"traefik.enable": "true", "traefik.http.routers.x.rule": "Host(`x`)"},
                "networks": {"default": {"aliases": ["api"]}},
                "ports": [{"target": 8000, "published": "8000"}],
                "volumes": [{"type": "volume", "source": "media", "target": "/app/media"}],
            },
            "db": {
                "image": "postgres:18",
                "environment": {"POSTGRES_DB": "app", "PGDATA": "/x", "PGUSER": "postgres"},
                "ports": [{"target": 5432, "published": "15432"}],
                "volumes": [{"type": "volume", "source": "data", "target": "/var/lib/postgresql"}],
            },
            "mailpit": {"ports": [{"target": 8025, "published": "18025"}]},
            "playwright": {
                "build": {"context": "/x", "dockerfile": "frontend/Dockerfile.playwright"},
                "environment": {
                    "MAILPIT_HOST": "http://mailpit:8025",
                    "PLAYWRIGHT_BASE_URL": "http://backend:8000",
                    "VITE_API_URL": "http://backend:8000",
                    "CI": "",
                },
                "depends_on": {"backend": {}},
                "networks": {"default": None},
                "ports": [{"target": 9323, "published": "9323"}],
            },
        },
        "networks": {"default": {"name": "shop_default"}},
        "volumes": {"media": {"name": "shop_media"}},
    }


OWNERS = {
    "containers": {"shop-backend-1": {"running": True}, "shop-db-1": {"running": True}},
    "networks": {"shop_default": {}},
    "images": {"shop-backend:latest": {"id": "old"}, "shop-backend:stable": {"id": "older"}},
}


class Site:
    """One generated project, its stub Docker, and the state before and after."""

    def __init__(self, tmp_path: Path) -> None:
        self.root = tmp_path / "shop"
        self.home = tmp_path / "stub"
        self.home.mkdir()
        answers = Answers("shop", self.root, ProjectSelection.default_set(CATALOG))
        self.script = self.root / SCRIPT
        self.script.parent.mkdir(parents=True)
        self.script.write_bytes(build_overlay_content(answers, CATALOG)[SCRIPT.as_posix()])
        (self.root / "frontend" / "node_modules" / "@playwright" / "test").mkdir(parents=True)
        (self.root / "backend" / "tests").mkdir(parents=True)
        bin_dir = tmp_path / "bin"
        bin_dir.mkdir()
        for name, body in (("docker", DOCKER_STUB), ("bunx", BUNX)):
            (bin_dir / name).write_text(f"#!{sys.executable}\n{body}", encoding="utf-8")
            (bin_dir / name).chmod(0o755)
        (self.home / "server.py").write_text(SERVER, encoding="utf-8")
        self.env = {
            **os.environ,
            "PATH": str(bin_dir),
            "STUB_HOME": str(self.home),
            "STUB_SECRET": SECRET,
            "TMPDIR": str(self.home),
        }
        self.write(daemon=True, secret=SECRET, config=_config(), **OWNERS)

    def write(self, **changes: object) -> None:
        path = self.home / "state.json"
        state = json.loads(path.read_text()) if path.exists() else {}
        path.write_text(json.dumps({**state, **changes}), encoding="utf-8")

    def service(self, name: str, **changes: object) -> None:
        """Change one Compose service; a dict is merged into what is there."""
        config = self.state["config"]
        for key, value in changes.items():
            old = config["services"][name].get(key)
            merged = {**old, **value} if isinstance(old, dict) and isinstance(value, dict) else value
            config["services"][name][key] = merged
        self.write(config=config)

    @property
    def state(self) -> dict:
        return json.loads((self.home / "state.json").read_text())

    @property
    def calls(self) -> str:
        log = self.home / "calls.log"
        return log.read_text() if log.exists() else ""

    @property
    def derived(self) -> list[dict]:
        log = self.home / "derived.jsonl"
        return [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []

    @property
    def file(self) -> dict:
        """The Compose file the script last used."""
        return self.derived[-1]["file"]

    @property
    def tests(self) -> dict:
        return json.loads((self.home / "bunx.json").read_text())

    def popen(self, *args: str, **env: str) -> subprocess.Popen[str]:
        return subprocess.Popen(
            [sys.executable, str(self.script), *args],
            cwd=self.root,
            env={**self.env, **env},
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )

    def run(self, *args: str, **env: str) -> tuple[int, str]:
        process = self.popen(*args, **env)
        output, _ = process.communicate(timeout=60)
        assert SECRET not in output, output
        return process.returncode, output

    def refuses(self, *args: str) -> str:
        """Exit 3 with the reason, and nothing built, started, or removed."""
        before = self.state
        code, output = self.run(*args)
        assert code == 3, output
        assert self.state == before
        assert not self.derived
        assert len(output.strip().splitlines()) == 1, output
        return output

    def assert_untouched(self) -> None:
        """Only what the owner had is left, exactly as it was."""
        state = self.state
        assert {kind: state[kind] for kind in OWNERS} == OWNERS


@pytest.fixture
def site(tmp_path: Path):
    made = Site(tmp_path)
    yield made
    for box in made.state["containers"].values():
        if box.get("pid"):
            try:
                os.kill(box["pid"], signal.SIGKILL)
            except OSError:
                pass


@pytest.fixture
def without_bun(site: Site) -> Site:
    (site.root / "frontend" / "node_modules" / "@playwright" / "test").rmdir()
    return site


def _wait_for(condition, seconds: float = 20) -> None:
    deadline = time.monotonic() + seconds
    while not condition():
        assert time.monotonic() < deadline, "timed out"
        time.sleep(0.05)


# --- start and stop -----------------------------------------------------------------


def test_start_runs_a_second_app_with_a_database_and_mail_of_its_own(site: Site) -> None:
    code, output = site.run("start")

    assert code == 0, output
    services = site.file["services"]
    assert set(services) == {"backend", "db", "mailpit"}
    port, mail = (services[name]["ports"][0]["published"] for name in ("backend", "mailpit"))
    assert f"http://localhost:{port}" in output and f"http://localhost:{mail}" in output
    assert f"http://host.docker.internal:{port}" in output
    # `db` and `mailpit` are names on the Test Site's own network, so they are its own copies.
    assert site.file["networks"] == {"default": {"labels": {LABEL: services["db"]["labels"][LABEL]}}}
    for service in services.values():
        assert "networks" not in service
        assert service["labels"]["traefik.enable"] == "false"
        assert len(service["labels"]) == 2
        assert not {"container_name", "restart", "develop", "secrets", "extra_hosts"} & set(service)
    assert services["backend"]["volumes"] == [{"type": "volume", "target": "/app/media"}]
    assert services["db"]["volumes"] == [{"type": "volume", "target": "/var/lib/postgresql"}]
    assert services["backend"]["depends_on"]["db"] == {"condition": "service_healthy"}


def test_its_settings_lead_to_the_test_site(site: Site) -> None:
    links = {
        "SUCCESS_URL": "http://localhost:8000/thanks",
        "ORIGINS": "http://127.0.0.1:8000,http://localhost:80001",
    }
    site.service("backend", environment=links)

    _, output = site.run("start")

    base = re.search(r"Test Site: +(\S+)", output).group(1)
    environment = site.file["services"]["backend"]["environment"]
    assert environment["SMTP_HOST"] == "mailpit" and environment["SMTP_PORT"] == "1025"
    assert environment["SMTP_TLS"] == environment["SMTP_SSL"] == "false"
    assert environment["SMTP_USER"] == environment["SMTP_PASSWORD"] == ""
    assert environment["FRONTEND_HOST"] == base
    assert environment["SUCCESS_URL"] == f"{base}/thanks"
    assert environment["ORIGINS"] == f"{base},http://localhost:80001"
    assert environment["ENABLE_PRIVATE_ROUTES"] == "true"


def test_a_service_the_app_needs_gets_a_copy_too(site: Site) -> None:
    config = _config()
    config["services"]["redis"] = {"image": "redis", "ports": [{"published": "6379"}]}
    config["services"]["unused"] = {"image": "x"}
    config["services"]["backend"]["environment"]["QUEUE_URL"] = "redis://redis:6379/0"
    site.write(config=config)

    assert site.run("start")[0] == 0

    services = site.file["services"]
    assert "unused" not in services
    assert "ports" not in services["redis"]
    assert "redis" in site.derived[-1]["words"]


def test_the_owners_containers_images_and_files_are_never_used(site: Site) -> None:
    for command in ("start", "test", "backend", "stop"):
        assert site.run(command)[0] == 0

    for line in site.calls.splitlines():
        words = line.split()[1:]
        assert words[0] not in {"build", "exec", "start", "stop", "restart", "kill", "run"}, line
        if words[0] == "compose":
            assert words[1:3] == ["config", "--format"] or "-f - " in line, line
    assert SECRET not in site.calls
    assert "shop_default" not in json.dumps(site.derived)
    assert "shop_media" not in json.dumps(site.derived)
    site.assert_untouched()


def test_stop_removes_everything_the_test_site_had_and_nothing_else(site: Site) -> None:
    site.run("start")
    code, output = site.run("stop")

    assert code == 0, output
    site.assert_untouched()
    code, output = site.run("stop")
    assert code == 0
    assert "nothing" in output.lower()


def test_the_image_is_built_under_a_tag_of_its_own(site: Site) -> None:
    code, output = site.run("start")

    assert code == 0, output
    images = site.state["images"]
    (own,) = set(images) - set(OWNERS["images"])
    assert re.fullmatch(r"shop-test-site-\w{12}:backend", own)
    build = site.derived[0]["file"]["services"]["backend"]
    assert site.derived[0]["verb"] == "build" and build["image"] == own
    assert build["build"]["dockerfile"] == "backend/Dockerfile"
    assert "tags" not in build["build"]


@pytest.mark.parametrize("command", ["start", "backend", "test"])
@pytest.mark.parametrize("where", ["dotenv", "environment"])
def test_the_owners_compose_settings_never_steer_the_test_site(
    site: Site, command: str, where: str
) -> None:
    """COMPOSE_PROJECT_NAME in `.env` once made Compose replace the owner's own containers."""
    names = {"COMPOSE_PROJECT_NAME": "shop", "COMPOSE_FILE": "x.yml", "COMPOSE_PROFILES": "x"}
    site.write(dotenv=names if where == "dotenv" else {})

    code, output = site.run(command, **(names if where == "environment" else {}))

    assert code == 0, output
    if command == "start":
        assert site.run("stop")[0] == 0
    site.assert_untouched()


def test_it_refuses_when_compose_would_use_another_project_name(site: Site) -> None:
    site.write(resolves_to="shop")

    assert "shop" in site.refuses("start")


def test_only_what_carries_its_mark_is_its_own(site: Site) -> None:
    """Things with the same kind of name, and another project's Test Site, stay."""
    theirs = {
        "containers": {**OWNERS["containers"], "shop-test-site-1-web-1": {"running": True}},
        "networks": {**OWNERS["networks"], "x_default": {"mark": "other-123"}},
        "images": {**OWNERS["images"], "shop-test-site-1:web": {}},
    }
    site.write(**theirs)

    for command in ("start", "test", "stop"):
        assert site.run(command)[0] == 0

    assert {kind: site.state[kind] for kind in theirs} == theirs


# --- the real data is out of reach -----------------------------------------------------


@pytest.mark.parametrize(
    "url",
    [
        "postgresql+psycopg://u:p@db/app?dbname=app",
        "postgresql://u:p@db/app?host=db.example.com",
        "postgresql://u:p@db/app?HOST=x",
        "postgresql://u:p@db/app?%68ost=x",
        "postgresql://u:p@db/app?hostaddr=10.0.0.1",
        "postgresql://u:p@db/app?port=6432",
        "postgresql://u:p@db/app?service=prod",
        "postgresql://u:p@db/app?sslmode=disable&host=x",
        "postgresql://u:p@db/app#x",
        "postgresql://u:p@db:5432,other:5432/app",
        "postgresql://u:p@db,other/app",
        "postgresql://u:p@db.example.com:5432/app",
        "postgresql://u:p@host.docker.internal:5432/app",
        "postgresql://u:p@localhost:5432/app",
        "postgresql://u:p@db:5432/",
        "sqlite:///app.db",
        "",
    ],
)
def test_it_refuses_an_address_that_can_lead_elsewhere(site: Site, url: str) -> None:
    site.service("backend", environment={"DATABASE_URL": url})

    assert "DATABASE_URL" in site.refuses("test")


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("OTHER_URL", "postgresql://u:p@elsewhere:5432/app"),
        ("OTHER_URL", "postgresql+asyncpg://u:p@db/app?host=x"),
        ("DSN", "host=elsewhere dbname=app user=postgres"),
        ("SETTINGS", '{"url": "postgresql://u:p@db/app"}'),
        ("PGHOST", "elsewhere"),
        ("PGHOSTADDR", "10.0.0.1"),
        ("PGSERVICE", "prod"),
        ("POSTGRES_SERVER", "elsewhere"),
        ("CALLBACK_URL", "http://host.docker.internal:8000/x"),
        ("CALLBACK_URL", "host.docker.internal:8000"),
        ("CALLBACK_URL", "http://host.docker.internal/x"),
        ("CACHE", "postgres.host.docker.internal:15432"),
    ],
)
@pytest.mark.parametrize("command", ["start", "backend"])
def test_it_refuses_any_other_way_to_the_real_data(
    site: Site, key: str, value: str, command: str
) -> None:
    site.service("backend", environment={key: value})

    assert key in site.refuses(command)


def test_other_ports_of_this_computer_are_not_the_owners_site(site: Site) -> None:
    site.service("backend", environment={"AI_URL": "http://host.docker.internal:11434/v1"})

    assert site.run("start")[0] == 0


@pytest.mark.parametrize("key", ["command", "entrypoint"])
@pytest.mark.parametrize(
    "words", ["DATABASE_URL=$$REAL exec fastapi run", "app --db postgresql://db/app", "PGHOST=x app"]
)
def test_it_refuses_a_command_that_chooses_the_database(site: Site, key: str, words: str) -> None:
    site.service("backend", **{key: ["sh", "-c", words]})

    assert "command" in site.refuses("start")


@pytest.mark.parametrize("missing", ["mailpit", "build"])
def test_it_refuses_a_project_without_mailpit_or_a_build(site: Site, missing: str) -> None:
    config = site.state["config"]
    (config["services"] if missing == "mailpit" else config["services"]["backend"]).pop(missing)
    site.write(config=config)

    assert missing in site.refuses("start")


def test_mounts_never_reach_the_owners_files(site: Site) -> None:
    site.service(
        "backend",
        volumes=[
            {"type": "bind", "source": "/var/run/docker.sock", "target": "/var/run/docker.sock"},
            {"type": "bind", "source": str(site.root), "target": "/data"},
            {"type": "volume", "source": "media", "target": "/media"},
        ],
    )

    assert site.run("start")[0] == 0
    assert site.file["services"]["backend"]["volumes"] == [
        {"type": "volume", "target": target} for target in ("/var/run/docker.sock", "/data", "/media")
    ]


@pytest.mark.parametrize("command", ["start", "test", "backend"])
def test_when_the_app_does_not_prove_where_it_connects_nothing_runs(
    site: Site, command: str
) -> None:
    site.write(backend_exit=77, log="refused: the app connects to another database\nx")

    code, output = site.run(command)

    assert code == 3, output
    assert "another database" in output
    assert "Test Site:" not in output and "Browser Tool:" not in output
    assert not (site.home / "bunx.json").exists()
    site.assert_untouched()


@pytest.mark.parametrize(
    ("command", "work"), [("start", "prestart.sh"), ("backend", "alembic upgrade")]
)
def test_the_proof_comes_before_the_first_write(site: Site, command: str, work: str) -> None:
    site.run(command)

    (_, _, steps, _) = site.file["services"]["backend"]["entrypoint"]
    assert steps.startswith("python -c")
    assert steps.index("SHOW cluster_name") < steps.index("|| exit\n") < steps.index(work)


FAKE_APP = {
    "sqlalchemy.py": (
        "import os\ntext = str\n"
        "class create_engine:\n"
        "    def __init__(self, url): self.url = url\n"
        "    def __enter__(self): return self\n"
        "    def __exit__(self, *_): pass\n"
        "    def connect(self): return self\n"
        "    def scalar(self, _): return os.environ[self.url]\n"
    ),
    "app/__init__.py": "",
    "app/core/__init__.py": "",
    "app/core/config.py": (
        "from types import SimpleNamespace\nsettings = SimpleNamespace(DATABASE_URL='SETTINGS')\n"
    ),
    "app/core/db.py": "from sqlalchemy import create_engine\nengine = create_engine('ENGINE')\n",
}


def _probe(site: Site, folder: Path, bundle: str | None, **reached: str) -> tuple[int, str]:
    """Run the container's first step for real, on a stand-in for the built app."""
    (site.root / "frontend" / "src").mkdir()
    (site.root / "frontend" / ".env").write_text("VITE_API_URL=http://localhost:8000\n")
    (site.root / "frontend" / ".env.production").write_text(
        "VITE_API_URL='https://staging.example/b$1'\n", encoding="utf-8"
    )
    site.service("backend", build={"args": {"VITE_API_URL": "https://args.example/"}})
    assert site.run("start")[0] == 0
    service = site.file["services"]
    steps = service["backend"]["entrypoint"][2].replace("$$", "$").partition("|| exit\n")[0]
    for name, body in FAKE_APP.items():
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        (folder / name).write_text(body, encoding="utf-8")
    if bundle is not None:
        (folder / "app" / "frontend" / "assets").mkdir(parents=True)
        (folder / "app" / "frontend" / "index.html").write_text("<html></html>")
        (folder / "app" / "frontend" / "assets" / "index.js").write_text(bundle, encoding="utf-8")
    mark = service["db"]["command"][-1].partition("cluster_name=")[2]
    assert re.fullmatch(r"\w{12}", mark)
    (folder / "python").symlink_to(sys.executable)
    done = subprocess.run(
        ["/bin/bash", "-c", steps],
        cwd=folder,
        env={"PATH": str(folder), "ENGINE": mark, "SETTINGS": mark, **reached},
        capture_output=True, text=True, timeout=30, check=False,
    )
    assert "Traceback" not in done.stderr, done.stderr
    return done.returncode, done.stdout


@pytest.mark.parametrize(
    ("reached", "code"),
    [({}, 0), ({"ENGINE": ""}, 77), ({"SETTINGS": ""}, 77), ({"SETTINGS": "another"}, 77)],
)
def test_only_the_marked_database_server_is_accepted(
    site: Site, tmp_path: Path, reached: dict[str, str], code: int
) -> None:
    done, output = _probe(site, tmp_path / "inside", "", **reached)

    assert done == code
    assert output.startswith("refused: the app connects") == bool(code)


@pytest.mark.parametrize(
    ("bundle", "found"),
    [
        ("f.setConfig({baseURL:``,auth:1});x=`http://localhost`;y=`http://www.w3.org/2000/svg`", None),
        ("a({baseURL:o,x:1});b=`https://react.dev/errors/`", None),
        ("f.setConfig({baseURL:`http://localhost:50000`})", "localhost:50000"),
        ('f.setConfig({baseURL:"https://api.shop.example"})', "api.shop.example"),
        ("f.setConfig({baseURL:'//api.shop.example'})", "api.shop.example"),
        ("f.setConfig({baseURL:`http://localhost`})", "http://localhost"),
        ("var u=`http://127.0.0.1:8000`;fetch(u)", "127.0.0.1:8000"),
        ("new WebSocket(`ws://host.docker.internal:8000/ws`)", "host.docker.internal:8000"),
        ("fetch(`https://shop.example/api/v1/items/`)", "shop.example/api/v1"),
        ("fetch(`https://staging.example/b$1`+x)", "staging.example/b$1"),  # frontend/.env.production
        ("fetch(`https://args.example`+x)", "args.example"),  # a build argument
        (None, "is not in app/frontend"),
    ],
)
def test_what_counts_as_another_address_in_the_built_frontend(
    site: Site, tmp_path: Path, bundle: str | None, found: str | None
) -> None:
    code, output = _probe(site, tmp_path / "inside", bundle)

    assert code == (77 if found else 0), output
    assert (found or "") in output


@pytest.mark.parametrize("arguments", [None, {"VITE_API_URL": "http://localhost:50000", "A": "b"}])
def test_the_frontend_is_built_for_its_own_site(
    without_bun: Site, arguments: dict[str, str] | None
) -> None:
    for name in ("backend", "playwright"):
        without_bun.service(name, build={"args": arguments})

    assert without_bun.run("test", "--build-runner")[0] == 0

    services = without_bun.derived[0]["file"]["services"]
    for name in ("backend", "playwright"):
        assert services[name]["build"]["args"] == {**(arguments or {}), "VITE_API_URL": ""}


# --- what is printed ----------------------------------------------------------------


def test_docker_must_run(site: Site) -> None:
    site.write(daemon=False)

    code, output = site.run("start")

    assert code == 4, output
    assert "Docker is not running" in output


def test_a_config_error_says_what_to_check_but_not_what_compose_said(site: Site) -> None:
    site.write(fail=["compose config"])

    code, output = site.run("start")

    assert code == 1
    assert ".env" in output
    assert "stub failure" not in output


# --- who can reach it ----------------------------------------------------------------

LINUX = """
import runpy, socket, sys
sys.platform = "linux"
real = socket.socket.bind
def bind(self, address):
    if address[0] == "172.17.0.1":
        return real(self, ("127.0.0.1", 0))
    return real(self, address)
socket.socket.bind = bind
sys.argv = sys.argv[1:]
runpy.run_path(sys.argv[0], run_name="__main__")
"""


def _hosts(site: Site) -> set[tuple[str, ...]]:
    return {
        tuple(port["host_ip"] for port in service["ports"])
        for service in site.file["services"].values()
        if "ports" in service
    }


def _start_on_linux(site: Site) -> str:
    wrapper = site.home / "linux.py"
    wrapper.write_text(LINUX)
    done = subprocess.run(
        [sys.executable, str(wrapper), str(site.script), "start"],
        cwd=site.root, env=site.env, capture_output=True, text=True, timeout=60, check=False,
    )
    assert done.returncode == 0, done.stdout + done.stderr
    return done.stdout


def test_only_this_computer_can_open_it(site: Site) -> None:
    site.run("start")

    assert _hosts(site) == {("127.0.0.1",)}


def test_on_linux_only_the_docker_bridge_is_added(site: Site) -> None:
    site.write(engine="Ubuntu 24.04", gateway="172.17.0.1")

    output = _start_on_linux(site)

    assert _hosts(site) == {("127.0.0.1", "172.17.0.1")}
    assert "http://host.docker.internal:" in output


@pytest.mark.parametrize("gateway", ["", "0.0.0.0", "8.8.8.8", "fd00::1", "192.0.2.77", "x"])
def test_on_linux_without_a_bridge_it_says_the_browser_tool_cannot_reach_it(
    site: Site, gateway: str
) -> None:
    site.write(engine="Ubuntu 24.04", gateway=gateway)

    output = _start_on_linux(site)

    assert _hosts(site) == {("127.0.0.1",)}
    assert "host.docker.internal" not in output
    assert "Browser Tool cannot reach" in output


# --- test ---------------------------------------------------------------------------


def test_test_points_the_suite_at_the_test_site_and_removes_it(site: Site) -> None:
    code, output = site.run(
        "test", "tests/login.spec.ts", "--workers", "2",
        DATABASE_URL="postgresql://u:p@localhost/app", PGDATABASE="app",
    )

    assert code == 0, output
    ran = site.tests
    assert ran["args"] == ["playwright", "test", "tests/login.spec.ts", "--workers", "2"]
    assert Path(ran["cwd"]).name == "frontend"
    assert ran["answer"] == "true"
    base = ran["env"]["PLAYWRIGHT_BASE_URL"]
    assert ran["env"]["VITE_API_URL"] == base != "http://localhost:8000"
    mail = site.file["services"]["mailpit"]["ports"][0]["published"]
    assert ran["env"]["MAILPIT_HOST"] == f"http://localhost:{mail}"
    assert ran["env"]["PLAYWRIGHT_HTML_OPEN"] == "never"  # a report server would never exit
    assert ran["env"]["DATABASE_URL"] == ""
    assert ran["env"]["PGDATABASE"] is None
    assert "Running 3 tests" in output
    site.assert_untouched()


def test_failing_tests_keep_their_exit_code_and_still_clean_up(site: Site) -> None:
    code, _ = site.run("test", BUNX_EXIT="1")

    assert code == 1
    site.assert_untouched()


@pytest.mark.parametrize(
    "change", [{"backend_exit": 1}, {"fail": ["-f - build"]}, {"fail": ["-f - up"]}]
)
def test_a_start_that_fails_leaves_nothing_behind(site: Site, change: dict) -> None:
    site.write(**change)

    code, output = site.run("start")

    assert code == 1, output
    assert "FAIL" in output
    site.assert_untouched()


@pytest.mark.parametrize("number", [signal.SIGINT, signal.SIGTERM, signal.SIGHUP])
def test_an_interrupted_run_cleans_up(site: Site, number: signal.Signals) -> None:
    process = site.popen("test", BUNX_SLEEP="60")
    _wait_for(lambda: (site.home / "bunx.json").exists())
    process.send_signal(number)
    output, _ = process.communicate(timeout=60)

    assert process.returncode == 128 + number, output
    site.assert_untouched()


def test_a_second_signal_does_not_break_the_clean_up(site: Site) -> None:
    site.write(slow={"network rm": 1})
    process = site.popen("test", BUNX_SLEEP="60")
    _wait_for(lambda: (site.home / "bunx.json").exists())
    process.send_signal(signal.SIGINT)
    _wait_for(lambda: (site.home / "slow").exists())
    process.send_signal(signal.SIGTERM)
    process.communicate(timeout=60)

    assert process.returncode == 128 + signal.SIGINT
    site.assert_untouched()


@pytest.mark.parametrize("moment", ["-f - up", "-f - build"])
def test_an_interrupt_during_the_start_cleans_up(site: Site, moment: str) -> None:
    site.write(slow={moment: 1})
    process = site.popen("start")
    _wait_for(lambda: (site.home / "slow").exists())
    process.send_signal(signal.SIGTERM)
    process.communicate(timeout=60)

    assert process.returncode == 128 + signal.SIGTERM
    site.assert_untouched()


def test_a_killed_run_is_recognised_and_replaced(site: Site) -> None:
    process = site.popen("test", BUNX_SLEEP="3")
    _wait_for(lambda: (site.home / "bunx.json").exists())
    process.kill()
    process.wait()
    for kind, owners in OWNERS.items():
        assert len(site.state[kind]) > len(owners)

    code, output = site.run("test")

    assert code == 0, output
    assert "an earlier run left" in output
    site.assert_untouched()


def test_two_runs_at_once_do_not_remove_each_other(site: Site) -> None:
    process = site.popen("test", BUNX_SLEEP="60")
    _wait_for(lambda: (site.home / "bunx.json").exists())
    elsewhere = site.home / "elsewhere"
    elsewhere.mkdir()
    try:
        before = site.state
        for command in ("start", "test", "stop"):
            code, output = site.run(command, TMPDIR=str(elsewhere), HOME=str(elsewhere))
            assert code == 3, output
            assert "already" in output
        assert site.state == before
        assert site.run("backend")[0] == 0  # it has a database and a mark of its own
        assert site.state == before
    finally:
        process.send_signal(signal.SIGTERM)
        process.communicate(timeout=60)
    site.assert_untouched()


# --- backend ------------------------------------------------------------------------


@pytest.mark.parametrize("arguments", [(), ("tests/api/test_x.py", "-k", "a$b")])
def test_backend_tests_run_the_code_on_disk_apart_from_everything(
    site: Site, arguments: tuple[str, ...]
) -> None:
    site.write(backend_exit=1, log="=== 1 failed, 2 passed in 3s ===")

    code, output = site.run("backend", *arguments)

    assert code == 1
    assert "1 failed, 2 passed" in output
    service = site.derived[0]["file"]["services"]["backend"]
    assert service["volumes"][-1] == {
        "type": "bind", "source": str(site.root / "backend" / "tests"),
        "target": "/app/backend/tests", "read_only": True,
    }
    # No frontend is built for them, so a half-finished screen does not block a backend test.
    assert "frontend-build" in service["build"]["additional_contexts"]
    assert service["environment"]["ENABLE_PRIVATE_ROUTES"] == "true"
    assert service["command"] == [word.replace("$", "$$") for word in arguments]
    steps = service["entrypoint"][2]
    assert ('python -m pytest "$$@"' in steps) == bool(arguments)
    assert ("scripts/lint.sh" in steps) == ("scripts/tests-start.sh" in steps) == (not arguments)
    site.assert_untouched()


@pytest.mark.parametrize(("lint", "tests"), [(0, 0), (1, 0), (0, 1), (1, 1)])
def test_a_lint_error_or_a_failed_test_fails_the_backend_run(
    site: Site, tmp_path: Path, lint: int, tests: int
) -> None:
    site.run("backend")
    work = site.file["services"]["backend"]["entrypoint"][2].replace("$$", "$").partition("|| exit\n")[2]
    scripts = tmp_path / "inside" / "scripts"
    scripts.mkdir(parents=True)
    (scripts / "lint.sh").write_text(f"echo E501; exit {lint}\n")
    (scripts / "tests-start.sh").write_text(f"echo 3 passed; exit {tests}\n")
    (scripts / "alembic").write_text("#!/bin/sh\n")
    (scripts / "alembic").chmod(0o755)

    done = subprocess.run(
        ["/bin/bash", "-c", work.replace("/tmp/lint.log", str(tmp_path / "lint.log"))],
        cwd=scripts.parent, env={"PATH": f"{scripts}:/usr/bin:/bin"},
        capture_output=True, text=True, timeout=30, check=False,
    )

    assert done.returncode == int(bool(lint or tests))
    assert "3 passed" in done.stdout
    assert ("E501" in done.stdout) == bool(lint)


# --- without Bun on this computer ------------------------------------------------------


def test_without_local_playwright_the_projects_own_image_runs_the_suite(without_bun: Site) -> None:
    site = without_bun
    site.write(images={**OWNERS["images"], "shop-playwright": {}})
    site.service(
        "playwright",
        volumes=[{"type": "bind", "source": str(site.root), "target": "/app/frontend/test-results"}],
        environment={  # the owner's site and mailbox, by this computer's address in the network
            "PLAYWRIGHT_BASE_URL": "http://192.0.2.30:8000",
            "VITE_API_URL": "http://192.0.2.30:8000",
            "MAILPIT_HOST": "http://192.0.2.30:18025",
        },
    )

    code, output = site.run("test", "--workers=2")

    assert code == 0, output
    assert "3 passed" in output
    assert site.derived[-1]["words"][-1] == "playwright"
    service = site.file["services"]["playwright"]
    assert service["command"] == ["bunx", "playwright", "test", "--workers=2"]
    # On the Test Site's own network these are its own backend and Mailpit.
    assert service["environment"]["PLAYWRIGHT_BASE_URL"] == "http://backend:8000"
    assert service["environment"]["VITE_API_URL"] == "http://backend:8000"
    assert service["environment"]["MAILPIT_HOST"] == "http://mailpit:8025"
    assert service["volumes"] == [{"type": "volume", "target": "/app/frontend/test-results"}]
    assert "ports" not in service
    assert site.state["images"] == {**OWNERS["images"], "shop-playwright": {}}


@pytest.mark.parametrize(
    "environment",
    [
        {"DATABASE_URL": "postgresql://elsewhere/app"},
        {"DATABASE_URL": "postgresql://u:p@db/app?host=x"},
        {"PGHOST": "elsewhere"},
        {"API": "http://host.docker.internal:8000"},
    ],
)
def test_the_browser_runner_is_kept_apart_like_the_backend(
    without_bun: Site, environment: dict[str, str]
) -> None:
    without_bun.service("playwright", environment=environment)

    without_bun.refuses("test", "--build-runner")


def test_a_large_download_needs_the_users_word(without_bun: Site) -> None:
    code, output = without_bun.run("test")

    assert code == 4, output
    assert "ask the user" in output.lower()
    assert "--build-runner" in output
    assert not without_bun.derived
    without_bun.assert_untouched()

    code, output = without_bun.run("test", "--build-runner")
    assert code == 0, output
    without_bun.assert_untouched()


def test_usage_errors_change_nothing(site: Site) -> None:
    for arguments in ((), ("remove",), ("start", "--copy-data"), ("stop", "x"), ("start", "x")):
        code, _ = site.run(*arguments)
        assert code == 2
    assert site.calls == ""


def test_the_script_is_standard_library_and_parses_on_python_39(site: Site) -> None:
    source = (site.root / SCRIPT).read_text(encoding="utf-8")
    tree = ast.parse(source, feature_version=(3, 9))
    imported = {
        (node.module if isinstance(node, ast.ImportFrom) else alias.name).split(".")[0]
        for node in ast.walk(tree)
        if isinstance(node, (ast.Import, ast.ImportFrom))
        for alias in node.names
    }
    assert imported <= set(sys.stdlib_module_names)
    assert "from __future__ import annotations" in source
