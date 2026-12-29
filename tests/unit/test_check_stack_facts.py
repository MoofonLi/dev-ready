"""Offline tests for scripts/check_stack_facts.py."""

from __future__ import annotations

import importlib.util
import json
import re
import shutil
from pathlib import Path

import pytest

from dev_ready.overlay.code_rules import render_code_rules
from dev_ready.upstream_edits import UPSTREAM_EDITS
from project_factory import write_upstream_workflows

_SCRIPT_PATH = Path(__file__).resolve().parents[2] / "scripts" / "check_stack_facts.py"
_spec = importlib.util.spec_from_file_location("check_stack_facts", _SCRIPT_PATH)
assert _spec is not None and _spec.loader is not None
check_stack_facts = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(check_stack_facts)

_FEATURE_PAGES = _SCRIPT_PATH.parents[1] / "src" / "dev_ready" / "templates" / "docs" / "features"

_AGENTS = """\
FastAPI SQLModel PostgreSQL Pydantic Alembic
React TypeScript Vite Tailwind CSS shadcn/ui
TanStack Query TanStack Router TanStack Table react-hook-form zod
Docker Compose Traefik
database
python3 .agents/start/start_app.py docker compose watch
python3 .agents/skills/verify/scripts/verify_app.py python3 .agents/skills/verify/scripts/test_site.py
scripts/tests-start.sh scripts/lint.sh scripts/format.sh scripts/generate-client.sh
fastapi dev app/main.py bun install bun run dev bunx vite build pytest with coverage
biome check ./ biome format --write ./
pytest coverage ruff check ruff format mypy ty Bun Playwright biome tsc 90%
live services generated frontend API client generated route tree Alembic migration
backend tests mirror FastAPI application React application SQLModel models Alembic migrations
Backend Frontend Infra
backend/ frontend/ app/main.py http://localhost:8000
compose.yml compose.override.yml
fastapi/full-stack-fastapi-template
tsconfig.build.json
deployment.md deployment-docker-compose.md FastAPI Cloud
"""


_UPSTREAM_SUPERUSER_EMAIL = "admin@example.com"
_CHANGING_CONFIGURATION = """\
## Changing configuration

`.env` holds passwords for local development (`FASTAPI_ENV=development`). Git ignores it.
`.env.example` is tracked.
The backend creates the superuser on first start and the user is looked up by email.
Local Compose captures email in Mailpit.
Keep deployment secrets where `deployment.md` and `deployment-docker-compose.md` specify, never in `.env`.
"""
_DEPLOYMENT_CONFIGURATION = """\
## Deployment configuration

Local Compose captures email with Mailpit. For production email and error reporting, configure `SMTP_HOST`, `SMTP_USER`, `SMTP_PASSWORD`, `EMAILS_FROM_EMAIL`, and `SENTRY_DSN` through `deployment.md` or `deployment-docker-compose.md` rather than storing live secrets in `.env`.
"""

_FIXED_STACK_FACTS = """\
Every dev-ready project uses FastAPI, React, PostgreSQL, and Docker Compose.
Every dev-ready project has a frontend.
The frontend is React.
"""
_README_STACK_SENTENCE = (
    "Every generated project is FastAPI, React, PostgreSQL, and Docker Compose "
    "at a pinned commit.\n"
)


def _write_repository(
    tmp_path: Path,
    *,
    skill_text: str = _FIXED_STACK_FACTS,
    readme_text: str | None = _README_STACK_SENTENCE,
) -> Path:
    repository = tmp_path / "repository"
    skill = repository / "skills" / "dev-ready" / "SKILL.md"
    skill.parent.mkdir(parents=True)
    skill.write_text(skill_text, encoding="utf-8")
    if readme_text is not None:
        (repository / "README.md").write_text(readme_text, encoding="utf-8")
    return repository


def _write_project(
    tmp_path: Path,
    *,
    agents: str = _AGENTS,
    env_email: str | None = _UPSTREAM_SUPERUSER_EMAIL,
    readme_email: str | None = _UPSTREAM_SUPERUSER_EMAIL,
) -> Path:
    project = tmp_path / "project"
    (project / "backend" / "scripts").mkdir(parents=True)
    (project / "backend" / "app" / "core").mkdir(parents=True)
    (project / "backend" / "app" / "api" / "routes").mkdir(parents=True)
    (project / "backend" / "app" / "alembic").mkdir(parents=True)
    (project / "backend" / "tests").mkdir()
    (project / "frontend" / "src" / "client").mkdir(parents=True)
    (project / ".github" / "workflows").mkdir(parents=True)
    (project / ".agents" / "skills" / "deploy").mkdir(parents=True)

    (project / "AGENTS.md").write_text(
        agents + "\n" + _CHANGING_CONFIGURATION, encoding="utf-8"
    )
    readme_login = f"- **Email**: `{readme_email}`\n" if readme_email else ""
    (project / "README.md").write_text(
        "https://github.com/fastapi/full-stack-fastapi-template\n"
        + readme_login
        + _DEPLOYMENT_CONFIGURATION,
        encoding="utf-8",
    )
    if env_email is not None:
        (project / ".env").write_text(
            f"SECRET_KEY=changethis\nFIRST_SUPERUSER={env_email}\n"
            "FIRST_SUPERUSER_PASSWORD=changethis\n"
            "SMTP_HOST=localhost\n"
            "EMAILS_FROM_EMAIL=info@example.com\n"
            "SMTP_TLS=False\nSMTP_PORT=1025\nFASTAPI_ENV=development\n",
            encoding="utf-8",
        )
    (project / "backend" / "pyproject.toml").write_text(
        """\
dependencies = ["fastapi", "sqlmodel", "psycopg", "pydantic", "alembic"]
dev = ["pytest", "mypy", "ty", "ruff", "coverage"]
strict = true
""",
        encoding="utf-8",
    )
    (project / "backend" / "app" / "main.py").write_text(
        "from fastapi import FastAPI\n"
        "import sentry_sdk\n"
        "from app.api.main import api_router\n"
        "from app.core.config import settings\n\n"
        'FRONTEND_DIR = Path(__file__).parent / "frontend"\n'
        "if settings.SENTRY_DSN and settings.FASTAPI_ENV != \"development\":\n"
        "    sentry_sdk.init(dsn=str(settings.SENTRY_DSN), enable_tracing=True)\n\n"
        "app = FastAPI()\n"
        "app.add_middleware(CORSMiddleware, allow_origins=[settings.FRONTEND_HOST])\n"
        "app.include_router(api_router, prefix=settings.API_V1_STR)\n"
        'app.frontend("/", directory=FRONTEND_DIR)\n',
        encoding="utf-8",
    )
    (project / "backend" / "app" / "api" / "main.py").write_text(
        "from fastapi import APIRouter\n"
        "from app.api.routes import utils\n"
        "api_router = APIRouter()\n"
        "api_router.include_router(utils.router)\n",
        encoding="utf-8",
    )
    (project / "backend" / "app" / "api" / "routes" / "utils.py").write_text(
        "from fastapi import APIRouter\n"
        'router = APIRouter(prefix="/utils", tags=["utils"])\n'
        '@router.get("/health-check/")\n'
        "async def health_check() -> bool:\n"
        "    return True\n",
        encoding="utf-8",
    )
    (project / "backend" / "app" / "utils.py").write_text(
        "mail_from=(settings.EMAILS_FROM_NAME, settings.EMAILS_FROM_EMAIL)\n"
        "smtp_options = {\"host\": settings.SMTP_HOST, \"port\": settings.SMTP_PORT}\n"
        "if settings.SMTP_TLS:\n"
        "    smtp_options[\"tls\"] = True\n"
        "elif settings.SMTP_SSL:\n"
        "    smtp_options[\"ssl\"] = True\n"
        "if settings.SMTP_USER:\n"
        "    smtp_options[\"user\"] = settings.SMTP_USER\n"
        "if settings.SMTP_PASSWORD:\n"
        "    smtp_options[\"password\"] = settings.SMTP_PASSWORD\n"
        "message.send(to=email_to, smtp=smtp_options)\n",
        encoding="utf-8",
    )
    (project / "backend" / "app" / "models.py").write_text(
        "from sqlmodel import SQLModel\n",
        encoding="utf-8",
    )
    (project / "backend" / "app" / "core" / "config.py").write_text(
        'env_file="../.env"\n'
        'API_V1_STR: str = "/api/v1"\n'
        "DATABASE_URL: PostgresDsn\n"
        'FRONTEND_HOST: str = "http://localhost:5173"\n'
        'FASTAPI_ENV: Literal["development"] | None = None\n'
        "FIRST_SUPERUSER: EmailStr\n"
        "FIRST_SUPERUSER_PASSWORD: str\n"
        "SMTP_TLS: bool = True\nSMTP_SSL: bool = False\nSMTP_PORT: int = 587\n"
        "SMTP_HOST: str | None = None\nSMTP_USER: str | None = None\n"
        "SMTP_PASSWORD: str | None = None\nEMAILS_FROM_EMAIL: EmailStr | None = None\n"
        "SENTRY_DSN: HttpUrl | None = None\n"
        "settings = Settings()\n",
        encoding="utf-8",
    )
    (project / "backend" / "app" / "core" / "db.py").write_text(
        "engine = create_engine(str(settings.DATABASE_URL))\n"
        "select(User).where(User.email == settings.FIRST_SUPERUSER)\n"
        "if not user:\n"
        "password=settings.FIRST_SUPERUSER_PASSWORD\n"
        "is_superuser=True\n",
        encoding="utf-8",
    )
    script_contents = {
        "prestart.sh": (
            "#!/bin/sh\nalembic upgrade head\npython app/initial_data.py\n"
        ),
        "tests-start.sh": "#!/bin/sh\nbash scripts/test.sh\n",
        "test.sh": "#!/bin/sh\ncoverage run -m pytest\n",
        "lint.sh": ("#!/bin/sh\nmypy app\nty check app\nruff check app\nruff format app --check\n"),
        "format.sh": "#!/bin/sh\nruff format app scripts\n",
    }
    for script, content in script_contents.items():
        (project / "backend" / "scripts" / script).write_text(content, encoding="utf-8")
    (project / "frontend" / "package.json").write_text(
        json.dumps(
            {
                "dependencies": {
                    "react": "*",
                    "typescript": "*",
                    "vite": "*",
                    "tailwindcss": "*",
                    "@tanstack/react-query": "*",
                    "@tanstack/react-router": "*",
                    "@tanstack/react-table": "*",
                    "react-hook-form": "*",
                    "zod": "*",
                },
                "devDependencies": {
                    "@biomejs/biome": "*",
                    "@playwright/test": "*",
                },
                "scripts": {
                    "dev": "vite",
                    "build": "tsc -p tsconfig.build.json && vite build",
                    "generate-client": "openapi-ts",
                    "lint": "biome check --write --unsafe ./",
                    "test": "bunx playwright test",
                },
            }
        ),
        encoding="utf-8",
    )
    (project / "frontend" / "tsconfig.build.json").write_text(
        '{"compilerOptions": {"noEmit": true, "strict": true}}\n',
        encoding="utf-8",
    )
    (project / "frontend" / "components.json").write_text(
        '{"$schema": "https://ui.shadcn.com/schema.json"}\n', encoding="utf-8"
    )
    (project / "package.json").write_text('{"workspaces": ["frontend"]}\n', encoding="utf-8")
    (project / "bun.lock").write_text("bun lockfile\n", encoding="utf-8")
    (project / "compose.yml").write_text(
        "services:\n"
        "  db:\n"
        "    image: postgres:18\n"
        "  traefik:\n"
        "  backend:\n"
        "    environment:\n"
        "      FIRST_SUPERUSER: ${FIRST_SUPERUSER:?Variable not set}\n"
        "      FIRST_SUPERUSER_PASSWORD: ${FIRST_SUPERUSER_PASSWORD:?Variable not set}\n"
        "      SMTP_HOST: ${SMTP_HOST}\n"
        "      SMTP_USER: ${SMTP_USER:-}\n"
        "      SMTP_PASSWORD: ${SMTP_PASSWORD:-}\n"
        "      EMAILS_FROM_EMAIL: ${EMAILS_FROM_EMAIL}\n"
        "      SENTRY_DSN: ${SENTRY_DSN:-}\n"
        "      DATABASE_URL: postgresql://postgres:${POSTGRES_PASSWORD}@db:5432/app\n"
        "    labels:\n"
        "      - traefik.http.routers.backend-http.rule=Host(`${DOMAIN:-localhost}`)\n",
        encoding="utf-8",
    )
    (project / "compose.override.yml").write_text(
        "services:\n  db:\n  mailpit:\n  watch:\n"
        '  mailpit:\n    ports:\n      - "8025:8025"\n      - "1025:1025"\n'
        '  backend:\n    ports:\n      - "8000:8000"\n'
        '    environment:\n      SMTP_HOST: "mailpit"\n'
        '      SMTP_PORT: "1025"\n      SMTP_TLS: "false"\n'
        "  playwright:\n    build:\n      dockerfile: frontend/Dockerfile.playwright\n"
        "    environment:\n      - MAILPIT_HOST=http://mailpit:8025\n",
        encoding="utf-8",
    )
    (project / "scripts").mkdir(exist_ok=True)
    (project / "scripts" / "generate-client.sh").write_text(
        "npm run generate-client\n", encoding="utf-8"
    )
    (project / ".github" / "workflows" / "test-backend.yml").write_text(
        "coverage report --fail-under=90\n", encoding="utf-8"
    )
    (project / "frontend" / "src" / "routeTree.gen.ts").write_text(
        "// generated\n", encoding="utf-8"
    )
    (project / "frontend" / "src" / "client" / "index.ts").write_text(
        "// generated\n", encoding="utf-8"
    )
    (project / "development.md").write_text(
        "# Development\nRun `docker compose run --rm backend bash scripts/prestart.sh`.\n",
        encoding="utf-8",
    )
    (project / "deployment.md").write_text(
        "# Deployment to FastAPI Cloud\nSet `FIRST_SUPERUSER` and `SECRET_KEY`.\n",
        encoding="utf-8",
    )
    (project / "deployment-docker-compose.md").write_text(
        "# Deployment with Docker Compose\n"
        "Set `DOMAIN` and `POSTGRES_PASSWORD`. Uses a `self-hosted` runner.\n",
        encoding="utf-8",
    )
    (project / ".github" / "workflows" / "deploy.yml").write_text(
        "name: Deploy\n"
        "on:\n"
        "  push:\n"
        "    branches:\n"
        "      - master\n"
        "  workflow_dispatch:\n"
        "jobs:\n"
        "  deploy:\n"
        "    steps:\n"
        "      - env:\n"
        "          DATABASE_URL: ${{ secrets.DATABASE_URL }}\n"
        "          PROJECT_NAME: ${{ vars.PROJECT_NAME }}\n"
        "          SECRET_KEY: ${{ secrets.SECRET_KEY }}\n"
        "          FIRST_SUPERUSER: ${{ vars.FIRST_SUPERUSER }}\n"
        "          FIRST_SUPERUSER_PASSWORD: ${{ secrets.FIRST_SUPERUSER_PASSWORD }}\n"
        "      - env:\n"
        "          FASTAPI_CLOUD_TOKEN: ${{ secrets.FASTAPI_CLOUD_TOKEN }}\n"
        "          FASTAPI_CLOUD_APP_ID: ${{ secrets.FASTAPI_CLOUD_APP_ID }}\n",
        encoding="utf-8",
    )
    (project / ".github" / "workflows" / "deploy-docker-compose.yml").write_text(
        "name: Deploy with Docker Compose\n"
        "on:\n"
        "  workflow_dispatch:\n"
        "jobs:\n"
        "  deploy:\n"
        "    runs-on: self-hosted\n"
        "    env:\n"
        "      DOMAIN: ${{ vars.DOMAIN }}\n"
        "      PROJECT_NAME: ${{ vars.PROJECT_NAME }}\n"
        "      SECRET_KEY: ${{ secrets.SECRET_KEY }}\n"
        "      FIRST_SUPERUSER: ${{ vars.FIRST_SUPERUSER }}\n"
        "      FIRST_SUPERUSER_PASSWORD: ${{ secrets.FIRST_SUPERUSER_PASSWORD }}\n"
        "      SMTP_HOST: ${{ vars.SMTP_HOST }}\n"
        "      SMTP_USER: ${{ vars.SMTP_USER }}\n"
        "      SMTP_PASSWORD: ${{ secrets.SMTP_PASSWORD }}\n"
        "      EMAILS_FROM_EMAIL: ${{ vars.EMAILS_FROM_EMAIL }}\n"
        "      POSTGRES_PASSWORD: ${{ secrets.POSTGRES_PASSWORD }}\n"
        "      SENTRY_DSN: ${{ vars.SENTRY_DSN }}\n",
        encoding="utf-8",
    )
    (project / ".agents" / "skills" / "deploy" / "SKILL.md").write_text(
        "---\nname: deploy\ndisable-model-invocation: true\n---\n"
        "FastAPI Cloud uses `.github/workflows/deploy.yml` (push branch `master` and `workflow_dispatch`): "
        "Variables `PROJECT_NAME`, `FIRST_SUPERUSER`; "
        "Secrets `DATABASE_URL`, `SECRET_KEY`, `FIRST_SUPERUSER_PASSWORD`, "
        "`FASTAPI_CLOUD_TOKEN`, `FASTAPI_CLOUD_APP_ID`.\n"
        "Docker Compose VM uses `.github/workflows/deploy-docker-compose.yml` "
        "(`workflow_dispatch` on `self-hosted`, see `deployment-docker-compose.md`): "
        "Variables `DOMAIN`, `PROJECT_NAME`, `FIRST_SUPERUSER`, `SMTP_HOST`, "
        "`SMTP_USER`, `EMAILS_FROM_EMAIL`, `SENTRY_DSN`; "
        "Secrets `POSTGRES_PASSWORD`, `SECRET_KEY`, `FIRST_SUPERUSER_PASSWORD`, `SMTP_PASSWORD`.\n"
        "Poll `/api/v1/utils/health-check/`.\n",
        encoding="utf-8",
    )
    _write_verify_sources(project)
    _write_start_sources(project)
    _write_feature_page_sources(project)
    if env_email is not None:
        (project / ".env.example").write_bytes((project / ".env").read_bytes())
    for relative, replacements in UPSTREAM_EDITS.items():
        path = project / relative
        before = path.read_text(encoding="utf-8") if path.exists() else ""
        edits = "".join(f"{new}\n" for _, new in replacements)
        path.write_text(before + edits, encoding="utf-8")
    (project / ".python-version").write_text("3.14\n", encoding="utf-8")
    (project / "frontend" / "biome.json").write_text("{}\n", encoding="utf-8")
    write_upstream_workflows(project)
    with (project / ".github/workflows/playwright.yml").open("a", encoding="utf-8") as workflow:
        workflow.write('        version: "latest-known"\n    - run: bun ci\n')
    (project / ".github/workflows/code-rules.yml").write_bytes(render_code_rules(project))
    return project


_VERIFY_SKILL_TEXT = (
    "---\nname: verify\n---\n"
    "FastAPI serves the built frontend at `http://localhost:8000`; Mailpit at "
    "`http://localhost:8025`. Start with `docker compose watch`. Log in with "
    "`FIRST_SUPERUSER` and `FIRST_SUPERUSER_PASSWORD` from `.env`.\n"
    "Run `python3 .agents/skills/verify/scripts/test_site.py test`; add tests in "
    "`frontend/tests/`.\n"
    "Checks `/api/v1/utils/health-check/`, `scripts/lint.sh` (mypy, ty, ruff), "
    "`scripts/tests-start.sh` (pytest with coverage), and `tsc -p tsconfig.build.json` + "
    "`vite build` in the stage of `backend/Dockerfile` that builds the frontend.\n"
    "Upstream's suite deletes every user and item, so it gets a new database server of their own.\n"
    "Run `uv run alembic revision --autogenerate` and `uv run alembic upgrade head`.\n"
)
_VERIFY_RUNNER_TEXT = (
    'HEALTH = "/api/v1/utils/health-check/"\n'
    'STAGE = ("--target", "frontend-build", "-f", "backend/Dockerfile"); T = "tsconfig.build.json"\n'
    'LAYERS = ("live_health", "alembic_migrations")\n'
)
_TEST_SITE_TEXT = (
    'PROBE = "from app.core.db import engine; from app.core.config import settings"\n'
    'MARK = "cluster_name"; READY = "pg_isready"\n'
    'PREPARE = "bash scripts/prestart.sh"; HEALTH = "/api/v1/utils/health-check/"\n'
    'E = dict(FRONTEND_HOST=url, SMTP_HOST="mailpit", SMTP_PORT="1025", ENABLE_PRIVATE_ROUTES="true")\n'
    'PORTS = (("backend", 8000, ports[0]), ("mailpit", 8025, ports[1]))\n'
    'TESTS = "bash scripts/lint.sh; bash scripts/tests-start.sh", "/app/backend/tests"\n'
    'EMPTY = empty / "app" / "backend" / "app" / "frontend"; C = {"frontend-build": str(empty)}\n'
    'SUITE = ("PLAYWRIGHT_BASE_URL", "VITE_API_URL", "MAILPIT_HOST")\n'
    'BUILD = {"VITE_API_URL": ""}; BUILT = "frontend", "baseURL"\n'
)


_START_RUNNER_TEXT = (
    'PRESTART = ("bash", "scripts/prestart.sh")\n'
    'HEALTH_PATH = "/api/v1/utils/health-check/"\n'
    'TEST_RUNNER_SERVICES = ("playwright",)  # Dockerfile.playwright\n'
    'BASE = "http://localhost:8000"; MAILPIT = "http://localhost:8025"\n'
    'EMAIL = dotenv("FIRST_SUPERUSER")\n'
)


def _write_start_sources(project: Path) -> None:
    runner = project / ".agents" / "start" / "start_app.py"
    runner.parent.mkdir(parents=True)
    runner.write_text(_START_RUNNER_TEXT, encoding="utf-8")


def _write_verify_sources(project: Path) -> None:
    skill = project / ".agents" / "skills" / "verify" / "SKILL.md"
    (skill.parent / "scripts").mkdir(parents=True)
    skill.write_text(_VERIFY_SKILL_TEXT, encoding="utf-8")
    (skill.parent / "scripts" / "verify_app.py").write_text(_VERIFY_RUNNER_TEXT, encoding="utf-8")
    (skill.parent / "scripts" / "test_site.py").write_text(_TEST_SITE_TEXT, encoding="utf-8")
    (project / "frontend" / "playwright.config.ts").write_text(
        "const baseURL = process.env.PLAYWRIGHT_BASE_URL ?? 'http://localhost:5173'\n",
        encoding="utf-8",
    )
    (project / "frontend" / "src").mkdir(parents=True, exist_ok=True)
    (project / "frontend" / "src" / "main.tsx").write_text(
        'client.setConfig({ baseURL: import.meta.env.VITE_API_URL ?? "" })\n', encoding="utf-8"
    )
    utils = project / "frontend" / "tests" / "utils"
    utils.mkdir(parents=True, exist_ok=True)
    (utils / "privateApi.ts").write_text(
        "OpenAPI.BASE = `${process.env.VITE_API_URL}`\n", encoding="utf-8"
    )
    (utils / "mailpit.ts").write_text("const host = process.env.MAILPIT_HOST\n", encoding="utf-8")
    (project / "backend" / "Dockerfile").write_text(
        "FROM oven/bun:1 AS frontend-build\nRUN bun install\nCOPY ./frontend /app/frontend\n"
        "ARG VITE_API_URL=\nRUN bun run build\nFROM python:3.14\n"
        "COPY --from=frontend-build /app/backend/app/frontend /app/backend/app/frontend\n"
        "COPY ./backend/scripts /app/backend/scripts\nWORKDIR /app/backend/\n",
        encoding="utf-8",
    )
    (project / "backend" / "README.md").write_text(
        '$ uv run alembic revision --autogenerate -m "Add column"\n'
        "$ uv run alembic upgrade head\n",
        encoding="utf-8",
    )
    (project / "backend" / "tests" / "conftest.py").write_text(
        "statement = delete(Item)\nstatement = delete(User)\n", encoding="utf-8"
    )


def _write_feature_page_sources(project: Path) -> None:
    """The two shipped pages, and an upstream that says what the script expects of it."""
    shutil.copytree(_FEATURE_PAGES, project / "docs" / "features")
    for fact in check_stack_facts.FEATURE_PAGE_FACTS:
        for source in fact.sources:
            path = project / source.path
            if source.kind == "directory":
                path.mkdir(parents=True, exist_ok=True)
                continue
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("a", encoding="utf-8") as file:
                file.write("".join(f"{needle}\n" for needle in source.needles))


def test_every_claim_of_the_shipped_feature_pages_is_mapped() -> None:
    for page in sorted(_FEATURE_PAGES.glob("*.md")):
        text = page.read_text(encoding="utf-8")
        claims = " ".join(
            claim
            for fact in check_stack_facts.FEATURE_PAGE_FACTS
            if fact.claim_path == f"docs/features/{page.name}"
            for claim in fact.claim_needles
        )
        said = re.findall(r'"[^"]+"|`[^`]+`', text)
        assert len(said) > 8
        assert [part for part in said if part not in claims] == []


@pytest.mark.parametrize(
    ("path", "old", "label"),
    [
        ("frontend/tests/items.spec.ts", "Item created successfully", "feature page items:"),
        ("frontend/src/routes/_layout/admin.tsx", "is_superuser", "user administration"),
        ("frontend/src/components/Sidebar/User.tsx", "User Settings", "feature page settings"),
        ("docs/features/accounts.md", "Danger zone", "authored claim missing"),
    ],
)
def test_a_feature_page_that_upstream_no_longer_backs_is_reported(
    tmp_path: Path, path: str, old: str, label: str
) -> None:
    project = _write_project(tmp_path)
    target = project / path
    target.write_text(target.read_text(encoding="utf-8").replace(old, "gone"), encoding="utf-8")

    failures = check_stack_facts.check_stack_facts(project)

    assert any(label in failure for failure in failures), failures


def test_project_with_all_mapped_facts_is_clean(tmp_path: Path) -> None:
    assert check_stack_facts.check_stack_facts(_write_project(tmp_path)) == []


def test_repository_claim_with_upstream_evidence_is_clean(tmp_path: Path) -> None:
    assert (
        check_stack_facts.check_stack_facts(
            _write_project(tmp_path), repository_root=_write_repository(tmp_path)
        )
        == []
    )


def test_repository_claim_fails_when_upstream_evidence_is_missing(
    tmp_path: Path,
) -> None:
    project = _write_project(tmp_path)
    pyproject = project / "backend" / "pyproject.toml"
    pyproject.write_text(
        pyproject.read_text(encoding="utf-8").replace('"psycopg", ', ""),
        encoding="utf-8",
    )

    assert check_stack_facts.check_stack_facts(
        project, repository_root=_write_repository(tmp_path)
    ) == [
        "PostgreSQL",
        "Generation Skill fixed stack: upstream evidence missing from "
        "backend/pyproject.toml",
        "README stack sentence: upstream evidence missing from "
        "backend/pyproject.toml",
    ]


def test_repository_claim_fails_when_authored_claim_is_missing(tmp_path: Path) -> None:
    assert check_stack_facts.check_stack_facts(
        _write_project(tmp_path),
        repository_root=_write_repository(tmp_path, skill_text="No stack claim.\n"),
    ) == [
        "Generation Skill fixed stack: authored claim missing from "
        "skills/dev-ready/SKILL.md"
    ]


def test_readme_stack_claim_fails_when_authored_claim_is_missing(tmp_path: Path) -> None:
    assert check_stack_facts.check_stack_facts(
        _write_project(tmp_path),
        repository_root=_write_repository(tmp_path, readme_text="No stack claim.\n"),
    ) == [
        "README stack sentence: authored claim missing from README.md"
    ]


def test_repository_claim_is_checked_when_generated_env_is_missing(
    tmp_path: Path,
) -> None:
    project = _write_project(tmp_path, env_email=None)
    failures = check_stack_facts.check_stack_facts(
        project,
        repository_root=_write_repository(tmp_path, skill_text="No stack claim.\n"),
    )

    assert len(failures) == 2
    assert ".env is missing or unreadable" in failures[0]
    assert failures[1] == (
        "Generation Skill fixed stack: authored claim missing from "
        "skills/dev-ready/SKILL.md"
    )


def test_missing_backend_type_checker_returns_only_that_claim(tmp_path: Path) -> None:
    project = _write_project(tmp_path)
    pyproject = project / "backend" / "pyproject.toml"
    pyproject.write_text(
        pyproject.read_text(encoding="utf-8").replace('"mypy", ', ""), encoding="utf-8"
    )

    assert check_stack_facts.check_stack_facts(project) == ["mypy"]


def test_claim_matching_does_not_accept_longer_react_token(tmp_path: Path) -> None:
    agents = _AGENTS.replace("React", "reactive")

    assert check_stack_facts.check_stack_facts(_write_project(tmp_path, agents=agents)) == [
        "React",
        "React application",
    ]


def test_claim_matching_does_not_accept_longer_bun_token(tmp_path: Path) -> None:
    agents = _AGENTS.replace("Bun", "bunx").replace("bun ", "bunx ")

    assert check_stack_facts.check_stack_facts(_write_project(tmp_path, agents=agents)) == [
        "Bun",
        "bun install",
        "bun run dev",
    ]


def test_missing_backend_serve_target_returns_only_that_claim(tmp_path: Path) -> None:
    project = _write_project(tmp_path)
    main = project / "backend" / "app" / "main.py"
    main.write_text(
        main.read_text(encoding="utf-8").replace("app = FastAPI()", "app = object()"),
        encoding="utf-8",
    )

    assert check_stack_facts.check_stack_facts(project) == ["fastapi dev app/main.py"]


def test_missing_frontend_serve_script_returns_only_that_claim(tmp_path: Path) -> None:
    project = _write_project(tmp_path)
    package = project / "frontend" / "package.json"
    package.write_text(
        package.read_text(encoding="utf-8").replace('"dev": "vite"', '"dev": "missing"'),
        encoding="utf-8",
    )

    assert check_stack_facts.check_stack_facts(project) == ["bun run dev"]


def test_missing_backend_test_script_returns_only_what_rests_on_it(tmp_path: Path) -> None:
    project = _write_project(tmp_path)
    (project / "backend" / "scripts" / "test.sh").unlink()

    assert check_stack_facts.check_stack_facts(project) == [
        "pytest with coverage",
        "generator edit: upstream source missing: backend/scripts/test.sh",
    ]


def test_missing_frontend_tool_returns_only_that_claim(tmp_path: Path) -> None:
    project = _write_project(tmp_path)
    package = project / "frontend" / "package.json"
    package.write_text(
        package.read_text(encoding="utf-8").replace("playwright", "missing-tool"),
        encoding="utf-8",
    )

    assert check_stack_facts.check_stack_facts(project) == ["Playwright"]


def test_missing_upstream_script_returns_only_that_claim(tmp_path: Path) -> None:
    project = _write_project(tmp_path)
    (project / "backend" / "scripts" / "lint.sh").unlink()

    assert check_stack_facts.check_stack_facts(project) == [
        "scripts/lint.sh",
        "ruff check",
        "ruff format",
    ]


def test_missing_generated_claim_is_reported_in_the_reverse_direction(tmp_path: Path) -> None:
    project = _write_project(tmp_path, agents=_AGENTS.replace("TanStack Table ", ""))

    assert check_stack_facts.check_stack_facts(project) == ["TanStack Table"]


def test_unmapped_factual_bullet_is_reported(tmp_path: Path) -> None:
    project = _write_project(
        tmp_path,
        agents=_AGENTS + "\n## Stack\n\n- Mystery Tool\n",
    )

    assert check_stack_facts.check_stack_facts(project) == [
        "unmapped AGENTS.md claim: - Mystery Tool"
    ]


def test_unmapped_embedded_fact_is_reported(tmp_path: Path) -> None:
    project = _write_project(
        tmp_path,
        agents=_AGENTS + "\n## Stack\n\n- **Frontend**: React, Mystery Tool\n",
    )

    assert check_stack_facts.check_stack_facts(project) == [
        "unmapped AGENTS.md claim: Mystery Tool"
    ]


def test_unmapped_lowercase_embedded_fact_is_reported(tmp_path: Path) -> None:
    project = _write_project(
        tmp_path,
        agents=_AGENTS + "\n## Stack\n\n- **Frontend**: React, mystery-tool\n",
    )

    assert check_stack_facts.check_stack_facts(project) == [
        "unmapped AGENTS.md claim: mystery-tool"
    ]


def test_unmapped_lowercase_command_fact_is_reported(tmp_path: Path) -> None:
    project = _write_project(
        tmp_path,
        agents=_AGENTS + "\n## Commands\n\n- Frontend tests: `mystery`\n",
    )

    assert check_stack_facts.check_stack_facts(project) == ["unmapped AGENTS.md claim: mystery"]


def test_unmapped_lowercase_standards_fact_is_reported(tmp_path: Path) -> None:
    project = _write_project(
        tmp_path,
        agents=(
            _AGENTS
            + "\n## Standards Source\n\n"
            + "- Never hand-edit the generated frontend API client with mystery.\n"
        ),
    )

    assert check_stack_facts.check_stack_facts(project) == ["unmapped AGENTS.md claim: mystery"]


def test_unmapped_intro_fact_is_reported(tmp_path: Path) -> None:
    project = _write_project(
        tmp_path,
        agents=("demo-app is a FastAPI project with mystery-tool.\n\n## Stack\n\n" + _AGENTS),
    )

    assert check_stack_facts.check_stack_facts(project) == [
        "unmapped AGENTS.md claim: mystery-tool"
    ]


def test_unmapped_plain_intro_fact_is_reported(tmp_path: Path) -> None:
    project = _write_project(
        tmp_path,
        agents=("demo-app is a FastAPI project with mystery.\n\n## Stack\n\n" + _AGENTS),
    )

    assert check_stack_facts.check_stack_facts(project) == ["unmapped AGENTS.md claim: mystery"]


def test_unmapped_title_case_intro_fact_is_reported(tmp_path: Path) -> None:
    project = _write_project(
        tmp_path,
        agents=("demo-app is a FastAPI project with Mystery Tool.\n\n## Stack\n\n" + _AGENTS),
    )

    assert check_stack_facts.check_stack_facts(project) == [
        "unmapped AGENTS.md claim: Mystery Tool"
    ]


def test_unknown_upstream_addition_does_not_require_generated_documentation(
    tmp_path: Path,
) -> None:
    project = _write_project(tmp_path)
    package = project / "frontend" / "package.json"
    package.write_text(
        package.read_text(encoding="utf-8").replace(
            '"react": "*"', '"react": "*", "new-tool": "*"'
        ),
        encoding="utf-8",
    )

    assert check_stack_facts.check_stack_facts(project) == []


def test_missing_agents_file_fails_loudly(tmp_path: Path) -> None:
    project = _write_project(tmp_path)
    (project / "AGENTS.md").unlink()

    assert check_stack_facts.check_stack_facts(project) == ["AGENTS.md is missing"]


def test_generated_client_claim_requires_a_directory(tmp_path: Path) -> None:
    project = _write_project(tmp_path)
    client_dir = project / "frontend" / "src" / "client"
    (client_dir / "index.ts").unlink()
    client_dir.rmdir()
    client_dir.write_text("not a directory\n", encoding="utf-8")

    assert check_stack_facts.check_stack_facts(project) == ["generated frontend API client"]


# FR-38's login disclosure states an email dev-ready does not choose: it is
# upstream's own `first_superuser` copier default, which `_template_data`
# deliberately does not override. The generated `.env` is where the resolved
# value lands, so it is the only thing in a generated project that can prove the
# disclosure still true.


def test_superuser_disclosure_matching_the_generated_env_is_clean(tmp_path: Path) -> None:
    assert check_stack_facts.check_stack_facts(_write_project(tmp_path)) == []


def test_upstream_changing_the_superuser_default_is_reported(tmp_path: Path) -> None:
    project = _write_project(tmp_path, env_email="root@example.com", readme_email=None)

    failures = check_stack_facts.check_stack_facts(project)

    assert len(failures) == 1
    assert "root@example.com" in failures[0]
    assert "README.md" in failures[0]


def test_readme_disclosing_a_stale_superuser_email_is_reported(tmp_path: Path) -> None:
    project = _write_project(tmp_path, readme_email="stale@example.com")

    failures = check_stack_facts.check_stack_facts(project)

    assert len(failures) == 1
    assert _UPSTREAM_SUPERUSER_EMAIL in failures[0]


def test_missing_env_fails_loudly_rather_than_passing_vacuously(tmp_path: Path) -> None:
    project = _write_project(tmp_path, env_email=None)

    failures = check_stack_facts.check_stack_facts(project)

    assert len(failures) == 1
    assert ".env" in failures[0]


def test_env_without_the_superuser_key_is_reported(tmp_path: Path) -> None:
    project = _write_project(tmp_path)
    env_path = project / ".env"
    env_path.write_text(
        "\n".join(
            line
            for line in env_path.read_text(encoding="utf-8").splitlines()
            if not line.startswith("FIRST_SUPERUSER=")
        )
        + "\n",
        encoding="utf-8",
    )

    failures = check_stack_facts.check_stack_facts(project)

    assert len(failures) == 1
    assert "FIRST_SUPERUSER" in failures[0]


def test_readme_smtp_defaults_drift_is_reported(tmp_path: Path) -> None:
    project = _write_project(tmp_path)
    env_path = project / ".env"
    env_path.write_text(
        env_path.read_text(encoding="utf-8").replace("SMTP_PORT=1025", "SMTP_PORT=465"),
        encoding="utf-8",
    )

    assert check_stack_facts.check_stack_facts(project) == [
        "README deployment configuration: upstream evidence missing from .env"
    ]


def test_readme_authored_smtp_claim_drift_is_reported(tmp_path: Path) -> None:
    project = _write_project(tmp_path)
    readme = project / "README.md"
    readme.write_text(
        readme.read_text(encoding="utf-8").replace("SMTP_HOST", "MAIL_SERVER"),
        encoding="utf-8",
    )

    assert check_stack_facts.check_stack_facts(project) == [
        "README deployment configuration: authored claim missing from README.md"
    ]


def test_changing_configuration_superuser_initializer_drift_is_reported(
    tmp_path: Path,
) -> None:
    project = _write_project(tmp_path)
    prestart = project / "backend" / "scripts" / "prestart.sh"
    prestart.write_text(
        prestart.read_text(encoding="utf-8").replace("python app/initial_data.py\n", ""),
        encoding="utf-8",
    )

    assert check_stack_facts.check_stack_facts(project) == [
        "AGENTS.md superuser lifecycle: upstream evidence missing from "
        "backend/scripts/prestart.sh"
    ]


def test_changing_configuration_required_superuser_setting_drift_is_reported(
    tmp_path: Path,
) -> None:
    project = _write_project(tmp_path)
    config = project / "backend" / "app" / "core" / "config.py"
    config.write_text(
        config.read_text(encoding="utf-8").replace(
            "FIRST_SUPERUSER_PASSWORD: str\n", ""
        ),
        encoding="utf-8",
    )

    assert check_stack_facts.check_stack_facts(project) == [
        "AGENTS.md superuser lifecycle: upstream evidence missing from "
        "backend/app/core/config.py"
    ]


def test_readme_error_reporting_setting_drift_is_reported(
    tmp_path: Path,
) -> None:
    project = _write_project(tmp_path)
    compose = project / "compose.yml"
    compose.write_text(
        compose.read_text(encoding="utf-8").replace(
            "      SENTRY_DSN: ${SENTRY_DSN:-}\n", ""
        ),
        encoding="utf-8",
    )

    assert check_stack_facts.check_stack_facts(project) == [
        "README deployment configuration: upstream evidence missing from compose.yml"
    ]


def test_readme_email_runtime_consumption_drift_is_reported(
    tmp_path: Path,
) -> None:
    project = _write_project(tmp_path)
    utils = project / "backend" / "app" / "utils.py"
    utils.write_text(
        utils.read_text(encoding="utf-8").replace(
            '"host": settings.SMTP_HOST', '"host": "localhost"'
        ),
        encoding="utf-8",
    )

    assert check_stack_facts.check_stack_facts(project) == [
        "README deployment configuration: upstream evidence missing from "
        "backend/app/utils.py"
    ]


def test_readme_sentry_runtime_consumption_drift_is_reported(
    tmp_path: Path,
) -> None:
    project = _write_project(tmp_path)
    main = project / "backend" / "app" / "main.py"
    main.write_text(
        main.read_text(encoding="utf-8").replace(
            "    sentry_sdk.init(dsn=str(settings.SENTRY_DSN), enable_tracing=True)\n",
            "    pass\n",
        ),
        encoding="utf-8",
    )

    assert check_stack_facts.check_stack_facts(project) == [
        "README deployment configuration: upstream evidence missing from "
        "backend/app/main.py"
    ]


def test_changing_configuration_deployment_reference_drift_is_reported(
    tmp_path: Path,
) -> None:
    project = _write_project(tmp_path)
    (project / "deployment.md").unlink()

    assert check_stack_facts.check_stack_facts(project) == [
        "FastAPI Cloud",
        "deployment.md",
        "AGENTS.md deployment boundary: upstream source missing: deployment.md",
    ]


def test_changing_configuration_absent_image_variables_drift_is_reported(
    tmp_path: Path,
) -> None:
    project = _write_project(tmp_path)
    env_path = project / ".env"
    env_path.write_text(
        env_path.read_text(encoding="utf-8") + "DOCKER_IMAGE_BACKEND=backend\n",
        encoding="utf-8",
    )

    assert check_stack_facts.check_stack_facts(project) == [
        "AGENTS.md deployment boundary: forbidden upstream evidence present in .env"
    ]


def test_unreadable_generated_claim_file_has_an_accurate_diagnostic(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    project = _write_project(tmp_path)
    target = project / "README.md"
    original_read_text = Path.read_text

    def read_text(path: Path, *args: object, **kwargs: object) -> str:
        if path == target:
            raise PermissionError("simulated unreadable file")
        return original_read_text(path, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", read_text)

    failures = check_stack_facts.check_stack_facts(project)

    assert (
        "README deployment configuration: authored claim file unreadable: README.md"
        in failures
    )


def test_non_utf8_generated_claim_file_has_an_accurate_diagnostic(
    tmp_path: Path,
) -> None:
    project = _write_project(tmp_path)
    target = project / "README.md"
    target.write_bytes(b"\xff")

    failures = check_stack_facts.check_stack_facts(project)

    assert (
        "README deployment configuration: authored claim file unreadable: README.md"
        in failures
    )


def test_unreadable_forbidden_source_is_not_reported_as_forbidden_evidence(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    project = _write_project(tmp_path)
    target = project / ".env"
    original_read_text = Path.read_text

    def read_text(path: Path, *args: object, **kwargs: object) -> str:
        if path == target:
            raise PermissionError("simulated unreadable file")
        return original_read_text(path, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", read_text)

    failures = check_stack_facts.check_stack_facts(project)

    assert (
        "AGENTS.md deployment boundary: forbidden-evidence source unreadable: .env"
        in failures
    )
    assert not any("forbidden upstream evidence present" in failure for failure in failures)


def test_deploy_skill_missing_deploy_yml_fails_guard(tmp_path: Path) -> None:
    project = _write_project(tmp_path)
    (project / ".github" / "workflows" / "deploy.yml").unlink()

    failures = check_stack_facts.check_stack_facts(project)
    assert any("deploy.yml" in f for f in failures)


def test_deploy_skill_missing_deploy_docker_compose_yml_fails_guard(
    tmp_path: Path,
) -> None:
    project = _write_project(tmp_path)
    (project / ".github" / "workflows" / "deploy-docker-compose.yml").unlink()

    failures = check_stack_facts.check_stack_facts(project)
    assert any("deploy-docker-compose.yml" in f for f in failures)


def test_deploy_skill_push_branch_drift_fails_guard(tmp_path: Path) -> None:
    project = _write_project(tmp_path)
    wf = project / ".github" / "workflows" / "deploy.yml"
    wf.write_text(
        wf.read_text(encoding="utf-8").replace("- master", "- trunk"),
        encoding="utf-8",
    )

    failures = check_stack_facts.check_stack_facts(project)
    assert any("deploy.yml" in f for f in failures)


def test_deploy_skill_workflow_secret_or_variable_drift_fails_guard(
    tmp_path: Path,
) -> None:
    project = _write_project(tmp_path)
    wf = project / ".github" / "workflows" / "deploy.yml"
    original = wf.read_text(encoding="utf-8")

    # Removed secret fails
    wf.write_text(
        original.replace("secrets.FASTAPI_CLOUD_TOKEN", "secrets.RENAMED_TOKEN"),
        encoding="utf-8",
    )
    failures = check_stack_facts.check_stack_facts(project)
    assert any("deploy.yml" in f for f in failures)

    # Newly added upstream secret fails too
    wf.write_text(
        original + "          REDIS_URL: ${{ secrets.REDIS_URL }}\n",
        encoding="utf-8",
    )
    failures_added = check_stack_facts.check_stack_facts(project)
    assert any("deploy.yml" in f for f in failures_added)

    # Docker Compose workflow variable drift fails
    wf.write_text(original, encoding="utf-8")
    compose_wf = project / ".github" / "workflows" / "deploy-docker-compose.yml"
    compose_wf.write_text(
        compose_wf.read_text(encoding="utf-8")
        + "      EXTRA_VAR: ${{ vars.EXTRA_VAR }}\n",
        encoding="utf-8",
    )
    failures_compose = check_stack_facts.check_stack_facts(project)
    assert any("deploy-docker-compose.yml" in f for f in failures_compose)


def test_deploy_skill_health_check_path_drift_fails_guard(tmp_path: Path) -> None:
    project = _write_project(tmp_path)
    routes = project / "backend" / "app" / "api" / "routes" / "utils.py"
    routes.write_text(
        routes.read_text(encoding="utf-8").replace("/health-check/", "/healthz/"),
        encoding="utf-8",
    )

    failures = check_stack_facts.check_stack_facts(project)
    assert any("health-check" in f or "utils.py" in f for f in failures)



def test_verify_skill_mailpit_port_drift_fails_guard(tmp_path: Path) -> None:
    project = _write_project(tmp_path)
    override = project / "compose.override.yml"
    override.write_text(
        override.read_text(encoding="utf-8").replace('"8025:8025"', '"8026:8025"'),
        encoding="utf-8",
    )

    failures = check_stack_facts.check_stack_facts(project)
    assert any(f.startswith("verify skill local URLs") for f in failures)


def test_verify_playwright_base_url_drift_fails_guard(tmp_path: Path) -> None:
    project = _write_project(tmp_path)
    (project / "frontend" / "playwright.config.ts").write_text(
        "const baseURL = 'http://localhost:5173'\n", encoding="utf-8"
    )

    failures = check_stack_facts.check_stack_facts(project)
    assert any("Test Site browser suite settings" in f for f in failures)


@pytest.mark.parametrize(
    ("path", "old", "new", "label"),
    [
        ("frontend/tests/utils/mailpit.ts", "MAILPIT_HOST", "MAIL", "browser suite settings"),
        ("frontend/tests/utils/privateApi.ts", "VITE_API_URL", "API", "browser suite settings"),
        ("backend/app/core/db.py", "engine = create_engine(", "db = make(", "copy of the app"),
        ("backend/Dockerfile", "ARG VITE_API_URL=", "ARG API_URL=", "frontend build"),
        ("backend/Dockerfile", "AS frontend-build", "AS build", "backend tests"),
        ("frontend/src/main.tsx", "VITE_API_URL", "VITE_URL", "frontend build"),
        ("compose.yml", "@db:5432/app", "@db:5432/main", "copy of the app"),
    ],
)
def test_test_site_upstream_drift_fails_guard(
    tmp_path: Path, path: str, old: str, new: str, label: str
) -> None:
    project = _write_project(tmp_path)
    source = project / path
    text = source.read_text(encoding="utf-8")
    assert old in text
    source.write_text(text.replace(old, new), encoding="utf-8")

    failures = check_stack_facts.check_stack_facts(project)
    assert any(f"Test Site {label}" in f for f in failures)


def test_verify_test_database_claim_tracks_upstream_conftest(tmp_path: Path) -> None:
    project = _write_project(tmp_path)
    (project / "backend" / "tests" / "conftest.py").write_text("# no cleanup\n", encoding="utf-8")

    failures = check_stack_facts.check_stack_facts(project)
    assert any("verify skill isolated test database" in f for f in failures)
    assert any("Test Site backend tests" in f for f in failures)


def test_verify_skill_missing_fails_guard(tmp_path: Path) -> None:
    project = _write_project(tmp_path)
    (project / ".agents" / "skills" / "verify" / "SKILL.md").unlink()

    failures = check_stack_facts.check_stack_facts(project)
    assert any("authored claim file missing: .agents/skills/verify/SKILL.md" in f for f in failures)


@pytest.mark.parametrize(
    ("path", "old", "new", "expected"),
    [
        (".gitignore", "/.env\n", "\n", "settings file outside Git"),
        (".env.example", "FIRST_SUPERUSER_PASSWORD=changethis", "", "settings file outside Git"),
        ("backend/app/core/config.py", 'env_file="../.env"', 'env_file=".env"', "settings file"),
        ("backend/app/core/config.py", "ROUTES: bool = False", "ROUTES: bool = True", "generator edit"),
        ("backend/app/api/main.py", " and settings.ENABLE_PRIVATE_ROUTES", "", "generator edit"),
        ("scripts/generate-client.sh", "ENABLE_PRIVATE_ROUTES=true ", "", "generator edit"),
        (".github/workflows/playwright.yml", "    - main\n", "", "starts on master but not on main"),
        (".github/workflows/test-backend.yml", "cp .env.example .env", "", "without making a .env"),
        ("backend/Dockerfile", "RUN bun install", "RUN true", "frontend checks in Docker"),
        (".github/workflows/playwright.yml", "run: bun ci", "run: npm ci", "code-rules workflow"),
    ],
)
def test_upstream_changing_a_line_that_a_fix_relies_on_is_reported(
    tmp_path: Path, path: str, old: str, new: str, expected: str
) -> None:
    project = _write_project(tmp_path)
    text = (project / path).read_text(encoding="utf-8")
    assert old in text
    (project / path).write_text(text.replace(old, new), encoding="utf-8")

    assert any(expected in failure for failure in check_stack_facts.check_stack_facts(project))


def test_a_guide_or_workflow_that_undoes_a_fix_is_reported(tmp_path: Path) -> None:
    project = _write_project(tmp_path)
    workflows = project / ".github" / "workflows"
    (workflows / "pre-commit.yml").write_text("on:\n  pull_request:\n", encoding="utf-8")
    (workflows / "labels.yml").write_text("on:\n  pull_request:\n", encoding="utf-8")
    with (project / "development.md").open("a", encoding="utf-8") as guide:
        guide.write("```console\n$ docker compose exec backend bash scripts/tests-start.sh\n```\n")

    failures = check_stack_facts.check_stack_facts(project)

    assert [failure.split(":")[0] for failure in failures] == [
        "labels.yml",
        "pre-commit.yml",
        "development.md",
    ]


def test_a_new_upstream_workflow_and_a_second_open_route_are_reported(tmp_path: Path) -> None:
    project = _write_project(tmp_path)
    (project / ".github" / "workflows" / "new.yml").write_text(
        "branches:\n  - master\nrun: docker compose up\n", encoding="utf-8"
    )
    with (project / "backend" / "app" / "api" / "main.py").open("a", encoding="utf-8") as routes:
        routes.write("api_router.include_router(private.router)\n")

    assert check_stack_facts.check_stack_facts(project) == [
        "open account route: included in more than one place",
        "new.yml: runs Docker Compose without making a .env",
        "new.yml: starts on master but not on main",
    ]


def test_the_templates_own_rules_need_no_upstream_evidence() -> None:
    template = _SCRIPT_PATH.parents[1] / "src/dev_ready/templates/rules/AGENTS.md.tmpl"
    text = template.read_text(encoding="utf-8")
    assert check_stack_facts._unmapped_fact_bullets(text) == []
    folded = text.casefold()
    missing = [
        claim
        for claim in check_stack_facts.STACK_FACTS
        if not check_stack_facts._claim_is_present(claim, folded)
    ]
    assert missing == []
