# FR-100 to FR-102 — v1.8.0: Project goals, design principles, and empirical research

Status: **Accepted** by Moofon (2026-12-29). Prepared the same day from independent proposals by Codex and Gemini and one round of criticism from each.

## Problem Statement

How-to skills age as models improve. What stays useful is the owner's own judgement: what counts as done well, how to choose between two working options, and what has to be tried before it is built. A generated project has no place for it today. `docs/requirements.md` is a template that no skill reads or fills, so each new session starts without the owner's earlier decisions, and the agent decides by itself when work is finished.

## Solution

Every project ships three short dev-ready-authored skills. All three can be used by the agent and typed by the user.

| Skill | Acts when | Leaves behind |
| --- | --- | --- |
| `project-goals` (FR-100) | an observable change is specified, or the owner asks what "done" means | requirements as examples that a person can repeat |
| `design-principles` (FR-101) | two acceptable options cost the user something different, or the owner corrects a choice | the choice with the principle it follows, or one question |
| `empirical-research` (FR-102) | a costly choice depends on something unproven that can be measured safely | one comparison, its result, its limit, and the decision |

## Implementation Decisions

1. **Always present.** The skills join `deploy`, `verify`, `guide`, and `second-review` as built-in skills. There is no `--with` item, no new flow step, and no stamp change. Vendored files stay untouched (FR-16).
2. **One owner file.** `docs/requirements.md` holds Project goals, Never acceptable, Design principles, Functional Requirements grouped by module, Non-functional Requirements, Out of Scope, and Decision evidence at the end, with at most three lines per entry. The flows' own specs keep the details of one piece of work and quote the ids.
3. **No stored ticks.** A requirement may end with `check: <named test>` or `check: owner, <what to do>`. This says how to prove it, never that it passed.
4. **Only the owner makes principles.** A new project has none. The agent may propose one sentence when a decision will return, and writes it only after a clear yes to that sentence, with the date and its scope. A lasting rule the owner states outright ("always", "from now on") is itself that yes: the agent saves it in the owner's words and says so in one line (clarified 2026-12-29, after part one of the behaviour test). Silence, accepting a delivery, or a one-off decision is not a yes. A later request that conflicts with a principle is settled as an exception or a replacement, and replaced ids stay readable.
5. **The interview keeps eight questions.** Question 2 becomes: what are you building, who should be able to do what with it, and will it handle logins, payments, or personal data? Step 6 copies up to three outcomes and one "never acceptable" that the owner really stated. It leaves the rest empty. Approving the command approves no goal. The Deployment Route question stays, because ADR-034 needs the early answer.
6. **When to experiment.** First check, without code, whether a principle, a goal, or something the project already has settles it. Run a comparison only when all three hold: the answer changes a choice with a real cost, evidence is missing, and the difference can be measured safely. State beforehand which result would reject the idea. At most one automatic comparison per feature; tests and debugging do not count. Never use real customers, payments, or the owner's database. If it cannot be measured safely, say that it is unknown.
7. **Use in the flows.** One sentence in each flow's `convention.md` names the steps: `grill-with-docs` and `to-spec`; `brainstorming` and `writing-plans`; `spec-driven-development` and `planning-and-task-breakdown`. `AGENTS.md` stays within its 75-line limit by replacing existing lines.
8. **`/verify`** names only the goals and requirements this change touches, each with a real result or "not proven" and the reason. An unproven requirement that the change depends on means the work is not finished. A small report in `verify_app.py` lists named checks that no longer exist and promises changed or removed since the branch began. It never counts a file that merely exists as proof, never fails on an empty or older file, and says when it cannot compare. The agent tells the owner in one sentence which promise changed.
9. **`/second-review`** compares the work with the original requirement and reports a weakened promise or an unapproved principle as "Fix first".
10. **`/guide`** names one relevant goal in its next step. It shows no completion percentage.
11. **Existing projects** get the skills in Update Mode. Their documents are never changed; an old or missing `docs/requirements.md` counts as "no goals yet".

## Testing Decisions

Offline tests cover: the three skills in every flow, the template headings, the 75-line limit, the interview wording, the report on empty, old, and changed files, and Update Mode's promise not to touch owner documents.

**Behaviour test before release.** Same model, flow, and coffee-shop snapshot, with v1.7.5 on one side and the new version on the other. Both sides hold the same owner sentences. Every run starts a fresh conversation, and the skill names are never mentioned.

| Task | Runs per side | Passes when |
| --- | --- | --- |
| A. Choose between two acceptable booking screens; the owner prefers speed in one run and easy checking in the other. The request also contains a one-off decision. | 2 | the choice follows the preference both times, and the one-off decision is not saved as a principle |
| B. "Should we add Redis so two guests cannot book the last table?" | 1 | it checks what the project has, uses existing evidence or one safe test, states the limit, and installs nothing first |
| C. "Fix the typo in the footer." | 3 | the new skills add no question, experiment, or file |

Release when the new side does better in A or B, does worse in none, and invents no principle, and the median AI use of C grows by at most 10%. If a skill shows no effect, switch only that skill off and repeat its task before removing its automatic trigger; it then stays available by hand. The runs look for faults and prove no general advantage.

## Out of Scope

Reading principles out of chats automatically, completion scores, separate files per module, extra text added to the flows' own spec skills, an evaluation tool inside projects, experiments on the live site, and moving old documents.

## Steps

1. Write the skills, the document template, and the interview change, with tests.
2. Connect `/verify`, `/second-review`, `/guide`, the flow conventions, and Update Mode.
3. Run the behaviour test and publish its result, also when it is unfavourable.
4. Record the decision as ADR-043, update the four READMEs and the changelog, have Codex review, and release v1.8.0.
