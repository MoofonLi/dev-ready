"""Black-box seam for the generated Test Site script (FR-96).

Renders the overlay into ``tmp_path`` and runs
``.agents/skills/verify/scripts/test_site.py`` against a stub ``docker`` that keeps
the state of databases and containers in a JSON file, so every test can compare
what exists before and after. No Docker, no network beyond ``127.0.0.1``.
"""

from __future__ import annotations

import json
import os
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
    state_file.write_text(json.dumps(state))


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

if args[:1] == ["info"]:
    leave(0 if state["daemon"] else 1)
if args[:1] == ["ps"]:
    wanted = dict(re.findall(r"label=([\w.-]+)=(\S+)", line))
    ids = [
        name
        for name, box in state["containers"].items()
        if all(box["labels"].get(key) == value for key, value in wanted.items())
        and ("-a" in args or "-aq" in args or box["running"])
    ]
    leave(0, "\n".join(ids))
if args[:1] == ["rm"]:
    for name in args[1:]:
        box = state["containers"].pop(name, None)
        if box and box.get("pid"):
            try:
                os.kill(box["pid"], 9)
            except OSError:
                pass
    save()
    leave()
if args[:1] == ["logs"]:
    leave(0, "Traceback: boom " + state["secret"])
if args[:2] == ["image", "inspect"]:
    leave(0 if args[2] in state["images"] else 1)
if args[:2] == ["compose", "config"]:
    leave(0, json.dumps(state["config"]))
if args[:2] == ["compose", "build"]:
    leave()
if args[:2] == ["compose", "ps"]:
    leave(0, "\n".join(state["running"]))

if args[:2] == ["compose", "exec"]:
    if "pg_dump" in args:
        leave(0, "-- dump of " + args[-1])
    if "psql" not in args:
        leave(1, err="unexpected exec")
    if "-c" not in args:  # the copy arrives on standard input
        target = args[args.index("-d") + 1]
        state["databases"][target]["content"] = sys.stdin.read().strip()
        save()
        leave()
    for index, word in enumerate(args):
        if word != "-c":
            continue
        sql = args[index + 1]
        found = re.search(r'(?:DATABASE|datname =) "?\'?(\w+)', sql)
        name = found.group(1) if found else ""
        if sql.startswith("CREATE DATABASE"):
            if name in state["databases"]:
                leave(1, err="already exists")
            state["databases"][name] = {"comment": "", "allow": False, "limit": 97, "content": ""}
            save()
            if state.get("die_after_create"):
                os.kill(int(os.environ["STUB_PARENT_FILE"] and open(os.environ["STUB_PARENT_FILE"]).read()), 9)
                leave(1)
        elif sql.startswith("COMMENT ON DATABASE"):
            state["databases"][name]["comment"] = re.search(r"IS '(.*)'", sql).group(1)
            save()
        elif sql.startswith("ALTER DATABASE"):
            state["databases"][name].update(allow=True, limit=-1)
            save()
        elif sql.startswith("DROP DATABASE"):
            state["databases"].pop(re.search(r'"?(app_e2e)"?', sql).group(1), None)
            save()
        elif "FROM pg_database" in sql:
            box = state["databases"].get(name)
            if box:
                print("|".join(["t" if box["allow"] else "f", str(box["limit"]), box["comment"]]))
        elif "pg_terminate_backend" in sql:
            pass
        else:
            leave(1, err="unexpected SQL " + sql)
    leave()

if args[:2] == ["compose", "-p"]:  # the Test Site's own Compose project, config on stdin
    config = json.loads(sys.stdin.read())
    with open(home / "derived.jsonl", "a") as log:
        log.write(json.dumps(config) + "\n")
    verb = args[args.index("-") + 1]
    service = args[-1]
    definition = config["services"][service]
    database = definition["environment"].get("DATABASE_URL", "").rsplit("/", 1)[-1]
    if verb == "run":
        if service == "prepare":
            state["containers"]["prepare-1"] = {
                "labels": {**definition["labels"], "com.docker.compose.project": args[2]},
                "running": True,
            }
            save()
            code = state.get("prepare_exit", 0)
            if "prestart" in " ".join(definition["command"]) and not code:
                state["databases"][database]["content"] = "seeded"
            if not state.get("keep_prepare"):
                state["containers"].pop("prepare-1")
            save()
            leave(code, err="prepare output " + state["secret"] if code else "")
        leave(state.get("browser_exit", 0), "3 passed")
    if verb == "up":
        port = int(definition["ports"][0]["published"])
        server = subprocess.Popen(
            [sys.executable, str(home / "server.py"), str(port)],
            start_new_session=True,
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        state["containers"]["site-1"] = {
            "labels": {**definition["labels"], "com.docker.compose.project": args[2]},
            "running": not state.get("site_dies"),
            "pid": server.pid,
        }
        if state.get("site_dies"):
            server.kill()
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
keys = ("PLAYWRIGHT_BASE_URL", "VITE_API_URL", "MAILPIT_HOST", "PLAYWRIGHT_HTML_OPEN", "DATABASE_URL")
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
                "build": {"context": "/x"},
                "develop": {"watch": []},
                "command": ["fastapi", "dev", "--host", "0.0.0.0"],
                "container_name": "shop-api",
                "restart": "always",
                "depends_on": {"db": {"condition": "service_healthy"}},
                "environment": {
                    "DATABASE_URL": url,
                    "REPORTS_URL": url.replace("postgresql", "postgresql+asyncpg"),
                    "OTHER_URL": "postgresql://u:p@elsewhere:5432/app",
                    "SMTP_HOST": "smtp.real.example",
                    "SMTP_PORT": "587",
                    "SMTP_USER": "real",
                    "SMTP_PASSWORD": SECRET,
                    "FASTAPI_ENV": "development",
                },
                "labels": {"traefik.enable": "true", "traefik.http.routers.x.rule": "Host(`x`)"},
                "networks": {"default": {"aliases": ["api"]}},
                "ports": [{"target": 8000, "published": "8000"}],
                "volumes": [
                    {"type": "volume", "source": "media", "target": "/app/media"},
                    {"type": "volume", "source": "media", "target": "/ro", "read_only": True},
                ],
            },
            "db": {
                "image": "postgres:18",
                "environment": {"POSTGRES_DB": "app"},
                "ports": [{"target": 5432, "published": "15432"}],
            },
            "mailpit": {"ports": [{"target": 8025, "published": "18025"}]},
            "playwright": {
                "build": {"dockerfile": "frontend/Dockerfile.playwright"},
                "environment": {"MAILPIT_HOST": "http://mailpit:8025", "CI": ""},
                "depends_on": {"backend": {}},
                "networks": {"default": None},
                "ports": [{"target": 9323, "published": "9323"}],
            },
        },
        "networks": {"default": {"name": "shop_default"}},
        "volumes": {"media": {"name": "shop_media"}},
    }


class Site:
    """One generated project, its stub Docker, and the state before and after."""

    def __init__(self, tmp_path: Path) -> None:
        self.root = tmp_path / "shop"
        self.home = tmp_path / "stub"
        self.home.mkdir()
        answers = Answers("shop", self.root, ProjectSelection.default_set(CATALOG))
        target = self.root / SCRIPT
        target.parent.mkdir(parents=True)
        target.write_bytes(build_overlay_content(answers, CATALOG)[SCRIPT.as_posix()])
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
            "STUB_PARENT_FILE": str(self.home / "parent"),
        }
        self.write(
            daemon=True,
            secret=SECRET,
            config=_config(),
            running=["backend", "db", "mailpit"],
            images=["shop-backend:latest"],
            databases={"app": {"comment": "", "allow": True, "limit": -1, "content": "owner"}},
            containers={
                "shop-backend-1": {
                    "labels": {"com.docker.compose.project": "shop"}, "running": True
                }
            },
        )

    def write(self, **changes: object) -> None:
        path = self.home / "state.json"
        state = json.loads(path.read_text()) if path.exists() else {}
        path.write_text(json.dumps({**state, **changes}), encoding="utf-8")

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
    def tests(self) -> dict:
        return json.loads((self.home / "bunx.json").read_text())

    def popen(self, *args: str, **env: str) -> subprocess.Popen[str]:
        process = subprocess.Popen(
            [sys.executable, str(self.root / SCRIPT), *args],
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

    def assert_untouched(self) -> None:
        """Only what the owner had is left, exactly as it was."""
        state = self.state
        assert state["databases"] == {
            "app": {"comment": "", "allow": True, "limit": -1, "content": "owner"}
        }
        assert list(state["containers"]) == ["shop-backend-1"]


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
    state = site.state
    assert state["databases"]["app_e2e"]["content"] == "seeded"
    assert state["databases"]["app_e2e"]["comment"].startswith(MARKER)
    assert state["databases"]["app_e2e"]["allow"] is True
    assert state["databases"]["app"]["content"] == "owner"
    service = site.derived[-1]["services"]["test-site"]
    port = service["ports"][0]["published"]
    assert f"http://localhost:{port}" in output
    assert f"http://host.docker.internal:{port}" in output
    assert service["image"] == "shop-backend:latest"
    assert "docker compose build backend" in site.calls


def test_the_second_backend_shares_nothing_the_owner_would_notice(site: Site) -> None:
    site.run("start")

    derived = site.derived[-1]
    service = derived["services"]["test-site"]
    environment = service["environment"]
    assert environment["DATABASE_URL"].endswith("@db:5432/app_e2e")
    assert environment["REPORTS_URL"].endswith("@db:5432/app_e2e")
    assert environment["OTHER_URL"] == "postgresql://u:p@elsewhere:5432/app"
    assert environment["SMTP_HOST"] == "mailpit"
    assert environment["SMTP_PORT"] == "1025"
    assert environment["SMTP_TLS"] == environment["SMTP_SSL"] == "false"
    assert environment["SMTP_USER"] == environment["SMTP_PASSWORD"] == ""
    assert environment["FRONTEND_HOST"] == f"http://localhost:{service['ports'][0]['published']}"
    assert not {"container_name", "restart", "depends_on", "build", "develop"} & set(service)
    assert not any(key.startswith("traefik.http") for key in service["labels"])
    assert service["networks"] == {"default": None}
    assert derived["networks"] == {"default": {"name": "shop_default", "external": True}}
    # Uploads go to a throwaway volume; a read-only mount may stay.
    assert service["volumes"] == [
        {"type": "volume", "target": "/app/media"},
        {"type": "volume", "source": "media", "target": "/ro", "read_only": True},
    ]
    assert derived["volumes"] == {"media": {"name": "shop_media", "external": True}}


def test_the_projects_own_containers_are_never_started_or_recreated(site: Site) -> None:
    site.run("start")
    site.run("test")
    site.run("stop")

    for line in site.calls.splitlines():
        if re_verb := [word for word in ("up", "run", "down", "restart", "stop") if f" {word} " in f"{line} "]:
            assert line.startswith("docker compose -p shop-test-site -f - "), (re_verb, line)
    assert SECRET not in site.calls


def test_stop_removes_the_container_and_the_database_only(site: Site) -> None:
    site.run("start")
    code, output = site.run("stop")

    assert code == 0, output
    site.assert_untouched()
    code, output = site.run("stop")
    assert code == 0
    assert "nothing" in output.lower()


def test_copy_data_copies_the_real_database_and_does_not_migrate_it(site: Site) -> None:
    code, output = site.run("start", "--copy-data")

    assert code == 0, output
    state = site.state
    assert state["databases"]["app_e2e"]["content"] == "-- dump of app"
    assert state["databases"]["app"]["content"] == "owner"
    assert not any("prestart" in json.dumps(derived) for derived in site.derived)
    assert "/app/media" in output  # uploaded files are not part of the copy


# --- refusing -----------------------------------------------------------------------


@pytest.mark.parametrize("command", ["start", "test", "stop"])
@pytest.mark.parametrize("where", ["compose", "postgres_db", "dotenv"])
def test_it_refuses_when_the_project_itself_uses_app_e2e(
    site: Site, command: str, where: str
) -> None:
    config = _config()
    owner = {"comment": f"{MARKER}: x", "allow": True, "limit": -1, "content": "owner"}
    if where == "compose":
        config["services"]["backend"]["environment"]["DATABASE_URL"] = (
            f"postgresql://postgres:{SECRET}@db:5432/app_e2e"
        )
    elif where == "postgres_db":
        config["services"]["db"]["environment"]["POSTGRES_DB"] = "app_e2e"
    else:
        (site.root / ".env").write_text("DATABASE_URL='postgresql://u:p@localhost/app_e2e?x=1'\n")
    site.write(config=config, databases={"app_e2e": owner})

    code, output = site.run(command)

    assert code == 3, output
    assert "app_e2e" in output
    assert site.state["databases"] == {"app_e2e": owner}


@pytest.mark.parametrize("command", ["start", "test", "stop"])
def test_a_database_it_did_not_make_is_never_removed(site: Site, command: str) -> None:
    mine = {"comment": "my notes", "allow": True, "limit": -1, "content": "mine"}
    site.write(databases={**site.state["databases"], "app_e2e": mine})

    code, output = site.run(command)

    assert code == 3, output
    assert site.state["databases"]["app_e2e"] == mine
    assert "not made by" in output


def test_a_compose_project_it_did_not_make_is_never_touched(site: Site) -> None:
    other = {"labels": {"com.docker.compose.project": "shop-test-site"}, "running": True}
    site.write(containers={**site.state["containers"], "theirs": other})

    code, output = site.run("start")

    assert code == 3, output
    assert site.state["containers"]["theirs"] == other


@pytest.mark.parametrize(
    "url",
    [
        "postgresql://u:p@db.example.com:5432/app",
        "postgresql://u:p@db:5432/",
        "sqlite:///app.db",
        "",
    ],
)
def test_it_refuses_a_database_it_cannot_reach_through_compose(site: Site, url: str) -> None:
    config = _config()
    config["services"]["backend"]["environment"]["DATABASE_URL"] = url
    site.write(config=config)

    code, output = site.run("start")

    assert code == 3, output
    site.assert_untouched()


def test_it_refuses_when_the_backend_would_not_use_the_test_database(site: Site) -> None:
    site.write(prepare_exit=78)

    code, output = site.run("start")

    assert code == 1
    assert "does not use" in output
    site.assert_untouched()


@pytest.mark.parametrize(
    "change", [{"daemon": False}, {"running": ["backend", "mailpit"]}, {"running": ["db"]}]
)
def test_it_asks_for_the_app_to_be_started_first(site: Site, change: dict) -> None:
    site.write(**change)

    code, output = site.run("start")

    assert code == 4, output
    assert "app_e2e" not in site.state["databases"]


# --- test ---------------------------------------------------------------------------


def test_test_points_the_suite_at_the_test_site_and_removes_it(site: Site) -> None:
    code, output = site.run("test", "tests/login.spec.ts", "--workers", "2")

    assert code == 0, output
    ran = site.tests
    assert ran["args"] == ["playwright", "test", "tests/login.spec.ts", "--workers", "2"]
    assert Path(ran["cwd"]).name == "frontend"
    assert ran["answer"] == "true"
    base = ran["env"]["PLAYWRIGHT_BASE_URL"]
    assert ran["env"]["VITE_API_URL"] == base != "http://localhost:8000"
    assert ran["env"]["MAILPIT_HOST"] == "http://localhost:18025"
    assert ran["env"]["PLAYWRIGHT_HTML_OPEN"] == "never"  # a report server would never exit
    assert ran["env"]["DATABASE_URL"].endswith("@localhost:15432/app_e2e")
    assert ran["state"]["databases"]["app_e2e"]["content"] == "seeded"
    assert "Running 3 tests" in output
    site.assert_untouched()


def test_failing_tests_keep_their_exit_code_and_still_clean_up(site: Site) -> None:
    code, _ = site.run("test", BUNX_EXIT="1")

    assert code == 1
    site.assert_untouched()


@pytest.mark.parametrize(
    "change",
    [
        {"prepare_exit": 1, "keep_prepare": True},
        {"site_dies": True},
        {"fail": ["compose build"]},
        {"fail": ["COMMENT ON"]},
        {"fail": ["pg_dump"], "copy": True},
    ],
)
def test_a_start_that_fails_leaves_nothing_behind(site: Site, change: dict) -> None:
    copy = change.pop("copy", False)
    site.write(**change)

    code, output = site.run("start", *(["--copy-data"] if copy else []))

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
    site.write(slow={"DROP DATABASE": 1})
    process = site.popen("test", BUNX_SLEEP="60")
    _wait_for(lambda: (site.home / "bunx.json").exists())
    process.send_signal(signal.SIGINT)
    _wait_for(lambda: (site.home / "slow").exists())
    process.send_signal(signal.SIGTERM)
    process.communicate(timeout=60)

    assert process.returncode == 128 + signal.SIGINT
    site.assert_untouched()


@pytest.mark.parametrize("moment", ["CREATE DATABASE", "run --rm -T prepare", "compose build"])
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
    assert "app_e2e" in site.state["databases"]
    assert "site-1" in site.state["containers"]

    code, output = site.run("test")

    assert code == 0, output
    site.assert_untouched()


def test_a_run_killed_between_creating_and_marking_is_recognised(site: Site) -> None:
    half_made = {"comment": "", "allow": False, "limit": 97, "content": ""}
    site.write(databases={**site.state["databases"], "app_e2e": half_made})

    code, output = site.run("start")

    assert code == 0, output
    assert site.state["databases"]["app_e2e"]["content"] == "seeded"


def test_two_runs_at_once_do_not_remove_each_other(site: Site) -> None:
    process = site.popen("test", BUNX_SLEEP="60")
    _wait_for(lambda: (site.home / "bunx.json").exists())
    try:
        for command in ("start", "test", "stop"):
            code, output = site.run(command)
            assert code == 3, output
            assert "already" in output
        assert "app_e2e" in site.state["databases"]
    finally:
        process.send_signal(signal.SIGTERM)
        process.communicate(timeout=60)
    site.assert_untouched()


# --- without Bun on this computer ------------------------------------------------------


def test_without_local_playwright_the_projects_own_image_runs_the_suite(site: Site) -> None:
    (site.root / "frontend" / "node_modules" / "@playwright" / "test").rmdir()
    site.write(images=["shop-backend:latest", "shop-playwright"])

    code, output = site.run("test", "--workers=2")

    assert code == 0, output
    assert "docker compose build playwright" in site.calls
    service = site.derived[-1]["services"]["browser-tests"]
    assert service["command"] == ["bunx", "playwright", "test", "--workers=2"]
    assert service["environment"]["PLAYWRIGHT_BASE_URL"] == "http://test-site:8000"
    assert service["environment"]["VITE_API_URL"] == "http://test-site:8000"
    assert service["environment"]["MAILPIT_HOST"] == "http://mailpit:8025"
    assert not {"ports", "depends_on", "build"} & set(service)
    site.assert_untouched()


def test_a_large_download_needs_the_users_word(site: Site) -> None:
    (site.root / "frontend" / "node_modules" / "@playwright" / "test").rmdir()

    code, output = site.run("test")

    assert code == 4, output
    assert "ask the user" in output.lower()
    assert "--build-runner" in output
    assert "compose build" not in site.calls
    site.assert_untouched()

    code, output = site.run("test", "--build-runner")
    assert code == 0, output


def test_usage_errors_change_nothing(site: Site) -> None:
    for arguments in ((), ("remove",), ("start", "--copy")):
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
