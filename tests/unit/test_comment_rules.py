"""Comments need a reason (FR-102), checked through the generated ``guard.py`` only."""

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
PY = "backend/app/api/deps.py"
TS = "frontend/src/lib/price.ts"
TSX = "frontend/src/components/Orders/OrderCard.tsx"


@pytest.fixture
def project(tmp_path: Path) -> Path:
    root = tmp_path / "app"
    answers = Answers("app", root, ProjectSelection.default_set(CATALOG))
    for relative, data in build_overlay_content(answers, CATALOG).items():
        if Path(relative).as_posix().startswith(".agents/hooks/"):
            target = root / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
    return root


def _put(project: Path, relative: str, text: str) -> Path:
    target = project / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    return target


def _guard(project: Path, arguments: list[str], stdin: str = "") -> subprocess.CompletedProcess[str]:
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


def _tool(project: Path, tool: str, tool_input: dict[str, object], agent: str = "claude") -> str:
    """What the hook answers to one tool call: empty when it lets the call through."""
    event = {
        "hook_event_name": "PreToolUse",
        "cwd": str(project),
        "tool_name": tool,
        "tool_input": tool_input,
    }
    result = _guard(project, ["--agent", agent, "--event", "PreToolUse"], json.dumps(event))
    assert result.returncode == (2 if result.stderr else 0), result
    return result.stderr


def _write(project: Path, relative: str, content: str) -> str:
    return _tool(project, "Write", {"file_path": str(project / relative), "content": content})


def _edit(project: Path, relative: str, old: str, new: str) -> str:
    target = str(project / relative)
    return _tool(project, "Edit", {"file_path": target, "old_string": old, "new_string": new})


def _patch(project: Path, body: str) -> str:
    patch = f"*** Begin Patch\n{body}*** End Patch\n"
    return _tool(project, "apply_patch", {"command": patch}, agent="codex")


def _git(project: Path, *arguments: str) -> None:
    identity = ["-c", "user.name=t", "-c", "user.email=t@example.com"]
    subprocess.run(["git", *identity, *arguments], cwd=project, check=True, capture_output=True)


# --- What is stopped ----------------------------------------------------------


@pytest.mark.parametrize(
    ("content", "quoted"),
    [
        ("# Get the user\nuser = load()\n", "# Get the user"),
        ("user = load()  # Get the user\n", "# Get the user"),
        ("# ---------- Helpers ----------\nx = 1\n", "# ---------- Helpers"),
        ("##########\nx = 1\n", "##########"),
        ("# user = load()\nx = 1\n", "# user = load()"),
        ("x = 1  # TODO: make this fast\n", "# TODO"),
        ("# Changed because the owner asked for it\nx = 1\n", "# Changed because"),
        ("# why:\nx = 1\n", "# why:"),
        ("# This is why: it breaks\nx = 1\n", "# This is why"),
        ("# type: the kind of user\nx = 1\n", "# type: the kind"),
        ("# why: Stripe rounds down.\n\n# Get the user\nx = 1\n", "# Get the user"),
        ("a = 1  # why: Stripe rounds down.\nbc = 2  # Set b\n", "# Set b"),
        ("x = 1\n# Copyright checks start here\ny = 2\n", "# Copyright checks"),
        ("def f(\n    a,  # the first number\n):\n    return a\n", "# the first number"),
    ],
)
def test_a_python_comment_without_a_reason_is_stopped(
    project: Path, content: str, quoted: str
) -> None:
    reason = _write(project, PY, content)

    assert quoted in reason
    assert PY in reason


@pytest.mark.parametrize(
    ("relative", "content", "quoted"),
    [
        (TS, "// Format the price\nexport const a = 1\n", "// Format the price"),
        (TS, "export const a = 1\n/* Format the price */\n", "/* Format the price */"),
        (TS, "/*\n * Format the price\n */\nexport const a = 1\n", "/* Format the price */"),
        (TS, "/*****************/\nexport const a = 1\n", "/****"),
        (TS, "/////////////\nexport const a = 1\n", "/////"),
        (TS, "function f() {\n  // const a = 1\n  return 2\n}\n", "// const a = 1"),
        (TS, "const re = /'/\n// Format the price\n", "// Format the price"),
        (TS, "const re = /[/`]/g\n// Format the price\n", "// Format the price"),
        (TS, "const a = b / 2 / c\n// Format the price\n", "// Format the price"),
        (TS, "const a = `x ${`y ${b}`} z`\n// Format the price\n", "// Format the price"),
        (TS, "const a = `x ${\n  // Format it\n  b\n}`\n", "// Format it"),
        (TS, "const f = <T>(x: T) => x\n// Format the price\n", "// Format the price"),
        (TSX, "const f = <T,>(x: T) => x\n// Format the price\n", "// Format the price"),
        (
            TSX,
            "const A = () => (\n  <div>\n    {/* The title */}\n    <h1>Don't</h1>\n  </div>\n)\n",
            "/* The title */",
        ),
        (
            TSX,
            "const A = () => (\n  <p>https://example.com</p>\n)\n// Show the card\n",
            "// Show the card",
        ),
        (
            TSX,
            "const A = () => (\n  <Card\n    // The big one\n    size=\"lg\"\n  />\n)\n",
            "// The big one",
        ),
        (
            TSX,
            "const [a, setA] = useState<string>('')\nconst B = () => <>{a ? <i /> : null}</>\n"
            "// Show the card\n",
            "// Show the card",
        ),
    ],
)
def test_a_typescript_comment_without_a_reason_is_stopped(
    project: Path, relative: str, content: str, quoted: str
) -> None:
    reason = _write(project, relative, content)

    assert quoted in reason
    assert relative in reason


@pytest.mark.parametrize(
    "code",
    [
        "const Grid = <\n  TData extends Record<string, unknown>,\n  TValue = unknown,\n>({ data }: Props<TData, TValue>) => {\n  MARK\n  return <div>{data.length}</div>\n}\n",
        'export function Page({ rows }: Props) {\n  MARK\n  return <DataTable<{ id: string; on: () => void }, "a>b"> data={rows} />\n}\n',
        "export const Page = () => (\n  <div>\n    <Select<string> value={a}>x</Select>\n    {MARK_JSX}\n  </div>\n)\n",
        "type Formatter = <T = string>(value: T) => string\nMARK\nexport const fmt: Formatter = (v) => String(v)\n",
        "type Identity = <T>(x: T) => T\nMARK\nexport const View = () => <Table>hi</Table>\n",
        "const make = <const T,>(x: T) => x\nMARK\nexport const one = make(1)\n",
        "const make = <const T>(x: T) => x\nMARK\nexport const one = make(1)\n",
    ],
)
def test_generic_types_do_not_hide_the_comments_of_a_file(project: Path, code: str) -> None:
    code = code.replace("MARK_JSX", "/* Render the rows */").replace("MARK", "// Render the rows")
    assert "Render the rows" in _write(project, TSX, code)


@pytest.mark.parametrize(
    "first", ['/// <reference types="vite/client" />', "// @ts-check", "/* @jsxRuntime classic */"]
)
def test_a_licence_header_may_follow_an_instruction_to_a_tool(project: Path, first: str) -> None:
    header = f"{first}\n\n// Copyright 2026 Acme Corp\n// Licensed under the MIT License\n"
    assert _write(project, TS, f"{header}\nexport const price = 1\n") == ""
    late = f"{first}\nexport const price = 1\n\n// Copyright 2026 Acme Corp\n"
    assert "Copyright" in _write(project, TS, late)


def test_the_message_says_what_to_do_instead(project: Path) -> None:
    reason = _write(project, PY, "x = 1\n# Get the user\ny = 2\n")

    assert f"{PY}: line 2 `# Get the user`" in reason
    for advice in ("better name", "test", "delete", "workaround", "fix the cause", "`why:`"):
        assert advice in reason


def test_many_comments_make_one_short_finding(project: Path) -> None:
    content = "".join(f"# Step {number}\nx{number} = 1\n" for number in range(40))
    reason = _write(project, PY, content)

    assert reason.count(PY) == 1
    assert "`# Step 0`" in reason and "and 37 more" in reason


# --- What is allowed ----------------------------------------------------------


@pytest.mark.parametrize(
    "content",
    [
        "# why: the tax office wants seven years of invoices\nx = 1\n",
        "x = 1  # why: the tax office wants seven years of invoices\n",
        "#why: Safari drops the cookie\nx = 1\n",
        "# why: the tax office wants\n# seven years of invoices,\n#\n# counted in full years\nx = 1\n",
        "# why:\n#   the tax office wants seven years of invoices\nx = 1\n",
        "# Safari drops the cookie, see\n# https://bugs.webkit.org/1234\n# for the details\nx = 1\n",
        "x: int = f()  # type: ignore[assignment]\n",
        "x: int = f()  # ty: ignore[invalid-assignment]\n",
        "import os  # noqa: F401\n",
        "# ruff: noqa: E501\nx = 1\n",
        "# fmt: off\nx = 1\n# fmt: on\n",
        "if x:  # pragma: no cover\n    y = 1\n",
        "#!/usr/bin/env python3\n# -*- coding: utf-8 -*-\nx = 1\n",
        "# Copyright 2026 Example Ltd.\n#\n# Licensed under the MIT License.\nx = 1\n",
        "#!/usr/bin/env python3\n\n# SPDX-License-Identifier: MIT\nx = 1\n",
        "#\nx = 1\n",
        'def f():\n    """Return the user.\n\n    # Heading in Markdown\n    """\n',
        'x = "# not a comment"\ny = """\n# not a comment\n"""\n',
        "x = f\"{y['# no comment']}\"\n",
        'x = f"{y["# no comment"]}"\n',
        "# Get the user\nx = (\n",
        "# Get the user\nx = 'open\n",
    ],
)
def test_python_that_is_left_alone(project: Path, content: str) -> None:
    assert _write(project, PY, content) == ""


@pytest.mark.parametrize(
    ("relative", "content"),
    [
        (TS, "// why: Safari drops the cookie\nexport const a = 1\n"),
        (TS, "// why: Safari drops\n// the cookie after a week\nexport const a = 1\n"),
        (TS, "/* why: Safari drops\n   the cookie */\nexport const a = 1\n"),
        (TS, "/*\n * why: Safari drops\n * the cookie\n */\nexport const a = 1\n"),
        (TS, "// See https://bugs.webkit.org/1234\nexport const a = 1\n"),
        (TS, "/** Format the price. */\nexport const a = 1\n"),
        (TS, "/**\n * Format the price.\n * @param a the price\n */\nexport const f = (a: number) => a\n"),
        (TS, '/// <reference types="vite/client" />\n'),
        (TS, "// @ts-expect-error -- upstream typing gap\nexport const a = b\n"),
        (TS, "// external-sync: navigator.onLine events,\n// which React cannot see\nexport {}\n"),
        (TS, "/*! Copyright 2026 Example Ltd. */\nexport const a = 1\n"),
        (TS, "const a = import(\n  /* webpackChunkName: \"price\" */\n  './b'\n)\n"),
        (TS, "export const a = 1 // the price\n"),
        (TS, "export const a = /* the price */ 1\n"),
        (TS, "const a = `\n// not a comment\n/* not one */\n`\n"),
        (TS, "const a = `x ${b ? `\n// not a comment\n` : ''}\n// nor this\n`\n"),
        (TS, "const a = `\\`\n// not a comment\n`\n"),
        (TS, "const re = /^https?:\\/\\//\nconst s = /\\/\\//.test(a)\n"),
        (TS, "const re = /[`]/, a = `\n// not a comment\n`\n"),
        (TS, "const re = /'/; const x = '// not a comment'\n"),
        (TS, "const re = /\"`/\nconst a = `\n// not a comment\n`\n"),
        (TS, "if (a) /`/.test(b)\nconst c = `\n// not a comment\n`\n"),
        (TS, "const a = b! / 2, c = `\n// not a comment\n`\n"),
        (TS, "const a = i++ / 2, c = `\n// not a comment / `\n"),
        (TS, "// Get the price\nconst a = 'open\n"),
        (TS, "// Get the price\nconst a = `open\n"),
        (TSX, "const A = () => <p>Visit https://example.com</p>\n"),
        (TSX, "const A = () => <span>a // b</span>\n"),
        (TSX, "const A = () => (\n  <p>\n    // shown on the page\n    /* this too */\n  </p>\n)\n"),
        (TSX, "const A = () => (\n  <p>\n    Don't {b} `\n    // shown on the page\n  </p>\n)\n"),
        (TSX, 'const A = () => (\n  <p title="a\n// not a comment\n">b</p>\n)\n'),
        (TSX, "const A = () => (\n  <p>\n    {/* why: Safari drops the cookie */}\n    b\n  </p>\n)\n"),
        (TSX, "const A = () => <pre>{`\n// not a comment\n`}</pre>\n"),
        (TSX, "const A = () => (\n  <a>\n    <b.c x={1} />\n    // shown on the page\n  </a>\n)\n"),
        (TSX, "const A = () => (\n  <p>\n    {b && <i>it's</i>}\n    // shown on the page\n  </p>\n)\n"),
    ],
)
def test_typescript_that_is_left_alone(project: Path, relative: str, content: str) -> None:
    assert _write(project, relative, content) == ""


@pytest.mark.parametrize(
    "relative",
    [
        "backend/tests/test_orders.py",
        "backend/app/tests/test_orders.py",
        "backend/app/alembic/versions/1a2b_orders.py",
        "backend/scripts/seed.py",
        "scripts/seed.py",
    ],
)
def test_python_files_outside_the_rule(project: Path, relative: str) -> None:
    assert _write(project, relative, "# Get the user\nx = 1\n") == ""


@pytest.mark.parametrize(
    "relative",
    [
        "frontend/src/components/ui/button.tsx",
        "frontend/src/components/motion/BlurText.tsx",
        "frontend/src/components/Orders/OrderCard.test.tsx",
        "frontend/tests/login.spec.ts",
        "frontend/vite.config.ts",
        "frontend/src/index.css",
    ],
)
def test_frontend_files_outside_the_rule(project: Path, relative: str) -> None:
    assert _write(project, relative, "// Format the price\nexport const a = 1\n") == ""


@pytest.mark.parametrize("built_in", [None, {}, {"comments": False}, {"comments": "yes"}])
def test_the_rule_is_off_unless_the_project_switches_it_on(
    project: Path, built_in: object
) -> None:
    rules = project / ".agents/hooks/project-rules.json"
    rules.write_text(json.dumps({"built_in": built_in, "rules": []}), encoding="utf-8")

    assert _write(project, PY, "# Get the user\nx = 1\n") == ""


# --- Existing and moved comments ----------------------------------------------


OLD_PY = "# Get the user\nuser = load()  # from the cache\n"


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("user = load()  # from the cache", "user = load(1)  # from the cache"),
        ("user = load()  # from the cache", "if x:\n    # from the cache\n    user = load()"),
        ("# Get the user\nuser", "y = 1\nuser"),
        ("# Get the user\n", "#   Get the user\n"),
    ],
)
def test_changing_code_keeps_the_comment_it_had(project: Path, old: str, new: str) -> None:
    _put(project, PY, OLD_PY)

    assert _edit(project, PY, old, new) == ""


def test_old_comments_do_not_excuse_new_ones(project: Path) -> None:
    _put(project, PY, OLD_PY)

    reason = _edit(project, PY, "user = load()", "# user = load()\nuser = find()")
    assert "`# user = load()`" in reason
    assert "Get the user" not in reason and "from the cache" not in reason
    assert "`# Get`" in _edit(project, PY, "user = load()", "# Get\nuser = find()")


def test_reindenting_an_old_typescript_block_comment_is_allowed(project: Path) -> None:
    old = "/*\n * Format the price\n */\nexport const a = 1\n"
    _put(project, TS, old)

    indented = "export function f() {\n  /*\n   * Format the price\n   */\n  return 1\n}\n"
    assert _write(project, TS, indented) == ""
    assert "Format the tax" in _edit(project, TS, "Format the price", "Format the tax")


def test_switching_off_old_code_is_stopped(project: Path) -> None:
    _put(project, TS, "a()\nb()\n")

    assert "/* a() b() */" in _write(project, TS, "/*\na()\nb()\n*/\n")


def test_an_edit_that_continues_an_old_reason_is_allowed(project: Path) -> None:
    _put(project, PY, "# why: the tax office wants\n# seven years\nx = 1\n")

    assert _edit(project, PY, "# seven years\n", "# seven full years\n# of invoices\n") == ""


def test_a_comment_moved_by_a_patch_is_not_new(project: Path) -> None:
    block = "/*\n * The tax\n */\n"
    _put(project, PY, OLD_PY + "y = 1\n")
    _put(project, TS, block + "export const a = 1\n")
    move = (
        f"*** Update File: {PY}\n@@\n-# Get the user\n-user = load()  # from the cache\n y = 1\n"
        "*** Add File: backend/app/users.py\n"
        "+def get():\n+    # Get the user\n+    return load(2)  # from the cache\n"
        f"*** Update File: {TS}\n@@\n-/*\n- * The tax\n- */\n export const a = 1\n"
        "*** Add File: frontend/src/lib/tax.ts\n+/*\n+ * The tax\n+ */\n+export const b = 1\n"
    )

    assert _patch(project, move) == ""
    copied = "*** Add File: backend/app/users.py\n+# Get the user\n+user = load()\n"
    assert "# Get the user" in _patch(project, copied)


def test_a_change_that_cannot_be_read_with_certainty_is_left_alone(project: Path) -> None:
    _put(project, PY, "x = 1\n")
    patch = f"*** Update File: {PY}\n@@\n-not there\n+# Get the user\n"

    assert _patch(project, patch) == ""


def test_check_and_stop_judge_committed_and_moved_comments(project: Path) -> None:
    _put(project, PY, OLD_PY)
    _git(project, "init", "-q")
    _git(project, "add", "-A")
    _git(project, "commit", "-qm", "base")

    _put(project, PY, "user = load()  # from the cache\n")
    moved = _put(project, "backend/app/users.py", "# Get the user\nuser = load()\n")
    clean = _guard(project, ["--check"])
    assert clean.returncode == 0, clean.stdout

    moved.write_text("# Find the user\nuser = load()\n", encoding="utf-8")
    found = _guard(project, ["--check"])
    assert found.returncode == 1
    assert "backend/app/users.py: line 1 `# Find the user`" in found.stdout


# --- Second Review ------------------------------------------------------------


def test_second_review_looks_at_new_reasons() -> None:
    answers = Answers("app", Path("app"), ProjectSelection.default_set(CATALOG))
    overlay = build_overlay_content(answers, CATALOG)
    skill = next(
        data.decode("utf-8")
        for relative, data in overlay.items()
        if Path(relative).as_posix().endswith(".agents/skills/second-review/SKILL.md")
    )

    assert "new `why:` comment" in skill
