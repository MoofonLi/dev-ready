"""Exact edits to upstream files that keep a new project's passwords and data safe (ADR-042).

Each edit names the upstream line it replaces. When that line is gone, generation stops
instead of shipping a project without the fix.
"""

from pathlib import Path

from dev_ready.errors import VerificationError

__all__ = ["UPSTREAM_EDITS", "apply_upstream_edits", "rewrite_markers"]

_ON_MASTER = "    branches:\n      - master\n"
_ON_MAIN_AND_MASTER = "    branches:\n      - main\n      - master\n"
_TESTS_MAY = "ENABLE_PRIVATE_ROUTES=true"

UPSTREAM_EDITS: dict[str, tuple[tuple[str, str], ...]] = {
    # The owner's password is written to `.env`, so Git must never see it.
    ".gitignore": (
        (
            "node_modules/\n",
            "node_modules/\n# Your own settings and passwords. .env.example holds the defaults.\n"
            "/.env\n",
        ),
    ),
    "development.md": (
        (
            "The tracked `.env` file contains local development defaults, passwords, and other "
            "configuration.",
            "The `.env` file contains your local passwords and other configuration, and Git "
            "ignores it. A fresh clone has none: `python3 .agents/start/start_app.py` creates it "
            "from the tracked `.env.example`, or copy it yourself with `cp .env.example .env`. "
            "`.env.example` holds only the defaults, never a real password.",
        ),
    ),
    # Upstream lets anybody create an account without signing in while in development.
    "backend/app/core/config.py": (
        (
            '    FASTAPI_ENV: Literal["development"] | None = None\n',
            '    FASTAPI_ENV: Literal["development"] | None = None\n'
            "    # Lets anybody create accounts without signing in. Only for automated tests.\n"
            "    ENABLE_PRIVATE_ROUTES: bool = False\n",
        ),
    ),
    "backend/app/api/main.py": (
        (
            'if settings.FASTAPI_ENV == "development":\n    api_router.include_router(private.router)',
            'if settings.FASTAPI_ENV == "development" and settings.ENABLE_PRIVATE_ROUTES:\n'
            "    api_router.include_router(private.router)",
        ),
    ),
    "compose.override.yml": (
        (
            '      FASTAPI_ENV: "development"\n',
            '      FASTAPI_ENV: "development"\n'
            '      ENABLE_PRIVATE_ROUTES: "${ENABLE_PRIVATE_ROUTES:-false}"\n',
        ),
    ),
    "backend/scripts/test.sh": (
        (
            "FASTAPI_ENV=development coverage run",
            f"FASTAPI_ENV=development {_TESTS_MAY} coverage run",
        ),
    ),
    # The frontend's tests use the generated client, so it keeps describing the route.
    "scripts/generate-client.sh": (
        (
            "FASTAPI_ENV=development uv run",
            f"FASTAPI_ENV=development {_TESTS_MAY} uv run",
        ),
    ),
    # The test workflows start on `main` too and make the `.env` that Git no longer holds.
    # The deploy workflows stay as they are: /deploy aligns their branch with consent.
    ".github/workflows/test-backend.yml": (
        (_ON_MASTER, _ON_MAIN_AND_MASTER),
        (
            "      - run: docker compose down -v --remove-orphans\n"
            "      - run: docker compose up -d --wait db mailpit\n",
            "      - run: cp .env.example .env\n"
            "      - run: docker compose down -v --remove-orphans\n"
            "      - run: docker compose up -d --wait db mailpit\n",
        ),
    ),
    ".github/workflows/test-docker-compose.yml": (
        (_ON_MASTER, _ON_MAIN_AND_MASTER),
        (
            "      - run: docker compose build\n",
            "      - run: cp .env.example .env\n      - run: docker compose build\n",
        ),
    ),
    ".github/workflows/playwright.yml": (
        ("    branches:\n    - master\n", "    branches:\n    - main\n    - master\n"),
        ("            - .env\n", "            - .env.example\n"),
        (
            "    - run: bash scripts/generate-client.sh\n",
            f"    - run: cp .env.example .env && printf '\\n{_TESTS_MAY}\\n' >> .env\n"
            "    - run: bash scripts/generate-client.sh\n",
        ),
    ),
}


def rewrite_markers(path: Path, replacements: tuple[tuple[str, str], ...]) -> None:
    """Apply exact marker replacements, failing loudly if upstream drifted."""
    try:
        content = path.read_bytes().decode("utf-8")
    except (OSError, UnicodeDecodeError) as error:
        raise VerificationError(
            f"generated project is missing a readable {path.name} file: {error}"
        ) from error

    missing = [old for old, _ in replacements if old not in content]
    if missing:
        joined = ", ".join(missing)
        raise VerificationError(
            f"generated {path.name} is missing expected marker(s): {joined} — "
            "upstream may have renamed or dropped them. File an issue against dev-ready or "
            "check the upstream pin."
        )

    for old, new in replacements:
        content = content.replace(old, new)
    path.write_bytes(content.encode("utf-8"))


def apply_upstream_edits(project_staging: Path) -> None:
    """Apply every edit, and keep `.env`'s defaults in a file that Git tracks."""
    for relative, replacements in UPSTREAM_EDITS.items():
        rewrite_markers(project_staging / relative, replacements)
    example = project_staging / ".env.example"
    example.write_bytes((project_staging / ".env").read_bytes())
