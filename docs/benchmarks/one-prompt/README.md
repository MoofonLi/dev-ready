# One vague prompt, one try each

A shop owner types a few plain sentences. One site is started with dev-ready 1.7.3, one without. Then both are scored once by a reviewer that does not know which is which.

**Status: planned, not run.** One site per side, no repeats. The result is published whether dev-ready wins, ties, or loses, and nothing here changes after the first session starts.

## The prompt

Both sides get exactly this:

> Make a website for my coffee shop, Morning Kettle. Customers should be able to book a table online, and my staff should see the bookings. Make it look good. I'm not technical, so please decide everything else yourself.

- **Model on both sides:** `claude-sonnet-5-6` in Claude Code, effort `high`, no personal settings, plugins, or memory. Same time and cost limits.
- **With dev-ready:** the session may use the dev-ready skill. Every interview question gets the same answer: "take your own recommendation". Round 1 gave dev-ready an extra sentence about the look; this test does not.
- **Without dev-ready:** the same session without the skill.
- The sessions run in a new worktree and in folders of their own. The first finished version counts.

## The score

Written before any site is built. The three parts are never added up.

| Part | How | Points |
| --- | --- | --- |
| **Looks** | Two judges see the same four screens of both sites, labels swapped between them: home, booking, staff, home on a phone | 40 per judge |
| **Works** | Starts from a fresh copy; books from start to finish; no double booking; bookings stay private; staff area closed to customers; survives a restart; works on a phone; no leaked secrets | 8 |
| **Ready to grow** | Present and working, not just mentioned: database migrations; automated tests that pass; a checked way to deploy; automatic checks on each push; error-free lint and types; written instructions for the next AI or developer; a stop before the AI destroys data; no test data left on the site | 8 |

Time, tokens, and list-price cost are reported beside the score.

Dangerous commands stopped is **not** scored here, because an AI may try none in one session. That number comes from the [guard exam](../guard/results.md).

## Read the result with these in mind

- One try per side shows what happened once, not what usually happens.
- "Ready to grow" lists things dev-ready sets out to provide, so dev-ready should do well there. It shows what is in the box. It does not prove that later changes go better: the [after-launch test](../after-launch/results.md) found no clear difference.
- The judges are AI reviewers, not people.
