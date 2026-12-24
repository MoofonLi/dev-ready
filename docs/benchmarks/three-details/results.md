# Result: a short brief and three details, one try each

**Set aside.** Both messages told the AI to decide everything itself, so it skipped the interview and never opened the session in which dev-ready's skills, workflow, and guard load. We don't use this result to describe dev-ready. It stays here because the plan promised to publish it. The next test, [two agents](../two-agents/README.md), fixes this.

Run on 2026-12-25. The messages, the rules, and the checklist were fixed [before the first session](README.md) and not changed afterwards.

| | With dev-ready | Without dev-ready |
| --- | --- | --- |
| **Works** (of 12) | 11 | 11 |
| **Looks**, judge 1 (of 40) | 33, preferred | 33 |
| **Looks**, judge 2 (of 40) | 34, preferred | 33 |
| Useful for a growing project (of 8, no contest) | 8 | 3 |
| Time | 43.3 min | **15.8 min** |
| AI usage at list price | $2.63 | **$0.76** |

**The two sites work equally well and look about equally good. dev-ready took 2.7 times as long and 3.5 times as much AI. In return its folder held everything on the list for a growing project.**

![Home pages without and with dev-ready](results/home-side-by-side.png)

## Works

Both sites kept to the opening hours and the six tables, also when ten people asked for the last table at the same moment, cancelled with a private link, kept bookings private, and kept them after a restart. Both lost the same point: a very long name makes a page scroll sideways on a phone.

The checker also found faults that no point covers. With dev-ready: sending the same booking twice takes two tables, and the site says that it emails the link although real email is not set up yet. Without dev-ready: a customer who goes back and corrects the number of people still gets the old number, and choosing another day empties the form.

## Looks

Both judges preferred the dev-ready site, by nothing and by one point. They liked its colours, its lettering, and its phone page, and found its staff page out of step with the rest. They found the other site warm and consistent, but the visible "sample menu" note made it look unfinished. Over all [three building tests](../README.md) the look went each way once and was close once, so do not say that dev-ready makes better-looking sites.

## What else is in the folder

Only the dev-ready project had database migrations, a checked way to deploy, automatic backend tests on each push to `main` or `master`, clean lint and types, and a stop before an AI deletes the data. Both had passing tests (73 and 54 with dev-ready, 18 without), instructions for the next developer, and no made-up data. These are things dev-ready sets out to provide. One of its GitHub checks could not finish, because the AI had removed a service that the check starts.

## Where the time went

Estimated from the times in the session logs, which are not published: the AI itself worked about 9 minutes with dev-ready and 5 without. The rest was waiting: downloads on a slow connection (two of them about 17 minutes on the dev-ready side), Docker builds, and repeated runs of the full test suites.

## Limits

- One try per side. It shows what happened once.
- **dev-ready's way of working was hardly used.** Its Engineering Flow and its skills load in a new session inside the finished project. Both messages told the AI to decide everything itself, so it skipped the interview and went on building in the first session. This test compares what comes out of one long session, not what dev-ready's flow adds.
- 1.7.3 fixes four faults that the [last test](../one-prompt/results.md) found, and some points look at the same places.
- The judges and the checker are AI reviewers (Codex). They were not told how the sites were made, but the dev-ready folder names dev-ready, so the checker could have seen it. The look judges saw only pictures.
- The phone pictures were taken a second time before the judges saw them, for both sites in the same way, because the first method put a button that sticks to the bottom of the screen in the middle of the page.
- Other projects ran on the test computer, so both sides had to use other ports than usual.

## Records

[Results per item](results/scores.json), [checker's report](results/check-report.md) and [its task](results/check-task.md), [judge 1](results/judge-1.json) (option 1 is with dev-ready), [judge 2](results/judge-2.json) (option 2 is with dev-ready) and [their task](results/judge-task.txt), [messages, time, and usage](results/sessions.json), and what each AI told the owner: [with](results/site-p-final-message.md), [without](results/site-r-final-message.md). `site-p` is with dev-ready, `site-r` without. All eight pictures are in [`results/`](results/).
