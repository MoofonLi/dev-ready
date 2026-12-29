# FR-103 to FR-105 — v1.9.0: Find the feature, read less, fix the cause

Status: **Accepted** (2026-12-29). Moofon chose the three parts and approved building once Codex had checked the spec. Codex reviewed it twice; its findings are worked in below.

## Problem Statement

v1.8.0 gave every feature its own folder and made the rules hold on GitHub. Three gaps are left:

1. **An agent cannot look up what the app does.** The folders show where code lives, not what a person sees, how to get there, or what proves that it works. A new session searches the code again each time, and `/verify` leaves it to the agent which screen to open and what counts as right. The owner has no list of what the app can do either.
2. **`AGENTS.md` is long.** A new project's fixed part is 10,200 to 10,430 characters, and every session reads all of it. One paragraph of almost 2,000 characters lists what the guard stops, although the guard says so itself at the moment it matters. The limit in our tests counts lines (75), so paragraphs grew instead.
3. **Nothing stops the plainest ways to hide a fault.** "Touch only what the task requires" can be read as "make the message go away". An agent can swallow an error or switch a failing test off, and every check stays green. The `/verify` skill even says to repair first and add the test afterwards.

Source of the idea: Lauren Tan's public talks, posts, and `pstack` (MIT). Her feature map describes the app from the user's side, her order puts checks before prose, and one of her principles is to fix root causes. No text or code of hers is copied.

## Solution

| | What | Where it holds |
| --- | --- | --- |
| FR-103 | A short page per feature: what it does, where it opens, what proves that it works | `/verify`, GitHub, `/guide` |
| FR-104 | `AGENTS.md` at most 7,000 characters: what a check already stops is not explained there again | every session |
| FR-105 | The listed ways to swallow an error or switch a test off are stopped, and a bug fix needs evidence | agent hooks, `/verify`, GitHub |

Two new switches join `built_in` in the user-owned `project-rules.json`: `feature_map` and `hidden_failures`. New projects have both on. Missing or malformed means off.

## FR-103: A map of features

1. **One page per feature**, `docs/features/<name>.md`, at most 40 lines, in plain words:

   ```markdown
   # Trips

   A rider books a trip with a free driver and sees its price first.

   - **Opens at**: `/trips`, signed in
   - **Works when**: after "Book", the trip is at the top of the list with its price, also after a reload.

   - **Opens at**: `/trips/$tripId`, by choosing a trip in the list
   - **Works when**: the page shows the driver, the price, and a "Cancel" button.

   - **Watch out**: a driver on a trip is not offered.
   ```

   - The first paragraph is the one-sentence summary that the index shows.
   - `Opens at` and `Works when` come in pairs, at least one and one per place that matters. `Opens at` says who can open it and how to get there when the address alone is not enough, such as "by the link in the recovery email". It never holds a token, a password, or a real record's id.
   - Something without a page says `no page`, what starts it, and which test shows the result.
   - `Watch out` is optional.
   - `Code` names paths inside the project. It is required when no feature folder of that name exists, and allowed when the component folder has another name.
2. **What can be derived is not written down.** The name `trip_history` leads to `backend/app/features/trip_history/`, `backend/tests/features/trip_history/`, and `frontend/src/components/TripHistory/`; the index shows those that exist. There is no index file to keep in step or to conflict in a merge.
3. **`.agents/skills/verify/scripts/feature_map.py`**, standard library only, changes nothing. Without arguments it prints the index; `--check` answers with an exit code:

   | Code | Means |
   | --- | --- |
   | `0` | all structural checks passed |
   | `1` | one line per problem, also when all pages are gone |
   | `2` | something could not be read or has an unknown form |
   | `3` | the switch is off; nothing was looked at, also when `docs/features/` holds documents of the user's own |

   `--check --preview` ignores only the switch and writes nothing. Update Mode uses it to check proposed pages before it turns the switch on.

4. **What `--check` finds**, in the whole project, not only in the change:

   | Found | Message says |
   | --- | --- |
   | a feature folder with Python source, tracked or new, without its page; caches and hidden folders do not count | write `docs/features/<name>.md`, with the shape |
   | a page without a title, a summary, or a pair, with a placeholder, or over 40 lines | which one |
   | a page whose `Code` names a path that is gone or outside the project, or that has neither `Code` nor a feature folder | correct it, or delete the page with its feature |
   | `Opens at` naming an address that the app does not have | the nearest address that exists |
   | a route list that names a page file which is gone, or a page file that the list does not name | how to refresh the list |

   Addresses are the backticked ones that start with `/`, except `/api/`. They are compared only with the keys of `FileRoutesByFullPath` in `frontend/src/routeTree.gen.ts`, written as the router writes them; an internal name such as `/_layout/items` is not an address. The type check alone misses a page that was renamed, removed, or copied with its old address, therefore the last row: it compares the page files under `frontend/src/routes/` with the ones the list imports, without working out their addresses. Files and folders that start with `-` are not pages.
5. **The guard's advice on that list is wrong today and is corrected**: `scripts/generate-client.sh` refreshes only the API client. The router's list is refreshed by the frontend's own build (`bunx vite build`) or its running dev server. The guard names the right command for each generated file, and so does `AGENTS.md`.
6. **Where it runs**: a new `feature_map` layer in `/verify` (`3` is `SKIP`); a step of its own in `code-rules.yml`, which runs also when the guard has nothing to compare with and shows `3` as a notice; and `/guide`, which says in one or two lines what the app does and shows the full list when asked. It does not run in agent hooks: a page is written when the feature works, not before its first file.
7. **How `/verify` uses it**: before the browser walk, the agent reads the page of each feature that the change can affect, including those that share a changed component or core file. It walks only the affected pairs, by the skill's existing rules for the Test Site and for services outside the project. The Verification Evidence gets one line per pair: the page, what was expected, and what was seen, or why it was not checked. A change to what a person sees corrects the page in the same change. `/second-review` compares these lines with the pages; it runs nothing new.
8. **Two pages ship with every project**, for what the template already does: `accounts.md` (login, sign-up, password recovery by the emailed link, settings, user administration) and `items.md`. Both name their `Code`. `scripts/check_stack_facts.py` holds each of their claims against a line in upstream's pages and browser tests.
9. **Its limits**: the check proves that a page exists and points at real places, not that its sentences are true. That rests on the evidence lines. A feature that lives only in the frontend is not demanded.

## FR-104: A shorter `AGENTS.md`

1. **The limit counts characters**: the fixed part, up to the heading `## Project context`, has at most 7,000 for every flow with no and with every optional item, measured with one fixed project name. No list item or paragraph is over 600. This replaces the 75-line limit.
2. **Two ways to get shorter**:
   - *A rule leaves* only when an automatic check stops the mistake with a message that says what to do instead, **and** the mistake can be undone.
   - *A procedure moves* to the skill that already holds it, and one sentence stays that says when to open that skill.
3. **What stays in words, always**: asking before a command that destroys data or work, in Docker, Git, or the database; never running `pytest` or `scripts/tests-start.sh` directly, with the safe command; the owner's site is only looked at; being signed in does not make a user staff; `ENABLE_PRIVATE_ROUTES`; the first password and when it can change; `.env` and `.env.example`; and opening `/verify`'s section on broken apps **before** changing anything when something is broken.
4. **Part by part**:

   | Part | Now | Then |
   | --- | ---: | ---: |
   | Agent Guard Hooks: the guard may stop you, do what its message says, never work around it; the switches; which data-destroying commands need a yes; Codex asks to review new or changed hooks with `/hooks`; GitHub repeats the code checks on pull requests and pushes to the main branch | 1,964 | 500 |
   | Verification Evidence, Second Review, and "something is broken": when to use which skill | about 1,500 | 500 |
   | Changing configuration: the same facts, shorter | about 1,280 | 800 |
   | Guardrail Ratchet | 562 | 300 |
   | Development guardrails after Karpathy, with the attribution and FR-105 | about 1,000 | 700 |
   | The rest: the same content, slightly shorter, and one new line on `feature_map.py` | | |

   Those five make `mattpocock`, the longest, about 7,060; the rest gives what is left.
5. **What is said about the hooks is true for each agent**: Claude and Antigravity ask, Codex and IBM Bob block; IBM Bob has no check at the end of a turn; GitHub cannot stop a command on this computer.
6. **Nothing is lost on the way**: ADR-044 lists once each statement that leaves or moves, with the check or skill that holds it. Tests cover the behaviour of those checks and that the sentences of point 3 are present, not the list itself.

## FR-105: Fix the cause

1. **New built-in check `hidden_failures`** in `guard.py`, for `backend/app/`, `backend/tests/`, `frontend/src/`, and `frontend/tests/`, without migrations, installed components, and generated files:

   | Stopped | Left alone |
   | --- | --- |
   | Python: `except:`, `except Exception:`, or `except BaseException:` that does nothing (`pass`, `...`), and `suppress(Exception)` or `suppress(BaseException)` | a named exception such as `except KeyError: pass`; a handler that does anything else |
   | TypeScript: a `catch` block with nothing in it, and `.catch(() => {})` with an empty block | a `catch` with any statement; `.catch("")`, `.catch(() => null)`, and the like, because Zod uses the same word for a fallback value |
   | a test switched off without a condition: `@pytest.mark.skip`, `pytest.skip()` as the first statement after a docstring, `test.skip()`, `test.fixme()`, both also with a title and a body, `test.describe.skip`, `test.describe.fixme` | `skipif`, `importorskip`, `test.skip(condition, "reason")` |
   | `@pytest.mark.xfail` without a condition, when it is not `strict=True` or has `run=False`; a literal `True` is no condition | `xfail(condition, ...)`, and `xfail(strict=True, reason=...)`, which fails as soon as the fault is gone |
   | `test.only` and `test.describe.only`: the other tests no longer run | `test.describe` |

2. **It compares what was there with what is there, instead of looking at new lines.** So deleting the only `logger.exception(...)` or `throw error` of a handler is caught, although no line was added, and so is deleting the reason that excused one.
   - Each case without a valid reason, before and after, is matched one for one by its rule and its own text, for a test together with the test's name. What has no partner is new. Repairing one skipped test therefore never pays for another one.
   - A partner may be in another file that the same change edits or deletes: a move is free, a move and a copy is not. A hook sees one tool call and matches only inside it; `/verify` and GitHub see the whole change.
3. **The way out is the one FR-102 already has**: a `why:` comment directly above or inside, with a reason from outside this code. It does not excuse `.only`.
4. **The messages differ**: for errors, find out why it fails and repair it there, or catch the one error you expect, by name; for tests, repair the code or the test, or delete the test when what it checks is gone.
5. **False alarms are worse than misses**, as in FR-102: Python is read with `ast`, TypeScript with the reader that FR-102 brought. Text on a page, strings, and regular expressions are not code. What cannot be read for certain is not judged.
6. **In words**, in place of the opening of today's "surgical changes" in `AGENTS.md`: fix the cause with the smallest change. The rest stays, shorter: match the style around it, leave unrelated code alone, and name unrelated dead code instead of deleting it. Looking for the same mistake elsewhere is no permission to widen the change.
7. **`/verify`, "when something is broken", gets the right order**: find the case in the real data by reading only; reproduce it on the Test Site; write the test for it and **see it fail** for that reason; repair the cause where it arises, and look for the same mistake elsewhere; see the same test pass.
8. **What counts as proof of a repair**: the cause in one sentence, the failing assertion before the repair, and the same named test passing after it, both from real output, shortened and without passwords or personal data. A setup error, a skipped test, an expected failure, or a missing run before the repair means **not proven**, and the agent says so. When the cause was not found, it calls the change a workaround. It never undoes unrelated work to make up for a missed run. `/second-review` asks whether the change removes the cause or only its symptom.
9. **Its limits**: only the patterns in the table are stopped. A handler that answers "all is well" after an error, or a repair in the wrong place, is not seen by a check. That stays with the test and the reviewer.

## Existing projects

Update Mode compares and refreshes files as before. Its one question about growing projects gains two parts, each only after a yes, and it adds only what the project can run:

| Part | Needs | Does |
| --- | --- | --- |
| Hidden failures | a `guard.py` equal to the fresh one | sets `"hidden_failures": true` and nothing else |
| Map of features | `feature_map.py` and the `/verify` layer that calls it | the agent writes pages from the app itself, with `Code` where there are no feature folders, and shows them; it sets `"feature_map": true` only after `--check --preview` answers `0` |
| GitHub checks (since v1.8.0) | a fresh `guard.py`; for the map's step also `feature_map.py` | replaces a `code-rules.yml` that the user has not changed; otherwise shows the difference and asks |

- A user who keeps their own version of `/verify` is offered the script and the layer separately, as already happens with `test_site.py`.
- An existing `docs/features/<name>.md` is never overwritten: the agent shows a difference and asks. The two shipped pages are not copied into an existing app.
- A project from before v1.4 that has no `project-rules.json` gets the starter copy without `built_in`, then only the switches it said yes to.
- `/guide` and the offered `AGENTS.md` text name only what the project has. The shorter text is offered as a difference that names each line of the user's own it would remove; those stay unless the user agrees.
- No application code is changed, and a second update after a "no" changes nothing by itself.

## Testing Decisions

- Offline tests at the seams that exist: the hook with real payloads of all four agents, `--check` with and without `--base` in temporary Git repositories, `verify_app.py`, `guide.py`, the generated tree, and the workflow's own commands. One new seam: `feature_map.py` as a command.
- Each rule has a real mistake that it must stop and allowed code that it must leave alone. Among them: all pages deleted, a user's own `docs/features/` with the switch off, `/_layout/items` as an address, a renamed and a copied page file with an old list, a preview of right and wrong pages with the switch off, the deletions of FR-105.2, one skipped test traded for another, a move from a deleted file, a move with a copy, and Zod's `.catch`.
- **A freshly generated project passes its own rules** (`feature_map.py --check` and `guard.py --check` exit `0` after the initial commit). When every upstream file counts as new, `hidden_failures`, import, and file-size rules report nothing, and only the exact tested baseline of inherited findings in untouched upstream files (ADR-022) appears.
- The answers on empty `catch` blocks are compared with the TypeScript parser on public code, as in v1.8.0.
- This repository's CI writes the pages of its two linked features, runs the map's check, breaks one address, and expects the check to fail.
- Update Mode is walked through on projects generated by the released v1.3.0, v1.5.0, and v1.8.0: unchanged, with an edited `/verify`, with an edited workflow, with every answer "no", and twice in a row.
- The published guard exam must not get worse. No comparison of AI sessions is run.

## Out of Scope

- **A command that proves by itself that a new test fails without the repair.** It would build and run an older copy of the app next to the current one, which doubles the time and adds a second kind of Test Site. The two test runs come first; this can follow when they turn out not to be enough.
- Screenshots or selectors in the pages: they go stale, and browser tests already hold them.
- Finding deleted tests or weakened assertions, setting branch protection, and moving old code.

## Steps

1. Codex reviews this spec; its findings are worked in; Moofon accepts it (done).
2. A small shared base: the two switches, the corrected advice on generated files, and the names both parts use.
3. FR-103 and FR-105 side by side in two worktrees, built test-first.
4. After merging them, FR-104, because it shortens what both of them touch; then ADR-044, the four READMEs, `CONTEXT.md`, Update Mode, and the changelog.
5. Codex reviews the finished work; findings are fixed and checked again; release v1.9.0.
