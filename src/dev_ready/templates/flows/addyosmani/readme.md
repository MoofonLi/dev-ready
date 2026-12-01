## Addy Osmani Engineering Flow

This project uses Addy Osmani's Agent Skills as a model-driven Engineering Flow.
It is a default path through a change, not a rule that every task must traverse
from beginning to end. Every step is model-invoked, and supporting skills are
used by the agent as needed.

### Flow steps

1. **`spec-driven-development`** — Define the problem and write its durable specification before implementation begins.
2. **`planning-and-task-breakdown`** — Turn the accepted specification into an implementation plan at `tasks/plan.md` and a task list at `tasks/todo.md`.
3. **`incremental-implementation`** — Build the planned work in small, verifiable slices while keeping the project working between slices.
4. **`test-driven-development`** — Drive each behaviour through a failing test, minimal passing implementation, and cleanup once green.
5. **`code-review-and-quality`** — Review the implementation for correctness, maintainability, and alignment with the specification.
6. **`shipping-and-launch`** — Prepare the completed work for release and carry the change through shipping.

### Checkpoints and upstream entry points

The flow does not need to finish in one session. A written specification, an accepted plan, and a completed task slice are useful checkpoints rather than failed runs.

dev-ready vendors the selected skill directories, not Addy Osmani's upstream slash commands or personas. A skill may therefore refer to an entry point such as `/build` or a persona such as `code-reviewer` that is not installed in this project; follow the skill's underlying instructions within the Engineering Flow instead.
