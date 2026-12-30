# dev-ready

Domain glossary for dev-ready — an Agent Skill and non-interactive CLI that
scaffolds AI-assisted-development-ready FastAPI projects from a pinned upstream
template plus a curated overlay. Glossary only: no implementation details, no
specs. Decisions live in `docs/decisions/`.

## Language

### Methodology

**Handoff Protocol**:
The macro, cross-role collaboration mechanism for a multi-agent team: role
definitions, handoff sequence, review gates, and loop rules (ADR-007).
**Retired.** Removed from generated projects in v0.9 (ADR-020) and retired as
this repository's own practice by ADR-021.
_Avoid_: workflow, team workflow, agent workflow, multi-agent flow

**Protocol Configuration**:
The runtime description of a Handoff Protocol. Retired with the Handoff Protocol
in v0.9 (ADR-020).
_Avoid_: rendered role table, workflow config

**Spec Loop**:
The micro, within-session development loop one agent follows for one task:
grill → spec → (optional tickets) → implement (TDD, review). Every generated
project includes an [[Engineering Flow]] built around spec-driven work (ADR-018,
ADR-024), and this repository itself develops on `grill-with-docs → to-spec →
implement` (ADR-021, amended by ADR-032).
_Avoid_: spec-workflow, Pocock workflow, dev workflow, spine, backbone

**Engineering Flow**:
The development method a generated project is built around, selected via `--flow`
and recorded in `.dev-ready.json` (`mattpocock`, `superpowers`,
`addyosmani`, or `pstack`). Named for its upstream author because what distinguishes flows is
who authored their steps and invocation style rather than whether they are
spec-driven (ADR-024, ADR-032). `pstack` keeps its author's own name for it
(ADR-045).
_Avoid_: development loop (as a user-facing word), workflow, methodology,
pipeline, spine

**Announced Flow**:
An [[Engineering Flow]] marked `coming-soon` in manifest fixtures before it
ships, partitioned into `announced_loops` at load so selection machinery never
treats a non-selectable entry as a [[Catalog Item]] (ADR-024). No shipped item
currently carries `status`, while the loader and `--flow` exit-2 branch remain
covered by unit fixtures.
_Avoid_: placeholder item, disabled item, stub flow, future flow

**Flow Chain**:
The ordered steps of an [[Engineering Flow]], declared in that flow's `chain`
field and rendered into `AGENTS.md` (ADR-029, ADR-032). A **default path, not a
rule** — a trivial change adding no observable behaviour may start partway along
it. Supporting tools invoked inside a step (`tdd`, `code-review`) are not chain
entries. A chain may hold one entry when that entry is a [[Playbook Router]]
(ADR-045).
_Avoid_: pipeline, stages, phase order

**Playbook Router**:
A [[Flow Chain]] entry that chooses the steps for each task itself, as
`poteto-mode` does in `pstack` by picking one of its playbooks. It carries the
`build` and `review` roles, so every selected [[Enhancement]] reaches the
playbooks through it (ADR-045).
_Avoid_: orchestrator, dispatcher, meta-skill

**Flow Convention**:
The optional extra prose an [[Engineering Flow]] adds after its rendered
[[Flow Chain]] sentence in the generated `AGENTS.md`. Declared as a template
path on the development-loop [[Catalog Item]] and interpolated during overlay
rendering.
_Avoid_: flow guidance, guidance dict, convention paragraph

**Flow Invocation**:
Who starts a [[Flow Chain]]'s entries — `user` (every chain entry declares
`disable-model-invocation: true`, as in `mattpocock` and `pstack`) or `model` (no shipped
step declares it, as in `superpowers` and `addyosmani`), guarded by an
asymmetric frontmatter test (ADR-024, ADR-029).
_Avoid_: trigger mode, auto-invoke, activation, enforcement

**Step Source**:
Where a vendored step's files live inside dev-ready's own templates tree, read
from that step's `paths` entry and never derived from the step id so identically
named skills from different upstreams never collide in the package (ADR-029).
_Avoid_: skill path, template path, vendor dir, skill folder

**Flow Guide**:
The per-[[Engineering Flow]] usage guide that maps one fixed set of development
situations (tiny change, single-session feature, multi-session feature, huge or
ambiguous goal, bug or regression, first deployment, each deployment, unsure) to
that flow's skills, naming only skills a generated project contains (ADR-033).
_Avoid_: flow intro, cheat sheet, playbook, routing table

**Flow Selection Criteria**:
The plain-language comparison that tells a user which [[Engineering Flow]] to
pick: who decides the next step (the user or the agent), which situations the
flow suits best, and where its work ends. It names no skill ids and no
jargon, so a non-engineer can choose from it. The recommendation follows
fixed rules applied to what the user said they are building, falling back to
`mattpocock` (ADR-035, amended by ADR-039, replacing the verbatim
`choose_when` quoting of ADR-024).
_Avoid_: flow recommendation, flow comparison, which-flow guidance, pick-this-if

**Workflow**:
Reserved exclusively for GitHub Actions workflow files (`ci.yml`, `release.yml`,
`upstream-bump.yml`, `vendored-bump.yml`).

### Catalog & Overlay

**Component**:
An internal manifest grouping (`skills`, `docs`) that determines where a
[[Catalog Item]]'s files are written. Never a user-facing flag or prompt.
_Avoid_: agents (as a component name); using it for anything a user picks

**Catalog Item**:
An individually selectable unit declared as data in `manifest.json` (ADR-010,
ADR-032) — either an [[Engineering Flow]] (`--flow`) or an [[Enhancement]]
(`--with`).
_Avoid_: skill entry, module, addon

**Project Name**:
The ASCII identifier (`[A-Za-z0-9][A-Za-z0-9_-]*`) written into `.env` and the
provenance stamp. Distinct from the [[Project Folder]]: the
[[Generation Skill]] derives it from what the user calls the project and states
it in one sentence rather than asking for it.
_Avoid_: app name, slug, folder name

**Project Folder**:
The absolute path the project is generated into, named as the user chose. The
[[Generation Skill]] recommends an ASCII name, because Docker cannot build from a
path in other scripts, but honours a name such as `~/Desktop/測試devReady` after
one warning. It confirms it can write there before generating, and never
generates elsewhere to move the result afterwards.
_Avoid_: destination, output dir, workspace

**Generation Intent**:
The pure resolved model (`Answers` + `ProjectSelection`) holding `project_name`,
`target_dir`, chosen [[Engineering Flow]], and selected `--with` items for one
`init` run.
_Avoid_: answers model, canonical intent

**Generation Skill**:
The skill package distributed at `skills/dev-ready/` (`SKILL.md` plus
`references/`) and installed into the user's coding agent via
`npx skills add MoofonLi/dev-ready --skill dev-ready` (ADR-032, FR-60). It is
dev-ready's primary entry point: it converses in the user's language, resolves
the [[Must-Ask]]s, runs one version-pinned `uvx dev-ready==X.Y.Z init` command,
fills [[Project Context]], walks superuser and flow setup before first start,
offers an initial Git commit, records the [[Deployment Route]], and provides
[[Update Mode]].
_Avoid_: setup skill, init skill, bootstrap skill, generate skill

**Project Context**:
The `## Project context` section at the end of a generated `AGENTS.md` recording
what the project builds, who it serves, sensitive data, the chosen
[[Engineering Flow]] and why, design direction, [[Deployment Route]], and
communication language (ADR-032, ADR-034). Written by the [[Generation Skill]] and maintained whenever
project configuration changes; never holds passwords or secret values.
_Avoid_: project profile, project memory, user settings, custom section

**Conversation Language**:
The language the user picks in the [[Generation Skill]]'s very first question,
before anything else is asked. Every later message in that conversation uses
it, and it is recorded in [[Project Context]] so later sessions in the
generated project keep it.
_Avoid_: locale, UI language, detected language

**Update Mode**:
The [[Generation Skill]]'s Git-backed procedure (`references/update.md`) for
refreshing `.agents/skills/` in a stamp-v6 project: regenerate at the recorded
selection into a temporary directory, replace untouched skills, prompt with a
diff for locally modified skills, and never touch application code, `.env`, or
[[Project Context]] (ADR-032, FR-60). It points out a `.env` that Git tracks and
stops tracking it only with consent (ADR-042).
_Avoid_: upgrade (the retired CLI command), sync, migrate, refresh command

**Must-Ask**:
One of the eight fixed questions the [[Generation Skill]]'s interview must
resolve before proposing an `init` command ([[Conversation Language]] first,
then what is being built / who it serves / sensitive data, [[Project Folder]],
flow steering preference, coding tools, look and design language, the
[[Scenario Bundle]], and [[Deployment Route]]), asked one at a time in plain
language with a recommended answer (ADR-035, amended by ADR-036 and ADR-040). An obligation to resolve
rather than repeat if already stated.
_Avoid_: required question, mandatory prompt, questionnaire item

**Scenario Bundle**:
The single [[Must-Ask]] step that groups optional [[Enhancement]]
recommendations around what the user's app does and the outcomes each helper
provides, rather than asking one question per skill (ADR-036, amended by
ADR-037). Real-browser and live-stack verification moves out of this bundle into
unconditional [[Overlay Infrastructure]] via the [[Verify Skill]].
It leaves out a helper that repeats what the chosen [[Engineering Flow]] already
covers, unless the user asks for it (ADR-045).
_Avoid_: optional checklist, skill-by-skill prompt, add-on menu

**Enhancement**:
An optional [[Catalog Item]] selected via `--with`, optionally declaring a
[[Mount Point]] (`build`, `test`, or `review`).
_Avoid_: plugin, extra, addon, optional skill

**Plugin Distribution**:
Packaging the dev-ready repository root as an installable skills-only plugin
across Claude, Codex, Antigravity, and IBM Bob from the single
`skills/dev-ready/` source alongside `npx skills add`, without gating releases
on external storefront review queues (ADR-036).
_Avoid_: forked skill copy, storefront-gated release

**Deploy Skill**:
The dev-ready-authored, user-invoked `deploy` skill in every generated project
(ADR-034). It configures production Secrets and Variables for the recorded
[[Deployment Route]], runs pre-flight checks, triggers and health-checks each
deployment, and tags it by date.
_Avoid_: release skill, ship skill, publish

**Verify Skill**:
The dev-ready-authored, built-in `verify` skill shipped in every generated
project (ADR-037), invoked by the agent before claiming observable work is
complete and available to the user on demand via `/verify`. It exercises the
live local stack, runs deterministic checks and database-migration alignment,
captures visual and check proof, and produces [[Verification Evidence]].
_Avoid_: webapp-testing (the third-party toolkit removed in v1.6), manual QA checklist, test reminder

**Start Script**:
The dev-ready-authored `.agents/start/start_app.py` shipped in every generated
project (ADR-039, as amended), deliberately a plain script rather than a skill.
The agent runs it when the user asks to start the app, at the end of setup, and
when the [[Verify Skill]] finds the stack down; `AGENTS.md` names it. It brings
the local stack up and proves `http://localhost:8000` answers, owning first
start and port-conflict diagnosis; the [[Verify Skill]] only observes.
_Avoid_: Start Skill, `/start`, launcher, `dev-ready start`, first-start commands

**Guide Skill**:
The dev-ready-authored, built-in `guide` skill shipped in every generated
project (ADR-039) that tells the user, in their own language, which flow,
skills, and tools the project has, how the [[Flow Chain]] runs, and where the
work currently stands. The [[Generation Skill]]'s hand-off map comes from the
same inventory.
_Avoid_: help, cheat sheet, skill list, `/help`

**Browser Tool**:
The pinned, project-configured browser-automation MCP server (Playwright MCP
from its official container image) that lets the agent drive and screenshot
the running app as part of [[Verification Evidence]] (ADR-039).
_Avoid_: webapp-testing, browser skill, crawler, scraper

**Test Site**:
A second, temporary copy of a generated project's app with a new, empty
database server and a Mailpit of its own, run by the [[Verify Skill]]'s
`test_site.py`. Browser tests, and any browser walk that creates or changes
records, happen there; the owner's site is only looked at. It never holds the
owner's data: a fault is found in the real database and reproduced here by
entering the same case. Only what carries its own mark is ever replaced or
removed.
_Avoid_: staging, sandbox, test environment, second stack

**Secret Scan**:
The pinned gitleaks check that looks for committed or about-to-be-committed
credentials, run by the [[Verify Skill]] over the working tree and by the
[[Deploy Skill]] over git history before any push (ADR-039).
_Avoid_: secret check, leak audit, security-audit (the review Enhancement)

**Environment Check**:
The [[Generation Skill]]'s deterministic prerequisite report (tools present,
Docker running, operating system, hosting app) that decides what to install
with consent before the interview continues (ADR-039).
_Avoid_: doctor, preflight prose, prerequisite reminder

**Session Launch**:
The [[Generation Skill]]'s consented hand-off step that opens a new Claude
Desktop Code session at the [[Project Folder]] with the chosen flow's first
prompt prefilled, offered only where it is confirmed to work (ADR-039).
_Avoid_: deep link, auto-open, new chat button

**Verification Evidence**:
The concrete proof an agent hands back before claiming user-visible or
functional work is complete: live browser screenshots of the changed flow,
executed check and test results, and explicit disclosure of anything that
could not be run (ADR-037). Replaces unverified prose completion claims so a
project owner can accept work without reading source code.
_Avoid_: verbal sign-off, "should work" summary, diff walkthrough

**Second Review**:
A review of finished work by a reviewer that did not write it: a different
coding tool when the user has one, otherwise a fresh sub-agent that checks the
fixes made after the flow's own review. The reviewer reports and never edits
(ADR-040).
_Avoid_: reviewer role, agent team, swarm, Handoff Protocol

**Review Setup**:
The line in [[Project Context]] naming which coding tool builds and which
reviews, taken from the [[Generation Skill]]'s question about the tools the
user has (ADR-040).
_Avoid_: agent count, role assignment, topology

**Motion Source**:
A third-party registry of animated components that the `motion-ui`
[[Enhancement]] allows the user's agent to install from. dev-ready names these
sources and bundles none of their components (ADR-040).
_Avoid_: animation library bundle, vendored components

**Stack Skills**:
The byte-identical third-party official framework skills (`fastapi`,
`sqlmodel`, `shadcn`, `router-core`, `react-router`, and `router-query`)
vendored under `manifest.json` provenance and shipped unconditionally in
every generated project as part of [[Overlay Infrastructure]] (ADR-038).
Delivered automatically to existing stamp-v6 projects by [[Update Mode]].
_Avoid_: optional framework add-on, dangling `.venv` skill symlink

**Deployment Route**:
Where a generated project is deployed, chosen during the [[Generation Skill]]
interview and recorded in [[Project Context]]. The supported routes are FastAPI
Cloud and Docker Compose on a Linux VM from any provider. Any other platform is
unsupported: the [[Deploy Skill]] helps only after warning that dev-ready does
not recommend or test that platform (ADR-034).
_Avoid_: deploy target, hosting, environment, platform

**Mount Point**:
The role (`build`, `test`, or `review`) an [[Enhancement]] attaches to, resolved
at generation time onto the selected [[Engineering Flow]]'s declared role steps
(ADR-018, ADR-029).
_Avoid_: hook, anchor, attachment point, phase, mount role

**Agent Guard Hooks**:
The deterministic lifecycle hooks shipped in every generated project so the
agent's environment blocks edits to generated client/route files, gates
destructive database-reset and Git history/worktree-wiping commands, blocks
high-slop patterns in changed code, runs fast turn-end lint checks locally or
through a running Docker container, and enforces [[Project Guard Rules]]
rather than relying on prose reminders alone (ADR-036, amended by ADR-037 and
ADR-043). The same rules run in agent hooks, in the [[Verify Skill]], and in
[[Code Rules on GitHub]].
_Avoid_: sticky-note rules, pre-commit config, manual lint reminder

**Code Rules on GitHub**:
The `.github/workflows/code-rules.yml` workflow of a generated project, which
runs the [[Agent Guard Hooks]]' rules, the linters, and the type checks on every
pull request and every push to the main branch (ADR-043). It shows a red cross;
only branch protection, which the owner turns on, stops a merge.
_Avoid_: merge gate, enforced CI, guard server

**Feature Folder**:
The place where a new feature of a generated project lives:
`backend/app/features/<name>/` with `models.py`, `service.py`, and `routes.py`,
plus `backend/tests/features/<name>/` and `frontend/src/components/<Name>/`. Its
`service` and `models` are its public side; everything else is internal
(ADR-043). The template's own users and items stay where they are.
_Avoid_: module, domain package, app, plugin

**Feature Page**:
The short page `docs/features/<name>.md` of a generated project that says where
a feature opens and when it works, for a person and an agent alike. All pages
together are the map of features: `feature_map.py` lists them and checks that
they point at real places, and the [[Verify Skill]] walks the ones a change can
affect (ADR-044).
_Avoid_: feature spec, user story, documentation page, sitemap

**Hidden Failure**:
Code that makes an error or a failing test disappear instead of repairing it: a
broad exception handler that does nothing, an empty `catch`, a test switched off
without a condition. The [[Agent Guard Hooks]] stop a change that adds one
(ADR-044).
_Avoid_: silent error, code smell, tech debt

**Project Guard Rules**:
The user-owned, declarative set of project-specific deterministic checks
loaded by the [[Agent Guard Hooks]] on every turn and preserved untouched
across [[Update Mode]] runs (ADR-037).
_Avoid_: prose reminders in AGENTS.md, hardcoded hook edits

**Guardrail Ratchet**:
The practice of turning each recurring agent mistake or user correction into
an automated check — a test, a [[Project Guard Rules]] entry, or a dedicated
project skill for multi-step procedures — while reserving `AGENTS.md` for
concise project identity facts and principles tools cannot judge (ADR-037).
_Avoid_: sticky-note accumulation, appending rules to AGENTS.md

**Default Set**:
What `dev-ready init my-app` generates when no `--flow` or `--with` flags are
given: the default [[Engineering Flow]] (`mattpocock`) and nothing else, alongside
[[Overlay Infrastructure]] (ADR-018, amended by ADR-032).
_Avoid_: default selection, baseline, starter set, the cap

**Overlay Infrastructure**:
Overlay content every generated project receives unconditionally: `AGENTS.md`,
`CLAUDE.md` (`@AGENTS.md`), `.claude/skills -> ../.agents/skills`,
`.bob/skills -> ../.agents/skills`, the [[Agent Guard Hooks]], [[Project Guard Rules]],
the [[Deploy Skill]], the [[Verify Skill]], the [[Start Script]], the [[Guide Skill]],
the [[Browser Tool]] configuration, the [[Stack Skills]], `README.md`, `docs/architecture.md`,
`docs/requirements.md`, [[Code Rules on GitHub]], the empty home of every
[[Feature Folder]], and `.dev-ready.json` (v6) (ADR-032, ADR-034, ADR-036,
ADR-037, ADR-038, ADR-039, ADR-043).
_Avoid_: always-on item, implicit default, base overlay, core set

**Canonical Content**:
The single authoritative copy of generated project rules (`AGENTS.md`) and
skills (`.agents/skills/<id>/`). Antigravity and Codex read both directly;
Claude reaches them through `CLAUDE.md` (`@AGENTS.md`) and the committed
`.claude/skills -> ../.agents/skills` symlink; IBM Bob reads `AGENTS.md`
directly and reaches `.agents/skills/` through the committed
`.bob/skills -> ../.agents/skills` symlink (ADR-015, ADR-032, ADR-036).
_Avoid_: master copy, source-of-truth copy, primary

**Standards Source**:
The generated `AGENTS.md`, which documents the project's stack, commands,
concise non-automated engineering principles for code review, and the
three-way routing rule separating project identity facts (`AGENTS.md`),
multi-step custom procedures (project skills), and deterministic red-line
rules ([[Project Guard Rules]] and tests) (ADR-037).
_Avoid_: coding standards file, CONTRIBUTING.md, style guide, sticky-note wall

**Bundle**:
A [[Catalog Item]] that materializes multiple related skill or doc assets
selected as one unit, including its dependency closure.

**Design Reference**:
An [[Enhancement]] (`design-<slug>`) derived from `VoltAgent/awesome-design-md`
by `scripts/sync_design_references.py` that places an inspired `DESIGN.md`
reference into `docs/`, requires `frontend-design` so visual tokens always pair
with UI engineering methodology, and mounts paired guidance on `build` (FR-40,
ADR-036).
_Avoid_: theme, skin, style guide, brand pack

### Destination & Language

**Occupied Target**:
A destination directory that already contains entries when `init` runs, accepted
when no top-level entry collides with generated output and committed via atomic
per-entry moves that never touch pre-existing files (ADR-031, amended by
ADR-032).
_Avoid_: non-empty target, existing directory, in-place init, merge mode

**Language Boundary**:
The rule fixing what language each authored surface uses (ADR-016, amended by
ADR-032 and ADR-033): English across CLI output, source, tests, `docs/`, and
generated files; full French, Simplified Chinese, and Traditional Chinese
translations of the README and of each [[Flow Guide]] only; and the user's own
language in live [[Generation Skill]] conversations. Byte-identical vendored
snapshots retain their upstream language.
_Avoid_: localization, i18n, localized surface, translation policy

### Internal Process

**Spec**:
The durable, committed specification at `docs/specs/<version>/fr-NN-<slug>.md`
produced by `to-spec` and accepted by Moofon in the `grill-with-docs → to-spec →
implement` loop (ADR-021, amended by ADR-032). Large specs may include an
inline ordered step or ticket list; code is reviewed against the spec.
_Avoid_: plan, PRD, 01-plan
