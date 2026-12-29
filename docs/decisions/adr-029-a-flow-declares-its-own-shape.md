# ADR-029: An Engineering Flow declares its own chain and its own mount roles

- Status: **Accepted** (2026-08-20, CEO Moofon). Targets v0.12. Amends [ADR-018](adr-018-spec-loop-spine-and-default-set.md)'s Mount Point decision, which named a skill directly, and supplies the field [ADR-024](adr-024-engineering-flow-selection-spine.md)'s 2026-08-18 amendment needed but did not define. [ADR-026](adr-026-setup-project-is-project-infrastructure.md) is unchanged and load-bearing here.
- Amended 2026-12-29: since Superpowers 7.1.0, brainstorming hands over to writing-plans directly and isolation happens when execution starts, so its `chain` is brainstorming → writing-plans → using-git-worktrees → **subagent-driven-development *or* executing-plans** → …
- Context: v0.11 shipped one Engineering Flow, so every question of the form "which step does this attach to?" could be answered with that flow's own skill name. FR-47 adds a second flow whose twelve skills share no name with the first's. Four facts were measured on 2026-08-20, during the v0.12 Phase 2 `grill-with-docs` session and before any code was written.
  - **The manifest stops loading the moment a second flow exists.** Seventy-eight Catalog Items declare a `mount` — 74 Design References plus `react-doctor`, `security-audit`, `webapp-testing`, and `frontend-design` — and its value is always `code-review`, `tdd`, or `implement`. `manifest/loader.py:167-172` requires every mount to name a step of **every** development loop. `obra/superpowers` ships `test-driven-development`, `requesting-code-review`, `executing-plans`, and `subagent-driven-development`; it ships nothing called `code-review`, `tdd`, or `implement`. The failure is not one red test, it is `ManifestError` from every test that loads the catalog. `overlay/rendering.py:141-144` then raises `OverlayError` for the same reason at generation time, so relaxing the loader alone moves the failure from the maintainer to the user.
  - **The chain is already hardcoded, in the one place no test can read it.** `overlay/rendering.py:31-56` holds `_FLOW_GUIDANCE`, a dict keyed by flow id whose `rules` value is a Python string containing the sentence `setup-project` → `grill-with-docs` → `to-spec` → `to-tickets` → `implement` → `improve-codebase-architecture`. Phase 2 must write a second such string for `superpowers`, and that one contains a fork.
  - **The guard ADR-024 specified cannot be written.** It asks the frontmatter test to assert the declared `invocation` against every step a flow ships. `mattpocock` declares `user` and ships twelve steps, of which six declare `disable-model-invocation: true` and six do not. Measured across all twelve template directories: the six that declare it are exactly the chain entries plus `setup-matt-pocock-skills`; the six that do not are the tools. `steps` holds all twelve and nothing separates them, so the list the test needs does not exist as data.
  - **Superpowers' chain forks and mattpocock's does not.** Upstream's declared order is brainstorming → using-git-worktrees → writing-plans → **subagent-driven-development *or* executing-plans** → test-driven-development → requesting-code-review → finishing-a-development-branch. A chain field that cannot express a choice cannot describe this flow.
- Decision: the flow owns the answers to "what order?" and "which step plays this part?", and both become manifest data.
  - **A development-loop Catalog Item declares `chain`** — the ordered entries of its [[Flow Chain]]. An entry is a step id, or a list of step ids when the flow offers a choice at that position. `chain` entries must be a subset of `steps`; the loader asserts it. **`setup-project` is not a `chain` entry.** It is unconditional non-catalog infrastructure under ADR-026, and rendering prepends it to every flow, so listing it would put one fact in two places and let them disagree.
  - **A development-loop Catalog Item declares `roles`** — a mapping from role name to the set of its own steps that play that part. `mattpocock` maps `build → [implement]`, `test → [tdd]`, `review → [code-review]`. `superpowers` maps `build → [subagent-driven-development, executing-plans]`, `test → [test-driven-development]`, `review → [requesting-code-review]`.
  - **A mounted Enhancement declares a role, never a step.** `mount: "implement"` becomes `mount: "build"`. The value space stops being one flow's vocabulary and becomes a vocabulary both flows implement.
  - **A role resolves to a set, not to one step.** `build` covers both branches of the superpowers fork, so `mounted_enhancements` emits one destination per resolved step and an enhancement reaches the user whichever branch they take. Every other role resolves to a set of one. The duplication is in the repository, not in the user's session: a user takes one branch.
  - **The loader validates in both directions.** Every role a mounted item names is declared by every flow — the same strength `loader.py:167-172` has today, restated in role space. Every role a flow declares resolves to steps that flow actually ships. The second half is new, and it is what turns a typo like `test-driven-developement` into a load-time error instead of an `OverlayError` in a user's terminal.
  - **Every step id must have a `paths` entry whose destination leaf equals it.** ADR-024's amendment asserts this rule already exists; it does not. Verified on 2026-08-20 by appending `this-skill-does-not-exist` to `mattpocock`'s `steps` — the manifest loaded without complaint. `_parse_item_kind_and_steps` (`loader.py:797-843`) checks the list is non-empty, that each entry matches the id pattern, and that no entry repeats; it never reads `paths`. **The rule runs in one direction only.** `mattpocock` declares one path that is not a step, `claude/mattpocock` → `docs/agents`, and `superpowers` will declare twelve whose leaf is `LICENSE`. The rule passes today's data unchanged.
  - **The frontmatter guard is asymmetric, and each half is separately true.** `invocation: user` asserts that every **chain entry** declares `disable-model-invocation: true`. `invocation: model` asserts that **no shipped step** declares it. A symmetric rule fails on `setup-matt-pocock-skills`, which declares the flag and is not a chain entry — `setup-project` reaches it and nothing follows it. Verified: `mattpocock`'s five chain entries all declare the flag, and none of superpowers' twelve does.
  - **The generated chain sentence renders from `chain` and `invocation` together, and describes its head separately.** `setup-project` declares `disable-model-invocation: true` and heads every chain, so a `superpowers` project's chain is a user-invoked head followed by model-invoked entries. A sentence claiming the agent starts every step is false about entry zero, in the flow where it would otherwise be true of everything else.
- Considered options:
  - **A per-flow map on each mounted item** (`mount: {"mattpocock": "implement", "superpowers": "executing-plans"}`) — rejected. It needs no loader change and no new flow field, and it is the cheaper edit today. It fails at the third flow: FR-48 is already scheduled for v0.13, and adding it would mean editing 78 items again. Roles put the per-flow knowledge in the one place that changes when a flow is added.
  - **Mounting into the flow's guidance instead of into a skill file** — rejected. It removes the coupling entirely, but it moves the reminder away from the moment it applies, which is the whole point ADR-018 recorded, and it silently changes what a `mattpocock` project has received since v0.11.
  - **Dropping a mount that the selected flow cannot satisfy** — rejected. A user who selects a Design Reference and never sees it referenced has lost data with no message.
  - **Keeping the guard whole-set and weakening it to "at least one step declares the flag"** — rejected. It needs no `chain` field, and it would not notice upstream removing the flag from `implement`, which is the drift on the `mattpocock` side worth catching.
  - **Deriving the chain by name** rather than declaring it — rejected. It is the same class of mistake as deriving the subagent axis from a directory name: a claim about meaning resting on a string.
- Consequences: `mount` values change on 78 Catalog Items. Seventy-four regenerate from one line in `scripts/sync_design_references.py:78`; four skills are edited by hand. `_FLOW_GUIDANCE` shrinks but does not disappear — the chain sentence renders from data, while each flow's convention paragraph and its `setup-project` contribution stay authored prose keyed by flow id, and `_selected_flow_guidance` still raises `OverlayError` for a flow with no entry. `mounted_enhancements` gains the resolved flow as an input, because a role cannot be resolved without knowing which flow was selected. The Generation Skill stops stating a chain at all: with `chain` as data rendered into `AGENTS.md` and `docs/agents/<flow-id>.md`, a third prose copy in `skills/dev-ready/SKILL.md` is a drift surface with no guard, and it would need editing again at FR-48. v0.12's plan called Phase 2 a data-only addition; this decision is why that is no longer true.

---

## 2026-08-29 amendment — Flow Convention and Setup Contribution leave Python

Decided in the v0.13 Phase 4 `improve-codebase-architecture` grilling. The
decision itself is unchanged: a flow still declares its chain and its mount
roles as catalog data, and the generated chain sentence still renders from
`chain` and `invocation`. What this amendment completes is the leftover the
Consequences paragraph recorded for v0.12.

v0.12 moved the structurally constrained half (`chain`, `roles`, `invocation`)
into the manifest and left two authored paragraphs keyed by flow id in overlay
Python. A valid catalog loop with no dict entry therefore crashed generation
(`OverlayError: flow guidance is missing`). That is the recorded-consequence
ADR-024 bought and the code did not deliver: adding an Engineering Flow is a
data change plus assets, not a Python edit.

- **A development-loop Catalog Item may declare `convention` and
  `setup_contribution`.** Each is an optional non-empty source path, relative
  to the overlay templates root, naming a literal markdown asset. Overlay reads
  the file to fill the existing `AGENTS.md` and Setup Step tokens and never
  copies it to a destination path. Omitted means empty extras; an empty string
  is `ManifestError`. An Enhancement and an Announced Flow cannot declare
  either field.
- **The files contain only the extra prose.** Python still composes the
  `## Engineering Flow` heading and the chain sentence from catalog data. The
  [[Flow Convention]] is concatenated after that sentence; the
  [[Setup Contribution]] is the Setup Step token. A missing declared file is
  `OverlayError` at generation, the same class as any other missing overlay
  asset, not a missing dict key.
- **The assets live in an overlay-only package root**, one directory per flow
  id, outside the three trees ADR-026 already split (vendored skills, flow-copied
  project docs, original skills). Nothing in that root is a `paths` destination.
- **Absence is empty, not an error.** A fixture loop that declares `chain` and
  `invocation` and neither extra generates: `AGENTS.md` carries the chain
  sentence alone, and the Setup Step carries no flow section. `superpowers`
  declares a Flow Convention and omits the Setup Contribution; `mattpocock`
  declares both.

Considered and rejected: keeping the Python dict and only mapping a missing key
to empty (Phase 5 would still edit Python); looking up files by flow id with no
manifest field (a typo silently ships chain-sentence-only `AGENTS.md`); putting
the extras under a flow's copied `docs/agents` directory (they would appear as
project files); collapsing the convention into the per-flow explainer (that
changes generated `AGENTS.md`, which this phase must not); adding prose fields
on `CatalogItem` (relocates a second catalog of strings into the loader). No
new ADR: this is the unpaid remainder of ADR-024 as named by this ADR's own
Consequences, not a new trade-off.

---

## 2026-08-30 amendment — a step's template source is manifest data, not its id

Decided in the v0.13 Phase 5 `grill-with-docs` session, run against
`addyosmani/agent-skills` read at `d2c37ef6225dd8726cdd369a8030307f48592d26`
before anything was written about it. The decision itself is unchanged: a flow
still declares its chain, its roles, and its invocation as catalog data. What
this amendment fixes is a convention this ADR left implicit and the third flow
falsifies.

### Two upstreams claim one step id

This ADR's rule "every step id must have a `paths` entry whose destination leaf
equals it" is about the **destination**. It says nothing about the source, and
the codebase filled that gap with a convention: a step's template files live at
`templates/claude/skills/<step-id>/`, which
`tests/unit/test_flow_frontmatter.py` hardcodes as `_step_skill_path`.

The convention holds only while step ids are globally unique across upstreams.
Measured 2026-08-30: `obra/superpowers` and `addyosmani/agent-skills` both ship
a skill named `test-driven-development`, with different content. It is the only
collision between the three flows, and one is enough — the templates namespace
is flat, so the second upstream's file cannot be vendored without overwriting
the first's, and the byte-identity guard would then fail for whichever flow lost.

The destination is not in conflict. A user selects one flow, so
`.agents/skills/test-driven-development` is unambiguous in any generated
project. The conflict exists only inside dev-ready's own templates tree.

### The decision

**A step's template source is read from that step's `paths` entry, never
derived from its id.** The `paths` entry already carries both halves; the
frontmatter guard and every other consumer resolve the source through it, and
the id → source convention is deleted rather than special-cased.

**A colliding step is vendored under an upstream-qualified source directory**,
its destination leaf unchanged. `addyosmani`'s copy is vendored to
`templates/claude/skills/addyosmani-test-driven-development` and generated to
`.agents/skills/test-driven-development`; superpowers' copy is untouched. The
source name is dev-ready's bookkeeping and is not a rename of the skill: FR-16
compares directory contents, and the shipped `SKILL.md` still declares
`name: test-driven-development`.

- **Considered: namespacing the whole templates root per flow**
  (`templates/claude/skills/<flow-id>/<step>/`) — the better architecture and
  rejected for this phase. It is the same seam, applied consistently rather than
  at the collision, but it rewrites every flow's `paths`, the vendored-drift
  job's expectations, and the Skill Link source resolution, in a phase whose job
  is vendoring. It is a Phase 4-shaped deepening and is recorded here as the
  next candidate rather than done now.
- **Considered: dropping `addyosmani`'s `test-driven-development`** — rejected.
  It is a chain entry and the `test` role; the flow cannot be described without
  it.
- **Considered: renaming the destination** so both could coexist in one project
  — rejected. No project holds two flows, so it pays a user-visible cost for a
  maintainer-side problem.

Consequences: `_step_skill_path` stops existing as a convention and becomes a
`paths` lookup, which is the same class of fix the 2026-08-29 amendment applied
to `_FLOW_GUIDANCE` — a rule the code encoded as a Python-side assumption
rather than as data. A fourth upstream sharing a step id with any earlier one
now costs a source directory name and nothing else. The flat templates root
survives this version and is named as the standing candidate for the next
architecture pass.
