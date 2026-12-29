#!/usr/bin/env python3
"""Prove "a place for every feature" (FR-101) on a freshly generated project.

Adds two linked features by the project's own rules (trips point to drivers and to users),
checks their pages in the map of features (FR-103), lets Alembic write their migration, and
runs the project's guard, lint, and tests with the 90% coverage floor. It works on a throwaway PostgreSQL container, never on the app's own
database, but it changes the project folder it is given: use a project made for this.

    uv run python scripts/add_linked_features.py demo-app

Needs Docker, Git, and uv.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
import uuid
from collections import Counter
from collections.abc import Sequence
from pathlib import Path

GUARD = Path(".agents", "hooks", "guard.py")
FEATURE_MAP = Path(".agents", "skills", "verify", "scripts", "feature_map.py")
IMAGE = "postgres:18"
IMPORT_RULES = ("may not import", "is not the public side", "[max_file_lines]", "[hidden_failures]")
# Upstream files are never edited (ADR-022), so comparing against an empty commit produces this
# exact set of inherited findings (7 legacy structure, 9 comments, 5 v1.4/v1.5 lint patterns) and
# zero findings from imports, file-size, or hidden-failure rules.
INHERITED_UPSTREAM_FINDINGS = frozenset(
    {
        ("backend/app/api/routes/items.py", "[structure]"),
        ("backend/app/api/routes/login.py", "[structure]"),
        ("backend/app/api/routes/login.py", "a comment must give a reason"),
        ("backend/app/api/routes/private.py", "[structure]"),
        ("backend/app/api/routes/users.py", "[structure]"),
        ("backend/app/api/routes/utils.py", "[structure]"),
        ("backend/app/core/config.py", "bare `# type: ignore`"),
        ("backend/app/core/config.py", "a comment must give a reason"),
        ("backend/app/core/db.py", "a comment must give a reason"),
        ("backend/app/crud.py", "[structure]"),
        ("backend/app/crud.py", "a comment must give a reason"),
        ("backend/app/models.py", "[structure]"),
        ("backend/app/models.py", "a comment must give a reason"),
        ("backend/app/utils.py", "a comment must give a reason"),
        ("frontend/src/components/Admin/EditUser.tsx", "a comment must give a reason"),
        ("frontend/src/components/UserSettings/UserInformation.tsx", "a comment must give a reason"),
        ("frontend/src/components/theme-provider.tsx", "`useEffect` is not allowed"),
        ("frontend/src/components/ui/sidebar.tsx", "`useEffect` is not allowed"),
        ("frontend/src/hooks/useMobile.ts", "`useEffect` in `frontend/src/hooks/`"),
        ("frontend/src/routes/signup.tsx", "a comment must give a reason"),
        ("frontend/src/utils.ts", "`as any` is not allowed"),
    }
)

DRIVER_MODELS = '''import uuid

from sqlmodel import Field, SQLModel


class DriverCreate(SQLModel):
    name: str = Field(min_length=1, max_length=255)


class Driver(DriverCreate, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)


class DriverPublic(DriverCreate):
    id: uuid.UUID
'''

DRIVER_SERVICE = '''import uuid

from sqlmodel import Session

from app.features.drivers.models import Driver, DriverCreate


def create_driver(*, session: Session, driver_in: DriverCreate) -> Driver:
    driver = Driver.model_validate(driver_in)
    session.add(driver)
    session.commit()
    session.refresh(driver)
    return driver


def get_driver(*, session: Session, driver_id: uuid.UUID) -> Driver | None:
    return session.get(Driver, driver_id)
'''

DRIVER_ROUTES = '''from typing import Any

from fastapi import APIRouter, Depends

from app.api.deps import SessionDep, get_current_active_superuser
from app.features.drivers import service
from app.features.drivers.models import DriverCreate, DriverPublic

router = APIRouter(prefix="/drivers", tags=["drivers"])


@router.post(
    "/",
    response_model=DriverPublic,
    dependencies=[Depends(get_current_active_superuser)],
)
def create_driver(session: SessionDep, driver_in: DriverCreate) -> Any:
    return service.create_driver(session=session, driver_in=driver_in)
'''

TRIP_MODELS = '''import uuid

from sqlmodel import Field, Relationship, SQLModel

from app.features.drivers.models import Driver


class TripCreate(SQLModel):
    driver_id: uuid.UUID
    price: int = Field(ge=0)


class Trip(SQLModel, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    rider_id: uuid.UUID = Field(foreign_key="user.id", ondelete="CASCADE", index=True)
    driver_id: uuid.UUID = Field(foreign_key="driver.id", ondelete="RESTRICT")
    driver: Driver = Relationship()


class TripPublic(SQLModel):
    id: uuid.UUID
    driver_name: str


class Payment(SQLModel, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    payer_id: uuid.UUID | None = Field(
        default=None, foreign_key="user.id", ondelete="RESTRICT", index=True
    )
    price: int
'''

TRIP_SERVICE = '''import uuid

from sqlmodel import Session, col, update

from app.features.drivers import service as drivers
from app.features.trips.models import Payment, Trip, TripCreate


def book_trip(
    *, session: Session, trip_in: TripCreate, rider_id: uuid.UUID
) -> Trip | None:
    if drivers.get_driver(session=session, driver_id=trip_in.driver_id) is None:
        return None
    trip = Trip(rider_id=rider_id, driver_id=trip_in.driver_id)
    session.add(trip)
    session.add(Payment(payer_id=rider_id, price=trip_in.price))
    session.commit()
    session.refresh(trip)
    return trip


def release_payments(*, session: Session, payer_id: uuid.UUID) -> None:
    statement = update(Payment).where(col(Payment.payer_id) == payer_id)
    session.exec(statement.values(payer_id=None))
'''

TRIP_ROUTES = '''from fastapi import APIRouter, HTTPException

from app.api.deps import CurrentUser, SessionDep
from app.features.trips import service
from app.features.trips.models import TripCreate, TripPublic

router = APIRouter(prefix="/trips", tags=["trips"])


@router.post("/", response_model=TripPublic)
def book_trip(
    session: SessionDep, current_user: CurrentUser, trip_in: TripCreate
) -> TripPublic:
    trip = service.book_trip(session=session, trip_in=trip_in, rider_id=current_user.id)
    if trip is None:
        raise HTTPException(status_code=404, detail="Driver not found")
    return TripPublic(id=trip.id, driver_name=trip.driver.name)
'''

TRIP_TESTS = '''import uuid
from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, col, delete, select

from app.core.config import settings
from app.features.drivers.models import Driver
from app.features.trips.models import Payment, Trip
from app.models import User
from tests.utils.user import authentication_token_from_email
from tests.utils.utils import random_email

API = settings.API_V1_STR


@pytest.fixture(autouse=True)
def own_rows(db: Session) -> Generator[None]:
    yield
    db.rollback()
    for table in (Payment, Trip, Driver):
        db.execute(delete(table))
    db.commit()


def book(client: TestClient, db: Session, admin: dict[str, str]) -> dict[str, str]:
    """Let a new rider book a trip; return the rider's headers."""
    driver = client.post(f"{API}/drivers/", headers=admin, json={"name": "Ann"})
    rider = authentication_token_from_email(client=client, email=random_email(), db=db)
    trip = client.post(
        f"{API}/trips/",
        headers=rider,
        json={"driver_id": driver.json()["id"], "price": 5},
    )
    assert trip.status_code == 200
    assert trip.json()["driver_name"] == "Ann"
    return rider


def assert_only_the_payment_is_left(db: Session) -> None:
    db.expire_all()
    assert db.exec(select(Trip)).all() == []
    payment = db.exec(select(Payment)).one()
    assert (payment.payer_id, payment.price) == (None, 5)


def test_unknown_driver(
    client: TestClient, normal_user_token_headers: dict[str, str]
) -> None:
    trip = {"driver_id": str(uuid.uuid4()), "price": 5}
    response = client.post(
        f"{API}/trips/", headers=normal_user_token_headers, json=trip
    )
    assert response.status_code == 404


def test_rider_deletes_own_account(
    client: TestClient, db: Session, superuser_token_headers: dict[str, str]
) -> None:
    rider = book(client, db, superuser_token_headers)
    assert client.delete(f"{API}/users/me", headers=rider).status_code == 200
    assert_only_the_payment_is_left(db)


def test_admin_deletes_rider(
    client: TestClient, db: Session, superuser_token_headers: dict[str, str]
) -> None:
    book(client, db, superuser_token_headers)
    rider_id = db.exec(select(Trip.rider_id)).one()
    response = client.delete(
        f"{API}/users/{rider_id}", headers=superuser_token_headers
    )
    assert response.status_code == 200
    assert_only_the_payment_is_left(db)


def test_database_refuses_to_lose_a_payment(
    client: TestClient, db: Session, superuser_token_headers: dict[str, str]
) -> None:
    book(client, db, superuser_token_headers)
    rider_id = db.exec(select(Trip.rider_id)).one()
    with pytest.raises(IntegrityError):
        db.execute(delete(User).where(col(User.id) == rider_id))
'''

DRIVER_PAGE = """# Drivers

An administrator adds the drivers that riders can book.

- **Opens at**: no page; an administrator calls `/api/v1/drivers/`
- **Works when**: a trip with the new driver can be booked (`backend/tests/features/trips/test_trips.py`).
"""

TRIP_PAGE = """# Trips

A rider books a trip with a driver and pays for it.

- **Opens at**: no page; a signed-in rider calls `/api/v1/trips/`
- **Works when**: `backend/tests/features/trips/test_trips.py` books a trip and gets the driver's name back.

- **Watch out**: when a rider's account is deleted, the trips go and the payments stay.
"""

PAGES = {
    "docs/features/drivers.md": DRIVER_PAGE,
    "docs/features/trips.md": TRIP_PAGE,
}
FILES = {
    "backend/app/features/drivers/__init__.py": "",
    "backend/app/features/drivers/models.py": DRIVER_MODELS,
    "backend/app/features/drivers/service.py": DRIVER_SERVICE,
    "backend/app/features/drivers/routes.py": DRIVER_ROUTES,
    "backend/app/features/trips/__init__.py": "",
    "backend/app/features/trips/models.py": TRIP_MODELS,
    "backend/app/features/trips/service.py": TRIP_SERVICE,
    "backend/app/features/trips/routes.py": TRIP_ROUTES,
    "backend/tests/features/trips/__init__.py": "",
    "backend/tests/features/trips/test_trips.py": TRIP_TESTS,
}
EDITS = {
    "backend/app/api/main.py": (
        (
            "from app.core.config import settings\n",
            "from app.core.config import settings\n"
            "from app.features.drivers import routes as drivers\n"
            "from app.features.trips import routes as trips\n",
        ),
        (
            "api_router.include_router(items.router)\n",
            "api_router.include_router(items.router)\n"
            "api_router.include_router(drivers.router)\n"
            "api_router.include_router(trips.router)\n",
        ),
    ),
    "backend/app/api/routes/users.py": (
        ("from app.models import (\n", "from app.features.trips import service as trips\n"
         "from app.models import (\n"),
        (
            "    session.delete(current_user)\n",
            "    trips.release_payments(session=session, payer_id=current_user.id)\n"
            "    session.delete(current_user)\n",
        ),
        (
            "    session.delete(user)\n",
            "    trips.release_payments(session=session, payer_id=user.id)\n"
            "    session.delete(user)\n",
        ),
    ),
}


def run(command: Sequence[str], cwd: Path, env: dict[str, str] | None = None) -> str:
    """Run one step and show it; end the script when it fails."""
    print(f"$ {' '.join(command)}", flush=True)
    result = subprocess.run(
        command, cwd=cwd, env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT
    )
    print(result.stdout, flush=True)
    if result.returncode != 0:
        sys.exit(f"failed with exit code {result.returncode}: {' '.join(command)}")
    return result.stdout


def commit(project: Path, message: str, *options: str) -> None:
    who = ("-c", "user.name=ci", "-c", "user.email=ci@example.invalid")
    run(("git", *who, "commit", "-q", "--no-verify", "-m", message, *options), project)


def check_untouched_project(project: Path) -> None:
    """Verify the fresh project passes its own checks, and only known upstream lines fire vs empty."""
    if (project / ".git").exists():
        sys.exit(f"{project} is a Git repository already; give a freshly generated project")
    run((sys.executable, str(FEATURE_MAP), "--check"), project)
    run(("git", "init", "-q"), project)
    commit(project, "empty", "--allow-empty")
    found = subprocess.run(
        (sys.executable, str(GUARD), "--check"), cwd=project, capture_output=True, text=True
    )
    lines = found.stdout.splitlines()
    summary = lines[0] if lines else ""
    finding_lines = [line for line in lines if line.startswith("- ")]
    wrong = [line for line in finding_lines if any(x in line for x in IMPORT_RULES)]
    matched: list[tuple[str, str]] = []
    unexpected: list[str] = []
    for line in finding_lines:
        hits = [
            pair
            for pair in INHERITED_UPSTREAM_FINDINGS
            if line.startswith(f"- {pair[0]}: ") and pair[1] in line
        ]
        if len(hits) == 1:
            matched.append(hits[0])
        else:
            unexpected.append(line)
    expected_counts = Counter(INHERITED_UPSTREAM_FINDINGS)
    observed_counts = Counter(matched)
    if (
        found.returncode not in (0, 1)
        or "changed file(s) scanned" not in summary
        or wrong
        or unexpected
        or observed_counts != expected_counts
    ):
        missing = sorted(expected_counts - observed_counts)
        duplicated = sorted(observed_counts - expected_counts)
        sys.exit(
            "\n".join(
                [
                    "upstream's own files did not match the exact inherited baseline:",
                    *wrong,
                    *unexpected,
                    *(f"missing: {pair}" for pair in missing),
                    *(f"duplicated: {pair}" for pair in duplicated),
                    found.stdout,
                    found.stderr,
                ]
            )
        )
    print(f"untouched upstream matches exact inherited baseline ({summary})", flush=True)
    run(("git", "add", "-A"), project)
    commit(project, "generated project")
    run((sys.executable, str(GUARD), "--check"), project)


def write_files(project: Path, files: dict[str, str]) -> None:
    for relative, text in files.items():
        target = project / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")


def add_features(project: Path) -> None:
    write_files(project, FILES)
    for relative, edits in EDITS.items():
        target = project / relative
        text = target.read_text(encoding="utf-8")
        for old, new in edits:
            if text.count(old) != 1:
                sys.exit(f"{relative} no longer holds this text exactly once:\n{old}")
            text = text.replace(old, new)
        target.write_text(text, encoding="utf-8")


def map_must_fail(project: Path, *expected: str) -> None:
    found = subprocess.run(
        (sys.executable, str(FEATURE_MAP), "--check"), cwd=project, capture_output=True, text=True
    )
    if found.returncode != 1 or not all(text in found.stdout for text in expected):
        sys.exit(f"the map's check did not name {expected}:\n{found.stdout}{found.stderr}")
    print(f"the map's check names {', '.join(expected)}", flush=True)


def check_feature_map(project: Path) -> None:
    """The map asks for the two pages, accepts them, and finds an address that is wrong."""
    map_must_fail(project, *PAGES)
    write_files(project, PAGES)
    run((sys.executable, str(FEATURE_MAP), "--check"), project)
    items = project / "docs" / "features" / "items.md"
    text = items.read_text(encoding="utf-8")
    items.write_text(text.replace("`/items`", "`/itemz`"), encoding="utf-8")
    map_must_fail(project, "`/itemz`", "`/items`")
    items.write_text(text, encoding="utf-8")


def prove(project: Path, database: str) -> None:
    backend = project / "backend"
    env = {name: value for name, value in os.environ.items() if name != "VIRTUAL_ENV"}
    env["DATABASE_URL"] = database
    uv = ("uv", "run")
    run((*uv, "alembic", "upgrade", "head"), backend, env)
    run((*uv, "alembic", "revision", "--autogenerate", "-m", "Add drivers and trips"), backend, env)
    added = run(("git", "ls-files", "-o", "--exclude-standard", "app/alembic"), backend).split()
    if len(added) != 1:
        sys.exit(f"expected one new migration, found {added}")
    migration = (backend / added[0]).read_text(encoding="utf-8")
    for table in ("driver", "trip", "payment"):
        if f"op.create_table('{table}'" not in migration:
            sys.exit(f"the migration does not create the table {table!r}:\n{migration}")
    run((*uv, "bash", "scripts/prestart.sh"), backend, env)
    run((*uv, "alembic", "check"), backend, env)
    run((*uv, "bash", "scripts/lint.sh"), backend, env)
    run((*uv, "bash", "scripts/tests-start.sh"), backend, env)
    run((*uv, "coverage", "report", "--fail-under=90"), backend, env)
    run((sys.executable, str(GUARD), "--check"), project)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("project", type=Path, help="a freshly generated project; it is changed")
    project = parser.parse_args().project.resolve()
    if not (project / GUARD).is_file():
        sys.exit(f"{project} is not a generated project")
    check_untouched_project(project)
    add_features(project)
    check_feature_map(project)

    name = f"dev-ready-linked-features-{uuid.uuid4().hex[:8]}"
    password = uuid.uuid4().hex
    try:
        run(
            ("docker", "run", "-d", "--rm", "--name", name, "-p", "127.0.0.1::5432", "-e")
            + (f"POSTGRES_PASSWORD={password}", "-e", "POSTGRES_DB=app", IMAGE),
            project,
        )
        port = run(("docker", "port", name, "5432/tcp"), project).strip().rpartition(":")[2]
        # Asked over TCP: while the image sets itself up, only its socket answers.
        ready = ("docker", "exec", name, "pg_isready", "-q", "-h", "127.0.0.1", "-d", "app")
        for _ in range(60):
            if subprocess.run(ready, capture_output=True).returncode == 0:
                break
            time.sleep(1)
        else:
            sys.exit("the throwaway database did not start")
        prove(project, f"postgresql://postgres:{password}@127.0.0.1:{port}/app")
    finally:
        subprocess.run(("docker", "rm", "-f", "-v", name), capture_output=True)
    print("Two linked features work by the project's own rules.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
