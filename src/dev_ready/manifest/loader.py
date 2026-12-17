"""Load and validate manifest.json.

Single source of truth for upstream pins (ADR-002). The canonical manifest
ships inside the package at dev_ready/manifest.json so an installed CLI
always carries the pin it was released and tested with.
"""

import json
import re
from importlib import resources
from pathlib import Path

from dev_ready.catalog_effects import CatalogEffectError, parse_catalog_effect
from dev_ready.errors import ManifestError
from dev_ready.manifest.models import (
    CATALOG_COMPONENTS,
    INFRASTRUCTURE_SKILL_NAMES,
    CatalogItem,
    ComponentCatalog,
    ContainerImage,
    DefaultSet,
    InstallRequirement,
    ItemPath,
    Manifest,
    RETIRED_LOOP_ITEM_IDS,
    UpstreamPin,
    VendoredPin,
)

SUPPORTED_MANIFEST_VERSION = 1
ALLOWED_MODES = ("builtin", "vendor", "pinned-dependency")
ANNOUNCED_FLOW_STATUS = "coming-soon"
_ITEM_ID_PATTERN = re.compile(r"^[a-z0-9][a-z0-9-]*$")
_PIN_PATTERN = re.compile(r"^[0-9]+\.[0-9]+\.[0-9]+(?:[-+.][0-9A-Za-z.-]+)?$")
_COMMIT_PATTERN = re.compile(r"^[0-9a-f]{40}$")
# owner/name, GitHub-shaped: each side must start with an alphanumeric so no
# segment can begin with '.' (blocks traversal-shaped values like '..x/y' that
# the old `[\w.-]+` permitted). owner is alphanumeric + hyphen; repo name also
# allows '.' and '_'. Defense-in-depth for the URL built in fetch, hardening the
# path before load_manifest() is ever pointed at a non-bundled manifest.
_REPO_PATTERN = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9-]*/[a-zA-Z0-9][a-zA-Z0-9._-]*$")
# Container images (ADR-039): a registry host plus lowercase path, an exact
# version tag (never `latest`), and a sha256 digest Docker pulls by.
_IMAGE_REPOSITORY_PATTERN = re.compile(r"^[a-z0-9][a-z0-9.-]*(?::[0-9]+)?(?:/[a-z0-9][a-z0-9._-]*)+$")
_IMAGE_TAG_PATTERN = re.compile(r"^v?[0-9]+\.[0-9]+\.[0-9]+(?:[-.][0-9A-Za-z.-]+)?$")
_IMAGE_DIGEST_PATTERN = re.compile(r"^sha256:[0-9a-f]{64}$")


def load_manifest(path: Path) -> Manifest:
    """Load and validate a manifest from an explicit path."""
    try:
        raw = path.read_text(encoding="utf-8")
    except OSError as error:
        raise ManifestError(f"cannot read manifest at {path}: {error}") from error
    return parse_manifest(raw, source=str(path))


def load_default_manifest() -> Manifest:
    """Load the manifest bundled inside the dev_ready package."""
    resource = resources.files("dev_ready").joinpath("manifest.json")
    try:
        raw = resource.read_text(encoding="utf-8")
    except OSError as error:
        raise ManifestError(f"bundled manifest.json is missing or unreadable: {error}") from error
    return parse_manifest(raw, source="dev_ready/manifest.json")


def parse_manifest(raw: str, source: str = "<string>") -> Manifest:
    """Parse and validate manifest JSON text."""
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as error:
        raise ManifestError(f"{source} is not valid JSON: {error}") from error
    if not isinstance(data, dict):
        raise ManifestError(f"{source}: top level must be a JSON object")

    version = data.get("manifest_version")
    if version != SUPPORTED_MANIFEST_VERSION:
        raise ManifestError(
            f"{source}: unsupported manifest_version {version!r},"
            f" expected {SUPPORTED_MANIFEST_VERSION}"
        )

    upstream_raw = data.get("upstream")
    if not isinstance(upstream_raw, dict) or not upstream_raw:
        raise ManifestError(f"{source}: 'upstream' must be a non-empty object")
    upstream = {name: _parse_pin(name, entry, source) for name, entry in upstream_raw.items()}

    vendored = _parse_vendored(data, source)
    images = _parse_images(data, source)
    components, announced_loops = _parse_components(
        data,
        source,
        vendored,
    )
    _validate_catalog_requirements(components, source)
    development_loop_ids = _validate_development_loops(components, source)
    default_set = _parse_default_set(
        data,
        development_loop_ids,
        source,
    )

    overlay_version = data.get("overlay_version")
    if not isinstance(overlay_version, str) or not overlay_version:
        raise ManifestError(f"{source}: 'overlay_version' must be a non-empty string")

    catalog = ComponentCatalog(
        components,
        default_set,
        announced_loops,
        images,
    )
    return Manifest(
        manifest_version=version,
        upstream=upstream,
        overlay_version=overlay_version,
        components=catalog,
        default_set=default_set,
        vendored=vendored,
    )


def _validate_development_loops(
    components: dict[str, tuple[CatalogItem, ...]],
    source: str,
) -> tuple[str, ...]:
    """Validate relationships between parsed loops and Enhancements."""
    items = tuple(item for component in components.values() for item in component)
    loops = tuple(item for item in items if item.kind == "development-loop")
    for item in items:
        if item.id in RETIRED_LOOP_ITEM_IDS:
            raise ManifestError(
                f"{source}: retired catalog id {item.id!r} cannot be declared selectable"
            )

    if not loops:
        raise ManifestError(
            f"{source}: catalog must declare at least one development loop"
        )

    for item in items:
        reserved = [item.id] if item.id in INFRASTRUCTURE_SKILL_NAMES else []
        reserved += [step for step in item.steps if step in INFRASTRUCTURE_SKILL_NAMES]
        if reserved:
            raise ManifestError(
                f"{source}: catalog item {item.id!r} reuses unconditional "
                f"infrastructure skill name {reserved[0]!r}"
            )

    loop_ids = {item.id for item in loops}
    step_ids = {step for loop in loops for step in loop.steps}
    duplicated_steps = sorted(({item.id for item in items} - loop_ids) & step_ids)
    if duplicated_steps:
        raise ManifestError(
            f"{source}: catalog item {duplicated_steps[0]!r} duplicates development "
            f"loop step {duplicated_steps[0]!r}"
        )
    for item in items:
        if item.kind == "development-loop" and item.mount is not None:
            raise ManifestError(
                f"{source}: development loop {item.id!r} cannot declare a mount"
            )
        if item.mount is not None:
            # The mount block points at the first path; further paths may only be
            # configuration files the content needs (ADR-039: knip, ast-grep).
            skill_paths = [
                index
                for index, path in enumerate(item.paths)
                if path.dest.startswith(".agents/skills/")
            ]
            if not item.paths or skill_paths not in ([], [0]):
                raise ManifestError(
                    f"{source}: catalog item {item.id!r} declaring a mount must have "
                    "at least one path, and at most one skill, listed first"
                )
        if item.mount is not None and not all(
            item.mount in loop.roles for loop in loops
        ):
            raise ManifestError(
                f"{source}: catalog item {item.id!r} mount {item.mount!r} must name "
                "a role declared by every development loop"
            )
    return tuple(item.id for item in loops)


def _parse_default_set(
    data: dict,
    development_loop_ids: tuple[str, ...],
    source: str,
) -> DefaultSet:
    raw = data.get("default_set")
    if not isinstance(raw, dict):
        raise ManifestError(f"{source}: 'default_set' must be an object")

    development_loop = raw.get("development_loop")
    if not isinstance(development_loop, str) or development_loop not in development_loop_ids:
        raise ManifestError(
            f"{source}: Default Set 'development_loop' must name one of "
            f"{list(development_loop_ids)!r}"
        )

    return DefaultSet(development_loop=development_loop)


def _parse_pin(name: str, entry: object, source: str) -> UpstreamPin:
    if not isinstance(entry, dict):
        raise ManifestError(f"{source}: upstream '{name}' must be an object")

    values: dict[str, str] = {}
    for field in ("repo", "ref", "commit", "license"):
        value = entry.get(field)
        if not isinstance(value, str) or not value:
            raise ManifestError(
                f"{source}: upstream '{name}' field '{field}' must be a non-empty string"
            )
        values[field] = value

    if not _REPO_PATTERN.fullmatch(values["repo"]):
        raise ManifestError(
            f"{source}: upstream '{name}' repo must look like 'owner/name',"
            f" got {values['repo']!r}"
        )
    if not _COMMIT_PATTERN.fullmatch(values["commit"]):
        raise ManifestError(
            f"{source}: upstream '{name}' commit must be a 40-character lowercase"
            f" hex sha, got {values['commit']!r}"
        )

    verified_at = entry.get("verified_at")
    if verified_at is not None and not isinstance(verified_at, str):
        raise ManifestError(
            f"{source}: upstream '{name}' field 'verified_at' must be a string or null"
        )

    exclude = _parse_path_list(name, entry, source, "exclude")
    prune = _parse_path_list(name, entry, source, "prune")

    return UpstreamPin(
        repo=values["repo"],
        ref=values["ref"],
        commit=values["commit"],
        license=values["license"],
        verified_at=verified_at,
        exclude=exclude,
        prune=prune,
    )


def _parse_path_list(name: str, entry: dict, source: str, field: str) -> tuple[str, ...]:
    """Validate optional per-pin path lists (exclude or prune).

    Entries are gitwildmatch-style patterns matched by ``dev_ready.fetch.snapshot`` against
    tarball member paths, never handed to filesystem APIs. Two accepted shapes:

    - relative pattern (``img/**``, ``CONTRIBUTING.md``): gitwildmatch treats a
      slash-free pattern as matching at ANY depth.
    - root-anchored pattern with a single leading ``/`` (``/README.md``): the
      leading slash anchors the match to the template root, so it hits only the
      top-level entry and not same-named entries in subdirectories. The ``/`` is
      a match anchor, not an absolute filesystem path.

    Rejected in every case: backslash-prefixed entries, a double leading slash,
    ``..`` path segments, and empty strings.
    """
    raw = entry.get(field)
    if raw is None:
        return ()
    if not isinstance(raw, list):
        raise ManifestError(f"{source}: upstream '{name}' field '{field}' must be a list")
    patterns: list[str] = []
    for item in raw:
        if not isinstance(item, str) or not item:
            raise ManifestError(
                f"{source}: upstream '{name}' '{field}' entries must be non-empty strings"
            )
        # A single leading '/' is a gitwildmatch root anchor, not an absolute
        # path; strip it before the traversal checks. Backslash prefixes and
        # double leading slashes stay rejected.
        unanchored = item[1:] if item.startswith("/") else item
        if (
            item.startswith("\\")
            or unanchored.startswith(("/", "\\"))
            or not unanchored
            or ".." in unanchored.split("/")
        ):
            raise ManifestError(
                f"{source}: upstream '{name}' '{field}' entries must be relative paths"
                f" (an optional single leading '/' root anchor is allowed),"
                f" without '..', got {item!r}"
            )
        patterns.append(item)
    return tuple(patterns)


def _parse_images(data: dict, source: str) -> dict[str, ContainerImage]:
    """Validate the optional `images` section: id -> {repository, tag, digest}."""
    raw = data.get("images", {})
    if not isinstance(raw, dict):
        raise ManifestError(f"{source}: 'images' must be an object")
    images: dict[str, ContainerImage] = {}
    for image_id, entry in raw.items():
        location = f"{source}: image {image_id!r}"
        if not isinstance(image_id, str) or not _ITEM_ID_PATTERN.fullmatch(image_id):
            raise ManifestError(f"{source}: image id must match the catalog id pattern, got {image_id!r}")
        if not isinstance(entry, dict) or set(entry) != {"repository", "tag", "digest"}:
            raise ManifestError(
                f"{location} must be an object with exactly 'repository', 'tag', and 'digest'"
            )
        repository, tag, digest = entry["repository"], entry["tag"], entry["digest"]
        if not isinstance(repository, str) or not _IMAGE_REPOSITORY_PATTERN.fullmatch(repository):
            raise ManifestError(
                f"{location} repository must look like 'registry/path', got {repository!r}"
            )
        if not isinstance(tag, str) or not _IMAGE_TAG_PATTERN.fullmatch(tag):
            raise ManifestError(f"{location} tag must be an exact version, got {tag!r}")
        if not isinstance(digest, str) or not _IMAGE_DIGEST_PATTERN.fullmatch(digest):
            raise ManifestError(f"{location} digest must be 'sha256:' and 64 hex digits, got {digest!r}")
        images[image_id] = ContainerImage(repository=repository, tag=tag, digest=digest)
    return images


def _parse_vendored_pin(index: int, entry: object, source: str) -> VendoredPin:
    if not isinstance(entry, dict):
        raise ManifestError(f"{source}: vendored entry[{index}] must be an object")

    repo = entry.get("repo")
    if not isinstance(repo, str) or not repo or not _REPO_PATTERN.fullmatch(repo):
        raise ManifestError(
            f"{source}: vendored entry[{index}] repo must look like 'owner/name', got {repo!r}"
        )

    commit = entry.get("commit")
    if not isinstance(commit, str) or not commit or not _COMMIT_PATTERN.fullmatch(commit):
        raise ManifestError(
            f"{source}: vendored entry[{index}] commit must be a 40-character lowercase hex sha, got {commit!r}"
        )

    lic = entry.get("license")
    if not isinstance(lic, str) or not lic:
        raise ManifestError(
            f"{source}: vendored entry[{index}] field 'license' must be a non-empty string"
        )

    paths_raw = entry.get("paths")
    parsed_paths: list[ItemPath] = []
    if paths_raw is not None:
        if not isinstance(paths_raw, list):
            raise ManifestError(
                f"{source}: vendored entry[{index}] field 'paths' must be a list"
            )
        for path_entry in paths_raw:
            if not isinstance(path_entry, dict):
                raise ManifestError(
                    f"{source}: vendored entry[{index}] path entry must be an object"
                )
            src = _parse_catalog_path("vendored", f"entry[{index}]", "src", path_entry.get("src"), source)
            dest = _parse_catalog_path("vendored", f"entry[{index}]", "dest", path_entry.get("dest"), source)
            parsed_paths.append(ItemPath(src=src, dest=dest))

    exec_raw = entry.get("executable")
    parsed_executable: list[str] = []
    if exec_raw is not None:
        if not isinstance(exec_raw, list):
            raise ManifestError(
                f"{source}: vendored entry[{index}] field 'executable' must be a list"
            )
        for exec_path in exec_raw:
            if not isinstance(exec_path, str) or not exec_path:
                raise ManifestError(
                    f"{source}: vendored entry[{index}] executable entry must be a non-empty string"
                )
            if not any(
                exec_path == p.src or exec_path.startswith(f"{p.src.rstrip('/')}/")
                for p in parsed_paths
            ):
                raise ManifestError(
                    f"{source}: vendored entry[{index}] declared executable path {exec_path!r} "
                    "is not carried by any path in this pin"
                )
            parsed_executable.append(exec_path)

    return VendoredPin(
        repo=repo,
        commit=commit,
        license=lic,
        paths=tuple(parsed_paths),
        executable=tuple(parsed_executable),
    )


def _parse_vendored(data: dict, source: str) -> tuple[VendoredPin, ...]:
    if "vendored" not in data:
        return ()
    raw = data["vendored"]
    if not isinstance(raw, list):
        raise ManifestError(f"{source}: 'vendored' must be a list")

    pins: list[VendoredPin] = []
    seen: set[tuple[str, str]] = set()
    for idx, entry in enumerate(raw):
        pin = _parse_vendored_pin(idx, entry, source)
        key = (pin.repo, pin.commit)
        if key in seen:
            raise ManifestError(
                f"{source}: duplicate vendored entry for repo {pin.repo!r} and commit {pin.commit!r}"
            )
        seen.add(key)
        pins.append(pin)
    return tuple(pins)


def _parse_components(
    data: dict,
    source: str,
    vendored: tuple[VendoredPin, ...],
) -> tuple[dict[str, tuple[CatalogItem, ...]], tuple[CatalogItem, ...]]:
    raw = data.get("components")
    if not isinstance(raw, dict):
        raise ManifestError(f"{source}: 'components' must be an object")

    for key in raw:
        if key not in CATALOG_COMPONENTS:
            raise ManifestError(f"{source}: unknown component key in 'components': {key!r}")

    for req in CATALOG_COMPONENTS:
        if req not in raw:
            raise ManifestError(f"{source}: missing required component in 'components': {req!r}")

    result: dict[str, tuple[CatalogItem, ...]] = {}
    announced_loops: list[CatalogItem] = []
    for comp_name, comp_dict in raw.items():
        if not isinstance(comp_dict, dict):
            raise ManifestError(f"{source}: component '{comp_name}' must be an object")
        items_raw = comp_dict.get("items")
        if not isinstance(items_raw, list):
            raise ManifestError(f"{source}: component '{comp_name}' field 'items' must be a list")

        seen_ids: set[str] = set()
        parsed_items: list[CatalogItem] = []
        for item_entry in items_raw:
            if not isinstance(item_entry, dict):
                raise ManifestError(f"{source}: item in '{comp_name}' must be an object")

            item_id = item_entry.get("id")
            if not isinstance(item_id, str) or not item_id or not _ITEM_ID_PATTERN.fullmatch(item_id):
                raise ManifestError(
                    f"{source}: component '{comp_name}' item 'id' must match pattern, got {item_id!r}"
                )

            if item_id in seen_ids:
                raise ManifestError(
                    f"{source}: duplicate item id {item_id!r} in component '{comp_name}'"
                )
            seen_ids.add(item_id)

            title = item_entry.get("title")
            if title is not None and (
                not isinstance(title, str) or not title
            ):
                raise ManifestError(
                    f"{source}: component '{comp_name}' item '{item_id}' field "
                    "'title' must be a non-empty string or null"
                )

            if "setup_contribution" in item_entry:
                raise ManifestError(
                    f"{source}: component '{comp_name}' item '{item_id}' field "
                    "'setup_contribution' was removed in v1.0"
                )

            status = item_entry.get("status")
            if "status" in item_entry:
                if status != ANNOUNCED_FLOW_STATUS:
                    raise ManifestError(
                        f"{source}: component '{comp_name}' item '{item_id}' field "
                        f"'status' must be {ANNOUNCED_FLOW_STATUS!r}"
                    )
                if comp_name != "skills":
                    raise ManifestError(
                        f"{source}: announced flow {item_id!r} must be in the skills "
                        "Component"
                    )
                kind = item_entry.get("kind", "development-loop")
                if kind != "development-loop":
                    raise ManifestError(
                        f"{source}: announced flow {item_id!r} must have kind "
                        "'development-loop'"
                    )
                materialization_fields = sorted(
                    set(item_entry)
                    & {
                        "chain",
                        "choose_when",
                        "convention",
                        "inject",
                        "invocation",
                        "license",
                        "mode",
                        "mount",
                        "paths",
                        "pin",
                        "requires",
                        "roles",
                        "steps",
                        "vendored_repo",
                    }
                )
                if materialization_fields:
                    raise ManifestError(
                        f"{source}: announced flow {item_id!r} must not define "
                        "materialized content fields "
                        f"{materialization_fields!r}"
                    )
                desc = item_entry.get("description")
                if not isinstance(desc, str) or not desc:
                    raise ManifestError(
                        f"{source}: announced flow {item_id!r} field 'description' "
                        "must be a non-empty string"
                    )
                announced_loops.append(
                    CatalogItem(
                        id=item_id,
                        kind=kind,
                        title=title,
                        status=status,
                        description=desc,
                        mode="builtin",
                        license="",
                    )
                )
                continue

            kind, steps = _parse_item_kind_and_steps(
                item_entry,
                component=comp_name,
                item_id=item_id,
                source=source,
            )
            mount = item_entry.get("mount")
            if "mount" in item_entry and (
                not isinstance(mount, str) or not mount
            ):
                raise ManifestError(
                    f"{source}: component '{comp_name}' item '{item_id}' field "
                    "'mount' must be a non-empty string"
                )

            desc = item_entry.get("description")
            if not isinstance(desc, str) or not desc:
                raise ManifestError(
                    f"{source}: component '{comp_name}' item '{item_id}' field 'description' must be a non-empty string"
                )

            mode = item_entry.get("mode")
            if not isinstance(mode, str) or mode not in ALLOWED_MODES:
                raise ManifestError(
                    f"{source}: component '{comp_name}' item '{item_id}' field 'mode' must be one of {ALLOWED_MODES!r}, got {mode!r}"
                )

            lic = item_entry.get("license")
            if not isinstance(lic, str) or not lic:
                raise ManifestError(
                    f"{source}: component '{comp_name}' item '{item_id}' field 'license' must be a non-empty string"
                )

            vendored_repo_val = item_entry.get("vendored_repo")
            if mode == "vendor":
                if not isinstance(vendored_repo_val, str) or not vendored_repo_val:
                    raise ManifestError(
                        f"{source}: component '{comp_name}' item '{item_id}' with mode 'vendor'"
                        " must have a non-empty 'vendored_repo' field"
                    )
                # cross-reference: the named repo must appear in vendored
                vendored_repos = {v.repo for v in vendored}
                if vendored_repo_val not in vendored_repos:
                    raise ManifestError(
                        f"{source}: component '{comp_name}' item '{item_id}' references"
                        f" vendored_repo {vendored_repo_val!r} which is not in the 'vendored' section"
                    )
            else:
                if vendored_repo_val is not None:
                    raise ManifestError(
                        f"{source}: component '{comp_name}' item '{item_id}' field 'vendored_repo'"
                        " is only allowed for mode 'vendor' items"
                    )

            paths_raw = item_entry.get("paths")
            parsed_paths: list[ItemPath] = []
            if paths_raw is not None:
                if not isinstance(paths_raw, list):
                    raise ManifestError(
                        f"{source}: component '{comp_name}' item '{item_id}' field 'paths' must be a list"
                    )
                for path_entry in paths_raw:
                    if not isinstance(path_entry, dict):
                        raise ManifestError(
                            f"{source}: component '{comp_name}' item '{item_id}' path entry must be an object"
                        )
                    src = _parse_catalog_path(comp_name, item_id, "src", path_entry.get("src"), source)
                    dest = _parse_catalog_path(comp_name, item_id, "dest", path_entry.get("dest"), source)
                    parsed_paths.append(ItemPath(src=src, dest=dest))

            pin = item_entry.get("pin")
            if mode == "pinned-dependency":
                if not isinstance(pin, str) or not pin or not _PIN_PATTERN.fullmatch(pin):
                    raise ManifestError(
                        f"{source}: component '{comp_name}' item '{item_id}' field 'pin' must be a valid exact-semver string, got {pin!r}"
                    )

            else:
                if pin is not None:
                    raise ManifestError(
                        f"{source}: component '{comp_name}' item '{item_id}' field 'pin' is only allowed for pinned-dependency items"
                    )

            requires = _parse_requirements(comp_name, item_id, item_entry, source)
            install_requirement = _parse_install_requirement(
                comp_name, item_id, item_entry, source
            )

            try:
                effect = parse_catalog_effect(
                    item_entry.get("inject"),
                    mode=mode,
                    pin=pin,
                    location=f"{source}: component '{comp_name}' item '{item_id}'",
                )
            except CatalogEffectError as error:
                raise ManifestError(str(error)) from error

            if not parsed_paths and effect is None:
                raise ManifestError(
                    f"{source}: component '{comp_name}' item '{item_id}' must define paths, inject, or both"
                )

            if kind == "enhancement":
                for prohibited in (
                    "invocation",
                    "chain",
                    "choose_when",
                    "roles",
                    "convention",
                ):
                    if prohibited in item_entry:
                        raise ManifestError(
                            f"{source}: component '{comp_name}' item '{item_id}' field '{prohibited}' "
                            "is only allowed for a development loop"
                        )
                invocation = None
                chain = ()
                choose_when = ()
                roles = ()
                convention = None
            else:
                invocation = _parse_loop_invocation(comp_name, item_id, item_entry, source)
                chain = _parse_loop_chain(comp_name, item_id, item_entry, steps, source)
                choose_when = _parse_loop_choose_when(
                    comp_name, item_id, item_entry, source
                )
                roles = _parse_loop_roles(comp_name, item_id, item_entry, steps, source)
                convention = _parse_optional_overlay_src(
                    comp_name, item_id, "convention", item_entry, source
                )
                dest_leaves = {Path(p.dest).name for p in parsed_paths}
                for step in steps:
                    if step not in dest_leaves:
                        raise ManifestError(
                            f"{source}: component '{comp_name}' item '{item_id}' declared step {step!r} "
                            "has no matching destination path"
                        )

            parsed_items.append(
                CatalogItem(
                    id=item_id,
                    title=title,
                    mount=mount if isinstance(mount, str) else None,
                    kind=kind,
                    steps=steps,
                    choose_when=choose_when,
                    description=desc,
                    mode=mode,
                    license=lic,
                    paths=tuple(parsed_paths),
                    pin=pin,
                    effect=effect,
                    vendored_repo=vendored_repo_val if mode == "vendor" else None,
                    requires=requires,
                    invocation=invocation,
                    chain=chain,
                    role_bindings=roles,
                    convention=convention,
                    install_requirement=install_requirement,
                )
            )

        result[comp_name] = tuple(parsed_items)
    return result, tuple(announced_loops)


def _parse_item_kind_and_steps(
    entry: dict,
    *,
    component: str,
    item_id: str,
    source: str,
) -> tuple[str, tuple[str, ...]]:
    kind = entry.get("kind", "enhancement")
    if kind not in {"development-loop", "enhancement"}:
        raise ManifestError(
            f"{source}: component '{component}' item {item_id!r} field 'kind' "
            "must be 'development-loop' or 'enhancement'"
        )
    if kind == "enhancement":
        if "steps" in entry:
            raise ManifestError(
                f"{source}: component '{component}' item {item_id!r} field 'steps' "
                "is only allowed for a development loop"
            )
        return kind, ()
    if component != "skills":
        raise ManifestError(
            f"{source}: development loop {item_id!r} must belong to the 'skills' component"
        )
    raw_steps = entry.get("steps")
    if not isinstance(raw_steps, list) or not raw_steps:
        raise ManifestError(
            f"{source}: development loop {item_id!r} field 'steps' must be a non-empty list"
        )
    steps: list[str] = []
    for step in raw_steps:
        if (
            not isinstance(step, str)
            or not step
            or not _ITEM_ID_PATTERN.fullmatch(step)
        ):
            raise ManifestError(
                f"{source}: development loop {item_id!r} step ids must match "
                f"the catalog id pattern, got {step!r}"
            )
        if step in steps:
            raise ManifestError(
                f"{source}: development loop {item_id!r} has duplicate step {step!r}"
            )
        steps.append(step)
    return kind, tuple(steps)


def _parse_loop_invocation(
    component: str,
    item_id: str,
    entry: dict[str, object],
    source: str,
) -> str:
    if "invocation" not in entry:
        raise ManifestError(
            f"{source}: component '{component}' item '{item_id}' field 'invocation' is required"
        )
    raw = entry["invocation"]
    if not isinstance(raw, str) or raw not in {"user", "model"}:
        raise ManifestError(
            f"{source}: component '{component}' item '{item_id}' field 'invocation' "
            f"must be 'user' or 'model', got {raw!r}"
        )
    return raw


def _parse_loop_choose_when(
    component: str,
    item_id: str,
    entry: dict[str, object],
    source: str,
) -> tuple[str, ...]:
    if "choose_when" not in entry:
        raise ManifestError(
            f"{source}: component '{component}' item '{item_id}' field "
            "'choose_when' is required"
        )
    raw = entry.get("choose_when")
    if not isinstance(raw, list) or not raw:
        raise ManifestError(
            f"{source}: component '{component}' item '{item_id}' field "
            "'choose_when' must be a non-empty list"
        )
    clauses: list[str] = []
    for clause in raw:
        if not isinstance(clause, str) or not clause:
            raise ManifestError(
                f"{source}: component '{component}' item '{item_id}' field "
                "'choose_when' entries must be non-empty strings"
            )
        clauses.append(clause)
    return tuple(clauses)


def _parse_loop_chain(
    component: str,
    item_id: str,
    entry: dict[str, object],
    steps: tuple[str, ...],
    source: str,
) -> tuple[str | tuple[str, ...], ...]:
    raw = entry.get("chain")
    if "chain" not in entry:
        raise ManifestError(
            f"{source}: component '{component}' item '{item_id}' field 'chain' is required"
        )
    if not isinstance(raw, list):
        raise ManifestError(
            f"{source}: component '{component}' item '{item_id}' field 'chain' must be a list"
        )
    chain_entries: list[str | tuple[str, ...]] = []
    for element in raw:
        if isinstance(element, str):
            if not element or not _ITEM_ID_PATTERN.fullmatch(element):
                raise ManifestError(
                    f"{source}: component '{component}' item '{item_id}' chain entry must match pattern, got {element!r}"
                )
            if element not in steps:
                raise ManifestError(
                    f"{source}: component '{component}' item '{item_id}' chain entry {element!r} "
                    "must name a declared step of the loop"
                )
            chain_entries.append(element)
        elif isinstance(element, list):
            if not element:
                raise ManifestError(
                    f"{source}: component '{component}' item '{item_id}' chain alternative list cannot be empty"
                )
            alt_steps: list[str] = []
            for alt in element:
                if not isinstance(alt, str) or not alt or not _ITEM_ID_PATTERN.fullmatch(alt):
                    raise ManifestError(
                        f"{source}: component '{component}' item '{item_id}' chain alternative must match pattern, got {alt!r}"
                    )
                if alt not in steps:
                    raise ManifestError(
                        f"{source}: component '{component}' item '{item_id}' chain alternative {alt!r} "
                        "must name a declared step of the loop"
                    )
                alt_steps.append(alt)
            chain_entries.append(tuple(alt_steps))
        else:
            raise ManifestError(
                f"{source}: component '{component}' item '{item_id}' chain entry must be a string or list of strings"
            )
    return tuple(chain_entries)


def _parse_loop_roles(
    component: str,
    item_id: str,
    entry: dict[str, object],
    steps: tuple[str, ...],
    source: str,
) -> tuple[tuple[str, tuple[str, ...]], ...]:
    raw = entry.get("roles")
    if "roles" not in entry:
        raise ManifestError(
            f"{source}: component '{component}' item '{item_id}' field 'roles' is required"
        )
    if not isinstance(raw, dict):
        raise ManifestError(
            f"{source}: component '{component}' item '{item_id}' field 'roles' must be an object"
        )
    roles: dict[str, tuple[str, ...]] = {}
    for role_name, target_steps in raw.items():
        if not isinstance(role_name, str) or not role_name or not _ITEM_ID_PATTERN.fullmatch(role_name):
            raise ManifestError(
                f"{source}: component '{component}' item '{item_id}' role name must match pattern, got {role_name!r}"
            )
        if not isinstance(target_steps, list) or not target_steps:
            raise ManifestError(
                f"{source}: component '{component}' item '{item_id}' role {role_name!r} must be a non-empty list of steps"
            )
        role_targets: list[str] = []
        for step in target_steps:
            if not isinstance(step, str) or not step or not _ITEM_ID_PATTERN.fullmatch(step):
                raise ManifestError(
                    f"{source}: component '{component}' item '{item_id}' role {role_name!r} step must match pattern, got {step!r}"
                )
            if step not in steps:
                raise ManifestError(
                    f"{source}: component '{component}' item '{item_id}' role {role_name!r} target {step!r} "
                    "must name a declared step of the loop"
                )
            if step in role_targets:
                raise ManifestError(
                    f"{source}: component '{component}' item '{item_id}' role {role_name!r} "
                    f"repeats target {step!r}"
                )
            role_targets.append(step)
        roles[role_name] = tuple(role_targets)
    return tuple(roles.items())


def _parse_install_requirement(
    comp_name: str,
    item_id: str,
    item_entry: dict[str, object],
    source: str,
) -> InstallRequirement | None:
    """Parse the optional exact-pinned external program an item needs."""
    if "install_requirement" not in item_entry:
        return None
    location = (
        f"{source}: component '{comp_name}' item '{item_id}' field 'install_requirement'"
    )
    raw = item_entry["install_requirement"]
    if not isinstance(raw, dict) or set(raw) != {"package", "version"}:
        raise ManifestError(
            f"{location} must be an object with exactly 'package' and 'version'"
        )
    package = raw["package"]
    version = raw["version"]
    if not isinstance(package, str) or not package:
        raise ManifestError(f"{location} 'package' must be a non-empty string")
    if not isinstance(version, str) or not _PIN_PATTERN.fullmatch(version):
        raise ManifestError(
            f"{location} 'version' must be an exact-semver string, got {version!r}"
        )
    return InstallRequirement(package=package, version=version)


def _parse_requirements(
    component: str, item_id: str, entry: dict[str, object], source: str
) -> tuple[str, ...]:
    raw = entry.get("requires")
    if raw is None:
        return ()
    if not isinstance(raw, list):
        raise ManifestError(
            f"{source}: component '{component}' item '{item_id}' field 'requires' must be a list"
        )
    requirements: list[str] = []
    for required_id in raw:
        if (
            not isinstance(required_id, str)
            or not required_id
            or not _ITEM_ID_PATTERN.fullmatch(required_id)
        ):
            raise ManifestError(
                f"{source}: component '{component}' item '{item_id}' requirement ids must match pattern, got {required_id!r}"
            )
        if required_id in requirements:
            raise ManifestError(
                f"{source}: component '{component}' item '{item_id}' has duplicate requirement {required_id!r}"
            )
        requirements.append(required_id)
    return tuple(requirements)


def _validate_catalog_requirements(
    components: dict[str, tuple[CatalogItem, ...]], source: str
) -> None:
    """Validate ``requires`` as one catalog-wide graph across Components (ADR-036)."""
    component_by_id = {
        item.id: component
        for component, items in components.items()
        for item in items
    }
    item_by_id = {item.id: item for items in components.values() for item in items}

    for component, items in components.items():
        for item in items:
            for required_id in item.requires:
                if required_id == item.id:
                    raise ManifestError(
                        f"{source}: component '{component}' item '{item.id}' cannot require itself"
                    )
                required = item_by_id.get(required_id)
                if required is None:
                    raise ManifestError(
                        f"{source}: component '{component}' item '{item.id}' requires unknown item {required_id!r}"
                    )
                if required.kind == "development-loop":
                    raise ManifestError(
                        f"{source}: component '{component}' item '{item.id}' cannot require development loop {required_id!r}"
                    )

    visiting: list[str] = []
    visited: set[str] = set()

    def visit(item_id: str) -> None:
        if item_id in visited:
            return
        if item_id in visiting:
            cycle_start = visiting.index(item_id)
            cycle = [*visiting[cycle_start:], item_id]
            raise ManifestError(
                f"{source}: component '{component_by_id[cycle[0]]}' dependency cycle: {' -> '.join(cycle)}"
            )
        visiting.append(item_id)
        for required_id in item_by_id[item_id].requires:
            visit(required_id)
        visiting.pop()
        visited.add(item_id)

    for items in components.values():
        for item in items:
            visit(item.id)


def _parse_optional_overlay_src(
    component: str,
    item_id: str,
    field: str,
    entry: dict[str, object],
    source: str,
) -> str | None:
    if field not in entry:
        return None
    return _parse_catalog_path(component, item_id, field, entry[field], source)


def _parse_catalog_path(
    component: str, item_id: str, field: str, value: object, source: str
) -> str:
    if not isinstance(value, str) or not value:
        raise ManifestError(
            f"{source}: component '{component}' item '{item_id}' path field '{field}' must be a non-empty string"
        )
    if (
        value.startswith("/")
        or value.startswith("\\")
        or "\\" in value
        or any(seg == ".." for seg in value.split("/"))
    ):
        raise ManifestError(
            f"{source}: component '{component}' item '{item_id}' path field '{field}' must be a relative path without '..', got {value!r}"
        )
    return value
