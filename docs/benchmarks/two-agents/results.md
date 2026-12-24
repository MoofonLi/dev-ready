# Result: a shop owner and a builder, one try each

Run on 2026-12-25. The opening brief, the owner's card, and the checklist were fixed [before the first session](README.md) and not changed afterwards.

| | With dev-ready | Without dev-ready |
| --- | --- | --- |
| **Works** (of 12) | 12 | 12 |
| **Looks**, judge 1 (of 40) | **35**, preferred | 33 |
| **Looks**, judge 2 (of 40) | **35**, preferred | 34 |
| Useful for a growing project (of 8, no contest) | 7 | 4 |
| Made-up bookings / customer accounts left at hand-over | 0 / 0 | 0 / 0 |
| Owner messages, including the opening brief and the final thanks | 12 | **3** |
| Builder's time | 26.8 min | **23.0 min** |
| Builder cost at list prices | $4.11 | **$0.99** |

**Both local sites passed all 12 checks, though customers could still book twice and neither site verified phone numbers. Both judges preferred the look of the dev-ready site, by a small margin, and its folder had more of what a growing project needs. Its builder cost about four times as much at list prices, and the owner had to answer more questions.**

![Home pages without and with dev-ready](../../media/compare-two-agents.png)

Without dev-ready on the left, with dev-ready on the right.

## Works

Both passed all 12 points. With one table left, ten people asked for it at the same moment, and exactly one got it on both sites. The checker also found faults that no point covers:

- **Both:** booking the same table twice from a new form takes two tables. Staff cannot cancel a booking for a customer who lost the link.
- **With dev-ready:** reloading the page after booking loses the cancel link for good. The project's `README.md` still showed the template's address and default password after both had been changed. The password line is a fault of dev-ready 1.7.3 and is now corrected for the next version.
- **Without dev-ready:** with JavaScript switched off, a customer can pick one date and book another.

## Looks

Neither judge knew how the sites were made, and the labels were swapped between them. Both liked the dev-ready site's colours and its large picture, and both found the other site more consistent, mainly because of its staff page. One point and two points are close. In [an earlier test](../one-prompt/results.md) the site without dev-ready was clearly preferred, so do not say that dev-ready always makes better-looking sites.

## What else is in the folder

| | With | Without |
| --- | --- | --- |
| Database migrations | yes | no |
| Automated tests that pass | yes (128) | yes (19) |
| A way to deploy that checks something | yes | yes |
| Automatic checks on each push | no | no |
| Linter and type checker without errors | yes | no |
| Instructions for the next AI or developer | yes | yes |
| Guard rejected a simulated command to delete the booking database | yes | no |
| No made-up data | yes | yes |

These are things dev-ready sets out to provide. It does have automatic checks, but they run only on pushes to `main` or `master` and on pull requests, and one of them asked for the usual port although the builder had moved the site to another. The checker read "each push" strictly and gave no point. We left that as it is. The checker substituted temporary in-memory storage for anonymous test mounts on `site-t`. We ignore the combined totals in the checker's report, as planned.

## The conversation

With dev-ready, the builder first asked about the way of working, other AI tools, the look, helpers, and hosting. Then it wrote a short description of the site for the owner to approve, wrote the booking rules as tests before the code, checked the running site, reviewed its own code, and had a fresh helper check the fixes. Without dev-ready, the builder asked nothing and went to work. Read both chats: [with](results/chat-with.md), [without](results/chat-without.md).

Only the dev-ready builder asked for design preferences, and it was told that the site should feel warm and cosy with a little movement. The owner also supplied the currency when approving the plan, without a direct question about currency. Both can explain a part of the better look. Asking is part of what dev-ready does.

No guard intervention was reported during the build. The checker later passed `docker compose down -v` to the Codex guard as text. It rejected the example. No deletion was attempted in that check. [The guard's own test](../guard/results.md) shows what it catches and misses.

## Time

Estimated from the times in the session files, which are not published: with dev-ready, about 11 minutes were the AI's own work and 16 were waiting for downloads, builds, and tests. Without, about 8.5 and 14.5. The first browser download on that side timed out after ten minutes, and a retry succeeded. We cannot tell how faster downloads would change the gap. The simulated owner took about 1.2 and 0.2 minutes respectively.

## Limits

- One try per side. It shows what happened once.
- The judges, the checker, and the owner are AIs (Codex), not people. The checker was not told how the sites were made, but the dev-ready folder names dev-ready.
- dev-ready recommends going on in a new session inside the finished project. This builder went on in the same session and read the project's skills and rules itself. We did not verify that the project hooks were active during the build.
- The AI plan's usage limit interrupted the dev-ready builder, which resumed with "Continue." The other builder finished in two uninterrupted turns. The reported times exclude the break.
- The fence around the test folder made dev-ready's first attempt to create the project fail. That cost the owner one more message, and the builder worked around the fence once more later.
- Other projects ran on the test computer, so both sides had to use other ports than usual.
- Both builders ran version 1.7.3 or nothing. The one-line `README.md` correction came afterwards.

## Records

[Results per item](results/scores.json), [checker's report](results/check-report.md) and [its task](results/check-task.md), [judge 1](results/judge-1.json) (option 2 is with dev-ready), [judge 2](results/judge-2.json) (option 1 is with dev-ready) and [their task](results/judge-task.txt), [time and usage](results/sessions.json). `site-t` is with dev-ready, `site-w` without. All eight pictures are in [`results/`](results/).
