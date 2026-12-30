# ADR-045: pstack ships whole as a router-driven flow, and the interview does not repeat it

- Status: **Accepted** (2026-12-30, Moofon requested the scope in [the spec](../specs/v1.10/fr-106-fr-107-pstack.md)). Implemented for FR-106 and FR-107; not released.
- Amends: ADR-024 and ADR-029 (a fourth Engineering Flow, whose Flow Chain has one entry), ADR-035 and ADR-036 (one more recommendation rule; the Scenario Bundle leaves out what the flow covers).
- Binding: ADR-002, ADR-008, ADR-009, ADR-030, ADR-032, ADR-033, ADR-037, ADR-040, and ADR-044; FR-16.

## Context

Lauren Tan's pstack is a complete way of working: 60 skills, 22 playbooks, two helper definitions, guides, and an automation pack. It differs from the first three flows in four ways:

1. One command, `/poteto-mode`, picks a playbook for each task. There is no fixed order of steps to write down.
2. Its skills link to files beside them (`docs/`, `README.md`), and it is written for Cursor, with an adapter page for Claude Code.
3. It tells the agent to act without asking: push, open pull requests, send chat messages, ask models of several vendors. One skill writes a settings file in the user's home folder.
4. It already does what some optional helpers do.

## Decision

- **The whole upstream directory is vendored at one commit**, byte for byte, into `templates/pstack/`. Nothing is selected, because playbooks and skills call each other by name, and a missing one breaks a step without a message. `tests/unit/test_pstack.py` holds the inventory.
- **What stood beside `skills/` upstream stands beside it in the project**, in `.agents/`. All relative links work, and `<pstack>` in upstream text means `.agents/`. The licence becomes `.agents/pstack-LICENSE`, so it does not read as the licence of the project's own `.agents/` files.
- **The Flow Chain is the router alone**: `poteto-mode`, started by the user. Writing one playbook down as the chain would be wrong for the other 21.
- **The router carries the `build` and `review` roles**; `interrogate` also carries `review`, and `tdd` carries `test`. Upstream runs `interrogate` only for a contested design, so a security check mounted there alone would usually not run.
- **The flow grants no permission.** The snapshot is not edited (FR-16). The Flow Convention in `AGENTS.md` overrides it: the agent asks each time before it pushes, opens a pull request, merges, deploys, sends a message, turns on an automation, sends code to other model vendors, starts paid work, or writes outside the project. Every delegation must explicitly override the worker defaults, pass these checks and restrictions on and send approval decisions back to the lead.
- **Nothing that depends on the host is switched on.** Helper definitions and automations ship as files in `.agents/` and are registered nowhere. Setup says what each needs. `/setup-pstack` is never run by dev-ready.
- **The project's own checks stay the last step**: `/verify`, then Second Review. pstack's skills that generate a verification skill stay available, but `AGENTS.md` names the one that exists.
- **The interview compares what helpers do.** It says first what the flow covers, leaves out equivalent helpers (`caveman`, `i-have-adhd`), keeps those that add something (`react-doctor`, `knip`, `security-audit`), and explains the difference. A helper the user asks for is always included. The CLI is unchanged: `--with` accepts every combination.
- **The pin moves by hand.** The monthly job compares only the paths it knows, so it cannot see a new skill, and new upstream text may give the agent new freedom.

## Considered options

- **A curated part of pstack.** Rejected: the owner asked for the complete set, and the parts depend on each other.
- **Install the upstream plugin at setup.** Rejected: it is not pinned, it is not in the project for other tools and people, and it changes the user's own tool.
- **Edit the lines on acting without asking.** Rejected: FR-16, and each update would need the same edits again.
- **Copy the helper definitions into `.cursor/agents/` and `.claude/agents/`.** Rejected as a default: they name models that a tool may not have. The user can ask for it.
- **Let the CLI refuse or drop repeated helpers.** Rejected: an explicit choice is the user's.
- **Compute overlap from a new manifest field.** Rejected for now: one flow has overlap, and ten rows in `items.md` that a test keeps complete are easier to read.

## Consequences

- A pstack project carries about 8 MB of skills, more than half of it test data of the `statechart` skill, and the wheel grows with it for everyone.
- The limits on permission are instructions. Cursor does not receive live hooks or browser configuration. On supported hosts the Agent Guard Hooks stop destructive commands, but nothing stops an ordinary push or a message if an agent ignores `AGENTS.md`.
- Outside Cursor some steps are adapted or skipped. The adapter page is written for Claude Code; other tools follow it by analogy.
- Every skill except `setup-pstack` can only be started by the user or by reading its file, so in tools that enforce this the agent reads the file.
