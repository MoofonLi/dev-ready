"""Exact edits to upstream files that keep a new project's passwords and data safe (ADR-042).

Each edit names the upstream line it replaces. When that line is gone, generation stops
instead of shipping a project without the fix.
"""

from pathlib import Path

from dev_ready.errors import VerificationError

__all__ = ["COMMIT_CHECKS", "UPSTREAM_EDITS", "apply_upstream_edits", "rewrite_markers"]

# Fails on every pull request unless the project has a hook configuration.
COMMIT_CHECKS = ".github/workflows/pre-commit.yml"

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
    # These two guides sent tests to the owner's own database.
    "backend/README.md": (
        (
            "To test the backend from the `backend` directory, run:\n"
            "\n"
            "```console\n"
            "$ uv run bash scripts/test.sh\n"
            "```\n"
            "\n"
            "The tests run with Pytest. Modify existing tests or add new ones in `./backend/tests/`.\n"
            "\n"
            "If you use GitHub Actions, the tests will run automatically.\n"
            "\n"
            "### Test a Running Stack\n"
            "\n"
            "If your stack is already up and you just want to run the tests, you can use:\n"
            "\n"
            "```bash\n"
            "docker compose exec backend bash scripts/tests-start.sh\n"
            "```\n"
            "\n"
            "The `/app/backend/scripts/tests-start.sh` script calls `pytest`. If you need to pass extra arguments to `pytest`, you can pass them to that command and they will be forwarded.\n"
            "\n"
            "For example, to stop on first error:\n"
            "\n"
            "```bash\n"
            "docker compose exec backend bash scripts/tests-start.sh -x\n"
            "```\n"
            "\n"
            "### Test Coverage\n"
            "\n"
            "When the tests run, they generate `htmlcov/index.html`. Open it in your browser to inspect the test coverage.\n"
            "\n",
            "Upstream's tests delete every user and item in the database they use. Run them from the project's root folder with this command, which needs Docker and gives them a throwaway database:\n"
            "\n"
            "```console\n"
            "$ python3 .agents/skills/verify/scripts/verify_app.py --only backend_checks\n"
            "```\n"
            "\n"
            "To run a single test file:\n"
            "\n"
            "```console\n"
            "$ python3 .agents/skills/verify/scripts/verify_app.py --test tests/api/routes/test_items.py\n"
            "```\n"
            "\n"
            "The tests run with Pytest. Modify existing tests or add new ones in `./backend/tests/`. **Never** run `scripts/test.sh`, `scripts/tests-start.sh`, or `pytest` yourself: they empty your local app's database.\n"
            "\n"
            "If you use GitHub Actions, the tests will run automatically, and each run keeps the test coverage report as an artifact.\n"
            "\n",
        ),
    ),
    "frontend/README.md": (
        (
            "The frontend includes initial end-to-end tests using Playwright. To run the tests, you need to have the Docker Compose stack running. Start the stack with the following command:\n"
            "\n"
            "```bash\n"
            "docker compose run --rm backend bash scripts/prestart.sh\n"
            "docker compose up -d --wait backend\n"
            "```\n"
            "\n"
            "Then, you can run the tests with the following command:\n"
            "\n"
            "```bash\n"
            "bunx playwright test\n"
            "```\n"
            "\n"
            "You can also run your tests in UI mode to see the browser and interact with it running:\n"
            "\n"
            "```bash\n"
            "bunx playwright test --ui\n"
            "```\n"
            "\n"
            "To stop and remove the Docker Compose stack and clean the data created in tests, use the following command:\n"
            "\n"
            "```bash\n"
            "docker compose down -v\n"
            "```\n",
            "The frontend includes initial end-to-end tests using Playwright. They create accounts and items, so they run on a Test Site: a temporary copy of the app with a database of its own, which is removed afterwards. Your own app and its data stay as they are. Run them from the project's root folder, with Docker running:\n"
            "\n"
            "```bash\n"
            "python3 .agents/skills/verify/scripts/test_site.py test\n"
            "```\n"
            "\n"
            "Playwright's own arguments go at the end, for example to run one file:\n"
            "\n"
            "```bash\n"
            "python3 .agents/skills/verify/scripts/test_site.py test tests/login.spec.ts\n"
            "```\n",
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
    # Without this, the tables of a feature that nobody imports get no migration, and
    # `alembic check` still passes.
    "backend/app/alembic/env.py": (
        (
            "from app.core.config import settings # noqa\n\ntarget_metadata = SQLModel.metadata\n",
            "from app.core.config import settings # noqa\n"
            "from app.features import load_feature_models  # noqa\n\n"
            "load_feature_models()\n"
            "target_metadata = SQLModel.metadata\n",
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
        # Reading a pull request's file list needs this in a private repository.
        (
            "  changes:\n    runs-on: ubuntu-latest\n",
            "  changes:\n    permissions:\n      contents: read\n      pull-requests: read\n"
            "    runs-on: ubuntu-latest\n",
        ),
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
        joined = ", ".join(old.strip().splitlines()[0] for old in missing)
        raise VerificationError(
            f"generated {path.name} is missing expected marker(s): {joined} — "
            "upstream may have renamed or dropped them. File an issue against dev-ready or "
            "check the upstream pin."
        )

    for old, new in replacements:
        content = content.replace(old, new)
    path.write_bytes(content.encode("utf-8"))


def apply_upstream_edits(project_staging: Path, *, commit_checks: bool) -> None:
    """Apply every edit, and keep `.env`'s defaults in a file that Git tracks.

    Without the commit checks (`prek`), their workflow is left out.
    """
    for relative, replacements in UPSTREAM_EDITS.items():
        rewrite_markers(project_staging / relative, replacements)
    example = project_staging / ".env.example"
    example.write_bytes((project_staging / ".env").read_bytes())
    workflow = project_staging / COMMIT_CHECKS
    if not workflow.is_file():
        raise VerificationError(f"generated project is missing {COMMIT_CHECKS}")
    if not commit_checks:
        workflow.unlink()
