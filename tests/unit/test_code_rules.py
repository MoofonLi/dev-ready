"""The same rules on GitHub (FR-100): `guard.py --check --base`, the `code-rules` workflow,
and what `/verify` and `/deploy` make of them.

The guard runs as a subprocess in real temporary Git repositories, and the workflow's own
shell script is what the workflow tests run.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from dev_ready.errors import VerificationError
from dev_ready.intent import Answers, ProjectSelection
from dev_ready.manifest import load_default_manifest
from dev_ready.overlay import build_overlay_content
from dev_ready.overlay.code_rules import CODE_RULES, render_code_rules
from project_factory import write_upstream_workflows

CATALOG = load_default_manifest().components
REPO_ROOT = Path(__file__).resolve().parents[2]
HOOKS = REPO_ROOT / "src" / "dev_ready" / "templates" / "hooks"
GUARD = Path(".agents", "hooks", "guard.py")
RULES = Path(".agents", "hooks", "project-rules.json")
ROUTE = "frontend/src/routes/"
BAD = "useEffect(() => {}, [])\n"
GOOD = "export const answer = 42\n"
POSIX_ONLY = pytest.mark.skipif(sys.platform == "win32", reason="runs sh scripts")

ENV = {
    **{key: value for key, value in os.environ.items() if not key.startswith("GIT_")},
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_CONFIG_NOSYSTEM": "1",
    "GIT_AUTHOR_NAME": "t",
    "GIT_AUTHOR_EMAIL": "t@example.com",
    "GIT_COMMITTER_NAME": "t",
    "GIT_COMMITTER_EMAIL": "t@example.com",
}


def _git(root: Path, *args: str) -> str:
    done = subprocess.run(
        ["git", *args], cwd=root, env=ENV, capture_output=True, text=True, check=True
    )
    return done.stdout.strip()


def _write(root: Path, relative: str, text: str) -> None:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _commit(root: Path, message: str = "x", **files: str) -> str:
    """Commit everything; `files` are routes, by name."""
    for name, text in files.items():
        _write(root, f"{ROUTE}{name}.tsx", text)
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "--allow-empty", "-m", message)
    return _git(root, "rev-parse", "HEAD")


def _check(
    root: Path, *args: str, env: dict[str, str] | None = None
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(root / GUARD), "--check", *args],
        cwd=root,
        env=env or ENV,
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )


@pytest.fixture
def bare(tmp_path: Path) -> Path:
    """The guard and its rules in a folder without a repository."""
    root = tmp_path / "app"
    (root / GUARD).parent.mkdir(parents=True)
    for path in (GUARD, RULES):
        shutil.copyfile(HOOKS / path.name, root / path)
    return root


@pytest.fixture
def repo(bare: Path) -> Path:
    """A repository whose first commit holds the guard and an old finding."""
    _git(bare, "init", "-q", "-b", "main")
    _commit(bare, "first", old=BAD)
    return bare


def _publish(root: Path, name: str = "origin.git") -> Path:
    """Give the project a remote and push the current branch."""
    remote = root.parent / name
    _git(root.parent, "init", "-q", "--bare", "-b", "main", str(remote))
    _git(root, "remote", "add", "origin", str(remote))
    _git(root, "push", "-q", "origin", "HEAD")
    return remote


# --- What `--base <ref>` judges -------------------------------------------------------


def test_commits_edits_and_new_files_since_the_base_are_judged(repo: Path) -> None:
    base = _git(repo, "rev-parse", "HEAD")
    _commit(repo, committed=BAD)
    _commit(repo, edited=GOOD)
    _write(repo, f"{ROUTE}edited.tsx", GOOD + BAD)
    _write(repo, f"{ROUTE}untracked.tsx", BAD)

    result = _check(repo, "--base", base)

    assert result.returncode == 1, result
    for name in ("committed", "edited", "untracked"):
        assert f"- {ROUTE}{name}.tsx: " in result.stdout
    assert "old.tsx" not in result.stdout
    assert base[:7] in result.stdout


def test_clean_work_since_the_base_passes(repo: Path) -> None:
    base = _git(repo, "rev-parse", "HEAD")
    _commit(repo, new=GOOD)

    result = _check(repo, "--base", base)

    assert result.returncode == 0, result
    assert "1 changed file(s) scanned, 0 finding(s)" in result.stdout


def test_without_a_base_only_uncommitted_work_is_judged(repo: Path) -> None:
    _commit(repo, committed=BAD)
    assert _check(repo).returncode == 0


def test_the_base_is_the_common_ancestor_not_the_tip_of_the_other_branch(repo: Path) -> None:
    _git(repo, "checkout", "-q", "-b", "feature")
    _commit(repo, mine=GOOD)
    _git(repo, "checkout", "-q", "main")
    _write(repo, f"{ROUTE}old.tsx", GOOD)  # judged from main's tip, the branch brings BAD back
    _commit(repo)
    _git(repo, "checkout", "-q", "feature")

    assert _check(repo, "--base", "main").returncode == 0


def test_renamed_and_moved_lines_are_not_new(repo: Path) -> None:
    long = "".join(f"export const n{index} = {index}\n" for index in range(30))
    base = _commit(repo, whole=long + BAD, giver=long.replace("n", "m") + BAD)
    _git(repo, "mv", f"{ROUTE}whole.tsx", f"{ROUTE}renamed.tsx")
    _write(repo, f"{ROUTE}giver.tsx", long.replace("n", "m"))
    _commit(repo, taker=GOOD + BAD)

    assert _check(repo, "--base", base).returncode == 0

    _write(repo, f"{ROUTE}renamed.tsx", long + BAD + "const a = b as any\n")
    result = _check(repo, "--base", base)
    assert result.returncode == 1
    assert "as any" in result.stdout and "useEffect" not in result.stdout


@pytest.mark.parametrize(
    "setting", ["diff.noprefix=true", "diff.mnemonicPrefix=true", "core.quotePath=true"]
)
def test_the_users_own_git_settings_hide_nothing(repo: Path, setting: str) -> None:
    base = _git(repo, "rev-parse", "HEAD")
    _git(repo, "config", *setting.split("="))
    _commit(repo, 'na"me ünï', **{'we"ird ünï': BAD})

    result = _check(repo, "--base", base)

    assert result.returncode == 1, result
    assert 'we"ird' in result.stdout


def test_files_git_calls_binary_and_files_in_another_encoding_are_judged(repo: Path) -> None:
    base = _git(repo, "rev-parse", "HEAD")
    _write(repo, ".gitattributes", "*.tsx -diff\n")
    _commit(repo, marked=BAD)
    latin = repo / ROUTE / "latin.tsx"
    latin.write_bytes("// é\n".encode("latin-1") + BAD.encode())
    _git(repo, "add", "-A")
    (repo / ROUTE / "loose.tsx").write_bytes("// é\n".encode("latin-1") + BAD.encode())
    (repo / ROUTE / "large.tsx").write_text(GOOD * 50_000 + BAD, encoding="utf-8")

    result = _check(repo, "--base", base)

    assert result.returncode == 1, result
    for name in ("marked", "latin", "loose", "large"):
        assert f"{name}.tsx" in result.stdout


def test_pictures_and_deleted_files_do_no_harm(repo: Path) -> None:
    base = _commit(repo, gone=GOOD)
    (repo / ROUTE / "gone.tsx").unlink()
    (repo / "logo.png").write_bytes(b"\x89PNG\r\n\x1a\n\x00\xff" * 50)
    _git(repo, "add", "logo.png")
    (repo / "loose.png").write_bytes(b"\x89PNG\r\n\x1a\n\x00\xff" * 50)

    assert _check(repo, "--base", base).returncode == 0


# --- Nothing unchecked looks like a pass ----------------------------------------------


def _refused(result: subprocess.CompletedProcess[str], *words: str) -> None:
    assert result.returncode == 2, result
    lines = result.stderr.strip().splitlines()
    assert len(lines) == 1, result
    assert lines[0].startswith("Agent Guard Hooks check NOT done: ")
    for word in words:
        assert word in lines[0]


@pytest.mark.parametrize("ref", ["no-such-branch", "0" * 40, "", "--all", "HEAD:frontend"])
def test_an_unknown_ref_is_refused(repo: Path, ref: str) -> None:
    _refused(_check(repo, f"--base={ref}"), "does not know")


def test_a_base_without_a_value_is_refused(repo: Path) -> None:
    assert _check(repo, "--base").returncode == 2
    assert _check(repo, "--base", "HEAD", "--nonsense").returncode == 2


def test_a_base_without_check_still_checks(repo: Path) -> None:
    _commit(repo, new=BAD)
    done = subprocess.run(
        [sys.executable, str(repo / GUARD), "--base", "HEAD~1"],
        cwd=repo, env=ENV, capture_output=True, text=True, check=False,
    )  # fmt: skip
    assert done.returncode == 1


def test_a_shallow_clone_is_refused(repo: Path) -> None:
    _commit(repo, new=BAD)
    _commit(repo, newer=GOOD)
    clone = repo.parent / "clone"
    _git(repo.parent, "clone", "-q", "--depth", "2", repo.as_uri(), str(clone))

    _refused(_check(clone, "--base", "HEAD~1"), "shallow", "git fetch --unshallow")
    _refused(_check(clone, "--base", "auto"), "shallow")


@pytest.mark.parametrize(
    "text",
    [
        "{ not json",
        "[]",
        '{"rules": {}}',
        '{"rules": [{"paths": ["**"], "forbid_regex": "("}]}',
        '{"rules": [{"paths": ["**"]}]}',
    ],
)
def test_project_rules_that_cannot_be_used_are_refused(repo: Path, text: str) -> None:
    _write(repo, RULES.as_posix(), text)

    _refused(_check(repo, "--base", "HEAD"), "project-rules.json")
    assert _check(repo).returncode == 0  # as before


def test_missing_project_rules_leave_the_standard_checks(repo: Path) -> None:
    (repo / RULES).unlink()
    _commit(repo, new=BAD)
    assert _check(repo, "--base", "HEAD~1").returncode == 1


def test_a_folder_without_a_repository_is_refused(bare: Path) -> None:
    _refused(_check(bare, "--base", "auto"), "not a Git repository")
    assert _check(bare).returncode == 0


def test_a_computer_without_git_is_refused(repo: Path, tmp_path: Path) -> None:
    (tmp_path / "empty").mkdir()
    env = {**ENV, "PATH": str(tmp_path / "empty")}
    _refused(_check(repo, "--base", "auto", env=env), "Git is not installed")


def _with_git_that(tmp_path: Path, subcommand: str, action: str) -> dict[str, str]:
    """A Git that does `action` for one subcommand and works for the others."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    stub = bin_dir / "git"
    real = shutil.which("git")
    stub.write_text(
        f'#!/bin/sh\ncase " $* " in *" {subcommand} "*) {action};; esac\nexec {real} "$@"\n',
        encoding="utf-8",
    )
    stub.chmod(0o755)
    return {**ENV, "PATH": f"{bin_dir}{os.pathsep}{ENV['PATH']}"}


@POSIX_ONLY
@pytest.mark.parametrize("base", ["HEAD~1", "auto"])
@pytest.mark.parametrize(
    "subcommand", ["rev-parse", "merge-base", "diff", "--name-status", "ls-files", "cat-file"]
)
def test_git_failing_at_any_step_is_refused(
    repo: Path, tmp_path: Path, subcommand: str, base: str
) -> None:
    _publish(repo)
    _commit(repo, new=BAD)
    _write(repo, f"{ROUTE}new.tsx", GOOD + BAD)

    env = _with_git_that(tmp_path, subcommand, "echo 'fatal: broken' >&2; exit 128")

    _refused(_check(repo, "--base", base, env=env))


@POSIX_ONLY
@pytest.mark.parametrize("subcommand", ["symbolic-ref", "log"])
def test_git_failing_while_the_base_is_chosen_is_refused(
    repo: Path, tmp_path: Path, subcommand: str
) -> None:
    _commit(repo, new=BAD)
    env = _with_git_that(tmp_path, subcommand, "echo 'fatal: broken' >&2; exit 128")
    _refused(_check(repo, "--base", "auto", env=env))


@POSIX_ONLY
def test_running_out_of_time_is_refused(repo: Path, tmp_path: Path) -> None:
    text = (repo / GUARD).read_text(encoding="utf-8")
    assert "CHECK_SECONDS = 120" in text
    _write(repo, GUARD.as_posix(), text.replace("CHECK_SECONDS = 120", "CHECK_SECONDS = 3"))
    _commit(repo, new=BAD)

    # `exec`: the time limit must stop the process that sleeps.
    env = _with_git_that(tmp_path, "ls-files", "exec sleep 20")

    _refused(_check(repo, "--base", "HEAD~1", env=env), "did not finish")


def test_an_internal_error_is_refused_with_a_base_and_lets_hooks_carry_on(repo: Path) -> None:
    text = (repo / GUARD).read_text(encoding="utf-8")
    broken = text.replace("def findings_for(", "def findings_for(*_):\n    1 / 0\n\n\ndef unused(")
    assert broken != text
    _write(repo, GUARD.as_posix(), broken)
    _commit(repo, new=BAD)

    _refused(_check(repo, "--base", "HEAD~1"), "ZeroDivisionError")
    assert _check(repo).returncode == 0


@pytest.mark.skipif(sys.platform == "win32" or os.geteuid() == 0, reason="needs file permissions")
def test_an_unreadable_file_is_refused(repo: Path) -> None:
    _write(repo, f"{ROUTE}locked.tsx", BAD)
    (repo / ROUTE / "locked.tsx").chmod(0)
    _refused(_check(repo, "--base", "HEAD"), "locked.tsx")


def test_a_source_file_that_is_not_text_is_refused(repo: Path) -> None:
    (repo / ROUTE / "wide.tsx").write_bytes(BAD.encode("utf-16"))
    _refused(_check(repo, "--base", "HEAD"), "wide.tsx")


def test_branches_without_a_common_commit_are_refused(repo: Path) -> None:
    _git(repo, "checkout", "-q", "--orphan", "other")
    _commit(repo, new=BAD)
    _refused(_check(repo, "--base", "main"), "no commit in common")


# --- Nothing to compare with ----------------------------------------------------------


@pytest.mark.parametrize("base", ["HEAD", "auto"])
def test_an_only_commit_has_nothing_to_compare_with(repo: Path, base: str) -> None:
    result = _check(repo, "--base", base)
    assert result.returncode == 3, result
    assert "nothing was checked" in result.stdout

    _write(repo, f"{ROUTE}new.tsx", BAD)
    assert _check(repo, "--base", base).returncode == 1


def test_a_repository_without_a_commit_has_nothing_to_compare_with(bare: Path) -> None:
    _git(bare, "init", "-q")
    result = _check(bare, "--base", "auto")
    assert result.returncode == 3, result
    assert "initial commit" in result.stdout


# --- `--base auto` --------------------------------------------------------------------


def test_auto_on_a_branch_checks_the_whole_branch(repo: Path) -> None:
    _commit(repo, on_main=BAD)
    _publish(repo)
    _git(repo, "remote", "set-head", "origin", "main")
    _git(repo, "checkout", "-q", "-b", "feature")
    _commit(repo, mine=BAD)
    _git(repo, "push", "-q", "origin", "feature")

    result = _check(repo, "--base", "auto")

    assert result.returncode == 1, result
    assert "mine.tsx" in result.stdout and "on_main.tsx" not in result.stdout
    assert "origin/main" in result.stdout


@pytest.mark.parametrize("branch", ["main", "master"])
def test_auto_works_without_the_remotes_own_default(repo: Path, branch: str) -> None:
    _git(repo, "branch", "-m", branch)
    _commit(repo, on_main=BAD)
    _publish(repo)
    _git(repo, "checkout", "-q", "-b", "feature")
    _commit(repo, mine=BAD)

    result = _check(repo, "--base", "auto")

    assert result.returncode == 1, result
    assert "on_main.tsx" not in result.stdout
    assert f"origin/{branch}" in result.stdout


def test_auto_on_a_default_branch_with_another_name(repo: Path) -> None:
    _git(repo, "branch", "-m", "trunk")
    _commit(repo, pushed=BAD)
    _publish(repo)
    _git(repo, "remote", "set-head", "origin", "trunk")
    _commit(repo, unpushed=BAD)

    result = _check(repo, "--base", "auto")

    assert result.returncode == 1
    assert "unpushed.tsx" in result.stdout and "/pushed.tsx" not in result.stdout


def test_auto_on_the_default_branch_checks_what_was_not_pushed(repo: Path) -> None:
    _commit(repo, pushed=BAD)
    _publish(repo)
    everything_pushed = _check(repo, "--base", "auto")
    assert everything_pushed.returncode == 0, everything_pushed

    _commit(repo, unpushed=BAD)
    _write(repo, f"{ROUTE}loose.tsx", BAD)
    result = _check(repo, "--base", "auto")

    assert result.returncode == 1
    assert "unpushed.tsx" in result.stdout and "loose.tsx" in result.stdout
    assert "/pushed.tsx" not in result.stdout


def test_auto_after_a_squash_merge_judges_only_the_branch(repo: Path) -> None:
    _publish(repo)
    _git(repo, "checkout", "-q", "-b", "feature")
    _commit(repo, one=GOOD)
    _commit(repo, two=GOOD)
    _git(repo, "checkout", "-q", "main")
    _commit(repo, theirs=BAD)
    _git(repo, "merge", "-q", "--squash", "feature")
    _commit(repo, "squashed")
    _git(repo, "push", "-q", "origin", "main")
    _git(repo, "checkout", "-q", "feature")

    result = _check(repo, "--base", "auto")

    assert result.returncode == 0, result
    assert "2 changed file(s)" in result.stdout


def test_auto_without_a_remote_starts_at_the_last_update_of_the_guard(repo: Path) -> None:
    _commit(repo, before_update=BAD)
    with (repo / GUARD).open("a", encoding="utf-8") as guard:
        guard.write("# refreshed\n")
    _commit(repo, "update", with_update=BAD)
    _commit(repo, after_update=BAD)

    result = _check(repo, "--base", "auto")

    assert result.returncode == 1
    assert "after_update.tsx" in result.stdout
    assert "before_update.tsx" not in result.stdout and "with_update.tsx" not in result.stdout
    assert ".agents/hooks/guard.py" in result.stdout


def test_auto_follows_the_first_parent_to_a_merged_guard_update(repo: Path) -> None:
    _git(repo, "checkout", "-q", "-b", "update")
    with (repo / GUARD).open("a", encoding="utf-8") as guard:
        guard.write("# refreshed\n")
    _commit(repo, "update")
    _git(repo, "checkout", "-q", "main")
    _commit(repo, before_merge=BAD)
    _git(repo, "merge", "-q", "--no-ff", "-m", "merge", "update")
    _commit(repo, after_merge=BAD)

    result = _check(repo, "--base", "auto")

    assert result.returncode == 1
    assert "after_merge.tsx" in result.stdout and "before_merge.tsx" not in result.stdout


def test_auto_with_a_remote_that_was_never_pushed_to(repo: Path) -> None:
    _git(repo, "remote", "add", "origin", "https://example.invalid/app.git")
    _commit(repo, new=BAD)
    assert _check(repo, "--base", "auto").returncode == 1


def test_auto_with_an_unrelated_remote_history(repo: Path, tmp_path: Path) -> None:
    other = tmp_path / "other"
    _git(tmp_path, "init", "-q", "-b", "main", str(other))
    _commit(other, readme=GOOD)
    _git(repo, "remote", "add", "origin", str(other))
    _git(repo, "fetch", "-q", "origin")
    _commit(repo, new=BAD)

    result = _check(repo, "--base", "auto")

    assert result.returncode == 1
    assert "new.tsx" in result.stdout and "old.tsx" not in result.stdout


def test_auto_on_a_detached_commit(repo: Path) -> None:
    _publish(repo)
    _commit(repo, new=BAD)
    _git(repo, "checkout", "-q", "--detach")
    assert _check(repo, "--base", "auto").returncode == 1


def test_auto_when_the_guard_was_never_committed(repo: Path) -> None:
    _git(repo, "rm", "-q", "--cached", GUARD.as_posix(), RULES.as_posix())
    _git(repo, "commit", "-q", "--amend", "-m", "first")
    _commit_only = _git(repo, "rev-parse", "HEAD")
    _write(repo, f"{ROUTE}loose.tsx", BAD)

    result = _check(repo, "--base", "auto")

    assert result.returncode == 1, result
    assert "loose.tsx" in result.stdout and "old.tsx" not in result.stdout
    assert _commit_only[:7] in result.stdout


# --- The workflow ---------------------------------------------------------------------


@pytest.fixture
def workflow(tmp_path: Path) -> str:
    upstream = tmp_path / "upstream"
    write_upstream_workflows(upstream)
    return render_code_rules(upstream).decode("utf-8")


def _step(workflow: str, name: str) -> str:
    """The shell script of one named step."""
    found = re.search(
        rf"(?m)^      - name: {re.escape(name)}\n(?:        .*\n|\n)*?        run: \|\n"
        r"((?:          .*\n|\n)+)",
        workflow,
    )
    assert found, name
    return re.sub(r"(?m)^          ", "", found[1])


def _run_guard_step(
    root: Path, workflow: str, event: str, before: str = "", step: str = "Check the project's rules"
) -> subprocess.CompletedProcess[str]:
    tools = root.parent / "tools"
    tools.mkdir(exist_ok=True)
    if not (tools / "python3").exists():
        (tools / "python3").symlink_to(sys.executable)
    return subprocess.run(
        ["bash", "-e", "-c", _step(workflow, step)],
        cwd=root,
        env={
            **ENV,
            "PATH": f"{tools}{os.pathsep}{ENV['PATH']}",
            "GITHUB_EVENT_NAME": event,
            "BEFORE": before,
        },
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )


@POSIX_ONLY
def test_a_pull_request_is_not_blamed_for_newer_work_on_main(repo: Path, workflow: str) -> None:
    _git(repo, "checkout", "-q", "-b", "feature")
    _commit(repo, mine=GOOD)
    _git(repo, "checkout", "-q", "main")
    _commit(repo, theirs=BAD)
    _git(repo, "checkout", "-q", "--detach", "main")  # what GitHub checks out
    _git(repo, "merge", "-q", "--no-ff", "-m", "Merge feature into main", "feature")

    result = _run_guard_step(repo, workflow, "pull_request")
    assert result.returncode == 0, result
    assert "1 changed file(s)" in result.stdout

    _git(repo, "checkout", "-q", "feature")
    _commit(repo, worse=BAD)
    _git(repo, "checkout", "-q", "--detach", "main")
    _git(repo, "merge", "-q", "--no-ff", "-m", "Merge feature into main", "feature")
    result = _run_guard_step(repo, workflow, "pull_request")
    assert result.returncode == 1
    assert "worse.tsx" in result.stdout and "theirs.tsx" not in result.stdout


@POSIX_ONLY
def test_a_push_is_compared_with_the_previous_commit(repo: Path, workflow: str) -> None:
    before = _commit(repo, earlier=BAD)
    _commit(repo, one=BAD)
    _commit(repo, two=GOOD)

    result = _run_guard_step(repo, workflow, "push", before)

    assert result.returncode == 1
    assert "one.tsx" in result.stdout and "earlier.tsx" not in result.stdout


@POSIX_ONLY
def test_a_first_push_with_one_commit_is_a_notice_not_a_silent_pass(
    repo: Path, workflow: str
) -> None:
    result = _run_guard_step(repo, workflow, "push", "0" * 40)
    assert result.returncode == 0, result
    assert "::notice" in result.stdout and "nothing was checked" in result.stdout


@POSIX_ONLY
@pytest.mark.parametrize("before", ["0" * 40, "deadbeef" * 5])
def test_a_first_or_forced_push_starts_at_the_last_guard_update(
    repo: Path, workflow: str, before: str
) -> None:
    _commit(repo, one=BAD)
    _commit(repo, two=GOOD)

    result = _run_guard_step(repo, workflow, "push", before)

    assert result.returncode == 1, result
    assert "one.tsx" in result.stdout and "old.tsx" not in result.stdout
    assert "::notice" not in result.stdout


@POSIX_ONLY
def test_a_squashed_pull_request_is_judged_as_one_push(repo: Path, workflow: str) -> None:
    before = _commit(repo, earlier=BAD)
    _git(repo, "checkout", "-q", "-b", "feature")
    _commit(repo, one=BAD)
    _git(repo, "checkout", "-q", "main")
    _git(repo, "merge", "-q", "--squash", "feature")
    _commit(repo, "squashed")

    result = _run_guard_step(repo, workflow, "push", before)

    assert result.returncode == 1
    assert "one.tsx" in result.stdout and "earlier.tsx" not in result.stdout


@POSIX_ONLY
def test_a_check_that_could_not_run_is_red(repo: Path, workflow: str) -> None:
    _write(repo, RULES.as_posix(), "{ not json")
    _commit(repo, new=GOOD)
    assert _run_guard_step(repo, workflow, "push", "0" * 40).returncode == 2


@POSIX_ONLY
@pytest.mark.parametrize("code", [0, 1, 2, 3])
def test_the_map_of_features_is_red_unless_it_passes_or_is_off(
    repo: Path, workflow: str, code: int
) -> None:
    script = ".agents/skills/verify/scripts/feature_map.py"
    _write(repo, script, f"import sys\nprint(sys.argv[1:])\nsys.exit({code})\n")

    result = _run_guard_step(repo, workflow, "push", step="Check the map of features")

    assert "['--check']" in result.stdout
    assert result.returncode == {3: 0}.get(code, code), result
    assert ("::notice" in result.stdout) is (code == 3)
    # It runs whatever the step before it answered.
    condition = "- name: Check the map of features\n        if: ${{ !cancelled() }}\n"
    assert condition in workflow.split("\n  lint:\n")[0]


def test_the_workflow_is_safe_and_starts_where_it_should(workflow: str) -> None:
    trigger = workflow.split("\npermissions:", 1)[0]
    assert re.search(r"(?m)^  pull_request:$", trigger)
    assert re.search(r"  push:\n    branches:\n      - main\n      - master\n", trigger)
    assert workflow.count("permissions:") == 1
    assert "\npermissions:\n  contents: read\n\n" in workflow
    assert "secrets." not in workflow and "pull_request_target" not in workflow
    assert workflow.count("persist-credentials: false") == workflow.count("actions/checkout@")
    assert "fetch-depth: 0" in workflow
    # A script never holds an expression: its value would run as code.
    scripts = re.findall(r"(?m)^        run: (?!\|)(.*)$", workflow)
    scripts += re.findall(r"(?m)^        run: \|\n((?:          .*\n|\n)+)", workflow)
    assert len(scripts) == workflow.count("run: ")
    assert not any("${{" in script for script in scripts)


def test_action_versions_come_from_upstreams_own_workflows(workflow: str) -> None:
    assert "UPSTREAM" not in workflow
    for needle in (
        "actions/checkout@v7.0.1",
        "actions/setup-python@v7.1.0",
        "astral-sh/setup-uv@v10.4.0",
        "oven-sh/setup-bun@v2.2.0",
        "bun-version: 1.3.12",
    ):
        assert needle in workflow


def test_an_action_pinned_by_commit_keeps_its_comment(tmp_path: Path) -> None:
    write_upstream_workflows(tmp_path)
    source = tmp_path / ".github" / "workflows" / "playwright.yml"
    pinned = f"oven-sh/setup-bun@{'a' * 40} # v2.2.0"
    text = source.read_text(encoding="utf-8")
    source.write_text(text.replace("oven-sh/setup-bun@v2.2.0", pinned), encoding="utf-8")

    assert f"uses: {pinned}\n" in render_code_rules(tmp_path).decode("utf-8")


@pytest.mark.parametrize(
    "gone",
    [
        "actions/checkout",
        "actions/setup-python",
        "astral-sh/setup-uv",
        "oven-sh/setup-bun",
        "bun-version",
    ],
)
def test_an_action_upstream_dropped_stops_generation(tmp_path: Path, gone: str) -> None:
    write_upstream_workflows(tmp_path)
    for path in (tmp_path / ".github" / "workflows").glob("*.yml"):
        text = path.read_text(encoding="utf-8").replace(gone, "somebody/else")
        path.write_text(text, encoding="utf-8")

    with pytest.raises(VerificationError, match=gone) as error:
        render_code_rules(tmp_path)
    assert error.value.exit_code == 5


def test_this_repositorys_ci_runs_every_command_of_the_workflow(workflow: str) -> None:
    ci = (REPO_ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    lint = workflow.split("\n  lint:\n", 1)[1]
    commands = re.findall(r"(?m)^        run: (.*)$", lint)
    assert len(commands) == 4
    for command in (*commands, "guard.py --check --base", "feature_map.py --check"):
        assert command in ci, command


# --- /verify and /deploy --------------------------------------------------------------


@pytest.fixture
def generated(tmp_path: Path) -> Path:
    root = tmp_path / "app"
    answers = Answers("app", root, ProjectSelection.default_set(CATALOG))
    for relative, data in build_overlay_content(answers, CATALOG).items():
        (root / relative).parent.mkdir(parents=True, exist_ok=True)
        (root / relative).write_bytes(data)
    _git(root, "init", "-q", "-b", "main")
    _write(root, "backend/app/models.py", "x = 1\n")
    _write(root, "backend/app/features/billing/models.py", "x = 1\n")
    _commit(root)
    return root


def _verify(root: Path, layer: str) -> str:
    env = {**ENV, "PATH": str(root.parent / "bin")}
    (root.parent / "bin").mkdir(exist_ok=True)
    for tool in ("git",):
        if not (root.parent / "bin" / tool).exists():
            (root.parent / "bin" / tool).symlink_to(shutil.which(tool) or tool)
    runner = root / ".agents" / "skills" / "verify" / "scripts" / "verify_app.py"
    return subprocess.run(
        [sys.executable, str(runner), "--only", layer],
        cwd=root, env=env, capture_output=True, text=True, timeout=120, check=False,
    ).stdout  # fmt: skip


@POSIX_ONLY
def test_verify_judges_committed_work_that_was_not_pushed(generated: Path) -> None:
    assert re.search(r"SKIP.*guard_rules|guard_rules.*SKIP", _verify(generated, "guard_rules"))

    _commit(generated, new=BAD)
    report = _verify(generated, "guard_rules")

    assert "FAIL" in report and "new.tsx" in report


@POSIX_ONLY
def test_verify_does_not_pass_a_check_that_could_not_run(generated: Path) -> None:
    _write(generated, RULES.as_posix(), "{ not json")
    report = _verify(generated, "guard_rules")
    assert "FAIL" in report and "NOT done" in report


@POSIX_ONLY
@pytest.mark.parametrize("feature", ["billing", "brand_new"])
def test_verify_sees_new_tables_in_feature_folders(generated: Path, feature: str) -> None:
    assert "table=True" not in _verify(generated, "alembic_migrations")

    table = "class Invoice(SQLModel, table=True):\n    id: int\n"
    _write(generated, f"backend/app/features/{feature}/models.py", table)
    report = _verify(generated, "alembic_migrations")

    assert "table=True" in report and "NOT verified" in report


def test_deploy_looks_at_the_code_rules_and_at_feature_tables(generated: Path) -> None:
    text = (generated / ".agents/skills/deploy/SKILL.md").read_text(encoding="utf-8")
    assert "gh run list --workflow=code-rules.yml --commit" in text
    assert "backend/app/features/*/models.py" in text
    assert "branch protection" in text


def test_the_guide_names_the_code_rules(generated: Path) -> None:
    guide_map = next((generated / ".agents/skills/guide").rglob("*.json"))
    assert CODE_RULES in guide_map.read_text(encoding="utf-8")
