# ADR-044: Find a feature, read less, fix the cause

- Status: **Accepted** (2026-12-29, CEO Moofon approved the direction and the order of work; Codex reviewed the spec twice). Targets v1.9.0 (FR-103 to FR-105).
- Amends: ADR-037 (the Verification Evidence names what was expected and seen on each affected page; a repair needs a test that failed first; the length limit of `AGENTS.md` counts characters), ADR-040 (the reviewer compares those lines with the pages and asks for the cause), and ADR-043 (two more switches, and a third step in `code-rules.yml`).
- Binding: ADR-002, ADR-003 (generated scripts stay standard library only), ADR-022 (no application source is edited), ADR-023, ADR-031, ADR-032, ADR-037, and ADR-043.

## Context

ADR-043 keeps the code of a growing project in order. Three gaps stayed:

1. A new session does not know what the app can do. It searches the code, misses a feature that already exists, and after a change checks only the page it worked on.
2. `AGENTS.md` is read in every session. Its limit counted lines, so paragraphs grew to 2,000 characters, and most of them explained what a hook already explains when it stops an agent.
3. An agent that meets an error can make it disappear: an empty `except`, an empty `catch`, a skipped test. The work looks finished, and the fault stays.

## Decision

- **One short page per feature** in `docs/features/<name>.md`, at most 40 lines: where it opens and when it works. `feature_map.py` lists them and checks that each feature folder has a page and that every address and file a page names exists. The check runs in `/verify` and on GitHub, not in agent hooks.
- **The pages are what `/verify` walks.** The agent reads the pages a change can affect and reports one line per pair: expected, seen, or why not checked.
- **The fixed part of `AGENTS.md` has at most 7,000 characters**, for every flow and selection, and no paragraph over 600. A rule leaves only when a check stops the mistake with a message that says what to do instead and the mistake can be undone. A procedure moves to its skill, and one sentence stays that says when to open it. What destroys data or opens access stays in words.
- **`hidden_failures`, a new built-in check of the guard**, stops errors that are swallowed and tests that are switched off. It compares the cases before and after a change one for one, so taking the last useful line out of a handler counts, and moving code does not. The way out is ADR-043's `why:` with an outside reason; `.only` has none.
- **A repair is proven by one test that failed before it and passes after it.** Anything less is called "not proven", and a change without a known cause is called a workaround.
- **Both are switches** in `built_in` of `project-rules.json` (`feature_map`, `hidden_failures`): on in new projects, off when missing or malformed. Existing projects are asked for each, and the map is switched on only after its pages pass.

## What left `AGENTS.md`, and what holds it

| Statement | Held by |
| --- | --- |
| Which files are generated, and that hand-edits to them are stopped | stays as one line; the guard's message names the command for each file |
| `useEffect` in pages and components, `external-sync`, silencing a checker, code outside its feature folder, files that grow past the limit | the guard's message for each |
| No comment that excuses a workaround | the guard's `comments` and `hidden_failures` checks |
| The check at the end of a turn, and which linters it runs | the guard runs them and prints what to repair |
| Which hook file belongs to which agent; who asks and who blocks | the files themselves, and the message at the moment it happens |
| `git checkout -- .`, `git restore .`, bulk deletion of source | the guard; the general sentence on destroying data or work stays |
| Logs, the real stack, the same case on the Test Site; a new database proves nothing about the real one | `verify` skill, "When something is broken"; the instruction to open it first stays |
| Where screenshots go, test counts, `alembic check`, reasons for skipped checks, the port when it is not 8000, when no evidence is needed | `verify` skill |
| What to do when the Secret Scan finds something | `verify` and `deploy` skills |
| Who reviews when only one tool is used | `second-review` skill |
| `.env` is copied in a fresh clone | the Start Script does it and says so |
| `changethis` is refused outside development | the backend refuses to start and names the setting; `/deploy` refuses it earlier |
| Who may switch on `ENABLE_PRIVATE_ROUTES` | nobody has to know it; that it must never be set in `.env` stays |

Advice that only repeated a sentence next to it, such as "if 200 lines could be 50, rewrite it", is gone without a replacement.

## Considered options

- **One file that lists all features.** Rejected: every feature branch would change the same file, and it would grow without end.
- **Generate the pages from the code.** Rejected: code says what exists, not when it works for the person using it.
- **Move whole sections of `AGENTS.md` into files it links to.** Rejected: agents often do not open a link. A skill with a clear moment to open it is read when it is needed.
- **Judge only added lines for hidden failures.** Rejected: deleting the one line that reported an error adds nothing.
- **Forbid every broad `except`.** Rejected: at the edge of a program it is right when it reports the error. False alarms teach agents to work around the guard.

## Consequences

- A new feature costs one more short file, and a change that people see costs a look at its page.
- The check proves that a page points at real places, not that its sentences are true. That rests on the evidence lines and the reviewer.
- A handler that answers "all is well" after an error is not seen by a check.
- A new paragraph in `AGENTS.md` now needs room: something else has to become a check, or go.
