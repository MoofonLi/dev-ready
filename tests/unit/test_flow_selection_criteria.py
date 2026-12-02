"""Offline guard for plain-language Engineering Flow Selection Criteria (ADR-035, FR-68)."""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import replace

import pytest

from dev_ready.manifest import CatalogItem, load_default_manifest

_EXPECTED_CRITERIA_COUNT = 3
# Manifest field names a plain clause must not leak. `steps` is left out on
# purpose: "the steps" is everyday English.
_FIELD_NAMES = frozenset({"choose_when", "invocation", "chain", "roles"})
# Clause order: who decides the next step, what the flow suits, where it ends.
_SUITS_PREFIX = "Best "
_ENDS_PREFIX = "Ends "


def check_flow_selection_criteria(
    loop: CatalogItem, skill_ids: Iterable[str]
) -> None:
    """Assert that every criterion is plain prose with no ids or field names."""
    forbidden = frozenset(skill_ids) | _FIELD_NAMES
    for clause in loop.choose_when:
        assert "`" not in clause, f"flow {loop.id!r} criterion contains a backtick"
        for name in sorted(forbidden):
            assert not re.search(rf"(?<![\w-]){re.escape(name)}(?![\w-])", clause), (
                f"flow {loop.id!r} criterion names {name!r}"
            )
    if len(loop.choose_when) == _EXPECTED_CRITERIA_COUNT:
        _decides, suits, ends = loop.choose_when
        assert suits.startswith(_SUITS_PREFIX), (
            f"flow {loop.id!r} second criterion must say what the flow suits"
        )
        assert ends.startswith(_ENDS_PREFIX), (
            f"flow {loop.id!r} third criterion must say where its work ends"
        )


def check_flow_selection_criteria_counts(loops: Iterable[CatalogItem]) -> None:
    """Assert that every flow declares the fixed, comparable criteria count."""
    counts = {loop.id: len(loop.choose_when) for loop in loops}
    assert counts and set(counts.values()) == {_EXPECTED_CRITERIA_COUNT}, (
        "flows must each declare exactly "
        f"{_EXPECTED_CRITERIA_COUNT} criteria, got {counts!r}"
    )


def _shipped_skill_ids() -> frozenset[str]:
    catalog = load_default_manifest().components
    return frozenset(
        path.dest.rsplit("/", 1)[-1]
        for item in catalog["skills"]
        for path in item.paths
        if path.dest.startswith(".agents/skills/")
    ) | {"deploy"}


def _loop(*criteria: str) -> CatalogItem:
    return CatalogItem(
        id="test-flow",
        kind="development-loop",
        description="Test flow.",
        mode="builtin",
        license="MIT",
        steps=("test-step",),
        choose_when=criteria,
        invocation="user",
        chain=("test-step",),
    )


_PLAIN = (
    "You start every step yourself.",
    "Best when the idea is still fuzzy.",
    "Ends when the code is reviewed.",
)


def test_default_manifest_flows_satisfy_selection_criteria_invariants() -> None:
    loops = load_default_manifest().components.loops()
    assert loops
    for loop in loops:
        check_flow_selection_criteria(loop, _shipped_skill_ids())
    check_flow_selection_criteria_counts(loops)


def test_plain_criteria_pass() -> None:
    check_flow_selection_criteria(_loop(*_PLAIN), {"test-step"})


def test_criterion_rejects_a_backtick() -> None:
    with pytest.raises(AssertionError, match="contains a backtick"):
        check_flow_selection_criteria(
            _loop("Start each `test-step` yourself.", *_PLAIN[1:]), {"test-step"}
        )


def test_criterion_rejects_a_bare_skill_id() -> None:
    with pytest.raises(AssertionError, match="names 'grill-with-docs'"):
        check_flow_selection_criteria(
            _loop("Start with grill-with-docs.", *_PLAIN[1:]), {"grill-with-docs"}
        )


@pytest.mark.parametrize("field", sorted(_FIELD_NAMES))
def test_criterion_rejects_a_field_name(field: str) -> None:
    with pytest.raises(AssertionError, match=f"names '{field}'"):
        check_flow_selection_criteria(
            _loop(f"Uses its {field} declaration.", *_PLAIN[1:]), set()
        )


def test_criteria_must_follow_decides_suits_ends_order() -> None:
    with pytest.raises(AssertionError, match="where its work ends"):
        check_flow_selection_criteria(
            _loop(_PLAIN[0], _PLAIN[1], "Finishes when reviewed."), set()
        )


def test_flows_reject_different_criteria_counts() -> None:
    three_criteria = _loop(*_PLAIN)
    two_criteria = replace(
        three_criteria,
        id="other-flow",
        choose_when=_PLAIN[:2],
    )

    with pytest.raises(AssertionError, match="each declare exactly 3 criteria"):
        check_flow_selection_criteria_counts((three_criteria, two_criteria))
