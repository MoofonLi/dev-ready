## Matt Pocock Engineering Flow

This project uses a Spec Loop assembled from Matt Pocock's engineering skills.
It is a default path through a change, not a rule that every task must traverse
from beginning to end. Every step is user-invoked; a step may use supporting
tools internally without turning those tools into more steps.

### Flow steps

1. **`grill-with-docs`** — Interrogate a feature, plan, or design before committing to a solution, making trade-offs, domain terms, and durable decisions explicit.
2. **`to-spec`** — Turn the settled conversation into the durable specification for the change before implementation is split into work.
3. **`to-tickets`** — Cut the accepted spec into tracer-bullet tickets, each declaring its blockers and file footprint.
4. **`implement`** — Build one frontier ticket with red-green TDD at the agreed public seams and run verification (`tdd`, `code-review`, and `diagnosing-bugs` support this step).
5. **`improve-codebase-architecture`** — Deepen module boundaries, improve testability, or clarify the design after behaviour is green (`codebase-design` and `domain-modeling` support this work).

### Checkpoints and where to start

The flow does not need to finish in one session. An accepted spec and an approved ticket set are useful checkpoints; stopping there is not a failed run.

Start at `implement` when the change adds no behaviour a user can observe — for example, a rename, formatting fix, dependency bump, or a test for behaviour that already works. For everything else, start at `grill-with-docs` to confirm the direction against the project's requirements and record any decision that must endure.
