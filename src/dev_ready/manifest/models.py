"""Data models for the upstream pin manifest."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from types import MappingProxyType
from typing import cast

from dev_ready.catalog_effects import CatalogEffect

RETIRED_LOOP_ITEM_IDS = frozenset(
    {"spec-loop", "tdd", "diagnosing-bugs", "code-review", "setup-all"}
)

# The Components a Catalog Item can be written under, in manifest order. The
# loader rejects any other key, so this tuple is the complete set — iterate it
# instead of restating the literal at a call site.
CATALOG_COMPONENTS: tuple[str, ...] = ("skills", "docs")

# Overlay Infrastructure skills every generated project ships unconditionally:
# the authored `deploy` (ADR-034), `verify` (ADR-037), `guide` (ADR-039),
# `second-review` (ADR-040), and Owner's Judgement skills (ADR-043), and the
# vendored official Stack Skills (ADR-038). No Catalog Item id
# or development-loop step may reuse one of these names.
BUILTIN_SKILL_NAMES: tuple[str, ...] = (
    "deploy",
    "verify",
    "guide",
    "second-review",
    "project-goals",
    "design-principles",
    "empirical-research",
)
STACK_SKILL_NAMES: tuple[str, ...] = (
    "fastapi",
    "sqlmodel",
    "shadcn",
    "router-core",
    "react-router",
    "router-query",
)
INFRASTRUCTURE_SKILL_NAMES: tuple[str, ...] = BUILTIN_SKILL_NAMES + STACK_SKILL_NAMES
_UNSET = object()


@dataclass(frozen=True)
class UpstreamPin:
    """One pinned upstream source (repo at an exact commit).

    `exclude` lists source paths filtered out prior to `tarfile` extraction
    with `filter="data"` — notably dangling symlinks into `.venv/` that
    `filter="data"` rejects as escaping destination (ADR-002, ADR-032).

    `prune` = paths that extract cleanly but do not belong in a user project
    (curated, reviewed at bump time), vs `exclude` = broken-by-design paths (ADR-006).
    """

    repo: str
    ref: str
    commit: str
    license: str
    verified_at: str | None = None
    exclude: tuple[str, ...] = ()
    prune: tuple[str, ...] = ()


@dataclass(frozen=True)
class ItemPath:
    src: str
    dest: str


@dataclass(frozen=True)
class VendoredPin:
    """One pinned vendored source (external repo at an exact commit).

    `repo` is in `owner/name` shape. `commit` is a 40-char lowercase hex sha.
    `license` is a non-empty SPDX-style string (e.g. "MIT"). `paths` maps each
    upstream source path (relative to the cloned repo root) to its destination
    path under `templates/` (relative to the repo root) — literal path pairs,
    no gitwildmatch patterns.
    """

    repo: str
    commit: str
    license: str
    paths: tuple[ItemPath, ...]
    executable: tuple[str, ...] = ()


@dataclass(frozen=True)
class InstallRequirement:
    """An external program a selected item needs, pinned to an exact version.

    dev-ready never installs it. The Generation Skill installs `package` at
    `version` only with the user's consent (ADR-002, ADR-035).
    """

    package: str
    version: str


@dataclass(frozen=True)
class ContainerImage:
    """An official container image a generated project runs, pinned by tag and digest.

    The Browser Tool and the Secret Scan run from these (ADR-039). Docker pulls
    by `digest`; `tag` keeps the pin readable.
    """

    repository: str
    tag: str
    digest: str

    @property
    def reference(self) -> str:
        """The exact `docker run` reference: repository, tag, and digest."""
        return f"{self.repository}:{self.tag}@{self.digest}"


@dataclass(frozen=True)
class DefaultSet:
    """Manifest-declared default selection produced when no selection flags are passed."""

    development_loop: str


@dataclass(frozen=True)
class CatalogItem:
    id: str
    description: str
    mode: str
    license: str
    title: str | None = None
    status: str | None = None
    mount: str | None = None
    kind: str = "enhancement"
    steps: tuple[str, ...] = ()
    choose_when: tuple[str, ...] = ()
    paths: tuple[ItemPath, ...] = ()
    pin: str | None = None
    effect: CatalogEffect | None = None
    vendored_repo: str | None = None
    requires: tuple[str, ...] = ()
    invocation: str | None = None
    chain: tuple[str | tuple[str, ...], ...] = ()
    role_bindings: tuple[tuple[str, tuple[str, ...]], ...] = ()
    convention: str | None = None
    install_requirement: InstallRequirement | None = None

    @property
    def display_name(self) -> str:
        """The user-facing name, falling back to the stable identifier."""
        return self.title or self.id

    @property
    def roles(self) -> Mapping[str, tuple[str, ...]]:
        """The immutable mapping from mount roles to this flow's steps."""
        return MappingProxyType(dict(self.role_bindings))


class ComponentCatalog(dict[str, tuple[CatalogItem, ...]]):
    """The catalog every module queries: items, default set, and container images.

    Callers take this type, not the bare mapping it subclasses — the extra axes
    are part of the interface, and every question they get asked is answered
    here rather than re-derived at the call site.
    """

    def __init__(
        self,
        components: Mapping[str, tuple[CatalogItem, ...]],
        default_set: DefaultSet | None = None,
        announced_loops: Iterable[CatalogItem] = (),
        images: Mapping[str, ContainerImage] | None = None,
    ) -> None:
        super().__init__(components)
        self.default_set = default_set
        self.announced_loops = tuple(announced_loops)
        self.images: Mapping[str, ContainerImage] = MappingProxyType(dict(images or {}))
        loops = tuple(
            item for item in self.all_items() if item.kind == "development-loop"
        )
        self.development_loop_ids = tuple(item.id for item in loops)
        self.development_loop_steps = {item.id: item.steps for item in loops}

    @classmethod
    def replace(
        cls,
        catalog: ComponentCatalog,
        *,
        components: Mapping[str, tuple[CatalogItem, ...]] | None = None,
        default_set: DefaultSet | None | object = _UNSET,
        announced_loops: Iterable[CatalogItem] | None = None,
        images: Mapping[str, ContainerImage] | None = None,
    ) -> ComponentCatalog:
        """Copy a catalog, replacing only explicitly supplied axes."""
        resolved_default_set = (
            catalog.default_set
            if default_set is _UNSET
            else cast(DefaultSet | None, default_set)
        )
        return cls(
            components if components is not None else catalog,
            resolved_default_set,
            announced_loops if announced_loops is not None else catalog.announced_loops,
            images if images is not None else catalog.images,
        )

    def all_items(self) -> tuple[CatalogItem, ...]:
        """Every declared item, in Component then declaration order."""
        return tuple(
            item
            for component in CATALOG_COMPONENTS
            for item in self.get(component, ())
        )

    def item_ids(self, component: str) -> frozenset[str]:
        """Every id declared under one Component."""
        return frozenset(item.id for item in self.get(component, ()))

    def by_component(self, item_ids: Iterable[str]) -> dict[str, frozenset[str]]:
        """Split one flat id set into the Component each id is written under."""
        wanted = frozenset(item_ids)
        return {
            component: frozenset(
                item.id for item in self.get(component, ()) if item.id in wanted
            )
            for component in CATALOG_COMPONENTS
        }

    def loops(self) -> tuple[CatalogItem, ...]:
        """Every Engineering Flow declared in the catalog."""
        return tuple(
            item for item in self.all_items() if item.kind == "development-loop"
        )

    @property
    def default_development_loop(self) -> str:
        """The Default Set's loop, or '' for a catalog that declares no Default Set."""
        return self.default_set.development_loop if self.default_set is not None else ""


@dataclass(frozen=True)
class Manifest:
    """Validated content of manifest.json."""

    manifest_version: int
    upstream: dict[str, UpstreamPin]
    overlay_version: str
    components: ComponentCatalog
    default_set: DefaultSet
    vendored: tuple[VendoredPin, ...] = ()

    @property
    def images(self) -> Mapping[str, ContainerImage]:
        """Pinned container images, by id (also on `components`)."""
        return self.components.images
