"""Unit tests for dev_ready.manifest."""

import json
import re

import pytest

from dev_ready.errors import ManifestError
from dev_ready.manifest import (
    INFRASTRUCTURE_SKILL_NAMES,
    STACK_SKILL_NAMES,
    InstallRequirement,
    ComponentCatalog,
    load_default_manifest,
    load_manifest,
    parse_manifest,
)

VALID = {
    "manifest_version": 1,
    "default_set": {
        "development_loop": "sample-skill",
    },
    "upstream": {
        "base_template": {
            "repo": "fastapi/full-stack-fastapi-template",
            "ref": "master",
            "commit": "4cd0d9e51aebd1af6f82d91ad0df4c9e41f4dea2",
            "verified_at": "2026-07-04",
            "license": "MIT",
        }
    },
    "components": {
        "skills": {
            "items": [
                {
                    "id": "sample-skill",
                    "kind": "development-loop",
                    "steps": ["sample-step"],
                    "choose_when": [
                        "Use the declared `steps`.",
                        "Follow the declared `chain`.",
                        "Prefer its `invocation` model.",
                    ],
                    "invocation": "user",
                    "chain": ["sample-step"],
                    "roles": {"build": ["sample-step"]},
                    "description": "Sample skill for manifest parsing.",
                    "mode": "builtin",
                    "license": "MIT",
                    "paths": [
                        {
                            "src": "claude/skills/sample-skill",
                            "dest": ".agents/skills/sample-step",
                        }
                    ],
                },
                {
                    "id": "sample-addon",
                    "description": "Sample enhancement skill for manifest parsing.",
                    "mode": "builtin",
                    "license": "MIT",
                    "paths": [
                        {
                            "src": "claude/skills/sample-addon",
                            "dest": ".agents/skills/sample-addon",
                        }
                    ],
                },
            ]
        },
        "docs": {"items": []},
    },
    "overlay_version": "0.1.0",
}


def test_parse_valid_manifest() -> None:
    manifest = parse_manifest(json.dumps(VALID))
    assert manifest.manifest_version == 1
    assert manifest.overlay_version == "0.1.0"
    assert not hasattr(manifest, "categories")
    assert not hasattr(manifest, "agent_targets")
    pin = manifest.upstream["base_template"]
    assert pin.repo == "fastapi/full-stack-fastapi-template"
    assert pin.commit == "4cd0d9e51aebd1af6f82d91ad0df4c9e41f4dea2"
    assert pin.verified_at == "2026-07-04"
    assert pin.license == "MIT"
    assert len(manifest.components["skills"]) == 2
    skill = manifest.components["skills"][0]
    assert skill.id == "sample-skill"
    assert skill.mode == "builtin"
    assert skill.license == "MIT"
    assert skill.paths[0].src == "claude/skills/sample-skill"
    assert skill.paths[0].dest == ".agents/skills/sample-step"
    assert skill.choose_when == (
        "Use the declared `steps`.",
        "Follow the declared `chain`.",
        "Prefer its `invocation` model.",
    )
    assert skill.invocation == "user"
    assert skill.chain == ("sample-step",)
    assert skill.roles == {"build": ("sample-step",)}
    assert "mcp" not in manifest.components


def test_catalog_item_display_name_falls_back_to_its_id() -> None:
    data = json.loads(json.dumps(VALID))

    fallback = parse_manifest(json.dumps(data)).components["skills"][0]
    assert fallback.display_name == "sample-skill"

    data["components"]["skills"]["items"][0]["title"] = "Sample Skill"
    titled = parse_manifest(json.dumps(data)).components["skills"][0]
    assert titled.title == "Sample Skill"
    assert titled.display_name == "Sample Skill"


def test_announced_flow_is_partitioned_out_of_every_selectable_catalog_view() -> None:
    data = json.loads(json.dumps(VALID))
    data["components"]["skills"]["items"].append(
        {
            "id": "future-flow",
            "kind": "development-loop",
            "title": "Future Flow",
            "status": "coming-soon",
            "description": "An Engineering Flow that has been announced but not shipped.",
        }
    )

    catalog = parse_manifest(json.dumps(data)).components

    assert [(flow.id, flow.display_name, flow.status) for flow in catalog.announced_loops] == [
        ("future-flow", "Future Flow", "coming-soon")
    ]
    assert "future-flow" not in {item.id for item in catalog.all_items()}
    assert "future-flow" not in catalog.item_ids("skills")
    assert "future-flow" not in catalog.by_component({"future-flow"})["skills"]
    assert "future-flow" not in catalog.development_loop_ids


@pytest.mark.parametrize("status", [None, 42, "available-later"])
def test_announced_flow_status_has_exactly_one_legal_value(status: object) -> None:
    data = json.loads(json.dumps(VALID))
    data["components"]["skills"]["items"].append(
        {
            "id": "future-flow",
            "category": "dev",
            "status": status,
            "description": "A future Engineering Flow.",
        }
    )

    with pytest.raises(ManifestError, match="status.*coming-soon"):
        parse_manifest(json.dumps(data))


def test_announced_flow_cannot_declare_materialized_content() -> None:
    data = json.loads(json.dumps(VALID))
    data["components"]["skills"]["items"].append(
        {
            "id": "future-flow",
            "category": "dev",
            "status": "coming-soon",
            "description": "A future Engineering Flow.",
            "paths": [
                {
                    "src": "claude/skills/future-flow",
                    "dest": ".agents/skills/future-flow",
                }
            ],
        }
    )

    with pytest.raises(ManifestError, match="announced flow.*must not define.*paths"):
        parse_manifest(json.dumps(data))


def test_bundled_manifest_loads_four_selectable_flows_and_no_announcements() -> None:
    catalog = load_default_manifest().components

    assert [flow.id for flow in catalog.loops()] == [
        "mattpocock",
        "superpowers",
        "addyosmani",
        "pstack",
    ]
    assert catalog.loops()[0].display_name == "Matt Pocock's skills"
    assert catalog.loops()[1].display_name == "Superpowers"
    assert catalog.loops()[2].display_name == "Addy Osmani's Agent Skills"
    assert catalog.loops()[3].display_name == "Lauren Tan's pstack"
    assert catalog.loops()[0].convention == "flows/mattpocock/convention.md"
    assert not hasattr(catalog.loops()[0], "setup_contribution")
    assert catalog.loops()[1].convention == "flows/superpowers/convention.md"
    assert catalog.loops()[2].convention == "flows/addyosmani/convention.md"
    assert catalog.loops()[3].convention == "flows/pstack/convention.md"
    assert catalog.announced_loops == ()
    assert all(item.status is None for item in catalog.all_items())


def test_catalog_must_declare_a_development_loop() -> None:
    data = json.loads(json.dumps(VALID))
    del data["components"]["skills"]["items"][0]["kind"]
    del data["components"]["skills"]["items"][0]["steps"]
    del data["components"]["skills"]["items"][0]["choose_when"]
    del data["components"]["skills"]["items"][0]["invocation"]
    del data["components"]["skills"]["items"][0]["chain"]
    del data["components"]["skills"]["items"][0]["roles"]

    with pytest.raises(ManifestError, match="development loop"):
        parse_manifest(json.dumps(data))

    data["components"]["skills"]["items"][0]["kind"] = "development-loop"
    data["components"]["skills"]["items"][0]["steps"] = ["sample-step"]
    data["components"]["skills"]["items"][0]["choose_when"] = ["Use `steps`."]
    data["components"]["skills"]["items"][0]["invocation"] = "user"
    data["components"]["skills"]["items"][0]["chain"] = ["sample-step"]
    data["components"]["skills"]["items"][0]["roles"] = {
        "build": ["sample-step"]
    }
    assert parse_manifest(json.dumps(data)).components["skills"][0].id == "sample-skill"


def test_second_development_loop_is_valid_manifest_data() -> None:
    data = json.loads(json.dumps(VALID))
    alternate = json.loads(json.dumps(data["components"]["skills"]["items"][0]))
    alternate["id"] = "alternate-loop"
    alternate["steps"] = ["alternate-step"]
    alternate["chain"] = ["alternate-step"]
    alternate["roles"] = {"build": ["alternate-step"]}
    alternate["paths"][0]["dest"] = ".agents/skills/alternate-step"
    data["components"]["skills"]["items"].append(alternate)

    manifest = parse_manifest(json.dumps(data))

    assert manifest.components.development_loop_ids == (
        "sample-skill",
        "alternate-loop",
    )
    assert manifest.default_set.development_loop == "sample-skill"


def test_enhancement_mount_is_parsed_as_a_development_loop_role() -> None:
    data = json.loads(json.dumps(VALID))
    data["components"]["skills"]["items"][0]["roles"] = {"build": ["sample-step"]}
    data["components"]["skills"]["items"][1]["mount"] = "build"

    item = parse_manifest(json.dumps(data)).components["skills"][1]

    assert item.mount == "build"


@pytest.mark.parametrize("mount", [None, "", 42])
def test_declared_mount_must_be_a_non_empty_string(mount: object) -> None:
    data = json.loads(json.dumps(VALID))
    data["components"]["skills"]["items"][1]["mount"] = mount

    with pytest.raises(ManifestError, match="item 'sample-addon'.*mount.*non-empty string"):
        parse_manifest(json.dumps(data))


def test_mount_must_name_a_role_of_the_development_loop() -> None:
    data = json.loads(json.dumps(VALID))
    data["components"]["skills"]["items"][0]["roles"] = {"build": ["sample-step"]}
    data["components"]["skills"]["items"][1]["mount"] = "unknown-role"

    with pytest.raises(ManifestError, match="mount 'unknown-role'.*every development loop"):
        parse_manifest(json.dumps(data))


def test_mount_must_name_a_role_shared_by_every_development_loop() -> None:
    data = json.loads(json.dumps(VALID))
    data["components"]["skills"]["items"][0]["roles"] = {"build": ["sample-step"]}
    data["components"]["skills"]["items"][1]["mount"] = "build"
    alternate = json.loads(json.dumps(data["components"]["skills"]["items"][0]))
    alternate["id"] = "alternate-loop"
    alternate["steps"] = ["alternate-step"]
    alternate["paths"][0]["dest"] = ".agents/skills/alternate-step"
    alternate["chain"] = ["alternate-step"]
    alternate["roles"] = {"other-role": ["alternate-step"]}
    data["components"]["skills"]["items"].append(alternate)

    with pytest.raises(ManifestError, match="mount 'build'.*every development loop"):
        parse_manifest(json.dumps(data))


def test_development_loop_cannot_declare_a_mount() -> None:
    data = json.loads(json.dumps(VALID))
    data["components"]["skills"]["items"][0]["mount"] = "build"

    with pytest.raises(ManifestError, match="development loop 'sample-skill'.*mount"):
        parse_manifest(json.dumps(data))


def test_mounted_enhancement_must_declare_one_content_path() -> None:
    data = json.loads(json.dumps(VALID))
    data["components"]["skills"]["items"][0]["roles"] = {"build": ["sample-step"]}
    item = data["components"]["skills"]["items"][1]
    item["mount"] = "build"
    item["mode"] = "pinned-dependency"
    item["pin"] = "1.2.3"
    item.pop("paths")
    item["inject"] = {
        "kind": "npm-dev-dependency",
        "target": "frontend/package.json",
        "package": "sample-package",
        "scripts": {"doctor": "sample-package"},
    }

    with pytest.raises(ManifestError, match="item 'sample-addon'.*mount.*at least one path"):
        parse_manifest(json.dumps(data))


def test_mounted_enhancement_cannot_declare_two_skills() -> None:
    data = json.loads(json.dumps(VALID))
    data["components"]["skills"]["items"][0]["roles"] = {"build": ["sample-step"]}
    item = data["components"]["skills"]["items"][1]
    item["mount"] = "build"
    item["paths"].append(
        {"src": "claude/skills/other", "dest": ".agents/skills/other"}
    )

    with pytest.raises(ManifestError, match="item 'sample-addon'.*mount.*at most one skill"):
        parse_manifest(json.dumps(data))


def test_mounted_enhancement_may_ship_configuration_after_its_skill() -> None:
    data = json.loads(json.dumps(VALID))
    data["components"]["skills"]["items"][0]["roles"] = {"build": ["sample-step"]}
    item = data["components"]["skills"]["items"][1]
    item["mount"] = "build"
    item["paths"].append({"src": "tools/sample/config.json", "dest": "frontend/config.json"})

    parsed = parse_manifest(json.dumps(data))

    addon = next(i for i in parsed.components["skills"] if i.id == "sample-addon")
    assert [path.dest for path in addon.paths][1] == "frontend/config.json"


def test_a_mounted_skill_must_come_first() -> None:
    data = json.loads(json.dumps(VALID))
    data["components"]["skills"]["items"][0]["roles"] = {"build": ["sample-step"]}
    item = data["components"]["skills"]["items"][1]
    item["mount"] = "build"
    item["paths"].insert(0, {"src": "tools/sample/config.json", "dest": "frontend/config.json"})

    with pytest.raises(ManifestError, match="item 'sample-addon'.*mount.*listed first"):
        parse_manifest(json.dumps(data))


@pytest.mark.parametrize(
    "retired_id",
    ["spec-loop", "tdd", "diagnosing-bugs", "code-review", "setup-all"],
)
def test_retired_loop_catalog_ids_cannot_be_declared(retired_id: str) -> None:
    data = json.loads(json.dumps(VALID))
    _add_required_skill(data, item_id=retired_id)

    with pytest.raises(ManifestError, match=f"retired.*{retired_id}"):
        parse_manifest(json.dumps(data))

    data["components"]["skills"]["items"][-1]["id"] = "new-enhancement"
    assert parse_manifest(json.dumps(data)).components["skills"][-1].id == "new-enhancement"


def test_catalog_item_cannot_duplicate_a_development_loop_step() -> None:
    data = json.loads(json.dumps(VALID))
    data["components"]["skills"]["items"][0]["steps"] = ["unit-test"]
    data["components"]["skills"]["items"][0]["paths"][0]["dest"] = ".agents/skills/unit-test"
    data["components"]["skills"]["items"][0]["chain"] = ["unit-test"]
    data["components"]["skills"]["items"][0]["roles"] = {"build": ["unit-test"]}
    _add_required_skill(data, item_id="unit-test")

    with pytest.raises(ManifestError, match="duplicates development loop step 'unit-test'"):
        parse_manifest(json.dumps(data))

    data["components"]["skills"]["items"][-1]["id"] = "new-enhancement"
    assert parse_manifest(json.dumps(data)).components["skills"][-1].id == "new-enhancement"


def test_default_set_declares_the_default_flow() -> None:
    data = json.loads(json.dumps(VALID))

    default_set = parse_manifest(json.dumps(data)).default_set

    assert default_set.development_loop == "sample-skill"


def test_default_manifest_omits_agent_targets_and_prunes_upstream_claude_skills() -> None:
    manifest = load_default_manifest()

    assert not hasattr(manifest, "agent_targets")
    assert not hasattr(manifest.components, "agent_targets")
    assert not hasattr(manifest, "standard_compliant_agents")
    assert not hasattr(manifest.components, "standard_compliant_agents")
    assert "vercel-labs/skills" not in {entry.repo for entry in manifest.vendored}
    assert {
        ".claude/skills",
        ".claude/skills/**",
    } <= set(manifest.upstream["base_template"].prune)


def test_default_manifest_declares_flat_enhancement_ids_without_token_optimize() -> None:
    manifest = load_default_manifest()
    items = {
        item.id: item
        for component_items in manifest.components.values()
        for item in component_items
    }

    assert not hasattr(manifest, "categories")
    assert {
        "security-audit",
        "react-doctor",
        "frontend-design",
        "caveman",
        "i-have-adhd",
        "graphify",
    }.issubset(items)
    assert {"code-memory", "headroom", "webapp-testing"}.isdisjoint(items)
    assert all(
        items[item_id].mount is None and items[item_id].mode == "vendor"
        for item_id in ("caveman", "i-have-adhd", "graphify")
    )
    assert "mcp" not in manifest.components


def test_default_manifest_mounts_every_design_reference_and_keeps_skill_mounts() -> None:
    catalog = load_default_manifest().components
    skill_mounts = {
        item.id: item.mount for item in catalog["skills"] if item.mount is not None
    }
    docs_mounts = {item.id: item.mount for item in catalog["docs"]}

    assert skill_mounts == {
        "frontend-design": "build",
        "motion-ui": "build",
        "react-doctor": "review",
        "security-audit": "review",
        "knip": "review",
        "ast-grep": "review",
    }
    assert len(docs_mounts) == 74
    assert set(docs_mounts.values()) == {"build"}


@pytest.mark.parametrize("reserved", INFRASTRUCTURE_SKILL_NAMES)
def test_catalog_item_id_cannot_reuse_an_infrastructure_skill_name(reserved: str) -> None:
    """ADR-038: `deploy`, `verify`, and the Stack Skills ship unconditionally."""
    data = json.loads(json.dumps(VALID))
    _add_required_skill(data, item_id=reserved)

    with pytest.raises(
        ManifestError,
        match=f"reuses unconditional infrastructure skill name '{reserved}'",
    ):
        parse_manifest(json.dumps(data))


@pytest.mark.parametrize("reserved", INFRASTRUCTURE_SKILL_NAMES)
def test_development_loop_step_cannot_reuse_an_infrastructure_skill_name(
    reserved: str,
) -> None:
    data = json.loads(json.dumps(VALID))
    loop = data["components"]["skills"]["items"][0]
    loop["steps"] = [reserved]
    loop["paths"][0]["dest"] = f".agents/skills/{reserved}"
    loop["chain"] = [reserved]
    loop["roles"] = {"build": [reserved]}

    with pytest.raises(
        ManifestError,
        match=f"item 'sample-skill' reuses unconditional infrastructure skill name '{reserved}'",
    ):
        parse_manifest(json.dumps(data))


def test_infrastructure_skill_names_match_the_shipped_infrastructure_paths() -> None:
    from dev_ready.overlay.infrastructure import infrastructure_skill_paths

    assert tuple(dest.name for _src, dest in infrastructure_skill_paths()) == (
        INFRASTRUCTURE_SKILL_NAMES
    )
    assert STACK_SKILL_NAMES == (
        "fastapi",
        "sqlmodel",
        "shadcn",
        "router-core",
        "react-router",
        "router-query",
    )


def test_default_manifest_offers_no_stack_skill_as_a_catalog_item() -> None:
    """Stack Skills are Overlay Infrastructure, never a `--with` Catalog Item."""
    catalog = load_default_manifest().components
    ids = {item.id for component in catalog.values() for item in component}
    steps = {step for item in catalog["skills"] for step in item.steps}
    assert not (ids | steps) & set(INFRASTRUCTURE_SKILL_NAMES)


def _add_required_skill(
    data: dict[str, object],
    *,
    item_id: str,
    requires: list[str] | None = None,
) -> None:
    components = data["components"]
    assert isinstance(components, dict)
    skills = components["skills"]
    assert isinstance(skills, dict)
    items = skills["items"]
    assert isinstance(items, list)
    item: dict[str, object] = {
        "id": item_id,
        "description": f"{item_id} skill",
        "mode": "builtin",
        "license": "MIT",
        "paths": [{"src": f"claude/skills/{item_id}", "dest": f".claude/skills/{item_id}"}],
    }
    if requires is not None:
        item["requires"] = requires
    items.append(item)


def test_catalog_item_requirements_are_parsed_in_manifest_order() -> None:
    data = json.loads(json.dumps(VALID))
    _add_required_skill(data, item_id="unit-test")
    _add_required_skill(data, item_id="bundle", requires=["unit-test", "sample-addon"])

    manifest = parse_manifest(json.dumps(data))

    assert manifest.components["skills"][-1].requires == ("unit-test", "sample-addon")


@pytest.mark.parametrize(
    ("requires", "match"),
    [
        (["missing"], "unknown item"),
        (["bundle"], "cannot require itself"),
    ],
)
def test_catalog_item_requirements_reject_invalid_references(
    requires: list[str], match: str
) -> None:
    data = json.loads(json.dumps(VALID))
    _add_required_skill(data, item_id="bundle", requires=requires)

    with pytest.raises(ManifestError, match=match):
        parse_manifest(json.dumps(data))


def _add_doc(
    data: dict[str, object], *, item_id: str, requires: list[str] | None = None
) -> None:
    item: dict[str, object] = {
        "id": item_id,
        "description": f"{item_id} doc",
        "mode": "builtin",
        "license": "MIT",
        "paths": [{"src": f"docs/{item_id}.md", "dest": f"docs/{item_id}.md"}],
    }
    if requires is not None:
        item["requires"] = requires
    data["components"]["docs"]["items"].append(item)


def test_catalog_item_requirements_span_components() -> None:
    data = json.loads(json.dumps(VALID))
    _add_doc(data, item_id="sample-doc", requires=["sample-addon"])
    _add_required_skill(data, item_id="bundle", requires=["sample-doc"])

    manifest = parse_manifest(json.dumps(data))

    assert manifest.components["docs"][-1].requires == ("sample-addon",)
    assert manifest.components["skills"][-1].requires == ("sample-doc",)


def test_catalog_item_requirements_reject_cycles_across_components() -> None:
    data = json.loads(json.dumps(VALID))
    _add_doc(data, item_id="sample-doc", requires=["bundle"])
    _add_required_skill(data, item_id="bundle", requires=["sample-doc"])

    with pytest.raises(ManifestError, match="dependency cycle.*sample-doc.*bundle"):
        parse_manifest(json.dumps(data))


@pytest.mark.parametrize("component", ["skills", "docs"])
def test_catalog_item_requirements_reject_development_loop_targets(component: str) -> None:
    data = json.loads(json.dumps(VALID))
    if component == "skills":
        _add_required_skill(data, item_id="bundle", requires=["sample-skill"])
    else:
        _add_doc(data, item_id="bundle", requires=["sample-skill"])

    with pytest.raises(ManifestError, match="development loop"):
        parse_manifest(json.dumps(data))


def test_catalog_item_requirements_reject_unknown_ids_from_docs() -> None:
    data = json.loads(json.dumps(VALID))
    _add_doc(data, item_id="sample-doc", requires=["missing"])

    with pytest.raises(ManifestError, match="unknown item"):
        parse_manifest(json.dumps(data))


def test_every_default_design_reference_requires_frontend_design() -> None:
    catalog = load_default_manifest().components
    for item in catalog["docs"]:
        assert item.id.startswith("design-")
        assert item.requires == ("frontend-design",), item.id


def test_catalog_item_requirements_reject_cycles() -> None:
    data = json.loads(json.dumps(VALID))
    _add_required_skill(data, item_id="grill", requires=["bundle"])
    _add_required_skill(data, item_id="bundle", requires=["grill"])

    with pytest.raises(ManifestError, match="dependency cycle.*grill.*bundle"):
        parse_manifest(json.dumps(data))


def test_default_manifest_contains_complete_spec_loop_bundle() -> None:
    manifest = load_default_manifest()
    skills = {item.id: item for item in manifest.components["skills"]}

    assert len(skills) == 14
    assert {"caveman", "i-have-adhd", "graphify"}.issubset(skills)
    assert "project-orientation" not in skills
    assert {"tdd", "diagnosing-bugs", "code-review", "setup-all"}.isdisjoint(skills)
    assert skills["mattpocock"].vendored_repo == "mattpocock/skills"
    assert {path.dest for path in skills["mattpocock"].paths} == {
        ".agents/skills/tdd",
        ".agents/skills/diagnosing-bugs",
        ".agents/skills/code-review",
        ".agents/skills/grill-with-docs",
        ".agents/skills/grilling",
        ".agents/skills/domain-modeling",
        ".agents/skills/to-spec",
        ".agents/skills/to-tickets",
        ".agents/skills/implement",
        ".agents/skills/improve-codebase-architecture",
        ".agents/skills/codebase-design",
        ".agents/skills/setup-matt-pocock-skills",
        ".agents/skills/wayfinder",
        ".agents/skills/research",
        ".agents/skills/prototype",
        ".agents/skills/wizard",
        ".agents/skills/implement-spec",
        ".agents/skills/handoff",
        ".agents/skills/wait-what",
        "docs/agents",
    }
    assert len(skills["mattpocock"].steps) == 19
    assert "wait-what" not in {
        step for entry in skills["mattpocock"].chain for step in ([entry] if isinstance(entry, str) else entry)
    }

    mattpocock = next(pin for pin in manifest.vendored if pin.repo == "mattpocock/skills")
    assert re.fullmatch(r"[0-9a-f]{40}", mattpocock.commit)
    assert mattpocock.executable == ()
    assert {path.src for path in mattpocock.paths} >= {
        "skills/engineering/grill-with-docs",
        "skills/productivity/grilling",
        "skills/engineering/domain-modeling",
        "skills/engineering/to-spec",
        "skills/engineering/to-tickets",
        "skills/engineering/implement",
        "skills/engineering/improve-codebase-architecture",
        "skills/engineering/codebase-design",
        "skills/engineering/wayfinder",
        "skills/engineering/research",
        "skills/engineering/prototype",
        "skills/engineering/wizard",
        "skills/engineering/implement-spec",
        "skills/productivity/handoff",
    }


def test_setup_skill_is_owned_by_the_mandatory_development_loop() -> None:
    manifest = load_default_manifest()
    loop = next(item for item in manifest.components["skills"] if item.id == "mattpocock")

    assert "setup-all" not in manifest.components.item_ids("skills")
    assert "setup-matt-pocock-skills" in loop.steps
    assert ".agents/skills/setup-matt-pocock-skills" in {
        path.dest for path in loop.paths
    }



def test_verified_at_may_be_null() -> None:
    data = json.loads(json.dumps(VALID))
    data["upstream"]["base_template"]["verified_at"] = None
    pin = parse_manifest(json.dumps(data)).upstream["base_template"]
    assert pin.verified_at is None


def test_load_manifest_from_path(tmp_path) -> None:
    path = tmp_path / "manifest.json"
    path.write_text(json.dumps(VALID), encoding="utf-8")
    manifest = load_manifest(path)
    assert "base_template" in manifest.upstream


def test_load_manifest_missing_file(tmp_path) -> None:
    with pytest.raises(ManifestError, match="cannot read manifest"):
        load_manifest(tmp_path / "nope.json")


def test_invalid_json() -> None:
    with pytest.raises(ManifestError, match="not valid JSON"):
        parse_manifest("{not json")


def test_top_level_must_be_object() -> None:
    with pytest.raises(ManifestError, match="top level"):
        parse_manifest("[1, 2]")


def test_unsupported_version() -> None:
    data = json.loads(json.dumps(VALID))
    data["manifest_version"] = 99
    with pytest.raises(ManifestError, match="unsupported manifest_version"):
        parse_manifest(json.dumps(data))


@pytest.mark.parametrize("field", ["repo", "ref", "commit", "license"])
def test_missing_pin_field(field: str) -> None:
    data = json.loads(json.dumps(VALID))
    del data["upstream"]["base_template"][field]
    with pytest.raises(ManifestError, match=f"field '{field}'"):
        parse_manifest(json.dumps(data))


@pytest.mark.parametrize(
    "commit",
    [
        "abc123",  # too short
        "4CD0D9E51AEBD1AF6F82D91AD0DF4C9E41F4DEA2",  # uppercase
        "master",  # a ref, not a sha
        "4cd0d9e51aebd1af6f82d91ad0df4c9e41f4dea2x",  # too long
    ],
)
def test_commit_must_be_full_lowercase_sha(commit: str) -> None:
    data = json.loads(json.dumps(VALID))
    data["upstream"]["base_template"]["commit"] = commit
    with pytest.raises(ManifestError, match="40-character lowercase"):
        parse_manifest(json.dumps(data))


def test_repo_must_be_owner_slash_name() -> None:
    data = json.loads(json.dumps(VALID))
    data["upstream"]["base_template"]["repo"] = "https://github.com/x/y"
    with pytest.raises(ManifestError, match="owner/name"):
        parse_manifest(json.dumps(data))


@pytest.mark.parametrize(
    "bad_repo",
    [
        "..x/y",  # owner segment starting with '.' (traversal-shaped)
        "x/..y",  # name segment starting with '.'
        ".hidden/y",  # leading dot owner
        "-x/y",  # owner cannot start with a hyphen
        "x/-y",  # name cannot start with a hyphen
        "owner//name",  # empty segment
        "owner/name/extra",  # more than one path segment
    ],
)
def test_repo_rejects_traversal_shaped_values(bad_repo: str) -> None:
    # The URL fetch builds is https://github.com/<repo>.git; each side must
    # start with an alphanumeric so no segment can begin with '.' or '-'.
    data = json.loads(json.dumps(VALID))
    data["upstream"]["base_template"]["repo"] = bad_repo
    with pytest.raises(ManifestError, match="owner/name"):
        parse_manifest(json.dumps(data))


def test_repo_accepts_dots_and_underscores_in_name() -> None:
    # GitHub repo names may contain '.' and '_' (just not as the first char).
    data = json.loads(json.dumps(VALID))
    data["upstream"]["base_template"]["repo"] = "octo-org/my_repo.name"
    assert parse_manifest(json.dumps(data)).upstream["base_template"].repo == "octo-org/my_repo.name"


def test_empty_upstream_rejected() -> None:
    data = json.loads(json.dumps(VALID))
    data["upstream"] = {}
    with pytest.raises(ManifestError, match="non-empty"):
        parse_manifest(json.dumps(data))


def test_exclude_defaults_to_empty_tuple() -> None:
    manifest = parse_manifest(json.dumps(VALID))
    assert manifest.upstream["base_template"].exclude == ()


def test_exclude_parsed_as_tuple_of_patterns() -> None:
    data = json.loads(json.dumps(VALID))
    data["upstream"]["base_template"]["exclude"] = [".agents/skills/fastapi", "docs/junk.md"]
    pin = parse_manifest(json.dumps(data)).upstream["base_template"]
    assert pin.exclude == (".agents/skills/fastapi", "docs/junk.md")


def test_exclude_must_be_a_list() -> None:
    data = json.loads(json.dumps(VALID))
    data["upstream"]["base_template"]["exclude"] = ".agents"
    with pytest.raises(ManifestError, match="must be a list"):
        parse_manifest(json.dumps(data))


@pytest.mark.parametrize("bad_entry", ["", 42, None])
def test_exclude_entries_must_be_non_empty_strings(bad_entry: object) -> None:
    data = json.loads(json.dumps(VALID))
    data["upstream"]["base_template"]["exclude"] = [bad_entry]
    with pytest.raises(ManifestError, match="non-empty strings"):
        parse_manifest(json.dumps(data))


@pytest.mark.parametrize("bad_entry", ["//etc/passwd", "\\windows", "../outside", "a/../b"])
def test_exclude_entries_must_be_relative_without_traversal(bad_entry: str) -> None:
    data = json.loads(json.dumps(VALID))
    data["upstream"]["base_template"]["exclude"] = [bad_entry]
    with pytest.raises(ManifestError, match="relative"):
        parse_manifest(json.dumps(data))


def test_prune_defaults_to_empty_tuple() -> None:
    manifest = parse_manifest(json.dumps(VALID))
    assert manifest.upstream["base_template"].prune == ()


def test_prune_parsed_as_tuple_of_patterns() -> None:
    data = json.loads(json.dumps(VALID))
    data["upstream"]["base_template"]["prune"] = ["docs/junk.md"]
    pin = parse_manifest(json.dumps(data)).upstream["base_template"]
    assert pin.prune == ("docs/junk.md",)


def test_prune_must_be_a_list() -> None:
    data = json.loads(json.dumps(VALID))
    data["upstream"]["base_template"]["prune"] = ".agents"
    with pytest.raises(ManifestError, match="must be a list"):
        parse_manifest(json.dumps(data))


@pytest.mark.parametrize("bad_entry", ["", 42, None])
def test_prune_entries_must_be_non_empty_strings(bad_entry: object) -> None:
    data = json.loads(json.dumps(VALID))
    data["upstream"]["base_template"]["prune"] = [bad_entry]
    with pytest.raises(ManifestError, match="non-empty strings"):
        parse_manifest(json.dumps(data))


@pytest.mark.parametrize("bad_entry", ["//etc/passwd", "\\windows", "../outside", "a/../b"])
def test_prune_entries_must_be_relative_without_traversal(bad_entry: str) -> None:
    data = json.loads(json.dumps(VALID))
    data["upstream"]["base_template"]["prune"] = [bad_entry]
    with pytest.raises(ManifestError, match="relative"):
        parse_manifest(json.dumps(data))


@pytest.mark.parametrize("field", ["exclude", "prune"])
def test_path_list_accepts_single_leading_slash_root_anchor(field: str) -> None:
    data = json.loads(json.dumps(VALID))
    data["upstream"]["base_template"][field] = ["/README.md"]
    pin = parse_manifest(json.dumps(data)).upstream["base_template"]
    assert getattr(pin, field) == ("/README.md",)  # stored verbatim, anchor kept


def test_bundled_manifest_is_valid() -> None:
    manifest = load_default_manifest()
    assert "base_template" in manifest.upstream
    pin = manifest.upstream["base_template"]
    # Shape only: automated upstream bumps must pass unit tests (FR-87.2).
    assert re.fullmatch(r"[0-9a-f]{40}", pin.commit)
    assert pin.ref
    assert pin.exclude != ()
    assert pin.prune != ()
    assert ".github/workflows/test-backend.yml" not in pin.prune


@pytest.mark.parametrize(
    "workflow",
    [".github/workflows/deploy.yml", ".github/workflows/deploy-docker-compose.yml"],
)
def test_deployment_workflows_are_not_pruned(workflow: str) -> None:
    """Upstream wrote both deployment workflows for downstream users."""
    pin = load_default_manifest().upstream["base_template"]
    assert workflow not in pin.prune
    assert workflow not in pin.exclude


def test_root_ignore_file_is_not_pruned() -> None:
    """The generator adds `.env` to upstream's own root .gitignore."""
    pin = load_default_manifest().upstream["base_template"]
    assert "/.gitignore" not in pin.prune
    assert ".gitignore" not in pin.prune


def test_repository_maintenance_workflows_stay_pruned() -> None:
    pin = load_default_manifest().upstream["base_template"]
    assert {
        ".github/workflows/add-to-project.yml",
        ".github/workflows/bump-pre-commit-hooks.yml",
        ".github/workflows/create-draft-release.yml",
        ".github/workflows/detect-conflicts.yml",
        ".github/workflows/guard-dependencies.yml",
        ".github/workflows/issue-manager.yml",
        ".github/workflows/prepare-release.yml",
        ".github/workflows/smokeshow.yml",
        ".github/workflows/zizmor.yml",
        ".github/latest-changes.yml",
        ".github/pr-submit.yml",
        "scripts/add_latest_release_date.py",
        "scripts/prepare_release.py",
        "hooks/**",
    } <= set(pin.prune)


def test_missing_components_rejected() -> None:
    data = json.loads(json.dumps(VALID))
    del data["components"]
    with pytest.raises(ManifestError, match="'components' must be an object"):
        parse_manifest(json.dumps(data))


def test_unknown_component_key_rejected() -> None:
    data = json.loads(json.dumps(VALID))
    data["components"]["unknown"] = {"items": []}
    with pytest.raises(ManifestError, match="unknown component key"):
        parse_manifest(json.dumps(data))


def test_missing_required_component_rejected() -> None:
    data = json.loads(json.dumps(VALID))
    del data["components"]["docs"]
    with pytest.raises(ManifestError, match="missing required component"):
        parse_manifest(json.dumps(data))


@pytest.mark.parametrize("bad_id", ["UPPERCASE", "-leading", "has,comma", "has space", ""])
def test_bad_item_id_rejected(bad_id: str) -> None:
    data = json.loads(json.dumps(VALID))
    data["components"]["skills"]["items"][0]["id"] = bad_id
    with pytest.raises(ManifestError, match="must match pattern"):
        parse_manifest(json.dumps(data))


def test_duplicate_item_id_rejected() -> None:
    data = json.loads(json.dumps(VALID))
    item = data["components"]["skills"]["items"][0]
    data["components"]["skills"]["items"].append(item)
    with pytest.raises(ManifestError, match="duplicate item id"):
        parse_manifest(json.dumps(data))


def test_empty_description_rejected() -> None:
    data = json.loads(json.dumps(VALID))
    data["components"]["skills"]["items"][0]["description"] = ""
    with pytest.raises(ManifestError, match="description"):
        parse_manifest(json.dumps(data))


def test_invalid_mode_rejected() -> None:
    data = json.loads(json.dumps(VALID))
    data["components"]["skills"]["items"][0]["mode"] = "unknown-mode"
    with pytest.raises(ManifestError, match="mode"):
        parse_manifest(json.dumps(data))


def test_empty_license_rejected() -> None:
    data = json.loads(json.dumps(VALID))
    data["components"]["skills"]["items"][0]["license"] = ""
    with pytest.raises(ManifestError, match="license"):
        parse_manifest(json.dumps(data))


def test_empty_paths_rejected() -> None:
    data = json.loads(json.dumps(VALID))
    data["components"]["skills"]["items"][0]["paths"] = []
    with pytest.raises(ManifestError, match="paths"):
        parse_manifest(json.dumps(data))


@pytest.mark.parametrize("bad_path", ["/abs/path", "\\win\\path", "with\\backslash", "../outside", "a/../b", ""])
def test_invalid_item_path_rejected(bad_path: str) -> None:
    data = json.loads(json.dumps(VALID))
    data["components"]["skills"]["items"][0]["paths"][0]["src"] = bad_path
    with pytest.raises(ManifestError, match=r"relative path|non-empty string"):
        parse_manifest(json.dumps(data))


def test_valid_pinned_dependency_npm_dev_dependency() -> None:
    data = json.loads(json.dumps(VALID))
    data["components"]["skills"]["items"].append({
        "id": "react-doctor",
        "description": "React doctor skill",
        "mode": "pinned-dependency",
        "license": "MIT",
        "pin": "0.8.1",
        "paths": [{"src": "claude/skills/react-doctor", "dest": ".agents/skills/react-doctor"}],
        "inject": {
            "kind": "npm-dev-dependency",
            "target": "frontend/package.json",
            "package": "react-doctor",
            "scripts": {"doctor": "react-doctor"},
        },
    })
    manifest = parse_manifest(json.dumps(data))
    item = manifest.components["skills"][2]
    assert item.id == "react-doctor"
    assert item.pin == "0.8.1"
    assert item.effect is not None
    assert item.effect.target == "frontend/package.json"


@pytest.mark.parametrize("bad_pin", ["", "latest", "^1.2.3", "1.2", "1.2.3 "])
def test_malformed_pin_rejected(bad_pin: str) -> None:
    data = json.loads(json.dumps(VALID))
    data["components"]["skills"]["items"].append({
        "id": "react-doctor",
        "description": "React doctor skill",
        "mode": "pinned-dependency",
        "license": "MIT",
        "pin": bad_pin,
        "inject": {
            "kind": "npm-dev-dependency",
            "target": "frontend/package.json",
            "package": "react-doctor",
            "scripts": {"doctor": "react-doctor"},
        },
    })
    with pytest.raises(ManifestError, match="pin"):
        parse_manifest(json.dumps(data))


def test_pinned_dependency_without_pin_rejected() -> None:
    data = json.loads(json.dumps(VALID))
    data["components"]["skills"]["items"].append({
        "id": "react-doctor",
        "description": "React doctor skill",
        "mode": "pinned-dependency",
        "license": "MIT",
        "inject": {
            "kind": "npm-dev-dependency",
            "target": "frontend/package.json",
            "package": "react-doctor",
            "scripts": {"doctor": "react-doctor"},
        },
    })
    with pytest.raises(ManifestError, match="pin"):
        parse_manifest(json.dumps(data))


def test_pin_on_builtin_item_rejected() -> None:
    data = json.loads(json.dumps(VALID))
    data["components"]["skills"]["items"][0]["pin"] = "1.0.0"
    with pytest.raises(ManifestError, match="is only allowed for pinned-dependency"):
        parse_manifest(json.dumps(data))


def test_inject_on_builtin_item_rejected() -> None:
    data = json.loads(json.dumps(VALID))
    data["components"]["skills"]["items"][0]["inject"] = {
        "kind": "npm-dev-dependency",
        "target": "frontend/package.json",
        "package": "foo",
        "scripts": {"foo": "foo"},
    }
    with pytest.raises(ManifestError, match="inject.*only allowed for pinned-dependency"):
        parse_manifest(json.dumps(data))


def test_unknown_inject_kind_rejected() -> None:
    data = json.loads(json.dumps(VALID))
    data["components"]["skills"]["items"].append({
        "id": "react-doctor",
        "description": "React doctor skill",
        "mode": "pinned-dependency",
        "license": "MIT",
        "pin": "0.8.1",
        "inject": {
            "kind": "unknown-kind",
            "target": "frontend/package.json",
            "package": "pkg",
        },
    })
    with pytest.raises(ManifestError, match="inject field 'kind'"):
        parse_manifest(json.dumps(data))


def test_mcp_server_inject_kind_rejected() -> None:
    data = json.loads(json.dumps(VALID))
    data["components"]["skills"]["items"].append({
        "id": "code-memory",
        "description": "Codebase memory server",
        "mode": "pinned-dependency",
        "license": "MIT",
        "pin": "0.9.0",
        "inject": {
            "kind": "mcp-server",
            "target": ".mcp.json",
            "server_name": "codebase-memory",
            "command": "uvx",
            "package": "codebase-memory-mcp",
        },
    })
    with pytest.raises(ManifestError, match="inject field 'kind'"):
        parse_manifest(json.dumps(data))


def test_npm_dev_dependency_missing_scripts_rejected() -> None:
    data = json.loads(json.dumps(VALID))
    data["components"]["skills"]["items"].append({
        "id": "react-doctor",
        "description": "React doctor skill",
        "mode": "pinned-dependency",
        "license": "MIT",
        "pin": "0.8.1",
        "paths": [{"src": "claude/skills/react-doctor", "dest": ".agents/skills/react-doctor"}],
        "inject": {
            "kind": "npm-dev-dependency",
            "target": "frontend/package.json",
            "package": "react-doctor",
        },
    })
    with pytest.raises(ManifestError, match="scripts"):
        parse_manifest(json.dumps(data))


def test_inject_target_traversal_rejected() -> None:
    data = json.loads(json.dumps(VALID))
    data["components"]["skills"]["items"].append({
        "id": "react-doctor",
        "description": "React doctor skill",
        "mode": "pinned-dependency",
        "license": "MIT",
        "pin": "0.8.1",
        "inject": {
            "kind": "npm-dev-dependency",
            "target": "../outside.json",
            "package": "react-doctor",
            "scripts": {"doctor": "react-doctor"},
        },
    })
    with pytest.raises(ManifestError, match="target"):
        parse_manifest(json.dumps(data))


def test_item_with_neither_paths_nor_inject_rejected() -> None:
    data = json.loads(json.dumps(VALID))
    data["components"]["skills"]["items"].append({
        "id": "empty-item",
        "description": "Empty item",
        "mode": "pinned-dependency",
        "license": "MIT",
        "pin": "1.0.0",
    })
    with pytest.raises(ManifestError, match="must define paths, inject, or both"):
        parse_manifest(json.dumps(data))


def test_default_catalog_excludes_mcp_and_token_optimize_and_loads_design_references() -> None:
    manifest = load_default_manifest()
    assert "mcp" not in manifest.components
    docs_items = {item.id: item for item in manifest.components["docs"]}
    assert len(docs_items) == 74
    assert all(re.fullmatch(r"[a-z0-9][a-z0-9-]*", item_id) for item_id in docs_items)
    assert docs_items["design-stripe"].paths[0].dest == "docs/design-stripe.md"
    assert docs_items["design-linear"].paths[0].dest == "docs/design-linear.md"
    assert docs_items["design-xai"].title == "xAI"
    skills_items = {item.id: item for item in manifest.components["skills"]}
    assert {"code-memory", "headroom"}.isdisjoint(skills_items)
    assert "react-doctor" in skills_items
    assert skills_items["react-doctor"].pin == "0.8.1"
    assert skills_items["react-doctor"].effect is not None
    assert skills_items["react-doctor"].effect.target == "frontend/package.json"


VALID_VENDORED_ENTRY = {
    "repo": "cloudflare/security-audit-skill",
    "commit": "a" * 40,
    "license": "MIT",
    "paths": [
        {
            "src": "SKILL.md",
            "dest": "templates/claude/skills/security-audit/SKILL.md",
        }
    ],
}


def test_parse_manifest_with_empty_vendored_list() -> None:
    data = json.loads(json.dumps(VALID))
    data["vendored"] = []
    manifest = parse_manifest(json.dumps(data))
    assert manifest.vendored == ()


def test_parse_manifest_with_absent_vendored_key() -> None:
    data = json.loads(json.dumps(VALID))
    data.pop("vendored", None)
    manifest = parse_manifest(json.dumps(data))
    assert manifest.vendored == ()


def test_parse_manifest_with_valid_vendored_entry() -> None:
    data = json.loads(json.dumps(VALID))
    data["vendored"] = [VALID_VENDORED_ENTRY]
    manifest = parse_manifest(json.dumps(data))
    assert len(manifest.vendored) == 1
    v = manifest.vendored[0]
    assert v.repo == "cloudflare/security-audit-skill"
    assert v.commit == "a" * 40
    assert v.license == "MIT"
    assert len(v.paths) == 1
    assert v.paths[0].src == "SKILL.md"
    assert v.paths[0].dest == "templates/claude/skills/security-audit/SKILL.md"


def test_vendored_39hex_commit_rejected() -> None:
    data = json.loads(json.dumps(VALID))
    bad_entry = json.loads(json.dumps(VALID_VENDORED_ENTRY))
    bad_entry["commit"] = "a" * 39
    data["vendored"] = [bad_entry]
    with pytest.raises(ManifestError, match="commit"):
        parse_manifest(json.dumps(data))


def test_vendored_uppercase_commit_rejected() -> None:
    data = json.loads(json.dumps(VALID))
    bad_entry = json.loads(json.dumps(VALID_VENDORED_ENTRY))
    bad_entry["commit"] = "A" * 40
    data["vendored"] = [bad_entry]
    with pytest.raises(ManifestError, match="commit"):
        parse_manifest(json.dumps(data))


def test_vendored_bad_repo_shape_rejected() -> None:
    data = json.loads(json.dumps(VALID))
    bad_entry = json.loads(json.dumps(VALID_VENDORED_ENTRY))
    bad_entry["repo"] = "not-a-repo"
    data["vendored"] = [bad_entry]
    with pytest.raises(ManifestError, match="repo"):
        parse_manifest(json.dumps(data))


def test_vendored_dotdot_path_rejected() -> None:
    data = json.loads(json.dumps(VALID))
    bad_entry = json.loads(json.dumps(VALID_VENDORED_ENTRY))
    bad_entry["paths"] = [{"src": "../outside", "dest": "templates/foo"}]
    data["vendored"] = [bad_entry]
    with pytest.raises(ManifestError, match=r"relative path without '\.\.'"):
        parse_manifest(json.dumps(data))


def test_vendored_leading_slash_path_rejected() -> None:
    data = json.loads(json.dumps(VALID))
    bad_entry = json.loads(json.dumps(VALID_VENDORED_ENTRY))
    bad_entry["paths"] = [{"src": "/README.md", "dest": "templates/foo"}]
    data["vendored"] = [bad_entry]
    with pytest.raises(ManifestError, match=r"relative path without '\.\.'"):
        parse_manifest(json.dumps(data))


def test_vendored_empty_license_rejected() -> None:
    data = json.loads(json.dumps(VALID))
    bad_entry = json.loads(json.dumps(VALID_VENDORED_ENTRY))
    bad_entry["license"] = ""
    data["vendored"] = [bad_entry]
    with pytest.raises(ManifestError, match="license"):
        parse_manifest(json.dumps(data))


def test_vendored_duplicate_repo_commit_rejected() -> None:
    data = json.loads(json.dumps(VALID))
    data["vendored"] = [VALID_VENDORED_ENTRY, VALID_VENDORED_ENTRY]
    with pytest.raises(ManifestError, match="duplicate"):
        parse_manifest(json.dumps(data))


def test_vendor_mode_item_without_vendored_repo_rejected() -> None:
    data = json.loads(json.dumps(VALID))
    data["vendored"] = [VALID_VENDORED_ENTRY]
    data["components"]["skills"]["items"].append({
        "id": "security-audit",
        "description": "Security audit skill",
        "mode": "vendor",
        "license": "MIT",
        "paths": [{"src": "SKILL.md", "dest": "templates/claude/skills/security-audit/SKILL.md"}],
    })
    with pytest.raises(ManifestError, match="vendored_repo"):
        parse_manifest(json.dumps(data))


def test_vendor_mode_item_dangling_vendored_repo_rejected() -> None:
    data = json.loads(json.dumps(VALID))
    data["vendored"] = [VALID_VENDORED_ENTRY]
    data["components"]["skills"]["items"].append({
        "id": "security-audit",
        "description": "Security audit skill",
        "mode": "vendor",
        "license": "MIT",
        "vendored_repo": "other/repo",
        "paths": [{"src": "SKILL.md", "dest": "templates/claude/skills/security-audit/SKILL.md"}],
    })
    with pytest.raises(ManifestError, match="not in the 'vendored' section"):
        parse_manifest(json.dumps(data))


def test_vendored_repo_on_non_vendor_item_rejected() -> None:
    data = json.loads(json.dumps(VALID))
    data["vendored"] = [VALID_VENDORED_ENTRY]
    data["components"]["skills"]["items"].append({
        "id": "builtin-skill",
        "description": "Builtin skill with vendored_repo",
        "mode": "builtin",
        "license": "MIT",
        "vendored_repo": "cloudflare/security-audit-skill",
        "paths": [{"src": "claude/skills/foo", "dest": ".claude/skills/foo"}],
    })
    with pytest.raises(ManifestError, match="only allowed for mode 'vendor'"):
        parse_manifest(json.dumps(data))






@pytest.mark.parametrize("invocation", ["user", "model"])
def test_development_loop_accepts_legal_invocation(invocation: str) -> None:
    data = json.loads(json.dumps(VALID))
    data["components"]["skills"]["items"][0]["invocation"] = invocation
    manifest = parse_manifest(json.dumps(data))
    assert manifest.components["skills"][0].invocation == invocation


@pytest.mark.parametrize("field", ["invocation", "chain", "choose_when", "roles"])
def test_development_loop_requires_shape_field(field: str) -> None:
    data = json.loads(json.dumps(VALID))
    del data["components"]["skills"]["items"][0][field]

    with pytest.raises(ManifestError, match=f"field '{field}'.*required"):
        parse_manifest(json.dumps(data))


@pytest.mark.parametrize("bad_invocation", ["agent", "cli", "", 42, False])
def test_development_loop_rejects_illegal_invocation(bad_invocation: object) -> None:
    data = json.loads(json.dumps(VALID))
    data["components"]["skills"]["items"][0]["invocation"] = bad_invocation
    with pytest.raises(ManifestError, match="invocation.*must be 'user' or 'model'"):
        parse_manifest(json.dumps(data))


def test_development_loop_stores_optional_convention() -> None:
    data = json.loads(json.dumps(VALID))
    loop = data["components"]["skills"]["items"][0]
    loop["convention"] = "flows/sample-skill/convention.md"

    item = parse_manifest(json.dumps(data)).components["skills"][0]

    assert item.convention == "flows/sample-skill/convention.md"


def test_development_loop_rejects_removed_setup_contribution_field() -> None:
    data = json.loads(json.dumps(VALID))
    data["components"]["skills"]["items"][0]["setup_contribution"] = "flows/sample-skill/setup.md"
    with pytest.raises(ManifestError):
        parse_manifest(json.dumps(data))


def test_development_loop_omits_optional_extras_when_undeclared() -> None:
    item = parse_manifest(json.dumps(VALID)).components["skills"][0]

    assert item.convention is None


@pytest.mark.parametrize("field", ["convention"])
def test_development_loop_rejects_empty_overlay_src(field: str) -> None:
    data = json.loads(json.dumps(VALID))
    data["components"]["skills"]["items"][0][field] = ""

    with pytest.raises(ManifestError, match=f"path field '{field}' must be a non-empty string"):
        parse_manifest(json.dumps(data))


@pytest.mark.parametrize("field", ["convention"])
def test_development_loop_rejects_traversal_overlay_src(field: str) -> None:
    data = json.loads(json.dumps(VALID))
    data["components"]["skills"]["items"][0][field] = "../secret.md"

    with pytest.raises(ManifestError, match=f"path field '{field}' must be a relative path"):
        parse_manifest(json.dumps(data))


@pytest.mark.parametrize("field", ["convention"])
def test_announced_flow_cannot_declare_overlay_extras(field: str) -> None:
    data = json.loads(json.dumps(VALID))
    data["components"]["skills"]["items"].append(
        {
            "id": "future-flow",
            "category": "dev",
            "status": "coming-soon",
            "description": "A future Engineering Flow.",
            field: f"flows/future-flow/{field}.md",
        }
    )

    with pytest.raises(ManifestError, match=f"announced flow.*{field}"):
        parse_manifest(json.dumps(data))


@pytest.mark.parametrize(
    "field",
    ["invocation", "chain", "choose_when", "roles", "convention"],
)
def test_enhancement_cannot_declare_loop_fields(field: str) -> None:
    data = json.loads(json.dumps(VALID))
    data["components"]["skills"]["items"][1][field] = "user" if field == "invocation" else []
    with pytest.raises(ManifestError, match=f"field '{field}' is only allowed for a development loop"):
        parse_manifest(json.dumps(data))


@pytest.mark.parametrize(
    "bad_choose_when",
    [[], "one criterion", [42], [""]],
)
def test_development_loop_rejects_invalid_choose_when(
    bad_choose_when: object,
) -> None:
    data = json.loads(json.dumps(VALID))
    data["components"]["skills"]["items"][0]["choose_when"] = bad_choose_when

    with pytest.raises(ManifestError, match="choose_when"):
        parse_manifest(json.dumps(data))


def test_announced_flow_cannot_declare_choose_when() -> None:
    data = json.loads(json.dumps(VALID))
    data["components"]["skills"]["items"].append(
        {
            "id": "future-flow",
            "status": "coming-soon",
            "description": "A future Engineering Flow.",
            "choose_when": ["Use its `steps`."],
        }
    )

    with pytest.raises(ManifestError, match="announced flow.*choose_when"):
        parse_manifest(json.dumps(data))


def test_development_loop_accepts_chain_with_single_and_alternative_steps() -> None:
    data = json.loads(json.dumps(VALID))
    loop = data["components"]["skills"]["items"][0]
    loop["steps"] = ["step-a", "step-b", "step-c", "step-d"]
    loop["paths"] = [{"src": f"skills/{s}", "dest": f".agents/skills/{s}"} for s in loop["steps"]]
    loop["chain"] = [
        "step-a",
        ["step-b", "step-c"],
        "step-d",
    ]
    loop["roles"] = {"build": ["step-a"]}
    manifest = parse_manifest(json.dumps(data))
    item = manifest.components["skills"][0]
    assert item.chain == ("step-a", ("step-b", "step-c"), "step-d")


def test_development_loop_chain_rejects_undeclared_step() -> None:
    data = json.loads(json.dumps(VALID))
    loop = data["components"]["skills"]["items"][0]
    loop["chain"] = ["sample-step", "unshipped-step"]
    with pytest.raises(ManifestError, match="chain entry 'unshipped-step' must name a declared step"):
        parse_manifest(json.dumps(data))


def test_development_loop_chain_alternative_rejects_undeclared_step() -> None:
    data = json.loads(json.dumps(VALID))
    loop = data["components"]["skills"]["items"][0]
    loop["chain"] = [["sample-step", "unshipped-step"]]
    with pytest.raises(ManifestError, match="chain alternative 'unshipped-step' must name a declared step"):
        parse_manifest(json.dumps(data))


def test_development_loop_accepts_role_mapping() -> None:
    data = json.loads(json.dumps(VALID))
    loop = data["components"]["skills"]["items"][0]
    loop["steps"] = ["step-build-1", "step-build-2", "step-test", "step-review"]
    loop["paths"] = [{"src": f"skills/{s}", "dest": f".agents/skills/{s}"} for s in loop["steps"]]
    loop["roles"] = {
        "build": ["step-build-1", "step-build-2"],
        "test": ["step-test"],
        "review": ["step-review"],
    }
    loop["chain"] = ["step-build-1", "step-test", "step-review"]
    manifest = parse_manifest(json.dumps(data))
    item = manifest.components["skills"][0]
    assert item.roles == {
        "build": ("step-build-1", "step-build-2"),
        "test": ("step-test",),
        "review": ("step-review",),
    }


def test_development_loop_role_mapping_preserves_frozen_item_semantics() -> None:
    data = json.loads(json.dumps(VALID))
    loop = data["components"]["skills"]["items"][0]
    loop["roles"] = {"build": ["sample-step"]}
    item = parse_manifest(json.dumps(data)).components["skills"][0]

    assert isinstance(hash(item), int)
    with pytest.raises(TypeError):
        item.roles["build"] = ("other-step",)  # type: ignore[index]


def test_component_catalog_replace_inherits_unspecified_axes_and_accepts_empty_overrides() -> None:
    catalog = load_default_manifest().components

    replaced = ComponentCatalog.replace(
        catalog,
        announced_loops=(),
    )

    assert dict(replaced) == dict(catalog)
    assert replaced.default_set == catalog.default_set
    assert replaced.announced_loops == ()


def test_development_loop_roles_rejects_undeclared_step() -> None:
    data = json.loads(json.dumps(VALID))
    loop = data["components"]["skills"]["items"][0]
    loop["roles"] = {"build": ["unshipped-step"]}
    with pytest.raises(ManifestError, match="role 'build' target 'unshipped-step' must name a declared step"):
        parse_manifest(json.dumps(data))


def test_development_loop_roles_rejects_duplicate_target_step() -> None:
    data = json.loads(json.dumps(VALID))
    data["components"]["skills"]["items"][0]["roles"] = {
        "build": ["sample-step", "sample-step"]
    }

    with pytest.raises(
        ManifestError,
        match="role 'build' repeats target 'sample-step'",
    ):
        parse_manifest(json.dumps(data))


def test_development_loop_step_without_matching_path_dest_leaf_fails() -> None:
    data = json.loads(json.dumps(VALID))
    loop = data["components"]["skills"]["items"][0]
    loop["steps"] = ["sample-step", "missing-dest-step"]
    loop["paths"] = [{"src": "claude/skills/sample-step", "dest": ".agents/skills/sample-step"}]
    with pytest.raises(ManifestError, match="declared step 'missing-dest-step' has no matching destination path"):
        parse_manifest(json.dumps(data))


def test_development_loop_path_not_matching_step_is_allowed() -> None:
    data = json.loads(json.dumps(VALID))
    loop = data["components"]["skills"]["items"][0]
    loop["steps"] = ["sample-step"]
    loop["paths"] = [
        {"src": "claude/skills/sample-step", "dest": ".agents/skills/sample-step"},
        {"src": "docs/agents", "dest": "docs/agents/sample-skill.md"},
        {"src": "LICENSE", "dest": ".agents/skills/sample-step/LICENSE"},
    ]
    manifest = parse_manifest(json.dumps(data))
    assert manifest.components["skills"][0].steps == ("sample-step",)
    assert len(manifest.components["skills"][0].paths) == 3


def test_default_manifest_loads_mattpocock_declarations() -> None:
    manifest = load_default_manifest()
    mattpocock = next(item for item in manifest.components.loops() if item.id == "mattpocock")
    assert mattpocock.invocation == "user"
    assert mattpocock.choose_when == (
        "You begin every step yourself, and nothing moves on until you say so.",
        "Best when the idea is still fuzzy and you want the agent to question you until the details are clear, then build in one session or across parallel tasks.",
        "Ends when the code is built, tested, and reviewed.",
    )
    assert mattpocock.chain == (
        "grill-with-docs",
        "to-spec",
        "to-tickets",
        ("implement", "implement-spec"),
        "improve-codebase-architecture",
    )
    assert mattpocock.roles == {
        "build": ("implement", "implement-spec"),
        "test": ("tdd",),
        "review": ("code-review",),
    }


def test_vendored_pin_parses_executable_field() -> None:
    data = json.loads(json.dumps(VALID))
    data["vendored"] = [
        {
            "repo": "owner/repo",
            "commit": "a" * 40,
            "license": "MIT",
            "executable": ["skills/demo/script.sh"],
            "paths": [{"src": "skills/demo", "dest": "src/dev_ready/templates/claude/skills/demo"}],
        }
    ]
    manifest = parse_manifest(json.dumps(data))
    assert manifest.vendored[0].executable == ("skills/demo/script.sh",)


@pytest.mark.parametrize("bad_executable", ["single-string", 42, True, {"path": "val"}])
def test_vendored_pin_rejects_executable_not_a_list(bad_executable: object) -> None:
    data = json.loads(json.dumps(VALID))
    data["vendored"] = [
        {
            "repo": "owner/repo",
            "commit": "a" * 40,
            "license": "MIT",
            "executable": bad_executable,
            "paths": [{"src": "skills/demo", "dest": "src/dev_ready/templates/claude/skills/demo"}],
        }
    ]
    with pytest.raises(ManifestError, match="field 'executable' must be a list"):
        parse_manifest(json.dumps(data))


@pytest.mark.parametrize("bad_entry", ["", None, 42])
def test_vendored_pin_rejects_executable_with_invalid_entry(bad_entry: object) -> None:
    data = json.loads(json.dumps(VALID))
    data["vendored"] = [
        {
            "repo": "owner/repo",
            "commit": "a" * 40,
            "license": "MIT",
            "executable": [bad_entry],
            "paths": [{"src": "skills/demo", "dest": "src/dev_ready/templates/claude/skills/demo"}],
        }
    ]
    with pytest.raises(ManifestError, match="executable entry must be a non-empty string"):
        parse_manifest(json.dumps(data))


def test_vendored_pin_rejects_executable_not_carried_by_pin() -> None:
    data = json.loads(json.dumps(VALID))
    data["vendored"] = [
        {
            "repo": "owner/repo",
            "commit": "a" * 40,
            "license": "MIT",
            "executable": ["other/script.sh"],
            "paths": [{"src": "skills/demo", "dest": "src/dev_ready/templates/claude/skills/demo"}],
        }
    ]
    with pytest.raises(ManifestError, match="declared executable path 'other/script.sh' is not carried"):
        parse_manifest(json.dumps(data))


def test_default_manifest_loads_superpowers_executable_paths() -> None:
    manifest = load_default_manifest()
    superpowers = next(entry for entry in manifest.vendored if entry.repo == "obra/superpowers")
    assert superpowers.executable == (
        "skills/brainstorming/scripts/start-server.sh",
        "skills/brainstorming/scripts/stop-server.sh",
        "skills/executing-plans/scripts/task-done",
        "skills/executing-plans/scripts/task-start",
        "skills/subagent-driven-development/scripts/review-package",
        "skills/subagent-driven-development/scripts/sdd-repo",
        "skills/subagent-driven-development/scripts/sdd-workspace",
        "skills/subagent-driven-development/scripts/task-brief",
        "skills/systematic-debugging/find-polluter.sh",
    )


def test_default_manifest_loads_superpowers_declarations() -> None:
    manifest = load_default_manifest()
    superpowers = next(item for item in manifest.components.loops() if item.id == "superpowers")
    assert superpowers.title == "Superpowers"
    assert superpowers.display_name == "Superpowers"
    assert superpowers.invocation == "model"
    assert superpowers.choose_when == (
        "Once the plan is agreed, the agent moves through the steps on its own.",
        "Best for larger, multi-part work, which it splits across fresh helper sessions so the agent stays sharp.",
        "Ends when the work is checked and finished on its own branch.",
    )
    assert superpowers.description == (
        "A model-driven Engineering Flow whose implementation can fan out across fresh subagents."
    )
    assert superpowers.chain == (
        "brainstorming",
        "writing-plans",
        "using-git-worktrees",
        ("subagent-driven-development", "executing-plans"),
        "test-driven-development",
        "requesting-code-review",
        "finishing-a-development-branch",
    )
    assert superpowers.roles == {
        "build": ("subagent-driven-development", "executing-plans"),
        "test": ("test-driven-development",),
        "review": ("requesting-code-review",),
    }
    assert len(superpowers.steps) == 12
    assert len(superpowers.paths) == 12


def test_install_requirement_is_parsed_for_an_enhancement() -> None:
    data = json.loads(json.dumps(VALID))
    _add_required_skill(data, item_id="mapper")
    data["components"]["skills"]["items"][-1]["install_requirement"] = {
        "package": "mapper-cli",
        "version": "1.2.3",
    }

    manifest = parse_manifest(json.dumps(data))
    item = next(i for i in manifest.components["skills"] if i.id == "mapper")

    assert item.install_requirement == InstallRequirement(
        package="mapper-cli", version="1.2.3"
    )


@pytest.mark.parametrize(
    "requirement",
    [
        "mapper-cli==1.2.3",
        {"package": "mapper-cli"},
        {"package": "", "version": "1.2.3"},
        {"package": "mapper-cli", "version": ">=1.2"},
        {"package": "mapper-cli", "version": "latest"},
        {"package": "mapper-cli", "version": "1.2.3", "extra": True},
    ],
)
def test_install_requirement_must_be_an_exact_pin(requirement: object) -> None:
    data = json.loads(json.dumps(VALID))
    _add_required_skill(data, item_id="mapper")
    data["components"]["skills"]["items"][-1]["install_requirement"] = requirement

    with pytest.raises(ManifestError, match="install_requirement"):
        parse_manifest(json.dumps(data))


def test_default_manifest_pins_the_graphify_cli() -> None:
    manifest = load_default_manifest()
    items = {item.id: item for item in manifest.components["skills"]}

    assert items["graphify"].install_requirement == InstallRequirement(
        package="graphifyy", version="0.9.124"
    )
    assert items["prek"].install_requirement.package == "prek"
    assert items["ast-grep"].install_requirement.package == "ast-grep-cli"
    for item_id in ("prek", "ast-grep"):
        assert re.fullmatch(r"\d+\.\d+\.\d+", items[item_id].install_requirement.version)
    assert items["knip"].pin and items["knip"].effect is not None
    assert all(
        item.install_requirement is None
        for item in items.values()
        if item.id not in {"graphify", "prek", "ast-grep"}
    )


def test_default_manifest_prunes_upstream_pre_commit_config() -> None:
    prune = load_default_manifest().upstream["base_template"].prune
    assert ".pre-commit-config.yaml" in prune


# --- Container image pins (ADR-039) -------------------------------------------------

VALID_IMAGE = {
    "repository": "ghcr.io/gitleaks/gitleaks",
    "tag": "v8.30.1",
    "digest": "sha256:" + "c" * 64,
}


def test_bundled_manifest_pins_the_secret_scan_and_browser_tool_images() -> None:
    images = load_default_manifest().images

    assert set(images) == {"gitleaks", "playwright-mcp"}
    for image in images.values():
        assert re.fullmatch(r"v\d+\.\d+\.\d+", image.tag)
        assert re.fullmatch(r"sha256:[0-9a-f]{64}", image.digest)
        assert image.reference == f"{image.repository}:{image.tag}@{image.digest}"
    assert images["gitleaks"].repository == "ghcr.io/gitleaks/gitleaks"
    assert images["playwright-mcp"].repository == "mcr.microsoft.com/playwright/mcp"


def test_parse_manifest_with_absent_images_key() -> None:
    data = json.loads(json.dumps(VALID))
    data.pop("images", None)
    assert dict(parse_manifest(json.dumps(data)).images) == {}


def test_parse_manifest_with_a_valid_image() -> None:
    data = json.loads(json.dumps(VALID))
    data["images"] = {"gitleaks": VALID_IMAGE}
    image = parse_manifest(json.dumps(data)).images["gitleaks"]
    assert image.reference == "ghcr.io/gitleaks/gitleaks:v8.30.1@sha256:" + "c" * 64


@pytest.mark.parametrize(
    ("change", "match"),
    [
        ({"tag": "latest"}, "tag"),
        ({"tag": "main"}, "tag"),
        ({"digest": "sha256:" + "c" * 63}, "digest"),
        ({"digest": "c" * 64}, "digest"),
        ({"repository": "Not A Repo"}, "repository"),
        ({"extra": "x"}, "exactly"),
    ],
)
def test_image_pins_reject_floating_or_malformed_values(change: dict, match: str) -> None:
    data = json.loads(json.dumps(VALID))
    data["images"] = {"gitleaks": {**VALID_IMAGE, **change}}
    with pytest.raises(ManifestError, match=match):
        parse_manifest(json.dumps(data))


@pytest.mark.parametrize("images", [[], "gitleaks", {"Bad Id": VALID_IMAGE}])
def test_images_section_must_be_an_object_of_catalog_ids(images: object) -> None:
    data = json.loads(json.dumps(VALID))
    data["images"] = images
    with pytest.raises(ManifestError, match="image"):
        parse_manifest(json.dumps(data))
