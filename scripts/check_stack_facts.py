#!/usr/bin/env python3
"""Check dev-ready-authored upstream claims against the generated tree."""

from __future__ import annotations

import argparse
import re
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Literal, NamedTuple

from dev_ready.upstream_edits import COMMIT_CHECKS, UPSTREAM_EDITS


# This is a claim-to-source mapping, not a second copy of AGENTS.md.  Claims
# are matched case-insensitively in the authored claim file; source needles are
# the upstream representation of the same fact and may use the project's names.
class SourceFact(NamedTuple):
    """The upstream path and evidence for one authored claim."""

    path: str
    needles: tuple[str, ...]
    kind: Literal["file", "directory"] = "file"


class ClaimFact(NamedTuple):
    """One authored claim and the upstream evidence that keeps it true."""

    label: str
    claim_path: str
    claim_needles: tuple[str, ...]
    sources: tuple[SourceFact, ...]
    forbidden_sources: tuple[SourceFact, ...] = ()
    claim_root: Literal["project", "repository"] = "project"


def _file(path: str, *needles: str) -> SourceFact:
    return SourceFact(path, needles)


def _directory(path: str) -> SourceFact:
    return SourceFact(path, (), "directory")


STACK_FACTS: dict[str, SourceFact] = {
    "FastAPI": _file("backend/pyproject.toml", "fastapi"),
    "SQLModel": _file("backend/pyproject.toml", "sqlmodel"),
    "PostgreSQL": _file("backend/pyproject.toml", "psycopg"),
    "Pydantic": _file("backend/pyproject.toml", "pydantic"),
    "Alembic": _file("backend/pyproject.toml", "alembic"),
    "React": _file("frontend/package.json", '"react":'),
    "TypeScript": _file("frontend/package.json", '"typescript":'),
    "Vite": _file("frontend/package.json", '"vite":'),
    "Tailwind CSS": _file("frontend/package.json", '"tailwindcss":'),
    "shadcn/ui": _file("frontend/components.json", "ui.shadcn.com"),
    "TanStack Query": _file("frontend/package.json", "@tanstack/react-query"),
    "TanStack Router": _file("frontend/package.json", "@tanstack/react-router"),
    "TanStack Table": _file("frontend/package.json", "@tanstack/react-table"),
    "react-hook-form": _file("frontend/package.json", "react-hook-form"),
    "zod": _file("frontend/package.json", "zod"),
    "database": _file("compose.yml", "db:"),
    "Docker Compose": _file("compose.yml", "services:"),
    "Traefik": _file("compose.yml", "traefik"),
    "docker compose watch": _file("compose.override.yml", "watch:"),
    # The start script (ADR-039); its upstream claims are GENERATED_CONFIG_FACTS.
    "python3 .agents/start/start_app.py": _file(
        ".agents/start/start_app.py",
        "scripts/prestart.sh",
        "/api/v1/utils/health-check/",
    ),
    # The Verify Skill's scripts; their upstream claims are GENERATED_CONFIG_FACTS.
    "python3 .agents/skills/verify/scripts/verify_app.py": _file(
        ".agents/skills/verify/scripts/verify_app.py", "alembic_migrations", "live_health"
    ),
    "python3 .agents/skills/verify/scripts/test_site.py": _file(
        ".agents/skills/verify/scripts/test_site.py", "cluster_name", "frontend-build"
    ),
    "Mailpit": _file("compose.override.yml", "mailpit:"),
    "scripts/prestart.sh": _file("backend/scripts/prestart.sh", "alembic upgrade head"),
    "scripts/tests-start.sh": _file("backend/scripts/tests-start.sh", "bash scripts/test.sh"),
    "scripts/generate-client.sh": _file("scripts/generate-client.sh", "generate-client"),
    "scripts/lint.sh": _file(
        "backend/scripts/lint.sh",
        "mypy app",
        "ty check app",
        "ruff check app",
        "ruff format app --check",
    ),
    "scripts/format.sh": _file("backend/scripts/format.sh", "ruff format"),
    "pytest": _file("backend/pyproject.toml", "pytest"),
    "coverage": _file("backend/pyproject.toml", "coverage"),
    "ruff check": _file("backend/scripts/lint.sh", "ruff check"),
    "ruff format": _file("backend/scripts/lint.sh", "ruff format"),
    "mypy": _file("backend/pyproject.toml", "mypy", "strict = true"),
    "ty": _file("backend/pyproject.toml", "ty"),
    "Bun": _file("bun.lock"),
    "Playwright": _file("frontend/package.json", '"test": "bunx playwright test'),
    "biome": _file("frontend/package.json", '"lint": "biome check'),
    "tsc": _file("frontend/package.json", '"build": "tsc -p tsconfig.build.json'),
    "90%": _file(".github/workflows/test-backend.yml", "--fail-under=90"),
    "generated frontend API client": _directory("frontend/src/client"),
    "client-generation script": _file("frontend/package.json", "generate-client"),
    "generated route tree": _file("frontend/src/routeTree.gen.ts"),
    "Alembic migration": _directory("backend/app/alembic"),
    "backend tests mirror": _directory("backend/tests"),
    "FastAPI application": _file("backend/app/main.py", "from fastapi import fastapi"),
    "React application": _file("frontend/package.json", '"react":'),
    "SQLModel models": _file("backend/app/models.py", "sqlmodel"),
    "Alembic migrations": _directory("backend/app/alembic"),
    "Backend": _directory("backend"),
    "Frontend": _directory("frontend"),
    "Infra": _file("compose.yml", "services:"),
    "backend/": _directory("backend"),
    "frontend/": _directory("frontend"),
    "app/main.py": _file("backend/app/main.py"),
    "compose.yml": _file("compose.yml"),
    "compose.override.yml": _file("compose.override.yml"),
    "http://localhost:8000": _file("compose.override.yml", '"8000:8000"'),
    "fastapi dev app/main.py": _file("backend/app/main.py", "app = fastapi("),
    "FastAPI Cloud": _file("deployment.md", "FastAPI Cloud"),
    "deployment.md": _file("deployment.md"),
    "deployment-docker-compose.md": _file("deployment-docker-compose.md"),
    "bun install": _file("package.json", '"workspaces"'),
    "bun run dev": _file("frontend/package.json", '"dev": "vite"'),
    "fastapi/full-stack-fastapi-template": _file(
        "README.md", "fastapi/full-stack-fastapi-template"
    ),
    "tsconfig.build.json": _file("frontend/tsconfig.build.json"),
    "pytest with coverage": _file("backend/scripts/test.sh", "coverage run -m pytest"),
    "biome check ./": _file("frontend/package.json", '"@biomejs/biome"'),
    "biome format --write ./": _file("frontend/package.json", '"@biomejs/biome"'),
}


_HEALTH_CHECK_SOURCES = (
    _file("backend/app/core/config.py", 'API_V1_STR: str = "/api/v1"'),
    _file(
        "backend/app/main.py",
        "app.include_router(api_router, prefix=settings.API_V1_STR)",
    ),
    _file("backend/app/api/main.py", "api_router.include_router(utils.router)"),
    _file(
        "backend/app/api/routes/utils.py",
        'APIRouter(prefix="/utils"',
        '@router.get("/health-check/")',
    ),
)
_VERIFY_SKILL = ".agents/skills/verify/SKILL.md"
_VERIFY_RUNNER = ".agents/skills/verify/scripts/verify_app.py"
_TEST_SITE = ".agents/skills/verify/scripts/test_site.py"
_START_RUNNER = ".agents/start/start_app.py"

GENERATED_CONFIG_FACTS = (
    ClaimFact(
        "AGENTS.md superuser lifecycle",
        "AGENTS.md",
        (
            "creates the superuser",
            "on first start",
            "looked up by email",
        ),
        (
            _file("backend/scripts/prestart.sh", "python app/initial_data.py"),
            _file(
                "backend/app/core/db.py",
                "select(User).where(User.email == settings.FIRST_SUPERUSER)",
                "if not user:",
                "password=settings.FIRST_SUPERUSER_PASSWORD",
                "is_superuser=True",
            ),
            _file(
                "backend/app/core/config.py",
                "FIRST_SUPERUSER: EmailStr",
                "FIRST_SUPERUSER_PASSWORD: str",
            ),
            _file(
                "compose.yml",
                "FIRST_SUPERUSER: ${FIRST_SUPERUSER:?Variable not set}",
                "FIRST_SUPERUSER_PASSWORD: ${FIRST_SUPERUSER_PASSWORD:?Variable not set}",
            ),
        ),
    ),
    ClaimFact(
        "AGENTS.md local Compose email capture",
        "AGENTS.md",
        ("Local Compose captures email in Mailpit",),
        (
            _file(
                "compose.override.yml",
                'SMTP_HOST: "mailpit"',
                'SMTP_PORT: "1025"',
                'SMTP_TLS: "false"',
                "mailpit:",
            ),
        ),
    ),
    ClaimFact(
        "AGENTS.md settings file outside Git",
        "AGENTS.md",
        ("`.env`", "Git ignores it", "`.env.example` is tracked"),
        (
            _file(".gitignore", "/.env"),
            _file(".env.example", "FIRST_SUPERUSER_PASSWORD=changethis", "SECRET_KEY=changethis"),
            _file("backend/app/core/config.py", 'env_file="../.env"'),
        ),
    ),
    ClaimFact(
        "AGENTS.md deployment boundary",
        "AGENTS.md",
        (
            ".env",
            "for local development",
            "FASTAPI_ENV=development",
            "deployment.md",
            "deployment-docker-compose.md",
        ),
        (
            _file(".env", "FASTAPI_ENV=development"),
            _file(
                "backend/app/core/config.py",
                "FASTAPI_ENV: Literal",
            ),
            _file(
                "deployment.md",
                "FIRST_SUPERUSER",
                "SECRET_KEY",
            ),
            _file(
                "deployment-docker-compose.md",
                "`DOMAIN`",
            ),
        ),
        (_file(".env", "DOCKER_IMAGE_BACKEND=", "DOCKER_IMAGE_FRONTEND="),),
    ),
    ClaimFact(
        "README deployment configuration",
        "README.md",
        (
            "Local Compose captures email with Mailpit",
            "SMTP_HOST",
            "SMTP_USER",
            "SMTP_PASSWORD",
            "EMAILS_FROM_EMAIL",
            "SENTRY_DSN",
            "deployment.md",
            "deployment-docker-compose.md",
        ),
        (
            _file(
                ".env",
                "SMTP_HOST=",
                "EMAILS_FROM_EMAIL=",
                "SMTP_PORT=1025",
                "SMTP_TLS=False",
            ),
            _file(
                "compose.yml",
                "SMTP_HOST: ${SMTP_HOST}",
                "SMTP_USER: ${SMTP_USER:-}",
                "SMTP_PASSWORD: ${SMTP_PASSWORD:-}",
                "EMAILS_FROM_EMAIL: ${EMAILS_FROM_EMAIL}",
                "SENTRY_DSN: ${SENTRY_DSN:-}",
            ),
            _file(
                "backend/app/utils.py",
                "settings.SMTP_HOST",
                "settings.SMTP_PORT",
                "settings.SMTP_TLS",
                "settings.SMTP_SSL",
                "settings.SMTP_USER",
                "settings.SMTP_PASSWORD",
                "settings.EMAILS_FROM_EMAIL",
                "message.send",
            ),
            _file(
                "backend/app/main.py",
                'if settings.SENTRY_DSN and settings.FASTAPI_ENV != "development":',
                "sentry_sdk.init(dsn=str(settings.SENTRY_DSN)",
            ),
            _file(
                "backend/app/core/config.py",
                "SMTP_PORT: int = 587",
                "SMTP_TLS: bool = True",
                "SMTP_SSL: bool = False",
                "SMTP_USER: str | None = None",
                "SMTP_PASSWORD: str | None = None",
                "SENTRY_DSN: HttpUrl | None = None",
                "settings = Settings()",
            ),
        ),
    ),
    ClaimFact(
        "deploy skill FastAPI Cloud workflow and trigger",
        ".agents/skills/deploy/SKILL.md",
        (
            ".github/workflows/deploy.yml",
            "master",
            "workflow_dispatch",
        ),
        (
            _file(
                ".github/workflows/deploy.yml",
                "push:",
                "branches:",
                "- master",
                "workflow_dispatch:",
            ),
        ),
    ),
    ClaimFact(
        "deploy skill FastAPI Cloud secrets and variables",
        ".agents/skills/deploy/SKILL.md",
        (
            "PROJECT_NAME",
            "FIRST_SUPERUSER",
            "DATABASE_URL",
            "SECRET_KEY",
            "FIRST_SUPERUSER_PASSWORD",
            "FASTAPI_CLOUD_TOKEN",
            "FASTAPI_CLOUD_APP_ID",
        ),
        (
            _file(
                ".github/workflows/deploy.yml",
                "vars.PROJECT_NAME",
                "vars.FIRST_SUPERUSER",
                "secrets.DATABASE_URL",
                "secrets.SECRET_KEY",
                "secrets.FIRST_SUPERUSER_PASSWORD",
                "secrets.FASTAPI_CLOUD_TOKEN",
                "secrets.FASTAPI_CLOUD_APP_ID",
            ),
        ),
    ),
    ClaimFact(
        "deploy skill Docker Compose workflow and runner",
        ".agents/skills/deploy/SKILL.md",
        (
            ".github/workflows/deploy-docker-compose.yml",
            "workflow_dispatch",
            "self-hosted",
            "deployment-docker-compose.md",
        ),
        (
            _file(
                ".github/workflows/deploy-docker-compose.yml",
                "workflow_dispatch:",
                "runs-on: self-hosted",
            ),
            _file("deployment-docker-compose.md", "self-hosted"),
        ),
    ),
    ClaimFact(
        "deploy skill Docker Compose secrets and variables",
        ".agents/skills/deploy/SKILL.md",
        (
            "DOMAIN",
            "PROJECT_NAME",
            "FIRST_SUPERUSER",
            "SMTP_HOST",
            "SMTP_USER",
            "EMAILS_FROM_EMAIL",
            "SENTRY_DSN",
            "POSTGRES_PASSWORD",
            "SECRET_KEY",
            "FIRST_SUPERUSER_PASSWORD",
            "SMTP_PASSWORD",
        ),
        (
            _file(
                ".github/workflows/deploy-docker-compose.yml",
                "vars.DOMAIN",
                "vars.PROJECT_NAME",
                "vars.FIRST_SUPERUSER",
                "vars.SMTP_HOST",
                "vars.SMTP_USER",
                "vars.EMAILS_FROM_EMAIL",
                "vars.SENTRY_DSN",
                "secrets.POSTGRES_PASSWORD",
                "secrets.SECRET_KEY",
                "secrets.FIRST_SUPERUSER_PASSWORD",
                "secrets.SMTP_PASSWORD",
            ),
        ),
    ),
    ClaimFact(
        "code-rules workflow commands",
        ".github/workflows/code-rules.yml",
        (
            "python-version-file: .python-version",
            'version: "latest-known"',
            "run: bun ci",
            "run: uv run bash scripts/lint.sh",
            "run: bunx biome check ./",
            "run: bunx tsc -p tsconfig.build.json",
        ),
        (
            _file(".python-version"),
            _file("frontend/biome.json"),
            _file("frontend/tsconfig.build.json"),
            _file(
                ".github/workflows/playwright.yml", 'version: "latest-known"', "run: bun ci"
            ),
        ),
    ),
    ClaimFact(
        "deploy skill health-check path",
        ".agents/skills/deploy/SKILL.md",
        ("/api/v1/utils/health-check/",),
        _HEALTH_CHECK_SOURCES,
    ),
    ClaimFact(
        "start runner prestart, health check, and test runner",
        _START_RUNNER,
        (
            '"bash", "scripts/prestart.sh"',
            "/api/v1/utils/health-check/",
            '"playwright"',
            "Dockerfile.playwright",
            "http://localhost:8000",
            "http://localhost:8025",
            "FIRST_SUPERUSER",
        ),
        (
            _file(
                "development.md",
                "docker compose run --rm backend bash scripts/prestart.sh",
            ),
            _file("backend/scripts/prestart.sh", "alembic upgrade head"),
            *_HEALTH_CHECK_SOURCES,
            _file(
                "compose.override.yml",
                "playwright:",
                "dockerfile: frontend/Dockerfile.playwright",
                '"8000:8000"',
                '"8025:8025"',
            ),
            _file("compose.yml", "FIRST_SUPERUSER: ${FIRST_SUPERUSER:?Variable not set}"),
        ),
    ),
    *(
        ClaimFact(
            f"verify {label}",
            path,
            claims,
            sources,
        )
        for label, path, claims, sources in (
            (
                "skill local URLs",
                _VERIFY_SKILL,
                ("http://localhost:8000", "http://localhost:8025", "docker compose watch"),
                (_file("compose.override.yml", '"8000:8000"', '"8025:8025"', "watch:"),),
            ),
            (
                "skill health-check path",
                _VERIFY_SKILL,
                ("/api/v1/utils/health-check/",),
                _HEALTH_CHECK_SOURCES,
            ),
            (
                "runner health-check path",
                _VERIFY_RUNNER,
                ("/api/v1/utils/health-check/",),
                _HEALTH_CHECK_SOURCES,
            ),
            (
                "skill browser suite on the Test Site",
                _VERIFY_SKILL,
                ("scripts/test_site.py test", "frontend/tests/"),
                (_directory("frontend/tests"),),
            ),
            (
                "Test Site browser suite settings",
                _TEST_SITE,
                ("PLAYWRIGHT_BASE_URL", "VITE_API_URL", "MAILPIT_HOST"),
                (
                    _file("frontend/playwright.config.ts", "process.env.PLAYWRIGHT_BASE_URL"),
                    _file("frontend/tests/utils/privateApi.ts", "process.env.VITE_API_URL"),
                    _file("frontend/tests/utils/mailpit.ts", "process.env.MAILPIT_HOST"),
                    _file("compose.override.yml", "playwright:", "MAILPIT_HOST=", '"8025:8025"'),
                ),
            ),
            (
                "Test Site frontend build",
                _TEST_SITE,
                ('"VITE_API_URL": ""', "baseURL", '"frontend"'),
                (
                    _file("backend/Dockerfile", "ARG VITE_API_URL=", "RUN bun run build"),
                    _file("frontend/src/main.tsx", "baseURL: import.meta.env.VITE_API_URL"),
                    _file("backend/app/main.py", 'FRONTEND_DIR = Path(__file__).parent / "frontend"'),
                ),
            ),
            (
                "Test Site copy of the app",
                _TEST_SITE,
                (
                    "from app.core.db import engine",
                    "from app.core.config import settings",
                    "bash scripts/prestart.sh",
                    "FRONTEND_HOST=",
                    'SMTP_HOST="mailpit"',
                    'SMTP_PORT="1025"',
                    'ENABLE_PRIVATE_ROUTES="true"',
                    "pg_isready",
                    '("backend", 8000, ports[0]), ("mailpit", 8025, ports[1])',
                ),
                (
                    _file("backend/app/core/db.py", "engine = create_engine("),
                    _file("backend/scripts/prestart.sh", "alembic upgrade head"),
                    _file(
                        "backend/app/core/config.py",
                        "settings = Settings()",
                        "DATABASE_URL: PostgresDsn",
                        "FRONTEND_HOST: str",
                        "SMTP_HOST: str",
                        "ENABLE_PRIVATE_ROUTES: bool = False",
                    ),
                    _file(
                        "compose.yml", "image: postgres:", "DATABASE_URL: postgresql://", "@db:5432/app"
                    ),
                    _file("compose.override.yml", "mailpit:", ':8025"', ':1025"'),
                    *_HEALTH_CHECK_SOURCES,
                ),
            ),
            (
                "Test Site backend tests",
                _TEST_SITE,
                (
                    "bash scripts/lint.sh",
                    "bash scripts/tests-start.sh",
                    '"/app/backend/tests"',
                    '"app" / "backend" / "app" / "frontend"',
                    '"frontend-build": str(empty)',
                ),
                (
                    _file(
                        "backend/Dockerfile",
                        "AS frontend-build",
                        "COPY --from=frontend-build /app/backend/app/frontend",
                        "WORKDIR /app/backend/",
                    ),
                    _file("backend/tests/conftest.py", "delete(Item)", "delete(User)"),
                ),
            ),
            (
                "runner frontend checks in Docker",
                _VERIFY_RUNNER,
                ('"--target", "frontend-build", "-f", "backend/Dockerfile"', "tsconfig.build.json"),
                (
                    _file(
                        "backend/Dockerfile",
                        "AS frontend-build",
                        "RUN bun install",
                        "COPY ./frontend /app/frontend",
                    ),
                    _file("frontend/package.json", '"@biomejs/biome"'),
                    _file("frontend/tsconfig.build.json"),
                ),
            ),
            (
                "skill frontend served and built by the backend image",
                _VERIFY_SKILL,
                (
                    "FastAPI serves the built frontend",
                    "in the stage of `backend/Dockerfile` that builds the frontend",
                    "tsc -p tsconfig.build.json",
                    "vite build",
                ),
                (
                    _file(
                        "backend/Dockerfile",
                        "AS frontend-build",
                        "RUN bun run build",
                        "COPY --from=frontend-build /app/backend/app/frontend",
                    ),
                    _file("frontend/package.json", '"build": "tsc -p tsconfig.build.json && vite build"'),
                ),
            ),
            (
                "skill backend checks",
                _VERIFY_SKILL,
                # The scripts themselves are STACK_FACTS; this pins that they run in the image.
                ("scripts/lint.sh", "scripts/tests-start.sh"),
                (
                    _file("backend/Dockerfile", "COPY ./backend/scripts /app/backend/scripts"),
                ),
            ),
            (
                "skill isolated test database",
                _VERIFY_SKILL,
                ("deletes every user and item", "a new database server of their own"),
                (_file("backend/tests/conftest.py", "delete(Item)", "delete(User)"),),
            ),
            (
                "skill Alembic migration commands",
                _VERIFY_SKILL,
                ("uv run alembic revision --autogenerate", "uv run alembic upgrade head"),
                (
                    _file(
                        "backend/README.md",
                        "uv run alembic revision --autogenerate",
                        "uv run alembic upgrade head",
                    ),
                ),
            ),
        )
    ),
)

_ACCOUNTS_PAGE = "docs/features/accounts.md"
_ITEMS_PAGE = "docs/features/items.md"
_PAGES = "frontend/src/routes"
_COMPONENTS = "frontend/src/components"
_API_ROUTES = "backend/app/api/routes"
_SIGNED_OUT = ("if (isLoggedIn()) {", 'to: "/"')
_SIGNED_IN = _file(f"{_PAGES}/_layout.tsx", "if (!isLoggedIn()) {", 'to: "/login"')

# The two pages that ship with the map of features (FR-103), claim by claim.
FEATURE_PAGE_FACTS = tuple(
    ClaimFact(f"feature page {label}", page, claims, sources)
    for label, page, claims, sources in (
        (
            "sign-up",
            _ACCOUNTS_PAGE,
            ("People sign up", "`/signup`, signed out", 'after "Sign Up", the login page opens'),
            (
                _file(f"{_PAGES}/signup.tsx", 'createFileRoute("/signup")', *_SIGNED_OUT),
                _file("frontend/tests/sign-up.spec.ts", 'name: "Sign Up"', "toHaveURL(/\\/login$/)"),
            ),
        ),
        (
            "log-in",
            _ACCOUNTS_PAGE,
            (
                "`/login`, signed out",
                "the new email and password log in there",
                'after "Log In", the dashboard says "Welcome back, nice to see you again!"',
                'a wrong password shows "Incorrect email or password"',
            ),
            (
                _file(f"{_PAGES}/login.tsx", 'createFileRoute("/login")', *_SIGNED_OUT),
                _file(
                    "frontend/tests/login.spec.ts",
                    'name: "Log In"',
                    'page.waitForURL("/")',
                    "Welcome back, nice to see you again!",
                    "Incorrect email or password",
                ),
                _file(
                    "frontend/tests/reset-password.spec.ts",
                    "await signUpNewUser(page, fullName, email, password)",
                ),
            ),
        ),
        (
            "password recovery",
            _ACCOUNTS_PAGE,
            (
                "recover a forgotten password by email",
                '`/recover-password`, signed out, by "Forgot your password?" on the login page',
                'after "Continue", the page says "Password recovery email sent successfully"',
                "an email with a link arrives",
                "gives the same answer for an unknown email, but sends nothing",
            ),
            (
                _file(
                    f"{_PAGES}/recover-password.tsx",
                    'createFileRoute("/recover-password")',
                    "Password recovery email sent successfully",
                    *_SIGNED_OUT,
                ),
                _file(f"{_PAGES}/login.tsx", 'to="/recover-password"', "Forgot your password?"),
                _file("frontend/tests/reset-password.spec.ts", 'name: "Continue"', "waitForEmailHtml"),
                _file(
                    f"{_API_ROUTES}/login.py",
                    "Only send email if user actually exists",
                    "If that email is registered, we sent a password recovery link",
                ),
            ),
        ),
        (
            "password reset",
            _ACCOUNTS_PAGE,
            (
                "`/reset-password`, signed out, by the link in the recovery email",
                'after "Reset Password", the page says "Password updated successfully"',
                "the new password logs in",
            ),
            (
                _file(
                    f"{_PAGES}/reset-password.tsx",
                    'createFileRoute("/reset-password")',
                    "if (!search.token) {",
                    *_SIGNED_OUT,
                ),
                _file(
                    "frontend/tests/reset-password.spec.ts",
                    'name: "Reset Password"',
                    "Password updated successfully",
                    "logInUser(page, email, newPassword)",
                ),
            ),
        ),
        (
            "settings",
            _ACCOUNTS_PAGE,
            (
                "change their own details",
                '`/settings`, signed in, by "User Settings" in the user menu',
                '"My profile" saves a new name or email with "User updated successfully"',
                '"Password" saves a new password',
                '"Danger zone" deletes the account and logs out',
                "Administrators cannot delete their own account",
            ),
            (
                _SIGNED_IN,
                _file(f"{_COMPONENTS}/Sidebar/User.tsx", 'to="/settings"', "User Settings"),
                _file(
                    f"{_PAGES}/_layout/settings.tsx",
                    'title: "My profile", component: UserInformation',
                    'title: "Password", component: ChangePassword',
                    'title: "Danger zone", component: DeleteAccount',
                ),
                _file(
                    "frontend/tests/user-settings.spec.ts",
                    'getByLabel("Full name").fill(updatedName)',
                    'getByLabel("Email").fill(updatedEmail)',
                    "User updated successfully",
                    "Password updated successfully",
                ),
                _file(
                    f"{_COMPONENTS}/UserSettings/DeleteConfirmation.tsx",
                    "UsersService.deleteUserMe()",
                    "logout()",
                ),
                _file(
                    f"{_API_ROUTES}/users.py",
                    "Super users are not allowed to delete themselves",
                ),
            ),
        ),
        (
            "user administration",
            _ACCOUNTS_PAGE,
            (
                "an administrator manages all users",
                '`/admin`, as an administrator, by "Admin" in the sidebar',
                "the list shows the users with their role",
                '"Add User", "Edit User", and "Delete User" change it',
                "lands on the dashboard, and so does anyone but an administrator at `/admin`",
            ),
            (
                _file(f"{_PAGES}/_layout/admin.tsx", "if (!user.is_superuser) {", 'to: "/"'),
                _file(
                    f"{_COMPONENTS}/Sidebar/AppSidebar.tsx",
                    "currentUser?.is_superuser",
                    'title: "Admin", path: "/admin"',
                ),
                _file(f"{_COMPONENTS}/Admin/columns.tsx", 'header: "Role"'),
                _file(
                    "frontend/tests/admin.spec.ts",
                    'name: "Add User"',
                    'name: "Edit User"',
                    'name: "Delete User"',
                    "The user was deleted successfully",
                    "Non-superuser cannot access admin page",
                ),
            ),
        ),
        (
            "accounts code",
            _ACCOUNTS_PAGE,
            (
                f"`{_API_ROUTES}/login.py`",
                f"`{_API_ROUTES}/users.py`",
                "`frontend/src/hooks/useAuth.ts`",
                f"`{_COMPONENTS}/UserSettings/`",
                f"`{_COMPONENTS}/Admin/`",
            ),
            (_file("frontend/src/hooks/useAuth.ts", "loginMutation", "signUpMutation"),),
        ),
        (
            "items",
            _ITEMS_PAGE,
            (
                "Each person keeps a list of items with a title and a description",
                '`/items`, signed in, by "Items" in the sidebar',
                'after "Add Item" and "Save", the page says "Item created successfully"',
                "the list shows the title",
                '"Edit Item" changes it, and "Delete Item" removes it',
                "Without items it says \"You don't have any items yet\"",
                "An item needs a title",
            ),
            (
                _SIGNED_IN,
                _file(f"{_PAGES}/_layout/items.tsx", 'createFileRoute("/_layout/items")'),
                _file(f"{_COMPONENTS}/Sidebar/AppSidebar.tsx", 'title: "Items", path: "/items"'),
                _file(
                    "frontend/tests/items.spec.ts",
                    'name: "Add Item"',
                    'getByLabel("Description").fill(description)',
                    'name: "Save"',
                    "Item created successfully",
                    "page.getByText(title)",
                    'name: "Edit Item"',
                    'name: "Delete Item"',
                    "You don't have any items yet",
                    "Title is required",
                ),
            ),
        ),
        (
            "items of other people",
            _ITEMS_PAGE,
            (
                "an administrator sees and changes the items of everybody, all others only their own",
                f"`{_API_ROUTES}/items.py`",
                f"`{_COMPONENTS}/Items/`",
            ),
            (
                _file(
                    f"{_API_ROUTES}/items.py",
                    "if current_user.is_superuser:",
                    ".where(Item.owner_id == current_user.id)",
                    "if not current_user.is_superuser and (item.owner_id != current_user.id):",
                ),
                _directory(f"{_COMPONENTS}/Items"),
            ),
        ),
    )
)

_WORKFLOW_CONTEXT_REF = re.compile(r"\$\{\{\s*(secrets|vars)\.([A-Z0-9_]+)\s*\}\}")
_EXPECTED_WORKFLOW_ENVS: tuple[tuple[str, frozenset[str], frozenset[str]], ...] = (
    (
        ".github/workflows/deploy.yml",
        frozenset(
            {
                "DATABASE_URL",
                "SECRET_KEY",
                "FIRST_SUPERUSER_PASSWORD",
                "FASTAPI_CLOUD_TOKEN",
                "FASTAPI_CLOUD_APP_ID",
            }
        ),
        frozenset({"PROJECT_NAME", "FIRST_SUPERUSER"}),
    ),
    (
        ".github/workflows/deploy-docker-compose.yml",
        frozenset(
            {
                "POSTGRES_PASSWORD",
                "SECRET_KEY",
                "FIRST_SUPERUSER_PASSWORD",
                "SMTP_PASSWORD",
            }
        ),
        frozenset(
            {
                "DOMAIN",
                "PROJECT_NAME",
                "FIRST_SUPERUSER",
                "SMTP_HOST",
                "SMTP_USER",
                "EMAILS_FROM_EMAIL",
                "SENTRY_DSN",
            }
        ),
    ),
)

_STACK_SENTENCE = (
    "Every generated project is FastAPI, React, PostgreSQL, and Docker Compose"
)
_STACK_SOURCES = (
    STACK_FACTS["FastAPI"],
    STACK_FACTS["React"],
    STACK_FACTS["PostgreSQL"],
    STACK_FACTS["Docker Compose"],
)

REPOSITORY_CLAIM_FACTS = (
    ClaimFact(
        "Generation Skill fixed stack",
        "skills/dev-ready/SKILL.md",
        (
            "Every dev-ready project uses FastAPI, React, PostgreSQL, and "
            "Docker Compose",
            "Every dev-ready project has a frontend",
            "The frontend is React",
        ),
        _STACK_SOURCES,
        claim_root="repository",
    ),
    ClaimFact(
        "README stack sentence",
        "README.md",
        (_STACK_SENTENCE,),
        _STACK_SOURCES,
        claim_root="repository",
    ),
)

_REPOSITORY_ROOT = Path(__file__).resolve().parents[1]


# FR-38's login disclosure. The generated `README.md` tells the user which email
# to log in with, and the generation report says the same thing from a constant
# in `dev_ready.report.render`. Neither is derived from anything: the address is
# upstream's own `FIRST_SUPERUSER` default in its tracked `.env`, which dev-ready
# keeps byte-for-byte apart from `PROJECT_NAME`. If upstream changes that default, both
# surfaces go stale in silence and the user is told to log in as somebody who
# does not exist.
#
# The generated `.env` carries the resolved answer, so the check needs no
# network and belongs here, in the guard that already runs against a real
# generated project immediately after generation. The renderer's constant is
# held to the README template by an offline test in tests/unit/test_report.py,
# which is what makes checking the README here cover both surfaces.
_SUPERUSER_EMAIL_KEY = "FIRST_SUPERUSER"
_EMAIL_IN_BACKTICKS = re.compile(r"`([^`\s@]+@[^`\s]+)`")

_FACT_SECTIONS = frozenset({"Stack", "Commands", "Repo layout", "Standards Source"})
# dev-ready's own rules: they say how to write new code, not what upstream holds.
_AUTHORED_RULES = (
    "- **New features** get their own folders",
    "- **What the app can do** is in `docs/features/`",
    "- Write no comment that retells",
)
_NON_FACTUAL_CAPITALIZED_TERMS = frozenset(
    {"A", "First", "Never", "Passing", "Site", "Test", "The", "When"}
)
_NON_FACTUAL_LOWERCASE_FACTS = frozenset({"hand-edit", "local-dev", "type-check"})
_NON_FACTUAL_INTRO_FACTS = frozenset(
    {"dev-ready", "full-stack", "github.com", "github.com/moofonli/dev-ready"}
)
_NON_FACTUAL_INTRO_WORDS = frozenset(
    {
        "built",
        "by",
        "into",
        "is",
        "of",
        "on",
        "project",
        "ready",
        "scaffolded",
        "served",
        "template",
        "top",
        "together",
        "wired",
    }
)
_NON_FACTUAL_LOWERCASE_WORDS = frozenset(
    {
        "a",
        "adds",
        "an",
        "and",
        "at",
        "bash",
        "before",
        "build",
        "built",
        "change",
        "check",
        "checks",
        "client",
        "cd",
        "database",
        "deployment",
        "dev",
        "development",
        "down",
        "edit",
        "first",
        "floor",
        "for",
        "from",
        "full",
        "generate",
        "generated",
        "generation",
        "guides",
        "hand",
        "hook",
        "install",
        "into",
        "layout",
        "live",
        "local",
        "main",
        "migration",
        "migrations",
        "mirror",
        "model",
        "models",
        "never",
        "or",
        "orchestration",
        "overrides",
        "package's",
        "p",
        "proxy",
        "regenerate",
        "reload",
        "repository",
        "required",
        "requires",
        "reverse",
        "rm",
        "root",
        "run",
        "script",
        "serve",
        "served",
        "serves",
        "services",
        "stack",
        "start",
        "stop",
        "strict",
        "test",
        "tests",
        "the",
        "them",
        "then",
        "tree",
        "type",
        "up",
        "upstream",
        "use",
        "uv",
        "watch",
        "with",
        "write",
        "bunx",
        "d",
        "form",
        # The rules for backend tests and for a broken app.
        "app's",
        "directly",
        "empty",
        "they",
        "on",
        "site",
        "when",
        "something",
        "is",
        "broken",
        "read",
        "logs",
        "only",
        "real",
        "needs",
        "not",
        "running",
        "enter",
        "same",
        "case",
        "new",
        "repeat",
        "failing",
        "action",
        "passing",
        "prove",
        "that",
        "healthy",
    }
)
_CAPITALIZED_TERM = re.compile(r"\b[A-Z][A-Za-z0-9]*(?:[/-][A-Za-z0-9]+)*\b")
_LOWERCASE_WORD = re.compile(r"\b[a-z][a-z0-9']*\b")
_LOWERCASE_FACT = re.compile(
    r"(?<![a-z0-9_])(?:[a-z0-9]+/|[a-z0-9]+(?:[-/.][a-z0-9]+)+)(?![a-z0-9_])"
)


def _claim_is_present(claim: str, text: str) -> bool:
    """Match a claim without accepting a longer tool or command token."""
    pattern = rf"(?<![A-Za-z0-9_-]){re.escape(claim.casefold())}(?![A-Za-z0-9_-])"
    return re.search(pattern, text.casefold()) is not None


def _contains_all_needles(text: str, needles: Sequence[str]) -> bool:
    """Match authored/source phrases without making line wrapping significant."""
    normalized = " ".join(text.casefold().split())
    return all(" ".join(needle.casefold().split()) in normalized for needle in needles)


def _source_fact_problem(project_dir: Path, source: SourceFact) -> str | None:
    """Describe why required source evidence fails, or return None."""
    source_path = project_dir / Path(source.path)
    if source.kind == "directory":
        return None if source_path.is_dir() else f"upstream source missing: {source.path}"
    if not source_path.is_file():
        return f"upstream source missing: {source.path}"
    if not source.needles:
        return None
    try:
        source_text = source_path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return f"upstream source unreadable: {source.path}"
    if not _contains_all_needles(source_text, source.needles):
        return f"upstream evidence missing from {source.path}"
    return None


def _source_fact_holds(project_dir: Path, source: SourceFact) -> bool:
    return _source_fact_problem(project_dir, source) is None


def _forbidden_source_problem(project_dir: Path, source: SourceFact) -> str | None:
    """Describe why forbidden-evidence checking fails, or return None."""
    source_path = project_dir / Path(source.path)
    if not source_path.is_file():
        return f"forbidden-evidence source missing: {source.path}"
    try:
        source_text = source_path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return f"forbidden-evidence source unreadable: {source.path}"
    normalized = " ".join(source_text.casefold().split())
    if any(
        " ".join(needle.casefold().split()) in normalized for needle in source.needles
    ):
        return f"forbidden upstream evidence present in {source.path}"
    return None


def _claim_failures(
    project_dir: Path,
    repository_root: Path,
    facts: Sequence[ClaimFact],
) -> list[str]:
    failures: list[str] = []
    for fact in facts:
        claim_root = repository_root if fact.claim_root == "repository" else project_dir
        claim_path = claim_root / fact.claim_path
        if not claim_path.is_file():
            failures.append(
                f"{fact.label}: authored claim file missing: {fact.claim_path}"
            )
            continue
        try:
            claim_text = claim_path.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            failures.append(
                f"{fact.label}: authored claim file unreadable: {fact.claim_path}"
            )
            continue
        if not _contains_all_needles(claim_text, fact.claim_needles):
            failures.append(
                f"{fact.label}: authored claim missing from {fact.claim_path}"
            )
            continue
        for source in fact.sources:
            if problem := _source_fact_problem(project_dir, source):
                failures.append(f"{fact.label}: {problem}")
        for source in fact.forbidden_sources:
            if problem := _forbidden_source_problem(project_dir, source):
                failures.append(f"{fact.label}: {problem}")
    return failures


def _is_mapped_term(term: str) -> bool:
    return any(
        _claim_is_present(term, claim) or _claim_is_present(claim, term) for claim in STACK_FACTS
    )


def _unmapped_structured_facts(section: str, bullet: str) -> list[str]:
    if section == "Stack":
        _, separator, facts = bullet.partition(":")
        if not separator:
            return []
        facts = facts.rsplit(" - ", 1)[0]
    elif section == "Repo layout":
        _, separator, facts = bullet.partition(" - ")
        if not separator or not any(_claim_is_present(claim, facts) for claim in STACK_FACTS):
            return []
    else:
        return []

    fragments = [fragment.strip(" `*.") for fragment in facts.split(",")]
    return [
        fragment
        for fragment in fragments
        if fragment and not any(_claim_is_present(claim, fragment) for claim in STACK_FACTS)
    ]


def _unmapped_intro_facts(agents_text: str) -> list[str]:
    if "## Stack" not in agents_text:
        return []

    intro = agents_text.split("## Stack", 1)[0]
    unknown: list[str] = []
    for line in intro.splitlines():
        statement = line.strip()
        if not statement or statement.startswith("#"):
            continue
        if " is " in statement:
            statement = statement.split(" is ", 1)[1]
        statement = re.sub(r"https?://\S+", "", statement)
        unknown_facts = [
            fact
            for fact in _LOWERCASE_FACT.findall(statement.casefold())
            if fact not in _NON_FACTUAL_INTRO_FACTS and not _is_mapped_term(fact)
        ]
        if unknown_facts:
            unknown.extend(unknown_facts)
            continue
        unknown_terms = [
            term
            for term in _CAPITALIZED_TERM.findall(statement)
            if term not in _NON_FACTUAL_CAPITALIZED_TERMS and not _is_mapped_term(term)
        ]
        if unknown_terms:
            unknown.append(" ".join(unknown_terms))
            continue
        unknown_words = [
            word
            for word in _LOWERCASE_WORD.findall(statement.casefold())
            if word not in _NON_FACTUAL_INTRO_WORDS
            and word not in _NON_FACTUAL_LOWERCASE_WORDS
            and not _is_mapped_term(word)
        ]
        unknown.extend(unknown_words)
    return [f"unmapped AGENTS.md claim: {fact}" for fact in unknown]


def _unmapped_fact_bullets(agents_text: str) -> list[str]:
    """Find factual bullets that are absent from the claim-to-source map."""
    section: str | None = None
    unmapped: list[str] = []
    for line in agents_text.splitlines():
        if line.startswith("## "):
            heading = line[3:].strip()
            section = heading if heading in _FACT_SECTIONS else None
            continue
        if section is None:
            continue
        bullet = line.strip()
        if not bullet.startswith("- ") or bullet.startswith(_AUTHORED_RULES):
            continue
        if not any(_claim_is_present(claim, bullet) for claim in STACK_FACTS):
            unmapped.append(f"unmapped AGENTS.md claim: {bullet}")
            continue
        structured_facts = _unmapped_structured_facts(section, bullet)
        if structured_facts:
            unmapped.extend(f"unmapped AGENTS.md claim: {fact}" for fact in structured_facts)
            continue
        lowercase_facts = [
            fact
            for fact in _LOWERCASE_FACT.findall(bullet.casefold())
            if fact not in _NON_FACTUAL_LOWERCASE_FACTS and not _is_mapped_term(fact)
        ]
        if lowercase_facts:
            unmapped.extend(f"unmapped AGENTS.md claim: {fact}" for fact in lowercase_facts)
            continue
        lowercase_words = [
            word
            for word in _LOWERCASE_WORD.findall(bullet.casefold())
            if word not in _NON_FACTUAL_LOWERCASE_WORDS and not _is_mapped_term(word)
        ]
        if lowercase_words:
            unmapped.extend(f"unmapped AGENTS.md claim: {word}" for word in lowercase_words)
            continue
        unknown_terms = [
            term
            for term in _CAPITALIZED_TERM.findall(bullet)
            if term not in _NON_FACTUAL_CAPITALIZED_TERMS and not _is_mapped_term(term)
        ]
        if unknown_terms:
            unmapped.append(f"unmapped AGENTS.md claim: {' '.join(unknown_terms)}")
    return unmapped


def _env_value(env_text: str, key: str) -> str | None:
    """Return the value of `key` in a dotenv file, or None when it is absent."""
    for raw in env_text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        name, separator, value = line.partition("=")
        if separator and name.strip() == key:
            return value.strip().strip("\"'")
    return None


def _superuser_disclosure_failures(project_dir: Path) -> list[str]:
    """Return the ways the generated login disclosure disagrees with `.env`.

    The `.env` value is the truth: it is what upstream's template resolved the
    superuser email to at the pinned commit. Anything dev-ready states about it
    must match, and a missing file is a failure rather than a silent pass —
    a guard that cannot read its evidence has not checked anything.
    """
    env_path = project_dir / ".env"
    try:
        env_text = env_path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return [
            "the generated .env is missing or unreadable, so the superuser email "
            "disclosed by README.md and the generation report cannot be checked"
        ]

    resolved = _env_value(env_text, _SUPERUSER_EMAIL_KEY)
    if not resolved:
        return [
            f"the generated .env has no {_SUPERUSER_EMAIL_KEY} value; upstream may have "
            "renamed or dropped the question, and the login disclosure in README.md "
            "and the generation report now describes nothing"
        ]

    try:
        readme_text = (project_dir / "README.md").read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return ["README.md is missing or unreadable"]

    disclosed = _EMAIL_IN_BACKTICKS.search(readme_text)
    if disclosed is None:
        return [
            f"README.md discloses no superuser email, but the generated .env resolved "
            f"{_SUPERUSER_EMAIL_KEY} to {resolved!r}; the first-login section is stale"
        ]
    if disclosed.group(1) != resolved:
        return [
            f"README.md discloses the superuser email {disclosed.group(1)!r}, but the "
            f"generated .env resolved {_SUPERUSER_EMAIL_KEY} to {resolved!r}; update the "
            "README template and the generation report's constant together"
        ]
    return []


def check_stack_facts(
    project_dir: Path, *, repository_root: Path | None = None
) -> list[str]:
    """Return dev-ready-authored claims that do not hold in project_dir."""
    if repository_root is None:
        repository_root = _REPOSITORY_ROOT
    agents_path = project_dir / "AGENTS.md"
    if not agents_path.is_file():
        return ["AGENTS.md is missing"]

    try:
        agents_source = agents_path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return ["AGENTS.md is unreadable"]

    agents_text = agents_source.casefold()
    failures = _unmapped_intro_facts(agents_source)
    failures.extend(_unmapped_fact_bullets(agents_source))
    for claim, source in STACK_FACTS.items():
        if not _claim_is_present(claim, agents_text):
            failures.append(claim)
            continue

        if not _source_fact_holds(project_dir, source):
            failures.append(claim)

    failures.extend(_superuser_disclosure_failures(project_dir))
    failures.extend(
        _claim_failures(project_dir, repository_root, REPOSITORY_CLAIM_FACTS)
    )
    if (project_dir / ".env").is_file():
        failures.extend(_claim_failures(project_dir, repository_root, GENERATED_CONFIG_FACTS))
        failures.extend(_claim_failures(project_dir, repository_root, FEATURE_PAGE_FACTS))
        failures.extend(_deploy_workflow_env_failures(project_dir))
        failures.extend(_upstream_edit_failures(project_dir))
    return failures


# Known to pass on a pull request without extra setup.
_PULL_REQUEST_WORKFLOWS = frozenset(
    {"code-rules.yml", "playwright.yml", "pre-commit.yml", "test-backend.yml", "test-docker-compose.yml"}
)
# A guide's command that runs tests on, or wipes, the owner's own database.
_UNSAFE_GUIDE_COMMAND = re.compile(
    r"(?m)^\s*(?:\$ )?(?:docker compose|uv run|bash|bunx|bun|pytest)\b.*"
    r"(?:down -v|--volumes|tests?(?:-start)?\.sh|pytest|playwright test).*$"
)


def _upstream_edit_failures(project_dir: Path) -> list[str]:
    """Fail when an edit is missing, or upstream brings back what the edits took away (ADR-042)."""
    failures: list[str] = []
    for relative, replacements in UPSTREAM_EDITS.items():
        source = SourceFact(relative, tuple(new for _, new in replacements))
        if problem := _source_fact_problem(project_dir, source):
            failures.append(f"generator edit: {problem}")

    routes = project_dir / "backend" / "app" / "api" / "main.py"
    if routes.is_file() and routes.read_text(encoding="utf-8").count("private.router") != 1:
        failures.append("open account route: included in more than one place")
    for path in sorted((project_dir / ".github" / "workflows").glob("*.yml")):
        text = path.read_text(encoding="utf-8")
        if path.name.startswith("deploy"):
            continue
        if "docker compose" in text and "cp .env.example .env" not in text:
            failures.append(f"{path.name}: runs Docker Compose without making a .env")
        if re.search(r"(?m)^  pull_request:", text) and path.name not in _PULL_REQUEST_WORKFLOWS:
            failures.append(f"{path.name}: a new check on pull requests; prove that it can pass")
        if re.search(r"- master\b", text) and not re.search(r"- main\b", text):
            failures.append(f"{path.name}: starts on master but not on main")
    if (project_dir / COMMIT_CHECKS).is_file() and not (project_dir / "prek.toml").is_file():
        failures.append("pre-commit.yml: fails on every pull request without a hook configuration")
    ours = {project_dir / name for name in ("AGENTS.md", "CLAUDE.md", "README.md")}
    guides = {*project_dir.glob("*.md"), *project_dir.glob("*/README.md")} - ours
    for path in sorted(guides):
        if unsafe := _UNSAFE_GUIDE_COMMAND.search(path.read_text(encoding="utf-8", errors="replace")):
            name = path.relative_to(project_dir).as_posix()
            failures.append(f"{name}: sends the reader to the app's own data: {unsafe[0].strip()}")
    return failures


def _deploy_workflow_env_failures(project_dir: Path) -> list[str]:
    """Fail when an upstream deploy workflow adds, drops, or renames Secrets or Variables."""
    failures: list[str] = []
    for rel_path, expected_secrets, expected_vars in _EXPECTED_WORKFLOW_ENVS:
        wf_path = project_dir / rel_path
        if not wf_path.is_file():
            continue
        try:
            text = wf_path.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            continue
        found_secrets = {
            name for kind, name in _WORKFLOW_CONTEXT_REF.findall(text) if kind == "secrets"
        }
        found_vars = {
            name for kind, name in _WORKFLOW_CONTEXT_REF.findall(text) if kind == "vars"
        }
        if found_secrets != expected_secrets:
            failures.append(
                f"deploy workflow secrets drift in {rel_path}: "
                f"expected {sorted(expected_secrets)}, got {sorted(found_secrets)}"
            )
        if found_vars != expected_vars:
            failures.append(
                f"deploy workflow variables drift in {rel_path}: "
                f"expected {sorted(expected_vars)}, got {sorted(found_vars)}"
            )
    return failures


def main(argv: Sequence[str] | None = None) -> int:
    """Run the stack-facts check for one generated project directory."""
    parser = argparse.ArgumentParser(
        description=(
            "Check dev-ready-authored upstream claims against the generated project tree."
        )
    )
    parser.add_argument(
        "project_dir",
        nargs="?",
        type=Path,
        default=Path("."),
        help="generated project directory (default: current directory)",
    )
    args = parser.parse_args(argv)

    failures = check_stack_facts(args.project_dir)
    if failures:
        print("Stack facts drift detected:", file=sys.stderr)
        for failure in failures:
            print(f"- {failure}", file=sys.stderr)
        return 1

    print("Stack facts match the pinned upstream tree")
    return 0


if __name__ == "__main__":
    sys.exit(main())
