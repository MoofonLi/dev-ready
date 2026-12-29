"""A place for every feature (FR-101): the guard's structure rules and the files behind them.

The generated ``guard.py`` runs as a subprocess, as each agent and ``/verify`` run it.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from dev_ready.intent import Answers, ProjectSelection
from dev_ready.manifest import load_default_manifest
from dev_ready.overlay import build_overlay_content
from dev_ready.upstream_edits import UPSTREAM_EDITS, rewrite_markers

CATALOG = load_default_manifest().components
GUARD = Path(".agents", "hooks", "guard.py")
RULES = Path(".agents", "hooks", "project-rules.json")
FEATURES = "backend/app/features"
COMPONENTS = "frontend/src/components"

MODELS = '''import uuid

from sqlmodel import Field, SQLModel


class UserBase(SQLModel):
    email: str = Field(max_length=255)


class User(UserBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    hashed_password: str


class Item(SQLModel, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    title: str
    owner_id: uuid.UUID = Field(foreign_key="user.id", ondelete="CASCADE")
'''
TRIP = '''

class Trip(SQLModel, table=True):
    number: int = Field(primary_key=True)
    distance: float
'''
CRUD = '''from sqlmodel import Session, select

from app.models import User


def get_user_by_email(*, session: Session, email: str) -> User | None:
    statement = select(User).where(User.email == email)
    session_user = session.exec(statement).first()
    return session_user
'''
CREATE_TRIP = '''

def create_trip(*, session: Session, distance: float) -> None:
    session.add(Trip(distance=distance))
    session.commit()
'''


@pytest.fixture
def project(tmp_path: Path) -> Path:
    root = tmp_path / "app"
    answers = Answers("app", root, ProjectSelection.default_set(CATALOG))
    for relative, data in build_overlay_content(answers, CATALOG).items():
        _put(root, relative, data)
    _put(root, "backend/app/models.py", MODELS)
    _put(root, "backend/app/crud.py", CRUD)
    return root


def _put(project: Path, relative: str, text: str | bytes) -> None:
    target = project / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(text if isinstance(text, bytes) else text.encode("utf-8"))


def _hook(project: Path, tool: str, tool_input: dict[str, object]) -> str:
    """What the guard says when it stops the write; empty when it lets the write pass."""
    event = {
        "hook_event_name": "PreToolUse",
        "cwd": str(project),
        "tool_name": tool,
        "tool_input": tool_input,
    }
    result = subprocess.run(
        [sys.executable, str(project / GUARD), "--agent", "claude", "--event", "PreToolUse"],
        input=json.dumps(event),
        capture_output=True,
        text=True,
        cwd=project,
        timeout=60,
        check=False,
    )
    assert result.returncode in (0, 2), result
    if result.returncode == 0:
        assert result.stderr == ""
    return result.stderr


def _write(project: Path, relative: str, text: str) -> str:
    return _hook(project, "Write", {"file_path": relative, "content": text})


def _edit(project: Path, relative: str, old: str, new: str) -> str:
    return _hook(
        project, "Edit", {"file_path": relative, "old_string": old, "new_string": new}
    )


def _patch(project: Path, *lines: str) -> str:
    patch = "\n".join(("*** Begin Patch", *lines, "*** End Patch", ""))
    return _hook(project, "apply_patch", {"command": patch})


def _git(project: Path, *args: str) -> None:
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args],
        cwd=project,
        check=True,
        capture_output=True,
    )


def _commit(project: Path) -> None:
    if not (project / ".git").exists():
        _git(project, "init", "-q")
    _git(project, "add", "-A")
    _git(project, "commit", "-qm", "work")


def _check(project: Path) -> tuple[int, str]:
    result = subprocess.run(
        [sys.executable, str(project / GUARD), "--check"],
        capture_output=True,
        text=True,
        cwd=project,
        timeout=60,
        check=False,
    )
    return result.returncode, result.stdout


# --- New code in upstream's shared files --------------------------------------


def test_new_table_in_shared_models_is_stopped(project: Path) -> None:
    said = _write(project, "backend/app/models.py", MODELS + TRIP)
    assert "backend/app/models.py: [structure]" in said
    assert "`Trip`" in said
    assert "backend/app/features/<name>/models.py" in said


def test_new_table_in_a_codex_patch_is_stopped(project: Path) -> None:
    added = [f"+{line}" for line in TRIP.splitlines()]
    said = _patch(project, "*** Update File: backend/app/models.py", "@@", *added)
    assert "`Trip`" in said


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("    hashed_password: str\n", "    hashed_password: str\n    phone: str | None = None\n"),
        ("class Item(SQLModel, table=True)", "class Product(SQLModel, table=True)"),
        ("    title: str\n", "    title: str\n\n\nclass ItemPublic(SQLModel):\n    title: str\n"),
    ],
    ids=["new field", "renamed table", "new schema without a table"],
)
def test_existing_models_may_change(project: Path, old: str, new: str) -> None:
    assert _edit(project, "backend/app/models.py", old, new) == ""


def test_a_new_table_in_the_place_of_a_deleted_one_is_not_a_rename(project: Path) -> None:
    kept = MODELS[: MODELS.index("class Item(")]
    assert "`Trip`" in _write(project, "backend/app/models.py", kept + TRIP.lstrip())


def test_new_function_in_crud_is_stopped(project: Path) -> None:
    said = _write(project, "backend/app/crud.py", CRUD + CREATE_TRIP)
    assert "`create_trip`" in said
    assert "backend/app/features/<name>/service.py" in said


def test_new_async_function_in_crud_is_stopped(project: Path) -> None:
    text = CRUD + CREATE_TRIP.replace("def create", "async def create")
    assert "`create_trip`" in _write(project, "backend/app/crud.py", text)


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("def get_user_by_email(", "def find_user_by_email("),
        ("    return session_user\n", "    if session_user is None:\n        return None\n"
         "    return session_user\n"),
        ("select(User)", "select(User).limit(1)"),
    ],
    ids=["renamed", "changed", "one line changed"],
)
def test_existing_functions_may_change(project: Path, old: str, new: str) -> None:
    assert _edit(project, "backend/app/crud.py", old, new) == ""


def test_new_route_file_is_stopped(project: Path) -> None:
    said = _write(project, "backend/app/api/routes/trips.py", "router = 1\n")
    assert "backend/app/features/<name>/routes.py" in said


def test_existing_route_file_may_change_and_be_renamed(project: Path) -> None:
    routes = "from fastapi import APIRouter\n\nrouter = APIRouter()\n\n\ndef read() -> int:\n    return 1\n"
    _put(project, "backend/app/api/routes/items.py", routes)
    assert _edit(project, "backend/app/api/routes/items.py", "return 1", "return 2") == ""
    _commit(project)
    old = project / "backend/app/api/routes/items.py"
    old.rename(old.with_name("products.py"))
    code, output = _check(project)
    assert code == 0, output


def test_new_feature_folder_is_left_alone(project: Path) -> None:
    assert _write(project, f"{FEATURES}/trips/models.py", "from app.models import User\n" + TRIP) == ""
    assert _write(project, f"{FEATURES}/trips/service.py", CREATE_TRIP) == ""
    assert _write(project, f"{FEATURES}/trips/routes.py", "router = 1\n") == ""


# --- Who may import whom ------------------------------------------------------


@pytest.mark.parametrize(
    "line",
    [
        "import app.features.drivers.routes",
        "import app.features.drivers.routes as driver_routes",
        "from app.features.drivers.routes import router",
        "from app.features.drivers import routes",
        "from app.features.drivers import service, _ranking",
        "from app.features.drivers.pricing.table import RATES",
        "from app.features import drivers",
        "from ..drivers import routes",
        "from ..drivers.routes import router",
        "from .. import drivers",
        "from ...features.drivers import routes",
        "def late() -> None:\n    from app.features.drivers import routes",
        "from typing import TYPE_CHECKING\n\nif TYPE_CHECKING:\n    from ..drivers import routes",
    ],
)
def test_feature_may_not_reach_inside_another(project: Path, line: str) -> None:
    said = _write(project, f"{FEATURES}/trips/service.py", line + "\n")
    assert f"{FEATURES}/trips/service.py: [structure]" in said
    assert "app.features.drivers" in said
    assert "`service` or `models`" in said


@pytest.mark.parametrize(
    "line",
    [
        "from app.features.drivers import service",
        "from app.features.drivers import service as drivers, models",
        "from app.features.drivers.service import assign",
        "from app.features.drivers.models import Driver",
        "import app.features.drivers.models",
        "from ..drivers.models import Driver",
        "from ..drivers import service",
        "from . import routes",
        "from .pricing import price",
        "from app.features.trips import routes",
        "from app.features.trips.pricing import price",
        "from app import crud",
        "from app.models import User",
        "TEXT = 'from app.features.drivers import routes'",
        "# from app.features.drivers import routes",
        "from app.features.drivers import (",
    ],
)
def test_feature_may_use_a_public_side_and_its_own_files(project: Path, line: str) -> None:
    # A leading `why:` keeps the comment rule out of this test.
    text = line.replace("# from", "# why: law, see https://example.com from") + "\n"
    assert _write(project, f"{FEATURES}/trips/service.py", text) == ""


@pytest.mark.parametrize(
    "path",
    [
        "backend/app/core/db.py",
        "backend/app/core/jobs/daily.py",
        "backend/app/models.py",
        "backend/app/crud.py",
        "backend/app/utils.py",
    ],
)
def test_core_may_not_import_a_feature(project: Path, path: str) -> None:
    _put(project, path, "VALUE = 1\n")
    said = _write(project, path, "from app.features.trips.service import x\n\nVALUE = 1\n")
    assert f"{path}: [structure]" in said
    assert "app.features.trips" in said
    assert "foreign key" in said


def test_core_may_load_the_tables_and_import_itself(project: Path) -> None:
    text = "from app.features import load_feature_models\nfrom app.models import User\nfrom .x import y\n"
    assert _write(project, "backend/app/core/db.py", text) == ""


def test_api_may_import_only_the_public_side_of_a_feature(project: Path) -> None:
    users = "backend/app/api/routes/users.py"
    _put(project, users, "router = 1\n")
    assert _write(project, users, "from app.features.trips import service\n") == ""
    assert _write(project, users, "from ...features.trips.models import Trip\n") == ""
    said = _write(project, users, "from ...features.trips.routes import router\n")
    assert "app.features.trips.routes" in said
    assert "`service` or `models`" in said


def test_api_main_may_include_a_features_router(project: Path) -> None:
    main = "backend/app/api/main.py"
    _put(project, main, "api_router = 1\n")
    assert _write(project, main, "from app.features.trips import routes as trips\n") == ""
    assert _write(project, main, "from app.features.trips.routes import router\n") == ""
    assert "pricing" in _write(project, main, "from app.features.trips import pricing\n")


def test_tests_and_the_app_entry_may_import_anything(project: Path) -> None:
    line = "from app.features.trips import routes\n"
    assert _write(project, "backend/tests/features/trips/test_routes.py", line) == ""
    assert _write(project, "backend/app/main.py", line) == ""


def test_only_a_new_import_counts(project: Path) -> None:
    path = f"{FEATURES}/trips/service.py"
    _put(project, path, "from app.features.drivers import routes\n\nA = 1\n")
    assert _edit(project, path, "A = 1", "A = 2") == ""
    assert "drivers.pricing" in _edit(
        project, path, "A = 1", "from app.features.drivers.pricing import A"
    )


@pytest.mark.parametrize(
    "line",
    [
        'import EditUser from "@/components/Admin/EditUser"',
        'import type { Row } from "@/components/Admin/columns"',
        'import {\n  columns,\n  type Row,\n} from "@/components/Admin/columns"',
        "import * as admin from '../Admin/columns'",
        'import "../Admin/setup"',
        'import EditUser from "./../Admin/EditUser"',
        'import EditUser from "../../components/Admin/EditUser"',
        'export { EditUser } from "../Admin/EditUser"',
        'export * from "../Admin/EditUser"',
        'const EditUser = lazy(() => import("@/components/Admin/EditUser"))',
        'const EditUser = lazy(\n  () => import(\n    "../Admin/EditUser"\n  ),\n)',
    ],
)
def test_component_folder_may_not_import_from_another(project: Path, line: str) -> None:
    path = f"{COMPONENTS}/Trips/TripCard.tsx"
    said = _write(project, path, line + "\n")
    assert f"{path}: [structure]" in said
    assert "components/Admin/" in said
    assert "components/Common/" in said


@pytest.mark.parametrize(
    "line",
    [
        'import { DataTable } from "@/components/Common/DataTable"',
        'import { Button } from "@/components/ui/button"',
        'import { Fade } from "../motion/fade"',
        'import { useTheme } from "@/components/theme-provider"',
        'import { useTheme } from "../theme-provider"',
        'import TripMenu from "./TripMenu"',
        'import TripMenu from "../Trips/TripMenu"',
        'import TripMenu from "@/components/Trips/TripMenu"',
        'import Map from "./Admin/Map"',
        'import useAuth from "@/hooks/useAuth"',
        'import { x } from "components/Admin/x"',
        'const path = "@/components/Admin/EditUser"',
        'const text = "import x from \'@/components/Admin/EditUser\'"',
    ],
)
def test_component_folder_may_use_shared_and_its_own_files(project: Path, line: str) -> None:
    assert _write(project, f"{COMPONENTS}/Trips/TripCard.tsx", line + "\n") == ""


def test_an_import_inside_a_comment_is_no_import(project: Path) -> None:
    text = '/** Example:\nimport EditUser from "@/components/Admin/EditUser"\n*/\nexport const a = 1\n'
    assert _write(project, f"{COMPONENTS}/Trips/TripCard.tsx", text) == ""


@pytest.mark.parametrize(
    "line",
    [
        'const E = lazy(() => import(/* @vite-ignore */ "@/components/Admin/EditUser"))',
        'import E from /* admin */ "@/components/Admin/EditUser"',
        'import /* side */ "@/components/Admin/setup"',
        'const E = lazy(() =>\n  import(\n                    "@/components/Admin/EditUser"\n  ),\n)',
        'import E from // admin\n  "@/components/Admin/EditUser"',
    ],
)
def test_comments_and_spaces_do_not_hide_an_import(project: Path, line: str) -> None:
    assert "components/Admin/" in _write(project, f"{COMPONENTS}/Trips/TripCard.tsx", line + "\n")


def test_a_folder_imported_through_its_index_counts(project: Path) -> None:
    _put(project, f"{COMPONENTS}/Admin/index.ts", "export const a = 1\n")
    said = _write(project, f"{COMPONENTS}/Trips/TripCard.tsx", 'import { a } from "@/components/Admin"\n')
    assert "components/Admin/" in said


@pytest.mark.parametrize(
    "body",
    [
        'const code = `\nimport EditUser from "@/components/Admin/EditUser"\n`\n',
        "const hint = 'Use import(\"@/components/Admin/EditUser\")'\n",
    ],
)
def test_an_import_inside_a_string_is_no_import(project: Path, body: str) -> None:
    assert _write(project, f"{COMPONENTS}/Orders/Snippet.tsx", f"export {body}") == ""


def test_pages_may_combine_features(project: Path) -> None:
    text = 'import AddUser from "@/components/Admin/AddUser"\nimport T from "@/components/Trips/T"\n'
    assert _write(project, "frontend/src/routes/_layout/admin.tsx", text) == ""


def test_only_a_new_component_import_counts(project: Path) -> None:
    path = f"{COMPONENTS}/Trips/TripCard.tsx"
    _put(project, path, 'import E from "../Admin/EditUser"\n\nexport const a = 1\n')
    assert _edit(project, path, "a = 1", "a = 2") == ""


# --- File size ----------------------------------------------------------------


@pytest.mark.parametrize(
    ("source", "target", "text", "words"),
    [
        (
            f"{FEATURES}/drivers/helper.py",
            f"{FEATURES}/trips/helper.py",
            "from app.features.drivers import routes\n\nROUTER = routes.router\n",
            "app.features.drivers.routes",
        ),
        (
            f"{FEATURES}/drivers/helper.py",
            f"{FEATURES}/trips/helper.py",
            "from app.features.drivers.pricing import price\n\nPRICE = price\n",
            "app.features.drivers.pricing",
        ),
        (
            f"{FEATURES}/drivers/routes.py",
            "backend/app/api/routes/drivers.py",
            "from fastapi import APIRouter\n\nrouter = APIRouter()\n",
            "a new route file",
        ),
        (
            f"{FEATURES}/trips/caller.py",
            "backend/app/core/caller.py",
            "from app.features.drivers.models import Driver\n\nTABLE = Driver\n",
            "shared code may not import",
        ),
        (
            f"{COMPONENTS}/Items/Helper.tsx",
            f"{COMPONENTS}/Trips/Helper.tsx",
            'import AddItem from "@/components/Items/AddItem"\n\nexport const Add = AddItem\n',
            "components/Items/",
        ),
    ],
)
def test_moving_a_file_into_another_place_does_not_carry_its_old_rights(
    project: Path, source: str, target: str, text: str, words: str
) -> None:
    _put(project, source, text)
    _commit(project)
    assert words in _patch(
        project,
        f"*** Update File: {source}",
        f"*** Move to: {target}",
        "@@",
        f"-{text.splitlines()[-1]}",
        f"+{text.splitlines()[-1]}  ",
    )
    (project / target).parent.mkdir(parents=True, exist_ok=True)
    _git(project, "mv", source, target)
    code, output = _check(project)
    assert code == 1
    assert words in output


def test_renaming_a_file_in_its_own_place_keeps_its_old_imports(project: Path) -> None:
    old = f"{FEATURES}/trips/helper.py"
    _put(project, old, "from ..drivers.pricing import price\n\nPRICE = price\n")
    _put(project, f"{COMPONENTS}/Trips/A.tsx", 'export { default } from "../Items/AddItem"\n')
    _commit(project)
    _git(project, "mv", old, f"{FEATURES}/trips/tools.py")
    _git(project, "mv", f"{COMPONENTS}/Trips/A.tsx", f"{COMPONENTS}/Trips/B.tsx")
    assert _check(project)[0] == 0


@pytest.mark.parametrize(
    "header",
    ["@@ -20,1 +20,4 @@", "@@ class Item(SQLModel, table=True):"],
)
def test_a_patch_with_line_numbers_or_a_repeated_anchor_is_judged(
    project: Path, header: str
) -> None:
    answer = _patch(
        project,
        "*** Update File: backend/app/models.py",
        header,
        " class Item(SQLModel, table=True):",
        "+    pass",
        "+",
        "+class Sneaky(SQLModel, table=True):",
        "     id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)",
    )
    assert "`Sneaky`" in answer


def _lines(count: int) -> str:
    return "".join(f"value_{number} = {number}\n" for number in range(count))


@pytest.mark.parametrize("path", [f"{FEATURES}/trips/service.py", "frontend/src/hooks/useTrips.ts"])
def test_a_file_that_grows_past_the_limit_is_stopped(project: Path, path: str) -> None:
    assert _write(project, path, _lines(400)) == ""
    said = _write(project, path, _lines(401))
    assert f"{path}: [max_file_lines]" in said
    assert "401" in said and "400" in said
    assert "by feature or by job" in said


def test_a_file_above_the_limit_may_shrink_or_stay_equal(project: Path) -> None:
    path = f"{FEATURES}/trips/service.py"
    _put(project, path, _lines(500))
    assert _edit(project, path, "value_7 = 7\n", "value_7 = 8\n") == ""
    assert _edit(project, path, "value_7 = 7\n", "") == ""
    assert "501" in _edit(project, path, "value_7 = 7\n", "value_7 = 7\nmore = 1\n")


@pytest.mark.parametrize(
    "path",
    [
        "backend/tests/features/trips/test_service.py",
        "backend/app/alembic/versions/abc_trips.py",
        f"{COMPONENTS}/ui/sidebar.tsx",
        f"{COMPONENTS}/motion/fade.tsx",
        "frontend/src/lib/api.gen.ts",
        "frontend/src/lib/price.test.ts",
        "scripts/tool.py",
    ],
)
def test_the_size_rule_leaves_other_files_alone(project: Path, path: str) -> None:
    assert _write(project, path, _lines(900)) == ""


def test_moving_a_long_file_is_not_growth(project: Path) -> None:
    _put(project, f"{FEATURES}/trips/service.py", _lines(500))
    _commit(project)
    (project / FEATURES / "rides").mkdir()
    (project / FEATURES / "trips/service.py").rename(project / FEATURES / "rides/service.py")
    code, output = _check(project)
    assert code == 0, output


# --- Switches and doubt -------------------------------------------------------


def test_switches_turn_each_check_off(project: Path) -> None:
    rules = json.loads((project / RULES).read_text(encoding="utf-8"))
    path = f"{FEATURES}/trips/service.py"
    text = "from app.features.drivers import routes\n" + _lines(500)

    rules["built_in"] = {"structure": True}
    _put(project, RULES.as_posix(), json.dumps(rules))
    said = _write(project, path, text)
    assert "[structure]" in said and "[max_file_lines]" not in said

    rules["built_in"] = {"max_file_lines": 400}
    _put(project, RULES.as_posix(), json.dumps(rules))
    said = _write(project, path, text)
    assert "[structure]" not in said and "[max_file_lines]" in said

    del rules["built_in"]
    _put(project, RULES.as_posix(), json.dumps(rules))
    assert _write(project, path, text) == ""


@pytest.mark.parametrize("broken", ["before", "after"])
def test_code_that_does_not_parse_is_not_judged(project: Path, broken: str) -> None:
    unreadable = MODELS + "\n\ndef (:\n"
    if broken == "before":
        _put(project, "backend/app/models.py", unreadable)
        assert _write(project, "backend/app/models.py", MODELS + TRIP) == ""
    else:
        assert _write(project, "backend/app/models.py", unreadable + TRIP) == ""


def test_the_backends_newest_syntax_does_not_hide_a_file(project: Path) -> None:
    text = "try:\n    pass\nexcept ValueError, KeyError:\n    pass\n"
    _put(project, f"{FEATURES}/trips/service.py", text)
    said = _write(
        project, f"{FEATURES}/trips/service.py", "from app.features.drivers import routes\n" + text
    )
    assert "[structure]" in said


def test_an_edit_with_an_unknown_place_is_not_judged(project: Path) -> None:
    assert _edit(project, "backend/app/models.py", "not there\n", TRIP) == ""


def test_check_names_every_misplaced_file(project: Path) -> None:
    _commit(project)
    _put(project, "backend/app/models.py", MODELS + TRIP)
    _put(project, "backend/app/api/routes/trips.py", "router = 1\n")
    _put(project, f"{COMPONENTS}/Trips/T.tsx", 'import E from "../Admin/E"\n')
    code, output = _check(project)
    assert code == 1
    assert "3 finding(s)" in output


# --- Tables cannot be forgotten -----------------------------------------------


ENV_EDIT = "backend/app/alembic/env.py"


def test_alembic_loads_every_features_tables(tmp_path: Path) -> None:
    env = tmp_path / "env.py"
    env.write_text(
        "from app.models import SQLModel  # noqa\n"
        "from app.core.config import settings # noqa\n"
        "\n"
        "target_metadata = SQLModel.metadata\n",
        encoding="utf-8",
    )
    rewrite_markers(env, UPSTREAM_EDITS[ENV_EDIT])
    text = env.read_text(encoding="utf-8")
    assert "from app.features import load_feature_models" in text
    assert text.index("\nload_feature_models()\n") < text.index("target_metadata =")


def _python(project: Path, code: str) -> str:
    result = subprocess.run(
        [sys.executable, "-c", code],
        cwd=project / "backend",
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    return result.stdout


def test_every_features_models_load_only_on_request(project: Path) -> None:
    _put(project, "backend/app/__init__.py", "")
    _put(project, f"{FEATURES}/trips/models.py", "print('trips')\n")
    _put(project, f"{FEATURES}/drivers/models/__init__.py", "print('drivers')\n")
    _put(project, f"{FEATURES}/drivers/__init__.py", "")
    _put(project, f"{FEATURES}/maps/service.py", "print('maps')\n")

    assert _python(project, "import app.features.trips.models") == "trips\n"
    loaded = _python(project, "from app.features import load_feature_models as f; f()")
    assert loaded == "drivers\ntrips\n"


def test_architecture_starts_with_the_real_boundaries(project: Path) -> None:
    text = (project / "docs/architecture.md").read_text(encoding="utf-8")
    for needed in (
        "backend/app/features/<name>/",
        "backend/app/api/main.py",
        "frontend/src/components/<Name>/",
        "load_feature_models()",
        "back_populates",
        "`CASCADE`",
        "`RESTRICT`",
        "`SET NULL`",
    ):
        assert needed in text
    assert len(text.splitlines()) <= 80
