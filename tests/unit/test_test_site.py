"""Black-box seam for the generated Test Site script (FR-96).

Renders the overlay into ``tmp_path`` and runs
``.agents/skills/verify/scripts/test_site.py`` against a stub ``docker`` that keeps
the state of databases, containers, and images in a JSON file, so every test can compare
what exists before and after. No Docker, no network beyond ``127.0.0.1``.
"""

from __future__ import annotations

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
MARKER = "dev-ready Test Site"
SECRET = "s3cret-pa55"
pytestmark = pytest.mark.skipif(sys.platform == "win32", reason="stub tools need POSIX")

DOCKER_STUB = r'''
import fcntl, json, os, re, signal, subprocess, sys, time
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

containers, images, databases = state["containers"], state["images"], state["databases"]

if args[:1] == ["info"]:
    leave(0 if state["daemon"] else 1, state.get("engine", "Docker Desktop"))
if args[:1] == ["ps"]:
    wanted = dict(re.findall(r"label=([\w.-]+)=(\S+)", line))
    one = re.search(r" id=(\S+)", line)
    leave(0, "\n".join(
        name + " " + box["labels"].get("dev-ready.test-site", "")
        for name, box in containers.items()
        if all(box["labels"].get(key) == value for key, value in wanted.items())
        and (not one or name == one.group(1))
        and ("-a" in args or box["running"])
    ))
if args[:1] == ["rm"]:
    for name in args[1:]:
        box = containers.pop(name, None)
        if box and box.get("pid"):
            try:
                os.kill(box["pid"], 9)
            except OSError:
                pass
    save()
    leave()
if args[:1] == ["wait"]:
    leave(0, str(containers[args[1]]["exit"]))
if args[:1] == ["logs"]:
    leave(0, containers[args[-1]]["log"] + " " + state["secret"])
if args[:1] == ["images"]:
    owner = re.search(r"label=dev-ready.test-site=(\S+)", line).group(1)
    leave(0, "\n".join(ref for ref, box in images.items() if box.get("owner") == owner))
if args[:2] == ["image", "inspect"]:
    leave(0 if args[2] in images else 1)
if args[:2] == ["image", "rm"]:
    for ref in args[2:]:
        images.pop(ref)
    save()
    leave()
if args[:1] == ["port"]:
    leave(0, state.get("mail_port", "0.0.0.0:18025\n[::]:18025") if args[1:] == [state["mail"], "8025"] else "")
if args[:3] == ["network", "inspect", "bridge"]:
    leave(0, json.dumps([{"IPAM": {"Config": [{"Gateway": state.get("gateway", "")}]}}]))
if args[:2] == ["compose", "config"]:
    leave(0, json.dumps(state["config"]))
if args[:2] == ["compose", "ps"]:
    leave(0, "\n".join(
        name for name, box in containers.items()
        if box["running"] and box["labels"].get("com.docker.compose.project") == "shop"
        and box["labels"].get("com.docker.compose.service") == args[-1]
    ))

if args[:1] == ["exec"]:
    if state["db"] not in args:
        leave(1, err="exec in the wrong container")
    who = re.search(r"PGAPPNAME=(\S+)", line).group(1)
    if "pg_dump" in args:
        leave(state.get("dump_exit", 0), "-- dump of " + args[-1])
    if "psql" not in args:
        leave(1, err="unexpected exec")
    if "-c" not in args and "app_e2e" in args:  # the copy arrives on standard input
        databases["app_e2e"]["content"] = sys.stdin.read().strip()
        save()
        leave()
    if "-c" not in args:  # the session that holds the lock
        assert "pg_try_advisory_lock" in sys.stdin.readline()
        with open(home / "advisory.lock", "a") as handle:
            try:
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError:
                print("f", flush=True)
            else:
                print("t", flush=True)
            sys.stdin.read()
        leave()
    for index, word in enumerate(args):
        if word != "-c":
            continue
        sql = args[index + 1]
        if sql.startswith("CREATE DATABASE"):
            if "app_e2e" in databases:
                leave(1, err="already exists")
            databases["app_e2e"] = {"comment": "", "content": ""}
            save()
            if state.get("die_after_create"):
                os.kill(int((home / "parent").read_text()), signal.SIGKILL)
                leave(1)
        elif sql.startswith("COMMENT ON DATABASE"):
            databases["app_e2e"]["comment"] = re.search(r"IS '(.*)'", sql).group(1)
            save()
        elif sql.startswith("DROP DATABASE"):
            assert "app_e2e" in sql
            databases.pop("app_e2e", None)
            save()
        elif "pg_terminate_backend" in sql:
            with open(home / "ended.log", "a") as log:
                log.write(re.search(r"application_name = '([^']+)'", sql).group(1) + "\n")
        elif "FROM pg_database" in sql:
            if "app_e2e" in databases:
                print("found:" + databases["app_e2e"]["comment"])
        else:
            leave(1, err="unexpected SQL " + sql)
    leave()

if args[:2] == ["compose", "-p"]:  # the Test Site's own Compose project, config on stdin
    config = json.loads(sys.stdin.read())
    verb, service = args[args.index("-") + 1], args[-1]
    definition = config["services"][service]
    with open(home / "derived.jsonl", "a") as log:
        log.write(json.dumps({"verb": verb, "service": service, **config}) + "\n")
    if verb == "build":
        owner = definition["build"]["labels"]["dev-ready.test-site"]
        images[definition["image"]] = {"id": "sha256:new", "owner": owner}
        save()
        leave(0, "#1 building")
    if verb != "up" or definition["image"] not in images:
        leave(1, err="unexpected verb or missing image")
    box = {
        "labels": {
            **definition["labels"],
            "com.docker.compose.project": args[2],
            "com.docker.compose.service": service,
        },
        "running": False, "exit": 0, "log": state.get("log", "Traceback: boom"),
    }
    words = " ".join(definition.get("entrypoint") or [])
    if "ports" in definition:
        port = int(definition["ports"][0]["published"])
        server = subprocess.Popen(
            [sys.executable, str(home / "server.py"), str(port)],
            start_new_session=True,
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        box.update(running=not state.get("site_dies"), pid=server.pid)
        if state.get("site_dies"):
            server.kill()
    elif "DATABASE_URL" in words or "app.core.db" in words:
        # The app's own connection: it must reach the database with this run's comment.
        url = definition["environment"]["DATABASE_URL"]
        reached = state.get("app_reaches") or url.rsplit("/", 1)[-1]
        comment = databases[reached]["comment"]
        proven = bool(comment) and comment in words and "@" + state["db"][:12] + ":" in url
        box["exit"] = state.get("prepare_exit", 0) if proven else 78
        if proven and "prestart" in words and not box["exit"]:
            databases["app_e2e"]["content"] = "seeded"
    else:
        box.update(exit=state.get("browser_exit", 0), log="3 passed")
    containers[(service + "0" * 64)[:64]] = box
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
keys = ("PLAYWRIGHT_BASE_URL", "VITE_API_URL", "MAILPIT_HOST", "PLAYWRIGHT_HTML_OPEN", "DATABASE_URL",
        "PGDATABASE")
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


def _container(service: str, project: str = "shop", **labels: str) -> dict:
    return {
        "labels": {
            "com.docker.compose.project": project,
            "com.docker.compose.service": service,
            **labels,
        },
        "running": True,
        "exit": 0,
        "log": "",
    }


DB, MAILPIT, BACKEND = "d" * 64, "e" * 64, "b" * 64
OWNERS_DATABASE = {"app": {"comment": "", "content": "owner"}}
OWNERS_IMAGES = {
    "shop-backend:latest": {"id": "sha256:old"},
    "shop-backend:stable": {"id": "sha256:older"},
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
        (self.root / ".env").write_text(
            f"DATABASE_URL=postgresql://postgres:{SECRET}@localhost:5432/app\n", encoding="utf-8"
        )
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
        self.owners_containers = {
            BACKEND: _container("backend"),
            DB: _container("db"),
            MAILPIT: _container("mailpit"),
        }
        self.write(
            daemon=True,
            secret=SECRET,
            db=DB,
            mail=MAILPIT,
            config=_config(),
            images=OWNERS_IMAGES,
            databases=OWNERS_DATABASE,
            containers=self.owners_containers,
        )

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

    def up(self, role: str) -> dict:
        """The last service definition the script started in that role."""
        return [
            derived["services"][derived["service"]]
            for derived in self.derived
            if derived["verb"] == "up" and derived["service"].endswith(role)
        ][-1]

    @property
    def tests(self) -> dict:
        return json.loads((self.home / "bunx.json").read_text())

    def popen(self, *args: str, **env: str) -> subprocess.Popen[str]:
        process = subprocess.Popen(
            [sys.executable, str(self.script), *args],
            cwd=self.root,
            env={**self.env, **env},
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        (self.home / "parent").write_text(str(process.pid))
        return process

    def run(self, *args: str, **env: str) -> tuple[int, str]:
        process = self.popen(*args, **env)
        output, _ = process.communicate(timeout=60)
        assert SECRET not in output, output
        return process.returncode, output

    def refuses(self, *args: str) -> str:
        """Exit 3 with the reason, and nothing built, created, started, or removed."""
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
        assert state["databases"] == OWNERS_DATABASE
        assert state["containers"] == self.owners_containers
        assert state["images"] == OWNERS_IMAGES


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


def _wait_for(condition, seconds: float = 20) -> None:
    deadline = time.monotonic() + seconds
    while not condition():
        assert time.monotonic() < deadline, "timed out"
        time.sleep(0.05)


# --- start and stop -----------------------------------------------------------------


def test_start_runs_a_second_backend_on_its_own_seeded_database(site: Site) -> None:
    code, output = site.run("start")

    assert code == 0, output
    databases = site.state["databases"]
    assert databases["app_e2e"]["content"] == "seeded"
    assert databases["app_e2e"]["comment"].startswith(f"{MARKER} of shop")
    assert databases["app"] == OWNERS_DATABASE["app"]
    port = site.up("site")["ports"][0]["published"]
    assert f"http://localhost:{port}" in output
    assert f"http://host.docker.internal:{port}" in output


def test_the_second_backend_shares_nothing_the_owner_would_notice(site: Site) -> None:
    site.run("start")

    derived = site.derived[-1]
    service = site.up("site")
    environment = service["environment"]
    # The container's own ID, so no alias or host entry can lead somewhere else.
    assert environment["DATABASE_URL"].endswith(f"@{DB[:12]}:5432/app_e2e")
    assert environment["REPORTS_URL"].endswith(f"@{DB[:12]}:5432/app_e2e?sslmode=disable")
    assert environment["SMTP_HOST"] == MAILPIT[:12]
    assert environment["SMTP_PORT"] == "1025"
    assert environment["SMTP_TLS"] == environment["SMTP_SSL"] == "false"
    assert environment["SMTP_USER"] == environment["SMTP_PASSWORD"] == ""
    assert environment["FRONTEND_HOST"] == f"http://localhost:{service['ports'][0]['published']}"
    assert not {"container_name", "restart", "depends_on", "develop"} & set(service)
    assert not any(key.startswith("traefik.http") for key in service["labels"])
    assert service["networks"] == {"default": None}
    assert derived["networks"] == {"default": {"name": "shop_default", "external": True}}
    assert service["volumes"] == [{"type": "volume", "target": "/app/media"}]


def test_the_projects_own_containers_are_never_started_or_recreated(site: Site) -> None:
    site.run("start")
    site.run("test")
    site.run("stop")

    for line in site.calls.splitlines():
        words = line.split()[1:]
        assert words[0] not in {"build", "start", "stop", "restart", "kill", "update", "run"}, line
        if words[0] == "compose" and words[1] not in {"config", "ps"}:
            assert line.startswith("docker compose -p shop-test-site -f - "), line
    assert SECRET not in site.calls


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
    assert {name: images[name] for name in OWNERS_IMAGES} == OWNERS_IMAGES
    (own,) = set(images) - set(OWNERS_IMAGES)
    assert own.startswith("shop-test-site:")
    build = next(derived for derived in site.derived if derived["verb"] == "build")
    (service,) = build["services"].values()
    assert service["image"] == own
    assert service["build"]["dockerfile"] == "backend/Dockerfile"
    assert "tags" not in service["build"]


def test_copy_data_copies_the_real_database_and_does_not_migrate_it(site: Site) -> None:
    code, output = site.run("start", "--copy-data")

    assert code == 0, output
    databases = site.state["databases"]
    assert databases["app_e2e"]["content"] == "-- dump of app"
    assert databases["app"] == OWNERS_DATABASE["app"]
    assert "prestart" not in json.dumps(site.derived)
    assert "/app/media" in output  # uploaded files are not part of the copy


def test_a_service_shared_with_the_real_site_is_mentioned(site: Site) -> None:
    config = _config()
    config["services"]["redis"] = {"image": "redis"}
    config["services"]["backend"]["environment"]["QUEUE_URL"] = "redis://redis:6379/0"
    site.write(config=config)

    code, output = site.run("start")

    assert code == 0, output
    assert "redis" in next(line for line in output.splitlines() if line.startswith("NOTE"))


# --- the real database is out of reach -------------------------------------------------


@pytest.mark.parametrize("command", ["start", "test"])
@pytest.mark.parametrize(
    "url",
    [
        "postgresql+psycopg://u:p@db/app?dbname=app",
        "postgresql://u:p@db/app?host=db.example.com",
        "postgresql://u:p@db/app?HOST=x",
        "postgresql://u:p@db/app?%64bname=app",
        "postgresql://u:p@db/app?hostaddr=10.0.0.1",
        "postgresql://u:p@db/app?port=6432",
        "postgresql://u:p@db/app?service=prod",
        "postgresql://u:p@db/app?options=-csearch_path%3Dx",
        "postgresql://u:p@db/app?sslmode=disable&dbname=app",
        "postgresql://u:p@db/app#x",
        "postgresql://u:p@db:5432,other:5432/app",
        "postgresql://u:p@db,other/app",
        "postgresql://u:p@db.example.com:5432/app",
        "postgresql://u:p@db:5432/",
        "sqlite:///app.db",
        "",
    ],
)
def test_it_refuses_an_address_that_can_lead_elsewhere(
    site: Site, url: str, command: str
) -> None:
    site.service("backend", environment={"DATABASE_URL": url})

    assert "DATABASE_URL" in site.refuses(command)


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("OTHER_URL", "postgresql://u:p@elsewhere:5432/app"),
        ("OTHER_URL", "postgresql://u:p@db:5432/analytics"),
        ("OTHER_URL", "postgresql+asyncpg://u:p@db/app?database=app"),
        ("DSN", "host=db dbname=app user=postgres"),
        ("SETTINGS", '{"url": "postgresql://u:p@db/app"}'),
        ("PGHOST", "elsewhere"),
        ("PGHOSTADDR", "10.0.0.1"),
        ("PGDATABASE", "app"),
        ("PGSERVICE", "prod"),
        ("PGOPTIONS", "-c search_path=x"),
        ("POSTGRES_DB", "app"),
        ("POSTGRES_SERVER", "db"),
        ("SELF_URL", "http://backend:8000/api"),
    ],
)
def test_it_refuses_any_other_way_to_the_real_data(site: Site, key: str, value: str) -> None:
    site.service("backend", environment={key: value})

    assert key in site.refuses("start")


@pytest.mark.parametrize("key", ["command", "entrypoint"])
@pytest.mark.parametrize(
    "words", ["DATABASE_URL=$$REAL exec fastapi run", "app --db postgresql://db/app", "PGHOST=x app"]
)
def test_it_refuses_a_command_that_chooses_the_database(site: Site, key: str, words: str) -> None:
    site.service("backend", **{key: ["sh", "-c", words]})

    assert "command" in site.refuses("start")


def test_stop_does_not_need_mailpit(site: Site) -> None:
    site.run("start")
    containers = site.state["containers"]
    containers[MAILPIT]["running"] = False
    site.write(containers=containers)

    code, output = site.run("stop")

    assert code == 0, output
    assert "app_e2e" not in site.state["databases"]


def test_it_refuses_a_database_container_that_connects_elsewhere(site: Site) -> None:
    site.service("db", environment={"PGHOST": "db.example.com"})

    assert "PGHOST" in site.refuses("start")
    assert "PGHOST" in site.refuses("stop")


@pytest.mark.parametrize("key", ["secrets", "configs"])
def test_it_refuses_mounted_secrets_it_cannot_judge(site: Site, key: str) -> None:
    site.service("backend", **{key: [{"source": "database_url"}]})

    assert key in site.refuses("start")


@pytest.mark.parametrize("name", ["db", "mailpit", "MailPit", "backend"])
@pytest.mark.parametrize("form", ["{}=192.0.2.123", "{}:192.0.2.123"])
def test_it_refuses_host_entries_for_the_database_and_mail(
    site: Site, name: str, form: str
) -> None:
    site.service("backend", extra_hosts=["other=10.0.0.1", form.format(name)])

    assert name.lower() in site.refuses("start").lower()


@pytest.mark.parametrize(
    "mount",
    [
        {"type": "bind", "source": "/var/run/docker.sock", "target": "/var/run/docker.sock"},
        {"type": "bind", "source": "/", "target": "/host", "read_only": True},
        {"type": "bind", "source": "FILE", "target": "/app/x.json"},
    ],
)
def test_it_refuses_mounts_that_reach_the_owners_files(site: Site, mount: dict) -> None:
    if mount["source"] == "FILE":
        mount = {**mount, "source": str(site.root / ".env")}
    site.service("backend", volumes=[mount])

    assert mount["target"] in site.refuses("start")


def test_writable_folders_become_throwaway_ones(site: Site) -> None:
    (site.root / "data").mkdir()
    bind = {"type": "bind", "source": str(site.root / "data"), "target": "/data"}
    not_yet = {"type": "bind", "source": str(site.root / "backend" / "new"), "target": "/new"}
    site.service(
        "backend",
        volumes=[
            bind,
            not_yet,
            {**bind, "target": "/ro", "read_only": True},
            {"type": "tmpfs", "target": "/scratch"},
        ],
    )

    code, output = site.run("start")

    assert code == 0, output
    assert site.up("site")["volumes"] == [
        {"type": "volume", "target": "/data"},
        {"type": "volume", "target": "/new"},
        {**bind, "target": "/ro", "read_only": True},
        {"type": "tmpfs", "target": "/scratch"},
    ]


def test_nothing_is_written_until_the_app_itself_proves_where_it_connects(site: Site) -> None:
    site.write(app_reaches="app")

    code, output = site.run("start")

    assert code == 3, output
    assert "real database" in output
    first = site.up("prepare")
    words = " ".join(first["entrypoint"])
    assert words.index("app.core.db") > 0
    assert words.index("&& bash scripts/prestart.sh") > words.index("python -c")
    assert not first.get("command")  # an entrypoint of the project's own must not run first
    site.assert_untouched()


# --- refusing what it did not make -------------------------------------------------------


@pytest.mark.parametrize("command", ["start", "test", "stop"])
@pytest.mark.parametrize("where", ["compose", "postgres_db", "dotenv"])
def test_it_refuses_when_the_project_itself_uses_app_e2e(
    site: Site, command: str, where: str
) -> None:
    if where == "compose":
        site.service("backend", environment={"DATABASE_URL": "postgresql://u:p@db:5432/app_e2e"})
    elif where == "postgres_db":
        site.service("db", environment={"POSTGRES_DB": "app_e2e"})
    else:
        (site.root / ".env").write_text("DATABASE_URL='postgresql://u:p@localhost/app_e2e?x=1'\n")

    assert "app_e2e" in site.refuses(command)


@pytest.mark.parametrize("command", ["start", "test", "stop"])
@pytest.mark.parametrize("comment", ["", "my notes", "dev-ready Test Site", f"{MARKER} of other"])
def test_a_database_without_its_mark_is_refused_and_left_alone(
    site: Site, command: str, comment: str
) -> None:
    mine = {"comment": comment, "content": "mine"}
    site.write(databases={**OWNERS_DATABASE, "app_e2e": mine})

    output = site.refuses(command)

    assert "app_e2e" in output and "mark" in output
    assert "ask the user" in output.lower()


def test_containers_count_as_its_own_only_with_label_and_project(site: Site) -> None:
    other = _container("x", project="mine", **{"dev-ready.test-site": "shop"})
    containers = {**site.owners_containers, "other": other}
    site.write(containers=containers)

    assert site.run("start")[0] == 0
    assert site.run("stop")[0] == 0

    assert site.state["containers"] == containers


def test_a_compose_project_it_did_not_make_is_never_touched(site: Site) -> None:
    site.write(
        containers={**site.owners_containers, "theirs": _container("web", project="shop-test-site")}
    )

    for command in ("start", "test", "stop"):
        assert "shop-test-site" in site.refuses(command)


def test_only_sessions_of_the_run_that_left_the_site_are_ended(site: Site) -> None:
    site.run("start")
    run = re.search(r"run (\w+)", site.state["databases"]["app_e2e"]["comment"]).group(1)
    site.run("stop")

    ended = (site.home / "ended.log").read_text().split()
    assert set(ended) == {f"dev-ready-test-site-{run}"}


def test_a_run_killed_between_creating_and_marking_is_refused_not_removed(site: Site) -> None:
    site.write(die_after_create=True)
    site.popen("start").communicate(timeout=60)
    site.write(die_after_create=False)
    assert site.state["databases"]["app_e2e"]["comment"] == ""

    for command in ("start", "test", "stop"):
        code, output = site.run(command)
        assert code == 3, output
        assert "killed" in output
    assert "app_e2e" in site.state["databases"]


@pytest.mark.parametrize(
    "stopped", [{"daemon": False}, {"running": DB}, {"running": MAILPIT}]
)
def test_it_asks_for_the_app_to_be_started_first(site: Site, stopped: dict) -> None:
    if "running" in stopped:
        containers = site.state["containers"]
        containers[stopped["running"]]["running"] = False
        stopped = {"containers": containers}
    site.write(**stopped)

    code, output = site.run("start")

    assert code == 4, output
    assert "start_app.py" in output
    assert "app_e2e" not in site.state["databases"]


# --- what is printed ----------------------------------------------------------------


def test_compose_errors_are_never_printed(site: Site) -> None:
    for needle in ("compose config", " up -d ", "compose ps"):
        site.write(fail=[needle])
        code, output = site.run("start")  # `run` also checks for the secret
        assert code in {1, 4}, output
        assert "stub failure" not in output


def test_a_config_error_says_what_to_check(site: Site) -> None:
    site.write(fail=["compose config"])

    code, output = site.run("start")

    assert code == 1
    assert ".env" in output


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


def _hosts(site: Site) -> list[str]:
    return [port["host_ip"] for port in site.up("site")["ports"]]


def _start_on_linux(site: Site, *args: str) -> str:
    wrapper = site.home / "linux.py"
    wrapper.write_text(LINUX)
    done = subprocess.run(
        [sys.executable, str(wrapper), str(site.script), "start", *args],
        cwd=site.root, env=site.env, capture_output=True, text=True, timeout=60, check=False,
    )
    assert done.returncode == 0, done.stdout + done.stderr
    return done.stdout


def test_only_this_computer_can_open_it(site: Site) -> None:
    site.run("start", "--copy-data")

    assert _hosts(site) == ["127.0.0.1"]


def test_on_linux_only_the_docker_bridge_is_added(site: Site) -> None:
    site.write(engine="Ubuntu 24.04", gateway="172.17.0.1")

    output = _start_on_linux(site, "--copy-data")

    assert _hosts(site) == ["127.0.0.1", "172.17.0.1"]
    assert "http://host.docker.internal:" in output


@pytest.mark.parametrize("gateway", ["", "0.0.0.0", "8.8.8.8", "fd00::1", "192.0.2.77", "x"])
def test_on_linux_without_a_bridge_it_says_the_browser_tool_cannot_reach_it(
    site: Site, gateway: str
) -> None:
    site.write(engine="Ubuntu 24.04", gateway=gateway)

    output = _start_on_linux(site)

    assert _hosts(site) == ["127.0.0.1"]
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
    assert ran["env"]["MAILPIT_HOST"] == "http://127.0.0.1:18025"
    assert ran["env"]["PLAYWRIGHT_HTML_OPEN"] == "never"  # a report server would never exit
    assert ran["env"]["DATABASE_URL"] == ""
    assert ran["env"]["PGDATABASE"] is None
    assert ran["state"]["databases"]["app_e2e"]["content"] == "seeded"
    assert "Running 3 tests" in output
    site.assert_untouched()


def test_the_suite_never_reads_another_projects_mail(site: Site) -> None:
    site.write(mail_port="")

    assert "Mailpit's port 8025" in site.refuses("test")


# --- The built frontend talks to its own site only -----------------------------------------------


@pytest.mark.parametrize("arguments", [None, {"VITE_API_URL": "http://localhost:50000", "A": "b"}])
def test_the_frontend_is_built_for_its_own_site(
    without_bun: Site, arguments: dict[str, str] | None
) -> None:
    for name in ("backend", "playwright"):
        without_bun.service(name, build={"args": arguments})
    without_bun.write(images={**OWNERS_IMAGES, "shop-playwright": {}})

    assert without_bun.run("test")[0] == 0

    built = [each for each in without_bun.derived if each["verb"] == "build"]
    assert len(built) == 2
    for each in built:
        given = each["services"][each["service"]]["build"]["args"]
        assert given == {**(arguments or {}), "VITE_API_URL": ""}


@pytest.mark.parametrize("command", ["start", "test"])
def test_a_built_frontend_with_another_address_is_refused(site: Site, command: str) -> None:
    site.write(prepare_exit=77, log="frontend: contains //localhost:50000")

    code, output = site.run(command)

    assert code == 3, output
    assert "contains //localhost:50000" in output
    assert "Test Site:" not in output and "Browser Tool:" not in output
    assert not (site.home / "bunx.json").exists()
    site.assert_untouched()


FAKE_APP = {
    "sqlalchemy.py": (
        "import os\ntext = str\n"
        "class create_engine:\n"
        "    def __init__(self, url): pass\n"
        "    def __enter__(self): return self\n"
        "    def __exit__(self, *_): pass\n"
        "    def connect(self): return self\n"
        "    def scalar(self, _): return os.environ['MARK']\n"
    ),
    "app/__init__.py": "",
    "app/core/__init__.py": "",
    "app/core/config.py": "from types import SimpleNamespace\nsettings = SimpleNamespace(DATABASE_URL='')\n",
    "app/core/db.py": "from sqlalchemy import create_engine\nengine = create_engine('')\n",
}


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
    (site.root / "frontend" / "src").mkdir()
    (site.root / "frontend" / ".env").write_text("VITE_API_URL=http://localhost:8000\n")
    (site.root / "frontend" / ".env.production").write_text(
        "VITE_API_URL='https://staging.example/b$1'\n", encoding="utf-8"
    )
    site.service("backend", build={"args": {"VITE_API_URL": "https://args.example/"}})
    assert site.run("start")[0] == 0
    probe = site.up("prepare")["entrypoint"][-1].replace("$$", "$")
    inside = tmp_path / "inside"
    for name, body in FAKE_APP.items():
        (inside / name).parent.mkdir(parents=True, exist_ok=True)
        (inside / name).write_text(body, encoding="utf-8")
    if bundle is not None:
        (inside / "app" / "frontend" / "assets").mkdir(parents=True)
        (inside / "app" / "frontend" / "index.html").write_text("<html></html>")
        (inside / "app" / "frontend" / "assets" / "index.js").write_text(bundle, encoding="utf-8")
    mark = site.state["databases"]["app_e2e"]["comment"]

    done = subprocess.run(
        [sys.executable, "-c", probe], cwd=inside, env={"MARK": mark},
        capture_output=True, text=True, timeout=30, check=False,
    )

    assert done.returncode == (77 if found else 0), done
    assert (found or "") in done.stdout


def test_links_the_backend_makes_stay_on_the_test_site(site: Site) -> None:
    links = {
        "SUCCESS_URL": "http://localhost:8000/thanks",
        "ORIGINS": "http://127.0.0.1:8000,http://localhost:80001",
    }
    site.service("backend", environment=links)

    _, output = site.run("start")

    base = re.search(r"Test Site: +(\S+)", output).group(1)
    environment = site.up("site")["environment"]
    assert environment["SUCCESS_URL"] == f"{base}/thanks"
    assert environment["ORIGINS"] == f"{base},http://localhost:80001"


def test_a_backend_without_a_port_keeps_its_links(site: Site) -> None:
    site.service("backend", ports=[], environment={"SHOP_URL": "http://localhost:5173"})

    assert site.run("start")[0] == 0
    assert site.up("site")["environment"]["SHOP_URL"] == "http://localhost:5173"


@pytest.mark.parametrize("value", ["http://host.docker.internal:8000/x", "host.docker.internal:8000"])
def test_it_refuses_the_owners_backend_by_its_port_on_this_computer(site: Site, value: str) -> None:
    site.service("backend", environment={"CALLBACK_URL": value})

    assert "real site's backend" in site.refuses("start")


def test_failing_tests_keep_their_exit_code_and_still_clean_up(site: Site) -> None:
    code, _ = site.run("test", BUNX_EXIT="1")

    assert code == 1
    site.assert_untouched()


@pytest.mark.parametrize(
    "change",
    [
        {"prepare_exit": 1},
        {"site_dies": True},
        {"fail": ["-f - build"]},
        {"fail": ["COMMENT ON"]},
        {"fail": ["pg_dump"], "copy": True},
        {"dump_exit": 124, "copy": True},
    ],
)
def test_a_start_that_fails_leaves_nothing_behind(site: Site, change: dict) -> None:
    copy = change.get("copy", False)
    site.write(**{key: value for key, value in change.items() if key != "copy"})

    code, output = site.run("start", *(["--copy-data"] if copy else []))

    assert code == 1, output
    assert "FAIL" in output
    site.assert_untouched()


def test_copying_has_a_time_limit_on_both_sides(site: Site) -> None:
    text = site.script.read_text()
    assert "COPY_SECONDS = 600" in text and "COPY_GRACE = 15" in text
    site.script.write_text(
        text.replace("COPY_SECONDS = 600", "COPY_SECONDS = 1").replace(
            "COPY_GRACE = 15", "COPY_GRACE = 0"
        )
    )
    site.write(slow={"pg_dump": 30})

    started = time.monotonic()
    code, output = site.run("start", "--copy-data")

    assert code == 1, output
    assert "did not finish" in output
    assert time.monotonic() - started < 25
    dump = next(line for line in site.calls.splitlines() if "pg_dump" in line)
    load = next(line for line in site.calls.splitlines() if "--single-transaction" in line)
    assert " timeout 1 pg_dump " in dump and "--lock-wait-timeout=10000" in dump
    assert " timeout 1 psql " in load
    # The server ends both jobs too: the names of their sessions carry this run's number.
    (name,) = set((site.home / "ended.log").read_text().split())
    assert f"PGAPPNAME={name} " in dump and f"PGAPPNAME={name} " in load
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
    site.write(slow={"DROP DATABASE": 1})
    process = site.popen("test", BUNX_SLEEP="60")
    _wait_for(lambda: (site.home / "bunx.json").exists())
    process.send_signal(signal.SIGINT)
    _wait_for(lambda: (site.home / "slow").exists())
    process.send_signal(signal.SIGTERM)
    process.communicate(timeout=60)

    assert process.returncode == 128 + signal.SIGINT
    site.assert_untouched()


@pytest.mark.parametrize("moment", ["CREATE DATABASE", "up -d", "-f - build", "pg_dump"])
def test_an_interrupt_during_the_start_cleans_up(site: Site, moment: str) -> None:
    site.write(slow={moment: 1})
    process = site.popen("start", *(["--copy-data"] if moment == "pg_dump" else []))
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
    assert "app_e2e" in site.state["databases"]
    assert len(site.state["containers"]) > len(site.owners_containers)
    assert len(site.state["images"]) > len(OWNERS_IMAGES)

    code, output = site.run("test")

    assert code == 0, output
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
    finally:
        process.send_signal(signal.SIGTERM)
        process.communicate(timeout=60)
    site.assert_untouched()


# --- without Bun on this computer ------------------------------------------------------


@pytest.fixture
def without_bun(site: Site) -> Site:
    (site.root / "frontend" / "node_modules" / "@playwright" / "test").rmdir()
    return site


def test_without_local_playwright_the_projects_own_image_runs_the_suite(without_bun: Site) -> None:
    site = without_bun
    images = {**OWNERS_IMAGES, "shop-playwright": {"id": "sha256:runner"}}
    site.write(images=images)
    (site.root / "frontend" / "test-results").mkdir()
    results = {"type": "bind", "source": str(site.root / "frontend" / "test-results")}
    site.service(
        "playwright",
        volumes=[
            {"type": "volume", "source": "media", "target": "/media"},
            {**results, "target": "/app/frontend/test-results"},
        ],
    )

    code, output = site.run("test", "--workers=2")

    assert code == 0, output
    assert "3 passed" in output
    service = site.up("tests")
    assert service["command"] == ["bunx", "playwright", "test", "--workers=2"]
    base = service["environment"]["PLAYWRIGHT_BASE_URL"]
    assert re.fullmatch(r"http://[\w-]{12}:8000", base) and "backend" not in base
    assert service["environment"]["VITE_API_URL"] == base
    assert service["environment"]["MAILPIT_HOST"] == f"http://{MAILPIT[:12]}:8025"
    assert service["volumes"] == [
        {"type": "volume", "target": "/media"},
        {"type": "volume", "target": "/app/frontend/test-results"},
    ]
    assert not {"ports", "depends_on"} & set(service)
    assert site.state["images"] == images


@pytest.mark.parametrize(
    "change",
    [
        {"environment": {"DATABASE_URL": "postgresql://db/other"}},
        {"environment": {"DATABASE_URL": "postgresql://u:p@db/app?dbname=app"}},
        {"environment": {"PGDATABASE": "app"}},
        {"environment": {"API": "http://backend:8000"}},
        {"environment": {"API": "http://host.docker.internal:8000"}},
        {"extra_hosts": ["mailpit=192.0.2.1"]},
        {"secrets": [{"source": "x"}]},
        {"volumes": [{"type": "bind", "source": "/var/run/docker.sock", "target": "/s"}]},
    ],
)
def test_the_browser_runner_is_kept_apart_like_the_backend(
    without_bun: Site, change: dict
) -> None:
    without_bun.service("playwright", **change)

    without_bun.refuses("test", "--build-runner")


def test_the_browser_runners_database_address_is_the_test_database(without_bun: Site) -> None:
    without_bun.service("playwright", environment={"DATABASE_URL": "postgresql://postgres@db/app"})

    code, output = without_bun.run("test", "--build-runner")

    assert code == 0, output
    address = without_bun.up("tests")["environment"]["DATABASE_URL"]
    assert address == f"postgresql://postgres@{DB[:12]}/app_e2e"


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
    for arguments in ((), ("remove",), ("start", "--copy"), ("stop", "x"), ("start", "x")):
        code, _ = site.run(*arguments)
        assert code == 2
    assert site.calls == ""


def test_the_script_is_standard_library_and_parses_on_python_39(site: Site) -> None:
    import ast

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
