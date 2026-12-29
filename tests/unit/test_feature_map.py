"""The map of features (FR-103): `feature_map.py` as a command, in small projects."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
TEMPLATES = REPO_ROOT / "src" / "dev_ready" / "templates"
SCRIPT = Path(".agents", "skills", "verify", "scripts", "feature_map.py")
RULES = ".agents/hooks/project-rules.json"
ROUTES = "frontend/src/routes"
ROUTE_LIST = "frontend/src/routeTree.gen.ts"
REFRESH = "cd frontend && bunx vite build"

PAGE = """\
# Trips

A rider books a trip with a free driver and sees its price first.

- **Opens at**: `/trips`, signed in
- **Works when**: after "Book", the trip is at the top of the list.

- **Opens at**: `/trips/$tripId`, by choosing a trip in the list
- **Works when**: the page shows the driver and the price.

- **Watch out**: a driver on a trip is not offered.
"""
SERVICE = PAGE.split("- **Opens at**")[0] + (
    "- **Opens at**: no page; every night a job starts it\n"
    "- **Works when**: `backend/tests/features/trips/test_trips.py` passes.\n"
)
# Page file -> address, as the router's own build writes them (checked with bunx vite build).
PAGE_FILES = {
    "_layout/index.tsx": "/",
    "_layout/trips.tsx": "/trips",
    "_layout/trips/$tripId.tsx": "/trips/$tripId",
    "_layout/orders.$id.edit.tsx": "/orders/$id/edit",
    "files[.]json.tsx": "/files.json",
    "posts/index.tsx": "/posts/",
    "posts/{-$locale}.tsx": "/posts/{-$locale}",
    "_layout/files/$.tsx": "/files/$",
    "(auth)/join.tsx": "/join",
}
ROUTE = 'export const Route = createFileRoute("/x")({ component: () => null })\n'


def _write(root: Path, relative: str, text: str = "x = 1\n") -> Path:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode("utf-8"))
    return path


def _route_list(files: dict[str, str], lazy: tuple[str, ...] = ()) -> str:
    def stem(path: str) -> str:
        return path.rsplit(".", 1)[0]

    imports = "".join(
        f"import {{ Route as R{number} }} from './routes/{stem(path)}'\n"
        for number, path in enumerate(files)
    )
    loads = "".join(
        f"  .lazy(() =>\n  import('./routes/{stem(path)}').then((d) => d.Route),\n)\n"
        for path in lazy
    )
    keys = "".join(f"  '{address}': typeof R{number}\n" for number, address in enumerate(files.values()))
    return (
        "import { createFileRoute } from '@tanstack/react-router'\n\n"
        "import { Route as rootRouteImport } from './routes/__root'\n"
        "import { Route as LayoutRouteImport } from './routes/_layout'\n"
        f"{imports}\n{loads}\n"
        f"export interface FileRoutesByFullPath {{\n{keys}}}\n"
        "export interface FileRoutesById {\n  '/_layout/trips': typeof R1\n}\n"
    )


@pytest.fixture
def project(tmp_path: Path) -> Path:
    """A project with one feature, its page, and a fresh route list."""
    root = tmp_path / "app"
    (root / SCRIPT).parent.mkdir(parents=True)
    shutil.copyfile(TEMPLATES / "skills/verify/scripts/feature_map.py", root / SCRIPT)
    _write(root, RULES, (TEMPLATES / "hooks/project-rules.json").read_text(encoding="utf-8"))
    for name in ("__root.tsx", "_layout.tsx", *PAGE_FILES):
        _write(root, f"{ROUTES}/{name}", ROUTE)
    _write(root, ROUTE_LIST, _route_list(PAGE_FILES))
    _write(root, "backend/app/features/__init__.py")
    _write(root, "backend/app/features/trips/service.py")
    _write(root, "docs/features/trips.md", PAGE)
    return root


def _run(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(root / SCRIPT), *args],
        cwd=root.parent,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=60,
        check=False,
    )


def _passes(root: Path) -> None:
    result = _run(root, "--check")
    assert result.returncode == 0, result


def _finds(root: Path, *words: str, problems: int = 1) -> str:
    """The check names exactly this many problems, one per line, and one holds all the words."""
    result = _run(root, "--check")
    assert result.returncode == 1, result
    lines = [line for line in result.stdout.splitlines() if line.startswith("- ")]
    assert len(lines) == problems == len(result.stdout.splitlines()) - 1, result.stdout
    assert any(all(word in line for word in words) for line in lines), result.stdout
    return result.stdout


def _cannot(root: Path, word: str, *args: str) -> None:
    result = _run(root, *(args or ("--check",)))
    assert result.returncode == 2, result
    assert word in result.stderr and len(result.stderr.splitlines()) == 1, result


def _page(root: Path, text: str, name: str = "trips") -> None:
    _write(root, f"docs/features/{name}.md", text)


# --- The index --------------------------------------------------------------------


def test_the_index_shows_what_the_app_does_and_what_the_name_leads_to(project: Path) -> None:
    _write(project, "backend/app/features/trip_history/models/__init__.py")
    _write(project, "backend/tests/features/trip_history/test_x.py")
    _write(project, "frontend/src/components/TripHistory/List.tsx")
    _page(project, PAGE.replace("# Trips", "# Past trips"), "trip_history")
    _write(project, "backend/app/features/drivers/models.py")

    result = _run(project)

    assert result.returncode == 0, result
    assert "- **Trips** (docs/features/trips.md): A rider books a trip" in result.stdout
    assert "Opens at: `/trips`, `/trips/$tripId`" in result.stdout
    past = result.stdout.split("**Past trips**")[1].split("**Trips**")[0]
    for folder in (
        "backend/app/features/trip_history/",
        "backend/tests/features/trip_history/",
        "frontend/src/components/TripHistory/",
    ):
        assert f"`{folder}`" in past
    assert "tests/features/trips/" not in result.stdout
    assert "Without a page: `backend/app/features/drivers/`" in result.stdout


# --- What is right ----------------------------------------------------------------


def test_a_project_with_its_pages_passes_and_nothing_is_written(project: Path) -> None:
    before = {path: path.stat().st_mtime_ns for path in project.rglob("*")}
    _passes(project)
    assert _run(project).returncode == 0
    assert {path: path.stat().st_mtime_ns for path in project.rglob("*")} == before


@pytest.mark.parametrize(
    "text",
    [
        PAGE.replace("\n", "\r\n"),
        "\ufeff" + PAGE,
        SERVICE,
        PAGE.replace("**Opens at**:", "**Opens at:**"),
        PAGE.replace("A rider books a trip", "乘客預約行程").replace(
            "**Works when**: the page shows", "**Works when**：頁面顯示"
        ),
        PAGE.replace("`/trips`, signed in", "`/trips`, `/` or\n  `/posts/`, not `/api/v1/trips/`"),
        PAGE.replace("**Works when**: after", "**Works when**:\n  - after"),
        PAGE.replace("a driver on", "a `useTodo` hook, a TODO list, 3 < 5 > 2: a driver on"),
        PAGE + "\n- **Code**: `frontend/src/routes/_layout/trips/$tripId.tsx`, `backend/app/`\n",
        PAGE.rstrip() + "\n" * 30,
    ],
    ids=["crlf", "bom", "no-page", "colon-inside", "chinese", "many", "list", "words", "code", "40"],
)
def test_right_pages_pass(project: Path, text: str) -> None:
    _page(project, text)
    _passes(project)


def test_caches_hidden_folders_and_folders_without_source_are_no_features(project: Path) -> None:
    for name in ("__pycache__/a.py", "gone/__pycache__/a.py", ".hidden/a.py", "notes/a.md"):
        _write(project, f"backend/app/features/{name}")
    _write(project, "frontend/src/components/Clock/Clock.tsx")
    _passes(project)


# --- A feature without a page -----------------------------------------------------


@pytest.mark.parametrize("source", ["trip_history/models/__init__.py", "trip_history/routes.py"])
def test_a_feature_without_a_page_is_found(project: Path, source: str) -> None:
    _write(project, f"backend/app/features/{source}")
    line = _finds(project, "features/trip_history/", "Write docs/features/trip_history.md")
    assert "**Opens at**" in line and "**Works when**" in line


def test_a_page_with_a_dash_is_not_the_page_of_a_name_with_an_underscore(project: Path) -> None:
    _write(project, "backend/app/features/trip_history/service.py")
    _page(project, PAGE, "trip-history")
    _finds(project, "Write docs/features/trip_history.md", problems=2)


def test_deleting_all_pages_is_found(project: Path) -> None:
    shutil.rmtree(project / "docs/features")
    _finds(project, "features/trips/ has no page")
    shutil.rmtree(project / "backend/app/features/trips")
    _finds(project, "holds no page")


# --- What a page has to say -------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "words"),
    [
        (PAGE.replace("# Trips", "Trips are nice."), ["no title"]),
        (PAGE.replace("A rider books a trip with a free driver and sees its price first.", ""),
         ["no summary"]),
        (PAGE.split("- **Opens")[0], ["Add one pair", "English"]),
        (PAGE.replace("Opens at", "開啟於").replace("Works when", "成功時"), ["Add one pair"]),
        (PAGE.replace("- **Works when**: the page shows the driver and the price.\n", ""),
         ["without its partner"]),
        (PAGE.replace("the page shows the driver and the price.", "..."), ["empty `Works when`"]),
        (PAGE.replace("the page shows the driver and the price.", "TBD"), ["placeholder `", "TBD"]),
        (PAGE.replace('after "Book"', "after <what happens>"), ["`<what happens>`"]),
        (PAGE.replace("`/trips`, signed in", "/trips, signed in"), ["Put it in backticks"]),
        (PAGE + "\n" * 30, ["41 lines", "40"]),
    ],
    ids=["title", "summary", "pairs", "labels", "alone", "empty", "tbd", "shape", "bare", "long"],
)  # fmt: skip
def test_an_unfinished_page_is_found(project: Path, text: str, words: list[str]) -> None:
    _page(project, text)
    _finds(project, "docs/features/trips.md", *words)


# --- A page that points at nothing ------------------------------------------------


@pytest.mark.parametrize(
    "path", ["backend/app/gone.py", "../app", "/etc/hosts", "backend/app/Features/", "link/x.py"]
)
def test_code_that_is_gone_or_outside_is_found(project: Path, path: str) -> None:
    _write(project.parent, "outside/x.py")
    (project / "link").symlink_to(project.parent / "outside")
    _page(project, f"{PAGE}\n- **Code**: `backend/app/`, `{path}`\n")
    _finds(project, f"`{path}`", "delete the page together with its feature")


def test_a_page_needs_a_feature_folder_or_code(project: Path) -> None:
    _page(project, PAGE, "billing")
    _finds(project, "docs/features/billing.md", "`- **Code**: `")
    _page(project, PAGE + "\n- **Code**: the billing files\n", "billing")
    _finds(project, "docs/features/billing.md", "in backticks")
    _page(project, PAGE + "\n- **Code**: `backend/app/features/`\n", "billing")
    _passes(project)


@pytest.mark.parametrize(
    ("wrong", "nearest"),
    [
        ("/trip", "/trips"),
        ("/_layout/trips", "/trips"),
        ("/trips/$id", "/trips/$tripId"),
        ("/posts", "/posts/"),
        ("/trips?day=1", "/trips"),
    ],
)
def test_an_address_the_app_does_not_have_is_found(
    project: Path, wrong: str, nearest: str
) -> None:
    _page(project, PAGE.replace("`/trips`,", f"`/`, `{wrong}`,"))
    _finds(project, f"`{wrong}`", f"nearest one is `{nearest}`")


# --- The route list ---------------------------------------------------------------


def test_a_renamed_page_file_with_an_old_list_is_found_twice(project: Path) -> None:
    routes = project / ROUTES / "_layout"
    (routes / "trips.tsx").rename(routes / "journeys.tsx")
    out = _finds(project, "names the page file", "_layout/trips, which is gone", problems=2)
    assert "does not name the page file frontend/src/routes/_layout/journeys.tsx" in out
    assert out.count(REFRESH) == 2


def test_a_copied_page_file_is_found(project: Path) -> None:
    shutil.copy(project / ROUTES / "_layout/trips.tsx", project / ROUTES / "_layout/$copy.tsx")
    _finds(project, "does not name the page file", "$copy.tsx", REFRESH)


def test_a_lazy_page_file_is_named_too(project: Path) -> None:
    lazy = "_layout/trips.lazy.tsx"
    _write(project, f"{ROUTES}/{lazy}", ROUTE.replace("createFile", "createLazyFile"))
    _finds(project, "does not name", lazy)
    _write(project, ROUTE_LIST, _route_list(PAGE_FILES, lazy=(lazy,)))
    _passes(project)


def test_files_that_are_no_pages_are_left_alone(project: Path) -> None:
    for name in ("-parts/Box.tsx", "_layout/-box.tsx", ".hidden.tsx", "style.css"):
        _write(project, f"{ROUTES}/{name}", ROUTE)
    _write(project, f"{ROUTES}/helper.ts", "// export const Route = 1\nexport const a = 1\n")
    _write(
        project,
        f"{ROUTES}/commented.tsx",
        "/*\nexport const Route = x\n*/\nexport const help = 1\n",
    )
    _write(project, f"{ROUTES}/quoted.ts", 'export const msg = "export const Route = 1"\n')
    _write(project, f"{ROUTES}/aliased.ts", "const Route = 1;\nexport { Route as helper }\n")
    _write(
        project,
        f"{ROUTES}/jsx_text.tsx",
        "export function Note() {\n  return (\n    <div>\nexport const Route = example\n    </div>\n  )\n}\n",
    )
    _passes(project)


def test_single_line_route_export_is_detected_as_unlisted_page(project: Path) -> None:
    _write(
        project,
        f"{ROUTES}/extra.tsx",
        'import {createFileRoute} from "@tanstack/react-router"; '
        'export const Route = createFileRoute("/login")({})\n',
    )
    _finds(project, "frontend/src/routes/extra.tsx")
    (project / ROUTES / "extra.tsx").unlink()
    _write(project, f"{ROUTES}/reexport.ts", "const x = 1; export { x as Route }\n")
    _finds(project, "frontend/src/routes/reexport.ts")


def test_dangling_and_cyclic_symlinks_in_code_are_handled_safely(project: Path) -> None:
    (project / "dangling").symlink_to("missing")
    _page(project, PAGE + "- **Code**: `dangling`\n")
    _finds(project, "`dangling`")

    (project / "loop").symlink_to("loop")
    _page(project, PAGE + "- **Code**: `loop`\n")
    _cannot(project, "loop could not be read")


def test_double_quotes_semicolons_and_windows_line_ends_are_known_forms(project: Path) -> None:
    text = _route_list(PAGE_FILES).replace("'", '"').replace("typeof R1\n", "typeof R1;\n")
    _write(project, ROUTE_LIST, text.replace("\n", "\r\n"))
    _passes(project)


# --- What could not be read -------------------------------------------------------


@pytest.mark.parametrize(
    "text",
    [
        "export const routes = []\n",
        _route_list(PAGE_FILES).replace("'/trips': typeof R1", "[trips]: typeof R1"),
        _route_list(PAGE_FILES).replace("./routes/", "./pages/"),
        _route_list(PAGE_FILES).replace("FileRoutesByFullPath", "RoutesByPath"),
    ],
)
def test_a_route_list_of_an_unknown_form_is_not_a_pass(project: Path, text: str) -> None:
    _write(project, ROUTE_LIST, text)
    _cannot(project, "form that this script does not know")


def test_missing_and_unreadable_files_are_not_a_pass(project: Path) -> None:
    (project / "docs/features/trips.md").write_bytes(b"# Caf\xe9\n")
    _cannot(project, "docs/features/trips.md is not a UTF-8 text file")
    _page(project, PAGE)
    (project / ROUTE_LIST).unlink()
    _cannot(project, ROUTE_LIST)
    _write(project, RULES, "{ not json")
    _cannot(project, "not valid JSON")
    _cannot(project, "not valid JSON", "--check", "--preview")


# --- The switch -------------------------------------------------------------------


@pytest.mark.parametrize(
    "rules",
    [None, "[]", "{}", '{"built_in": []}', '{"built_in": {"feature_map": "yes"}}',
     '{"built_in": {"feature_map": false}}'],
)  # fmt: skip
def test_with_the_switch_off_nothing_is_looked_at(project: Path, rules: str | None) -> None:
    _page(project, "The user's own notes.\n", "notes")
    (project / RULES).unlink()
    if rules is not None:
        _write(project, RULES, rules)
    for args in ((), ("--check",)):
        result = _run(project, *args)
        assert result.returncode == 3, result
        assert "is off" in result.stdout and "notes" not in result.stdout


def test_a_preview_ignores_only_the_switch(project: Path) -> None:
    rules = json.dumps({"built_in": {"feature_map": False}})
    _write(project, RULES, rules)
    assert _run(project, "--check", "--preview").returncode == 0
    _page(project, PAGE.replace("`/trips`", "`/trip`"))
    result = _run(project, "--check", "--preview")
    assert result.returncode == 1 and "`/trip`" in result.stdout
    assert (project / RULES).read_text(encoding="utf-8") == rules
    assert _run(project, "--preview").returncode == 2
