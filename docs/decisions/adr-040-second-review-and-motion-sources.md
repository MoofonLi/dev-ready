# ADR-040: Second Review, the coding-tools question, and Motion Sources

- Status: **Accepted** (2026-12-22, CEO Moofon). Targets v1.7.0.
- Amends: ADR-020 (one narrow two-party review returns; the Handoff Protocol stays retired), ADR-035 and ADR-036 (the interview gains one Must-Ask, making eight, and the look question also settles movement), ADR-036 and ADR-037 (one folder is exempt from the `useEffect` guard; IBM Bob stays supported but is no longer named in the READMEs or the interview), and ADR-039 (Overlay Infrastructure gains the Second Review Skill).
- Binding: ADR-002, ADR-003, ADR-008/ADR-009/FR-16 (vendored flow skills stay byte-identical), ADR-016/ADR-033, ADR-022, ADR-031, and ADR-032 (no new CLI subcommand).

## Context

Moofon asked for two additions: design help beyond static style guides, and an interview question about the user's agents, because one agent building while another reviews is the working standard he wants.

1. **Every flow reviews, but unevenly.** `mattpocock`'s `code-review` starts two fresh sub-agents, `superpowers` dispatches a fresh reviewer and re-reviews fixes, and `addyosmani` describes a multi-model pattern. In `mattpocock`, fixes made after the review are not reviewed again. In every flow the reviewer normally runs in the same tool as the builder, so it tends to share its blind spots.
2. **dev-ready does not know which tools the user has.** The Generation Skill is told never to ask about the coding agent, so it cannot set up a review by a different one.
3. **Design guidance has no moving parts.** `frontend-design` and the Design References set the look and mention motion, but name no source of ready-made animated components.
4. **The guard would block most animated components.** `guard.py` rejects `useEffect` anywhere in `frontend/src/components/`. React Bits' `BlurText`, for example, uses it.

ADR-020 rejected "a lighter two-role scaffold" for lack of evidence and said real demand should shape any replacement. The demand now comes from the project owner, for a review step rather than for roles.

Checked on 2026-12-22: React Bits, Motion Primitives, Cult UI, Animate UI, and Aceternity UI are all in the shadcn registry directory, and the base template already has a `components.json`. Motion Primitives and Cult UI are MIT. React Bits and Animate UI are MIT plus Commons Clause: usable inside an app, but the components may not be sold or redistributed themselves. Aceternity's terms forbid redistribution and its registry was reported `degraded`. Skillry and Libraries.dev both sell paid plans.

## Decision

- **Ship a Second Review Skill in Overlay Infrastructure.** `second-review` is dev-ready-authored and present in every project. The builder writes a review request; a reviewer that did not write the code reads it and the diff, changes no project code, and writes a report. It is a workflow, not a set of roles: no role files, no model names, no configuration schema.
- **Adapt it to the tools the user has.** With two or more tools, a different tool reviews each finished piece of work. With one tool, the flow's own review stands and a fresh sub-agent reviews only the fixes made after it.
- **Keep the switch manual.** The user opens the other tool and types `/second-review`. dev-ready does not launch one vendor's agent from another.
- **Ask which coding tools the user has, never how many agents to run.** The current tool is already known, so the question is only whether the user also has another one. Work never depends on the answer: every project still works in every supported tool.
- **Add a `motion-ui` Enhancement that points at sources and bundles none.** It lists three allowed registries and rules for using them. The user's agent installs a component into the user's own project when a screen needs it.
- **Exempt one folder from the `useEffect` rule.** `frontend/src/components/motion/` holds only components installed from a Motion Source. Every other guard still applies there.
- **Stop naming IBM Bob in the READMEs and the interview.** Its project files, plugin manifests, and guard support stay.

## Considered options

- **Asking how many agents to use** — rejected. A fixed number says nothing about the work, and a non-engineer cannot answer it. Which tools they have is a fact they know.
- **A swarm mode** — rejected. It suits many independent small tasks, costs a lot of tokens, and needs a mature verification setup; a new project has none of these.
- **Launching the reviewing tool automatically from the builder** — deferred to the roadmap. It needs each vendor's non-interactive mode, sign-in, and read-only sandbox confirmed, and it sends the user's code to another company without them seeing it happen.
- **Editing the vendored flow skills to re-review fixes** — rejected by FR-16.
- **Bundling the components in dev-ready** — rejected. The React Bits licence forbids it, and it would add a large vendored surface.
- **Including Aceternity UI, Skillry, or Libraries.dev** — rejected for now: licence terms and registry health for the first, paid plans and overlap with existing design guidance for the others.
- **Including Animate UI** — planned at first, then rejected on 2026-12-23. Its files ignore the target folder, or overwrite each other when it is forced, so they cannot live in the one exempt folder.
- **Allowing `useEffect` across `frontend/src/components/`** — rejected. It would remove a guard that matters for the app's own code.

## Consequences

- Every generated project receives ten unconditional skills: `deploy`, `verify`, `guide`, `second-review`, and the six Stack Skills.
- The interview grows from seven questions to eight.
- Users with two tools spend extra tokens and one manual switch per finished piece of work.
- Motion components are fetched when the user's agent installs them, not at generation time, so ADR-002 holds. Their source is committed and their packages are locked by the project's lockfile, but dev-ready does not pin them.
- `frontend/src/components/motion/` is a place an agent could hide a `useEffect`. The Second Review checks that the folder holds only installed components.
