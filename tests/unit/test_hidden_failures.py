"""Swallowed errors and switched-off tests (FR-105), through the generated ``guard.py`` only."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from dev_ready.intent import Answers, ProjectSelection
from dev_ready.manifest import load_default_manifest
from dev_ready.overlay import build_overlay_content

CATALOG = load_default_manifest().components
AGENTS = ("claude", "codex", "antigravity", "bob")
PY = "backend/app/features/trips/service.py"
PY_TEST = "backend/tests/features/trips/test_trips.py"
TS = "frontend/src/lib/price.ts"
TSX = "frontend/src/components/Trips/TripCard.tsx"
TS_TEST = "frontend/tests/trips.spec.ts"
SWALLOW = "try:\n    pay()\nexcept Exception:\n    pass\n"
LOGGED = "try:\n    pay()\nexcept Exception:\n    logger.exception('no')\n    pass\n"
IMPORT = 'import { expect, test } from "@playwright/test"\n'


@pytest.fixture
def project(tmp_path: Path) -> Path:
    root = tmp_path / "app"
    answers = Answers("app", root, ProjectSelection.default_set(CATALOG))
    for relative, data in build_overlay_content(answers, CATALOG).items():
        if Path(relative).as_posix().startswith(".agents/hooks/"):
            target = root / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
    rules = root / ".agents/hooks/project-rules.json"
    # The other built-in rules would answer first.
    rules.write_text(json.dumps({"built_in": {"hidden_failures": True}, "rules": []}))
    return root


def _put(project: Path, relative: str, text: str) -> None:
    target = project / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")


def _guard(project: Path, *arguments: str, stdin: str = "") -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(project / ".agents/hooks/guard.py"), *arguments],
        input=stdin,
        capture_output=True,
        text=True,
        encoding="utf-8",
        cwd=project,
        timeout=60,
        check=False,
    )


def _hook(project: Path, agent: str, name: str, args: dict[str, object]) -> str:
    """Why the hook stops one tool call; empty when it lets the call through."""
    call: dict[str, object] = {"tool_name": name, "tool_input": args}
    if agent == "antigravity":
        call = {"toolCall": {"id": "1", "name": name, "args": args}}
    event = json.dumps({"cwd": str(project), **call})
    result = _guard(project, "--agent", agent, "--event", "PreToolUse", stdin=event)
    if agent == "antigravity" and result.stdout:
        return json.loads(result.stdout)["reason"]
    assert result.returncode == (2 if result.stderr else 0), result
    return result.stderr


def _write(project: Path, relative: str, content: str, agent: str = "claude") -> str:
    if agent == "codex":
        added = "".join(f"+{line}\n" for line in content.splitlines())
        return _patch(project, f"*** Add File: {relative}\n{added}")
    if agent == "antigravity":
        return _hook(project, agent, "write_file", {"Path": relative, "Content": content})
    return _hook(project, agent, "write_file", {"path": relative, "content": content})


def _edit(project: Path, relative: str, old: str, new: str, agent: str = "claude") -> str:
    if agent == "codex":
        lines = [f"-{line}\n" for line in old.splitlines()]
        lines += [f"+{line}\n" for line in new.splitlines()]
        return _patch(project, f"*** Update File: {relative}\n@@\n{''.join(lines)}")
    if agent == "antigravity":
        edits = [{"Target": old, "Replacement": new}]
        return _hook(project, agent, "edit_file", {"Path": relative, "Edits": edits})
    args = {"file_path": relative, "old_string": old, "new_string": new}
    return _hook(project, agent, "Edit" if agent == "claude" else "replace_in_file", args)


def _patch(project: Path, body: str) -> str:
    patch = f"*** Begin Patch\n{body}*** End Patch\n"
    return _hook(project, "codex", "apply_patch", {"command": patch})


def _git(project: Path, *arguments: str) -> None:
    identity = ["-c", "user.name=t", "-c", "user.email=t@example.com"]
    subprocess.run(["git", *identity, *arguments], cwd=project, check=True, capture_output=True)


def _commit(project: Path) -> None:
    if not (project / ".git").exists():
        _git(project, "init", "-q")
    _git(project, "add", "-A")
    _git(project, "commit", "-qm", "work")


def _checks(project: Path) -> list[str]:
    """What `--check`, `--check --base`, and the end of a turn say about the same change."""
    said = []
    for arguments in (["--check"], ["--check", "--base", "HEAD"]):
        result = _guard(project, *arguments)
        assert result.returncode == ("- " in result.stdout), result
        said.append(result.stdout if result.returncode else "")
    return [*said, _stop(project)]


def _start_turn(project: Path) -> None:
    (project / ".git/dev-ready-guard-turn.json").unlink(missing_ok=True)
    assert _write(project, "notes.txt", "x") == ""


def _stop(project: Path) -> str:
    state = project / ".git/dev-ready-guard-turn.json"
    if not state.exists():
        state.write_text("{}")
    result = _guard(project, "--agent", "claude", "--event", "Stop", stdin='{"x": 1}')
    said = json.loads(result.stdout)["reason"] if result.stdout else ""
    return said if "[hidden_failures]" in said else ""  # a local ruff may have more to say


# --- Python: swallowed errors --------------------------------------------------


@pytest.mark.parametrize(
    ("content", "line"),
    [
        ("try:\n    a()\nexcept:\n    pass\n", 3),
        (SWALLOW, 3),
        ("try:\n    a()\nexcept BaseException as error:\n    ...\n", 3),
        ("try:\n    a()\nexcept (ValueError, Exception):\n    pass\n", 3),
        ("try:\n    a()\nexcept ValueError, Exception:\n    pass\n", 3),
        ("try:\n    a()\nexcept* Exception:\n    pass\n", 3),
        ("import builtins\ntry:\n    a()\nexcept builtins.Exception:\n    pass\n", 4),
        ("try:\n    a()\nexcept KeyError:\n    b()\nexcept Exception:\n    pass\n", 5),
        ("try:\n    a()\nexcept Exception:\n    pass\nelse:\n    b()\nfinally:\n    c()\n", 3),
        ("class A:\n    try:\n        import b\n    except Exception:\n        pass\n", 4),
        (
            "try:\n    a()\nexcept Exception:\n    try:\n        b()\n"
            "    except Exception:\n        pass\n",
            6,
        ),
        ("import contextlib\nwith contextlib.suppress(Exception):\n    a()\n", 2),
        ("from contextlib import suppress\nwith suppress(KeyError, BaseException):\n    a()\n", 2),
        ("from contextlib import suppress as quiet\nwith quiet(Exception):\n    a()\n", 2),
    ],
)
def test_a_swallowed_error_in_python_is_stopped(project: Path, content: str, line: int) -> None:
    said = _write(project, PY, content)

    assert f"{PY}: [hidden_failures] line {line} `" in said
    assert "Find out why it fails" in said
    assert "by name" in said


@pytest.mark.parametrize(
    "content",
    [
        "try:\n    a()\nexcept KeyError:\n    pass\n",
        "try:\n    a()\nexcept (KeyError, ValueError):\n    ...\n",
        "try:\n    a()\nexcept Exception:\n    b()\n",
        "try:\n    a()\nexcept Exception:\n    raise\n",
        "for x in y:\n    try:\n        a()\n    except Exception:\n        continue\n",
        "from contextlib import suppress\nwith suppress(KeyError):\n    a()\n",
        "from .quiet import suppress\nwith suppress(Exception):\n    a()\n",
        "def suppress(kind):\n    return kind\n\n\nsuppress(Exception)\n",
        "TEXT = '''\ntry:\n    a()\nexcept Exception:\n    pass\n'''\n",
        "# why: the bank answers twice.\ntry:\n    a()\nexcept KeyError:\n    pass\n",
        "try:\n    a()\n# why: the bank answers twice.\nexcept Exception:\n    pass\n",
        "try:\n    a()\nexcept Exception:  # why: the bank answers twice.\n    pass\n",
        "try:\n    a()\nexcept Exception:  # noqa: S110 why: the bank answers twice.\n    pass\n",
        "try:\n    a()\nexcept Exception:\n    # The bank\n    # why: answers twice.\n    pass\n",
        "try:\n    a()\nexcept Exception:\n    pass\n    # why: the bank answers twice.\n",
        "from contextlib import suppress\n# why: the bank.\nwith suppress(Exception):\n    a()\n",
        "from contextlib import suppress\nwith suppress(Exception):\n    # why: the bank.\n    a()\n",
        "try:\n    a()\nexcept Exception:\n    pass\nthis does not parse\n",
    ],
)
def test_python_that_is_left_alone(project: Path, content: str) -> None:
    assert _write(project, PY, content) == ""


@pytest.mark.parametrize(
    "content",
    [
        "# why:\n",
        "# The bank answers twice.\n",
        "# why: the bank answers twice.\n\n",
        "x = 1  # why: the bank answers twice.\n",
    ],
)
def test_what_is_no_reason_directly_above(project: Path, content: str) -> None:
    text = f"from contextlib import suppress\n{content}with suppress(Exception):\n    a()\n"
    assert "[hidden_failures]" in _write(project, PY, text)


def test_a_reason_in_another_branch_does_not_count(project: Path) -> None:
    text = SWALLOW + "finally:\n    # why: the bank answers twice.\n    done()\n"
    assert "line 3" in _write(project, PY, text)
    outer = "try:\n    a()\nexcept Exception:\n    # why: the bank.\n    b()\n"
    nested = outer + "    try:\n        c()\n    except Exception:\n        pass\n"
    assert "line 8" in _write(project, PY, nested)


# --- Python: tests switched off --------------------------------------------------


@pytest.mark.parametrize(
    ("content", "line"),
    [
        ("@pytest.mark.skip\ndef test_a():\n    a()\n", 2),
        ("@pytest.mark.skip(reason='broken')\ndef test_a():\n    a()\n", 2),
        ("@pytest.mark.skip()\nclass TestA:\n    def test_a(self):\n        a()\n", 2),
        ("class TestA:\n    pytestmark = pytest.mark.skip\n    def test_a(self):\n        a()\n", 3),
        ("pytestmark = pytest.mark.skip\ndef test_a():\n    a()\n", 2),
        ("pytestmark = [pytest.mark.db, pytest.mark.skip('x')]\ndef test_a():\n    a()\n", 2),
        ("def test_a():\n    '''Books.'''\n    pytest.skip('broken')\n    a()\n", 4),
        ("async def test_a():\n    pytest.skip()\n", 3),
        ("from app import a\n\npytest.skip('broken', allow_module_level=True)\n", 4),
        ("from pytest import mark\n\n@mark.skip\ndef test_a():\n    a()\n", 4),
        ("@pytest.mark.xfail\ndef test_a():\n    a()\n", 2),
        ("@pytest.mark.xfail(reason='broken')\ndef test_a():\n    a()\n", 2),
        ("@pytest.mark.xfail(True, reason='broken')\ndef test_a():\n    a()\n", 2),
        ("@pytest.mark.xfail(condition=True, reason='x')\ndef test_a():\n    a()\n", 2),
        ("@pytest.mark.xfail(strict=False)\ndef test_a():\n    a()\n", 2),
        ("@pytest.mark.xfail(strict=True, run=False)\ndef test_a():\n    a()\n", 2),
        ("x = 1\n# why:\n@pytest.mark.skip\ndef test_a():\n    a()\n", 4),
        ("@pytest.mark.skip\ndef test_a():\n    a()\n    # why: the bank.\n    b()\n", 2),
    ],
)
def test_a_python_test_without_a_condition_is_not_switched_off(
    project: Path, content: str, line: int
) -> None:
    said = _write(project, PY_TEST, "import pytest\n" + content)

    assert f"{PY_TEST}: [hidden_failures] line {line} `" in said
    assert "Repair the code or the test, or delete the test" in said


@pytest.mark.parametrize(
    "content",
    [
        "@pytest.mark.skipif(OLD, reason='x')\ndef test_a():\n    a()\n",
        "bank = pytest.importorskip('bank')\n",
        "@pytest.mark.xfail(OLD, reason='x')\ndef test_a():\n    a()\n",
        "@pytest.mark.xfail(strict=True, reason='x')\ndef test_a():\n    a()\n",
        "@pytest.mark.xfail(**OPTIONS)\ndef test_a():\n    a()\n",
        "def test_a():\n    if OLD:\n        pytest.skip('x')\n    a()\n",
        "def test_a():\n    a()\n    pytest.skip('x')\n",
        "def skip_old():\n    pytest.skip('x')\n",
        "if OLD:\n    pytest.skip('x', allow_module_level=True)\n",
        "@bank.mark.skip\ndef test_a():\n    a()\n",
        "TEXT = '@pytest.mark.skip'\n",
        "# why: the bank is closed.\n@pytest.mark.skip\ndef test_a():\n    a()\n",
        "@pytest.mark.skip  # why: the bank is closed.\ndef test_a():\n    a()\n",
        "# why: the bank is closed.\n@pytest.mark.db\n@pytest.mark.skip\ndef test_a():\n    a()\n",
        "@pytest.mark.db\n# why: the bank is closed.\n@pytest.mark.skip\ndef test_a():\n    a()\n",
        "@pytest.mark.skip\ndef test_a():\n    # why: the bank is closed.\n    a()\n",
        "def test_a():\n    # why: the bank is closed.\n    pytest.skip()\n",
        "# why: the bank is closed.\npytestmark = pytest.mark.skip\n",
    ],
)
def test_python_tests_that_are_left_alone(project: Path, content: str) -> None:
    assert _write(project, PY_TEST, "import pytest\n" + content) == ""


# --- TypeScript: swallowed errors --------------------------------------------------


@pytest.mark.parametrize(
    ("relative", "content", "line"),
    [
        (TS, "try {\n  a()\n} catch {}\n", 3),
        (TS, "try {\n  a()\n} catch (error) {\n}\n", 3),
        (TS, "try {\n  a()\n} catch {\n  // nothing to do\n}\n", 3),
        (TS, "try {\n  a()\n} catch ({ message }) {} finally {\n  b()\n}\n", 3),
        (TS, "a().catch(() => {})\n", 1),
        (TS, "a()\n  .then(b)\n  .catch((error: unknown): void => {\n  })\n", 3),
        (TS, "a?.b().catch(async function (e) {},)\n", 1),
        (TS, "const s = `${a(() => {\n  try { b() } catch {}\n})}`\n", 2),
        (TSX, "const A = () => (\n  <b onClick={() => a().catch(() => {})}>Don't</b>\n)\n", 2),
    ],
)
def test_a_swallowed_error_in_typescript_is_stopped(
    project: Path, relative: str, content: str, line: int
) -> None:
    said = _write(project, relative, content)

    assert f"{relative}: [hidden_failures] line {line} `" in said
    assert "Find out why it fails" in said


@pytest.mark.parametrize(
    ("relative", "content"),
    [
        (TS, "try {\n  a()\n} catch (error) {\n  report(error)\n}\n"),
        (TS, "try {\n  a()\n} catch {\n  return\n}\n"),
        (TS, 'const s = z.object({ a: z.string().catch(""), b: c.catch(() => null) })\n'),
        (TS, "const s = c.catch(() => ({}))\nd.catch(report)\ne.catch(() => () => {})\n"),
        (TS, "class A {\n  then() {}\n  catch(e: E) {}\n}\nconst b = { catch() {} }\n"),
        (TS, "a().then(b, () => {})\na().finally(() => {})\n"),
        (TS, "const s = 'try { a() } catch {}'\nconst t = `try { a() } catch {}`\n"),
        (TS, "const r = /try {} catch {}/\n// why: x\n// try { a() } catch {}\n"),
        (TSX, "const A = () => <code>try and .catch(() =&gt; 1) or catch</code>\n"),
        (TS, "try {\n  a()\n} catch {\n  // why: Safari has no storage in private mode.\n}\n"),
        (TS, "try {\n  a()\n  // why: Safari has no storage.\n} catch {}\n"),
        (TS, "try {\n  a()\n} catch {} // why: Safari has no storage.\n"),
        (TS, "// why: the bank answers twice.\na().catch(() => {})\n"),
        (TS, "// why: the bank answers twice.\nvoid a(1)\n  .b[0]!.c()\n  .catch(() => {})\n"),
        (TS, "/*\n * why: the bank answers twice.\n */\nawait a().catch(() => {})\n"),
        (TS, "a().catch(() => {\n  // why: the bank answers twice.\n})\n"),
        (TS, "try { a() } catch {}\nconst broken = `\n"),
    ],
)
def test_typescript_that_is_left_alone(project: Path, relative: str, content: str) -> None:
    assert _write(project, relative, content) == ""


# --- TypeScript: tests switched off --------------------------------------------------


@pytest.mark.parametrize(
    ("content", "line"),
    [
        ('test.skip("a", async ({ page }) => {\n  await page.goto("/")\n})\n', 2),
        ('test.fixme("a", { tag: "@slow" }, async () => {})\n', 2),
        ("test.skip(name, async () => {})\n", 2),
        ("test.skip(`a ${name}`, body(() => {}), () => {})\n", 2),
        ('test("a", async () => {\n  test.skip()\n  b()\n})\n', 3),
        ('test("a", async () => {\n  await b()\n  test.fixme()\n})\n', 4),
        ('test("a", async () => {\n  test.skip(true, "broken")\n})\n', 3),
        ('test.describe("a", () => {\n  test.beforeEach(() => {\n    test.skip()\n  })\n})\n', 4),
        ("test.skip()\n", 2),
        ('test.describe.skip("a", () => {\n  test("b", () => {})\n})\n', 2),
        ("test.describe.fixme(() => {})\n", 2),
        ('const it = test.extend<{ a: A }>({})\nit.skip("a", () => {})\n', 3),
    ],
)
def test_a_browser_test_without_a_condition_is_not_switched_off(
    project: Path, content: str, line: int
) -> None:
    said = _write(project, TS_TEST, IMPORT + content)

    assert f"{TS_TEST}: [hidden_failures] line {line} `test." in said
    assert "Repair the code or the test, or delete the test" in said


def test_a_test_imported_under_another_name_is_still_a_test(project: Path) -> None:
    said = _write(project, TS_TEST, 'import { test as it } from "./fixtures"\nit.skip("a", b)\n')
    assert "line 2 `test.skip`" in said


@pytest.mark.parametrize("call", ["test.only", "test.describe.only", "test.describe.serial.only"])
def test_only_is_stopped_even_with_a_reason(project: Path, call: str) -> None:
    said = _write(project, TS_TEST, f'{IMPORT}// why: the bank.\n{call}("a", () => {{}})\n')
    assert f"line 3 `{call}`" in said
    assert "the other tests no longer run" in said


@pytest.mark.parametrize(
    "content",
    [
        'test.skip(browserName === "webkit", "no camera")\n',
        'test.skip("webkit" === browserName, "no camera")\n',
        'test.skip(({ browserName }) => browserName === "webkit", "no camera")\n',
        'test("a", () => {\n  test.skip(!process.env.BANK, "no bank")\n})\n',
        'test("a", () => {\n  if (old) {\n    test.skip()\n  }\n})\n',
        'test("a", () => {\n  if (old) test.skip(true, "old")\n})\n',
        'test("a", () => {\n  if (old)\n    test.skip()\n})\n',
        'test("a", () => {\n  old && test.skip()\n})\n',
        'test("a", () => {\n  if (!old) return\n  test.skip()\n})\n',
        "function skipOld() {\n  test.skip()\n}\n",
        'test.describe.configure({ mode: "serial" })\n',
        'test.describe("a", () => {\n  test("b", () => {})\n})\n',
        'stream.skip()\na.test.skip("a", () => {})\nquery.only("a", () => {})\n',
        'const s = "test.skip()"\n// why: x test.only("a")\n',
        '// why: the bank is closed.\ntest.skip("a", () => {})\n',
        'test.skip("a", () => {\n  // why: the bank is closed.\n  b()\n})\n',
        'test("a", () => {\n  // why: the bank is closed.\n  test.skip()\n})\n',
    ],
)
def test_browser_tests_that_are_left_alone(project: Path, content: str) -> None:
    assert _write(project, TS_TEST, IMPORT + content) == ""


def test_a_skip_of_something_that_is_not_a_test(project: Path) -> None:
    assert _write(project, TS, 'const test = cursor()\ntest.skip()\ntest.only("a", b)\n') == ""


# --- Where it holds --------------------------------------------------------------


@pytest.mark.parametrize(
    ("relative", "content"),
    [
        ("backend/app/alembic/versions/1_a.py", SWALLOW),
        ("scripts/pay.py", SWALLOW),
        ("frontend/src/components/ui/sidebar.tsx", "a().catch(() => {})\n"),
        ("frontend/src/components/motion/dock.tsx", "a().catch(() => {})\n"),
        ("frontend/vite.config.ts", "a().catch(() => {})\n"),
    ],
)
def test_files_outside_the_rule(project: Path, relative: str, content: str) -> None:
    assert _write(project, relative, content) == ""


@pytest.mark.parametrize("built_in", [None, {}, {"hidden_failures": "yes"}])
def test_the_rule_is_off_unless_the_project_switches_it_on(
    project: Path, built_in: object
) -> None:
    rules = {"rules": []} if built_in is None else {"built_in": built_in, "rules": []}
    _put(project, ".agents/hooks/project-rules.json", json.dumps(rules))
    assert _write(project, PY, SWALLOW) == ""


# --- What was there against what is there --------------------------------------------


@pytest.mark.parametrize("agent", AGENTS)
def test_each_agent_is_stopped_by_an_edit_that_only_deletes(project: Path, agent: str) -> None:
    assert "[hidden_failures]" in _write(project, PY, SWALLOW, agent)
    _put(project, PY, LOGGED)
    said = _edit(project, PY, "    logger.exception('no')\n", "", agent)
    assert "line 3 `except Exception: pass`" in said
    _put(project, TS, "try {\n  a()\n} catch (error) {\n  throw error\n}\n")
    assert "line 3 `catch {}`" in _edit(project, TS, "  throw error\n", "", agent)


@pytest.mark.parametrize(
    ("relative", "content", "reason"),
    [
        (PY, f"{SWALLOW}    # why: the bank.\n", "    # why: the bank.\n"),
        (TS, "// why: the bank.\na().catch(() => {})\n", "// why: the bank.\n"),
        (
            PY_TEST,
            "import pytest\n# why: the bank.\n@pytest.mark.skip\ndef test_a():\n    a()\n",
            "# why: the bank.\n",
        ),
    ],
)
def test_deleting_the_reason_is_stopped(
    project: Path, relative: str, content: str, reason: str
) -> None:
    _put(project, relative, content)
    assert "[hidden_failures]" in _edit(project, relative, reason, "")
    _commit(project)
    _put(project, relative, content.replace(reason, ""))
    assert all("[hidden_failures]" in said for said in _checks(project))


def test_what_was_there_before_may_stay_and_change_around(project: Path) -> None:
    _put(project, PY, SWALLOW)
    assert _edit(project, PY, "    pay()\n", "    pay(1)\n") == ""
    assert _edit(project, PY, SWALLOW, f"def f():\n{_indented(SWALLOW)}") == ""
    _put(project, TS, "a().catch(() => {})\n")
    assert _edit(project, TS, "a()", "b()") == ""


def _indented(text: str) -> str:
    return "".join(f"    {line}\n" for line in text.splitlines())


def test_the_changed_one_of_several_equal_ones_is_named(project: Path) -> None:
    _put(project, PY, LOGGED + SWALLOW)
    said = _edit(project, PY, "    logger.exception('no')\n", "")
    assert "line 3 `except" in said
    assert "line 7" not in said


def _skipped(*names: str, among: tuple[str, ...] = ("test_a", "test_b")) -> str:
    parts = [
        ("@pytest.mark.skip\n" if name in names else "") + f"def {name}():\n    {name[5:]}()\n"
        for name in among
    ]
    return "import pytest\n" + "".join(parts)


def test_repairing_one_test_does_not_pay_for_another(project: Path) -> None:
    _put(project, PY_TEST, _skipped("test_a"))
    _put(project, TS_TEST, f'{IMPORT}test.skip("a", () => {{}})\ntest("b", () => {{}})\n')
    _commit(project)
    assert "line 4" in _write(project, PY_TEST, _skipped("test_b"))
    traded = f'{IMPORT}test("a", () => {{}})\ntest.skip("b", () => {{}})\n'
    assert "line 3" in _write(project, TS_TEST, traded)
    _put(project, PY_TEST, _skipped("test_b"))
    _put(project, TS_TEST, traded)
    for said in _checks(project):
        assert f"{PY_TEST}: [hidden_failures] line 4" in said
        assert f"{TS_TEST}: [hidden_failures] line 3" in said


def test_repairing_one_module_does_not_pay_for_another(project: Path) -> None:
    other = PY_TEST.replace("test_trips", "test_cars")
    mark = "pytestmark = pytest.mark.skip\n"
    first = "import pytest\n{}def test_a():\n    a()\n"
    second = "import pytest\n{}def test_b():\n    b()\n"
    _put(project, PY_TEST, first.format(mark))
    _put(project, other, second.format(""))
    _commit(project)
    _put(project, PY_TEST, first.format(""))
    _put(project, other, second.format(mark))
    assert all(f"{other}: [hidden_failures] line 2" in said for said in _checks(project))


# --- Moves --------------------------------------------------------------------------


OTHER = "backend/app/features/cars/service.py"


def test_a_move_out_of_a_deleted_file_is_free(project: Path) -> None:
    _put(project, PY, f"import bank\n\n\ndef one():\n{_indented(SWALLOW)}")
    _put(project, PY_TEST, _skipped("test_a"))
    _commit(project)
    (project / PY).unlink()
    (project / PY_TEST).unlink()
    filler = "".join(f"x{number} = {number}\n" for number in range(60))
    _put(project, OTHER, filler + SWALLOW)
    _put(project, "backend/tests/test_cars.py", filler + _skipped("test_a"))
    assert _checks(project) == ["", "", ""]
    _git(project, "add", "-A")
    assert _checks(project) == ["", "", ""]


def test_a_move_out_of_an_edited_file_is_free_and_a_copy_is_not(project: Path) -> None:
    _put(project, PY, "import bank\n" + SWALLOW)
    _commit(project)
    _put(project, PY, "import bank\n")
    _put(project, OTHER, SWALLOW)
    assert _checks(project) == ["", "", ""]
    _put(project, "backend/app/features/cars/more.py", SWALLOW)
    assert all(said.count("[hidden_failures]") == 1 for said in _checks(project))
    _put(project, PY, "import bank\n" + SWALLOW)
    assert all(said.count("[hidden_failures]") == 2 for said in _checks(project))


def test_a_copy_that_git_would_call_a_rename_is_not_free(project: Path) -> None:
    _put(project, PY, SWALLOW * 5)
    _commit(project)
    _git(project, "config", "status.renames", "copies")
    _put(project, PY, SWALLOW * 5 + "x = 1\n")
    _put(project, OTHER, SWALLOW * 5)
    _git(project, "add", "-A")
    assert all(OTHER in said for said in _checks(project))


@pytest.mark.parametrize("staged", [True, False])
def test_a_renamed_test_file_is_free(project: Path, staged: bool) -> None:
    renamed = PY_TEST.replace("test_trips", "test_journeys")
    text = "import pytest\npytestmark = pytest.mark.skip\ndef test_a():\n    a()\n"
    _put(project, PY_TEST, text)
    _commit(project)
    (project / PY_TEST).rename(project / renamed)
    if staged:
        _git(project, "add", "-A")
    assert _checks(project) == ["", "", ""]


def test_a_committed_move_out_of_a_deleted_file_is_free(project: Path) -> None:
    _put(project, PY, SWALLOW)
    _commit(project)
    _git(project, "tag", "start")
    (project / PY).unlink()
    _put(project, OTHER, "".join(f"x{n} = {n}\n" for n in range(60)) + SWALLOW)
    _commit(project)
    result = _guard(project, "--check", "--base", "start")
    assert result.returncode == 0, result
    assert "1 changed file(s) scanned, 0 finding(s)" in result.stdout


def test_a_patch_may_move_and_not_copy(project: Path) -> None:
    _put(project, PY, SWALLOW)
    added = "".join(f"+{line}\n" for line in SWALLOW.splitlines())
    removed = added.replace("+", "-")
    add = f"*** Add File: {OTHER}\n{added}"
    assert _patch(project, f"{add}*** Delete File: {PY}\n") == ""
    assert _patch(project, f"*** Update File: {PY}\n@@\n{removed}{add}") == ""
    assert _patch(project, f"*** Update File: {PY}\n*** Move to: {OTHER}\n") == ""
    copied = f"{add}*** Delete File: {PY}\n{add.replace('cars', 'vans')}"
    assert _patch(project, copied).count("[hidden_failures]") == 1
    assert "[hidden_failures]" in _patch(project, add)


def test_the_end_of_a_turn_knows_what_was_removed_before_it(project: Path) -> None:
    _put(project, PY, "import bank\n" + SWALLOW)
    _commit(project)
    _put(project, PY, "import bank\n")
    _start_turn(project)
    _put(project, OTHER, SWALLOW)
    assert _stop(project) == ""


def test_the_end_of_a_turn_does_not_judge_what_was_there_before_it(project: Path) -> None:
    _put(project, PY, "import bank\n")
    _commit(project)
    _put(project, OTHER, SWALLOW)
    _start_turn(project)
    (project / PY).unlink()
    assert _stop(project) == ""
    _start_turn(project)
    _put(project, PY, "import bank\n" + SWALLOW)
    said = _stop(project)
    assert PY in said
    assert OTHER not in said


def test_a_file_that_cannot_be_read_is_not_judged(project: Path) -> None:
    _put(project, PY, "this does not parse\n")
    assert _write(project, PY, SWALLOW) == ""


def test_many_cases_make_one_short_finding(project: Path) -> None:
    said = _write(project, PY, SWALLOW * 5)
    assert said.count("[hidden_failures]") == 1
    assert ", and 2 more:" in said


def test_trading_same_short_name_test_across_classes_or_describes_is_stopped(project: Path) -> None:
    py_test = "backend/tests/features/trips/test_trips.py"
    py_before = (
        "import pytest\n\n"
        "class TestAdmin:\n"
        "    @pytest.mark.skip\n"
        "    def test_delete(self):\n"
        "        assert True\n\n"
        "class TestUser:\n"
        "    def test_delete(self):\n"
        "        assert True\n"
    )
    py_after = (
        "import pytest\n\n"
        "class TestAdmin:\n"
        "    def test_delete(self):\n"
        "        assert True\n\n"
        "class TestUser:\n"
        "    @pytest.mark.skip\n"
        "    def test_delete(self):\n"
        "        assert True\n"
    )
    _put(project, py_test, py_before)
    assert "[hidden_failures]" in _write(project, py_test, py_after)

    # Moving the whole class to another file stays free.
    _put(project, py_test, py_before)
    _commit(project)
    other_test = "backend/tests/features/trips/test_admin.py"
    _put(
        project,
        py_test,
        "import pytest\n\nclass TestUser:\n    def test_delete(self):\n        assert True\n",
    )
    _put(
        project,
        other_test,
        "import pytest\n\nclass TestAdmin:\n    @pytest.mark.skip\n"
        "    def test_delete(self):\n        assert True\n",
    )
    assert _guard(project, "--check").returncode == 0

    ts_test = "frontend/tests/test.spec.ts"
    ts_before = (
        'import { test } from "@playwright/test"\n'
        'test.describe("Admin", () => {\n'
        '  test.skip("delete", async () => {})\n'
        "})\n"
        'test.describe("User", () => {\n'
        '  test("delete", async () => {})\n'
        "})\n"
    )
    ts_after = (
        'import { test } from "@playwright/test"\n'
        'test.describe("Admin", () => {\n'
        '  test("delete", async () => {})\n'
        "})\n"
        'test.describe("User", () => {\n'
        '  test.skip("delete", async () => {})\n'
        "})\n"
    )
    _put(project, ts_test, ts_before)
    assert "[hidden_failures]" in _write(project, ts_test, ts_after)

    # Expression-bodied test.describe suites also qualify their inner tests.
    ts_expr_before = (
        'import { test } from "@playwright/test"\n'
        'test.describe("Admin", () => test.skip("delete", async () => {}))\n'
        'test.describe("User", () => test("delete", async () => {}))\n'
    )
    ts_expr_after = (
        'import { test } from "@playwright/test"\n'
        'test.describe("Admin", () => test("delete", async () => {}))\n'
        'test.describe("User", () => test.skip("delete", async () => {}))\n'
    )
    _put(project, ts_test, ts_expr_before)
    assert "[hidden_failures]" in _write(project, ts_test, ts_expr_after)


def test_playwright_arrow_expression_body_skips_are_stopped(project: Path) -> None:
    ts_test = "frontend/tests/expr.spec.ts"
    header = 'import { test } from "@playwright/test"\n'
    assert "[hidden_failures]" in _write(project, ts_test, header + 'test("A", async () => test.skip())\n')
    assert "[hidden_failures]" in _write(project, ts_test, header + 'test("A", async () => test.fixme())\n')
    assert "[hidden_failures]" in _write(project, ts_test, header + 'test("A", async () => (test.skip()))\n')
    assert "[hidden_failures]" in _write(project, ts_test, header + 'test("A", () => void test.skip())\n')
    assert "[hidden_failures]" in _write(
        project, ts_test, header + 'test("A", async () => await (test.skip()))\n'
    )
    assert "[hidden_failures]" in _write(
        project, ts_test, header + 'test("A", async () => void (test.skip()))\n'
    )
    assert "[hidden_failures]" in _write(
        project,
        ts_test,
        header + 'test.describe("Admin", () => test("delete", async () => { test.skip() }))\n',
    )
    assert "[hidden_failures]" in _write(
        project,
        ts_test,
        header + 'test.describe("Admin", () => test("delete", async () => { test.fixme() }))\n',
    )
    assert _write(project, ts_test, header + 'test("A", () => cond && test.skip())\n') == ""
    assert _write(project, ts_test, header + 'test("A", async () => await (cond && test.skip()))\n') == ""
    assert _write(project, ts_test, header + 'test("A", () => helper(test.skip()))\n') == ""
    assert _write(project, ts_test, header + 'test("A", () => test.skip(cond, "reason"))\n') == ""


def test_typed_empty_promise_catch_is_stopped_and_zod_kept(project: Path) -> None:
    tsx = "frontend/src/components/Trips/Trip.tsx"
    assert "[hidden_failures]" in _write(project, tsx, "void request().catch<void>(() => {})\n")
    assert "[hidden_failures]" in _write(
        project, tsx, "void request().catch<Record<string, () => void>>(() => {})\n"
    )
    assert _write(project, tsx, 'const x = schema.catch<string>("")\n') == ""
    assert _write(project, tsx, "const x = schema.catch<null>(() => null)\n") == ""


def test_function_local_python_imports_do_not_leak_across_functions(project: Path) -> None:
    safe_with_local_conflict = (
        "from sqlalchemy.exc import IntegrityError as Conflict\n\n"
        "def save():\n"
        "    try:\n"
        "        session.commit()\n"
        "    except Conflict:\n"
        "        pass\n\n"
        "def load():\n"
        "    from builtins import Exception as Conflict\n"
        "    raise Conflict()\n"
    )
    assert _write(project, PY, safe_with_local_conflict) == ""

    swallow_with_local_shadow = (
        "def save():\n"
        "    try:\n"
        "        session.commit()\n"
        "    except Exception:\n"
        "        pass\n\n"
        "def load():\n"
        "    from fastapi import HTTPException as Exception\n"
        "    raise Exception(status_code=400)\n"
    )
    assert "[hidden_failures]" in _write(project, PY, swallow_with_local_shadow)

    default_arg_suppress = (
        "import contextlib\n\n"
        "def save(cm=contextlib.suppress(Exception)):\n"
        "    with cm:\n"
        "        session.commit()\n"
    )
    assert "[hidden_failures]" in _write(project, PY, default_arg_suppress)


# --- What the skills say ---------------------------------------------------------------


def _skill(tmp_path: Path, name: str) -> str:
    selection = ProjectSelection.from_items(CATALOG, skills=frozenset({"mattpocock"}))
    answers = Answers("app", tmp_path / "app", selection)
    content = build_overlay_content(answers, CATALOG)
    return content[f".agents/skills/{name}/SKILL.md"].decode("utf-8")


def test_verify_sees_the_test_fail_before_the_repair(tmp_path: Path) -> None:
    text = _skill(tmp_path, "verify")
    broken = text[text.index("## 4. When something is broken") : text.index("## 5.")]
    steps = ["only with `SELECT`", "Start a Test Site", "**see it fail**", "Repair the cause"]
    places = [broken.index(step) for step in [*steps, "see it pass"]]
    assert places == sorted(places)
    evidence = text[text.index("## 5.") : text.index("## 6.")]
    for words in ("the cause in one sentence", "**not proven**", "a workaround", "personal data"):
        assert words in evidence


def test_second_review_asks_for_the_cause(tmp_path: Path) -> None:
    assert "removes the cause or only its symptom" in _skill(tmp_path, "second-review")
