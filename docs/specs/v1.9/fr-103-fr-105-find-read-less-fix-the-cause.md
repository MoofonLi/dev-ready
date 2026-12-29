# FR-103 to FR-105 — v1.9.0: Find the feature, read less, fix the cause

Status: **Draft** (2026-12-29). Moofon chose the three parts and asked for this spec and a Codex review of it. Building starts when Moofon accepts it.

## Problem Statement

v1.8.0 gave every feature its own folder and made the rules hold on GitHub. Three gaps are left:

1. **An agent cannot look up what the app does.** The folders show where code lives, not what a person sees, how to get there, or what proves that it works. A new session searches the code again each time, and `/verify` leaves it to the agent which screen to open and what counts as right. The owner has no list of what the app can do either.
2. **`AGENTS.md` is long.** A new project's file is about 10,500 characters, and every session reads all of it. One paragraph of almost 2,000 characters lists what the guard stops, although the guard says so itself at the moment it matters. The limit in our tests counts lines (75), so paragraphs grew instead.
3. **Nothing stops a patch that hides a fault.** "Touch only what the task requires" can be read as "make the message go away". An agent can swallow an error or switch a failing test off, and every check stays green.

Source of the idea: Lauren Tan's public talks, posts, and `pstack` (MIT). Her feature map describes the app from the user's side, her order puts checks before prose, and one of her principles is to fix root causes. No text or code of hers is copied.

## Solution

| | What | Where it holds |
| --- | --- | --- |
| FR-103 | A short page per feature: what it does, where it opens, what proves that it works | `/verify`, GitHub, `/guide` |
| FR-104 | `AGENTS.md` at most 7,000 characters: what a check already stops is not explained there again | every session |
| FR-105 | New code that hides a failure is stopped, and a bug fix names its cause | agent hooks, `/verify`, GitHub |

## FR-103: A map of features

1. **One file per feature**, `docs/features/<name>.md`, at most 40 lines, in plain words:

   ```markdown
   # Trips

   A rider books a trip with a free driver and sees its price first.

   - **Opens at**: `/trips`, signed in
   - **Works when**: after "Book", the trip is at the top of the list with its price, also after a reload.
   - **Watch out**: a driver on a trip is not offered.
   ```

   `Opens at` and `Works when` are required; a feature without a page says `no page` and what starts it. `Watch out` is optional. `Code` is required only when no folder `backend/app/features/<name>/` exists: it names the paths.
2. **What can be derived is not written down.** The code, tests, and components of a feature follow from its name (FR-101), so the page does not repeat them. There is no index file to keep in step or to conflict in a merge.
3. **`.agents/skills/verify/scripts/feature_map.py`**, standard library only, changes nothing:
   - without arguments it prints the index: one line per feature with its sentence, where it opens, its code, and its page;
   - `--check` exits `1` with one line per problem, `2` when it could not check, and `3` when the project has no `docs/features/`.
4. **What `--check` finds**, in the whole project, not only in the change:

   | Found | Message says |
   | --- | --- |
   | a folder in `backend/app/features/` without its page | write `docs/features/<name>.md`, with the shape |
   | a page without a title, a sentence, or a required line, or with a placeholder left in it | which one |
   | a page whose `Code` names a path that is gone, or that has neither `Code` nor a feature folder | correct it, or delete the page with its feature |
   | `Opens at` naming an address that the app does not have | the nearest address that exists |

   Addresses are compared with the generated `frontend/src/routeTree.gen.ts` and written as the router writes them (`/trips/$tripId`). `/api/` addresses are not compared. When that file is missing or has no addresses, the result is `2`, never a pass.
5. **Where it runs**: a new `feature_map` layer in `/verify` (`3` is `SKIP`), a step in the `guard` job of `code-rules.yml`, and a "What the app does" part in `/guide`. It does not run in agent hooks: a page is written when the feature works, not before its first file.
6. **How `/verify` uses it**: before the browser walk, the agent reads the page of each feature it touched, opens that address, and looks for exactly what `Works when` says. A change that alters what a person sees corrects the page in the same change. `/second-review` compares the page with the app's behaviour.
7. **Two pages ship with every project**, for what the template already does: `accounts.md` (login, sign-up, password recovery, settings, user administration) and `items.md`. They name their `Code`, and `scripts/check_stack_facts.py` holds their claims against upstream.
8. **Its limits**: the check proves that a page exists and points at real places, not that its sentences are true. A feature that lives only in the frontend is not demanded.

## FR-104: A shorter `AGENTS.md`

1. **The limit counts characters**: at most 7,000 for every flow with every optional item, without `## Project context`, and no paragraph over 600. It replaces the 75-line limit.
2. **What may leave**: a rule leaves only when an automatic check stops the mistake with a message that says what to do instead, **and** the mistake can be undone. What destroys data, or what only shows up later in production, stays in words, also because Codex runs no hooks until the user trusts them.
3. **Section by section**:

   | Part | Becomes |
   | --- | --- |
   | Agent Guard Hooks (about 1,960 characters) | about 500: the guard may stop you, do what its message says, never work around it; data-destroying commands need the user's yes; the switches are in `project-rules.json`; GitHub repeats the checks; Codex asks once, via `/hooks` |
   | Verification Evidence, Second Review, "when something is broken" (about 1,500) | about 500: when to use `/verify` and `/second-review`, and that the owner's site is only looked at. The steps are in those two skills already |
   | Changing configuration (about 1,280) | about 800: the same facts, shorter. None is dropped, because no check holds them |
   | Guardrail Ratchet (about 560) | about 300 |
   | Development guardrails after Karpathy (about 1,000) | about 700, with the attribution, and with FR-105 worked in |
   | Stack, commands, layout, flow, provenance | same content, shorter wording; one new line names `feature_map.py` |

4. **Nothing is lost on the way**: each statement that leaves is listed in ADR-044 with the check or skill that now holds it. A test fails when a listed check or skill no longer mentions it.
5. The four agent tools still read the same file, and `## Project context` is untouched.

## FR-105: Fix the cause

1. **New built-in check `hidden_failures`** in `guard.py`, switched on in `project-rules.json` for new projects, off when missing. It judges new code in `backend/app/`, `backend/tests/`, `frontend/src/`, and `frontend/tests/`, without migrations, installed components, and generated files:

   | Stopped | Left alone |
   | --- | --- |
   | Python: `except:`, `except Exception:`, or `except BaseException:` that does nothing (`pass`, `...`), and `suppress(Exception)` | a named exception such as `except KeyError: pass`; a handler that logs, returns, or raises |
   | TypeScript: an empty `catch {}`, and `.catch(() => {})` or one that only returns `null` or `undefined` | a `catch` with any statement in it |
   | a test switched off without a condition: `@pytest.mark.skip`, `@pytest.mark.xfail`, `pytest.skip()` as the first statement of a test, `test.skip("...")`, `test.fixme("...")`, `describe.skip` | `skipif`, Playwright's `test.skip(condition, "reason")`, `pytest.importorskip` |
   | `test.only` and `describe.only`: the other tests no longer run | |

2. **The way out is the one FR-102 already has**: a `why:` comment directly above or inside, with a reason from outside this code. It does not excuse `.only`.
3. **The message says what to do instead**: find out why it fails and repair it there; catch the one error you expect, by name; let the others reach the log.
4. **False alarms are worse than misses**, as in FR-102: Python is read with `ast`, TypeScript with the reader that FR-102 brought. What cannot be read for certain is not judged. Code that the change only moves or renames is not new.
5. **In words**, replacing part of today's guardrails in `AGENTS.md`: the smallest change is the smallest one that removes the cause. For a bug: name the cause in one sentence, write the test that fails because of it, repair it where it arises, and look for the same mistake elsewhere.
6. **In `/verify`**: the evidence for a bug fix names the cause, the test that failed before the repair, and the same test passing after it, both with their real output. When the cause was not found, the agent says so and calls the change a workaround. `/second-review` asks whether the change removes the cause or only its symptom.
7. **Its limits**: a check sees that a failure is swallowed, not that a repair sits in the wrong place. That stays with the test and the reviewer.

## Existing projects

Update Mode refreshes `guard.py`, `/verify`, `/guide`, and `/second-review` as before. Its one question about growing projects gains two parts, each only after a yes:

- **the map of features**: the agent writes the pages for the features that exist, from the app itself, and shows them to the user;
- **hidden failures**: `"hidden_failures": true`, nothing else.

A `code-rules.yml` that the user has not changed is replaced by the new one. The step on `AGENTS.md` offers the shorter text as a diff and names every line of the user's own that it would remove; those stay unless the user agrees.

## Testing Decisions

- Offline tests at the seams that exist: the hook with real payloads of all four agents, `--check` with and without `--base` in temporary Git repositories, `verify_app.py`, `guide.py`, the generated tree, and the workflow's own commands. One new seam: `feature_map.py` as a command.
- Each rule has a real mistake that it must stop and allowed code that it must leave alone.
- **A freshly generated project passes its own rules**, also when every upstream file counts as new: no hidden failure, both pages correct.
- The reader's answers on empty `catch` blocks are compared with the TypeScript parser on public code, as in v1.8.0.
- This repository's CI writes the pages of its two linked features, runs the map's check, breaks one address, and expects the check to fail.
- The published guard exam must not get worse. No comparison of AI sessions is run.

## Out of Scope

- **A command that proves by itself that a new test fails without the repair.** It would build and run an older copy of the app next to the current one, which doubles the time and adds a second kind of Test Site. The two test runs in the evidence come first; this can follow when they turn out not to be enough.
- Screenshots or selectors in the pages: they go stale, and browser tests already hold them.
- Finding deleted tests or weakened assertions, making the map a merge gate, and moving old code.

## Steps

1. Codex reviews this spec; its findings are worked in; Moofon accepts it.
2. A small shared base: the `hidden_failures` switch, the new `/verify` layer, and the names both parts use.
3. FR-103 and FR-105 side by side in two worktrees, built test-first.
4. After merging them, FR-104, because it shortens what both of them touch; then ADR-044, the four READMEs, `CONTEXT.md`, Update Mode, and the changelog.
5. Codex reviews the finished work; findings are fixed and checked again; release v1.9.0.
