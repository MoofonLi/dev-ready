# Engineering Flows (`--flow`)

Every generated project includes one Engineering Flow (`mattpocock` by default). Present the three options using their manifest descriptions and verbatim `choose_when` criteria below.

## `mattpocock` — Matt Pocock's skills (default)

A user-driven Engineering Flow whose steps stay in one working session.

- Choose this flow when you want to start each `chain` entry yourself.
- Choose it when the work's shape needs `grill-with-docs`, `grilling`, or `domain-modeling` before specification.
- Choose it when one session should carry the work through `to-spec`, `to-tickets`, and `implement`.

Default chain: `grill-with-docs` → `to-spec` → `to-tickets` → `implement` → `improve-codebase-architecture` (user-invoked).

## `superpowers` — Superpowers

A model-driven Engineering Flow whose implementation can fan out across fresh subagents.

- Choose this flow when its model-driven `invocation` should start each chain entry after setup.
- Choose it when implementation should fan out through `subagent-driven-development` or `executing-plans`.
- Choose it when `verification-before-completion` should run before work is declared complete.

Default chain: `brainstorming` → `using-git-worktrees` → `writing-plans` → (`subagent-driven-development` or `executing-plans`) → `test-driven-development` → `requesting-code-review` → `finishing-a-development-branch` (model-invoked).

## `addyosmani` — Addy Osmani's Agent Skills

A model-driven Engineering Flow spanning specification, implementation, production readiness, and shipping.

- Choose this flow when `spec-driven-development` should produce a written spec before any code exists.
- Choose it when the work runs to production and wants `security-and-hardening`, `performance-optimization`, and `observability-and-instrumentation` beside the build steps.
- Choose it when its `chain` should end at `shipping-and-launch` rather than at a finished branch.

Default chain: `spec-driven-development` → `planning-and-task-breakdown` → `incremental-implementation` → `test-driven-development` → `code-review-and-quality` → `shipping-and-launch` (model-invoked).
