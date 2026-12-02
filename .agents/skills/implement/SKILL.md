---
name: implement
description: "Implement a piece of work based on an accepted spec."
disable-model-invocation: true
---

Implement the work described in the accepted spec (following its ordered steps or optional inline ticket list if present).

Use `/tdd` at pre-agreed public seams.

Run relevant unit tests and lint checks regularly, and the full verification suite at the end.

Once done, use `/code-review` to review the work.

## dev-ready conventions (ADR-021, amended by ADR-032)

This is the final step of the three-step internal Spec Loop — grill-with-docs → to-spec → **implement**:

- **TDD is mandatory**: red (failing test) → green (minimal implementation) → refactor.
- **Verification loop before work is done**, in order:
  1. `uv sync --dev`
  2. `uv run pytest`
  3. `uv run ruff check .`
  4. `uv run pytest -m network` (when touching `fetch/` or manifest pins)
- **Git authority (ADR-032)**: Never run state-changing git (`commit`, `push`, `branch`, `merge`, `reset`, `tag`) without Moofon's explicit permission for that specific action, asked at the moment it is due (the single exception is `release`, where one `"release vX.Y.Z"` from Moofon authorizes that release's commit, push, and tag sequence). Read-only git (`status`, `diff`, `log`) is always fine. Leave changes in the working tree and state the Conventional Commit message you would use.
- **Hard bug? STOP.** Do not keep grinding and never relax a guard to get green. Report symptom, what you tried, and suspected area.
- **Review lives inside this step.** Run `/code-review` against the starting commit or base branch once tests and lint are green. Do not generate separate gate reports.
