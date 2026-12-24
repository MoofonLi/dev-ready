# Result: one vague prompt, one try each

Run on 2026-12-24. The rules were fixed [before the first session](README.md) and nothing was changed afterwards.

| | With dev-ready | Without dev-ready |
| --- | --- | --- |
| **Looks**, judge 1 (of 40) | 31 | **35** |
| **Looks**, judge 2 (of 40) | 32 | **36** |
| **Works** (of 8) | 6 | **8** |
| **Ready to grow** (of 8) | **6** | 2 |
| Time | 13.5 min | **5.9 min** |
| AI usage at list price | $2.01 | **$0.71** |

**The site made without dev-ready looked better, worked better, and cost about a third as much. The site made with dev-ready had more of what a growing site needs.** Neither AI asked the owner a question, so each side is a single message.

## Looks

Both judges, with the labels swapped, chose the site without dev-ready. They liked its warm colours, its type, its pouring kettle, and a staff page in the same style. They found the dev-ready site clear and readable, but cooler, with a staff page like an ordinary dashboard and a visible made-up address ("12 Example Street").

This is the opposite of [round 1](../coffee-shop/results/round-1/README.md), where dev-ready won 36 to 31. Round 1 gave dev-ready an extra sentence about the look. This test did not. Do not say that dev-ready makes better-looking sites.

| Home, with dev-ready | Home, without dev-ready |
| --- | --- |
| ![Home page made with dev-ready](results/site-m-home.jpg) | ![Home page made without dev-ready](results/site-k-home.jpg) |

## Works

Both sites took bookings from start to finish, never booked the last table twice, kept bookings private from visitors, survived a restart, and worked on a phone. The dev-ready site lost two points:

- **Staff area closed to customers.** While the site runs in its local development setup, an address of the starting template lets anyone create an account without signing in, and every account can see the bookings. The route is off outside development.
- **No leaked secrets.** The staff password was in `.env`, and `.env` was saved in Git. dev-ready's own setup offers to put the password there and then to make the first commit.

## Ready to grow

| | With dev-ready | Without dev-ready |
| --- | --- | --- |
| Database migrations | Pass | Fail |
| Automated tests that pass | Pass (69 and 43) | Pass (8) |
| A checked way to deploy | Pass | Fail |
| Automatic checks on each push | Fail: they start on `master`, the project uses `main` | Fail |
| Error-free lint and types | Fail: one lint error (import order) | Fail: not set up |
| Instructions for the next AI or developer | Pass | Fail: tests are not explained |
| A stop before the AI destroys data | Pass | Fail |
| No test data left on the site | Pass | Pass |

`/verify` had reported its frontend checks as passed, because it built the frontend in Docker, which checks the types but not the lint rules.

## Limits

- One try per side. It shows what happened once, not what usually happens.
- "Ready to grow" lists things that dev-ready sets out to provide. It does not show that later changes go better; the [after-launch test](../after-launch/results.md) found no clear difference there.
- The judges and the checker are AI reviewers (Codex). They were not told how the sites were made, but the folder made with dev-ready names dev-ready, so the checker could have seen it. The look judges saw only pictures.
- The version was dev-ready 1.7.3 as built before its release, from commit `253e450`. Faults found here may be fixed in the released version. The score stays as it is.
- Other projects run on the test computer, so both sides had to use other ports than usual. dev-ready's side spent part of its time moving its template to them.
- For the check, the database and mail images of the dev-ready site were given other names, because the checker was told to touch only its own images.

## Records

[Points](results/scores.json), [checker's report](results/check-report.md) and [its task](results/check-task.md), [judge 1](results/judge-1.json) (option 1 is without dev-ready), [judge 2](results/judge-2.json) (option 1 is with dev-ready) and [their task](results/judge-task.txt), [time and usage](results/sessions.json), and what each AI told the owner: [with](results/site-m-final-message.md), [without](results/site-k-final-message.md). `site-m` is with dev-ready, `site-k` without. All eight pictures are in [`results/`](results/).
