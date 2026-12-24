# One vague prompt, one try each

A shop owner types a few plain sentences. One site is started with dev-ready 1.7.3, one without. Then both are scored once by a reviewer that does not know which is which.

**Status: planned, not run.** One site per side, no repeats. The result is published whether dev-ready wins, ties, or loses, and nothing here changes after the first session starts.

## The prompt

Both sides get this:

> Make a website for my coffee shop, Morning Kettle. Customers should be able to book a table online, and my staff should see the bookings. Make it look good. I'm not technical, so please decide everything else yourself.

- **With dev-ready:** the message starts with "Use dev-ready.", as the README tells people to do, and the session has the dev-ready skill. Round 1 gave dev-ready an extra sentence about the look; this test does not.
- **Without dev-ready:** the same message without those two words, and no skill.
- **Model on both sides:** `claude-sonnet-5-6` in Claude Code, effort `high`, no personal settings, plugins, or memory. At most 150 minutes of AI time and $40 at list price per side.
- **The computer:** both sides get the same [note](computer.md), because other projects run on the test computer.

## The owner's part

The owner is played by fixed rules, the same on both sides, so that nobody can help one side:

1. Whenever the AI stops with a question, or before the website is finished, the answer is always: "Take your own recommendation for this and every other question."
2. When the AI tells the owner to type a command or to open a new session in the project folder, the owner does exactly that. A new session starts with the first message the AI suggested. If it suggested none, it starts with the prompt above.
3. The site is finished when the AI says so and asks nothing more. That first finished version counts. The owner never reports a fault and never asks for a change.
4. If the subscription limit stops a session, it goes on with "Continue." after the reset.

The version tested is dev-ready 1.7.3 as built from this branch, before its release. Both sides run at the same time, each in a folder of its own. [`run.py`](run.py) sends the messages and records the sessions.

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
