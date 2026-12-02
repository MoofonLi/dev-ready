## Superpowers Engineering Flow

This project uses Jesse Vincent's (Obra's) Superpowers Engineering Flow. It is a
default path through a change, not a rule that every task must traverse from
beginning to end. Every step is model-invoked, and supporting tools and skills
are invoked by the agent as needed.

### Flow steps

1. **`brainstorming`** — Explore and refine ideas before writing code; design documents live under `docs/superpowers/specs/`.
2. **`using-git-worktrees`** — Create and manage isolated Git worktrees for branch-isolated development.
3. **`writing-plans`** — Break the design into a structured implementation plan under `docs/superpowers/plans/`.
4. **Execution choice: `subagent-driven-development` or `executing-plans`** — Either fan tasks out across fresh subagents in parallel worktrees with review passes, or execute the plan step-by-step in the current session.
5. **`test-driven-development`** — Implement plan items using red-green-refactor TDD at agreed seams.
6. **`requesting-code-review`** — Request and receive automated code review before finishing the branch (`receiving-code-review` handles review feedback).
7. **`finishing-a-development-branch`** — Verify, clean up, and integrate the completed branch (`verification-before-completion` ensures all tests pass).

### Checkpoints and session boundaries

The flow does not need to finish in one session. An accepted design in `docs/superpowers/specs/` or a structured plan in `docs/superpowers/plans/` is a durable checkpoint; stopping after planning is a successful session.
