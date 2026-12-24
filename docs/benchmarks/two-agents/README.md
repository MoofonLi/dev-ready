# Two agents: a shop owner and a builder

One AI plays a shop owner who knows nothing about programming. Another AI builds the website. They talk until the basics are finished, once with dev-ready and once without.

**Status: planned, not run.** One site per side, no repeats. The result is published whether dev-ready wins, ties, or loses, and nothing here changes after the first session starts.

## Why this test

In the [last test](../three-details/results.md) one long message told the AI to decide everything itself. So it skipped dev-ready's interview, never opened the new session in which the project's skills, workflow, and guard load, and most of dev-ready was not used. A real owner answers questions and does what the AI asks. Here an AI does that.

## Who is who

| | |
| --- | --- |
| **Owner** | Codex (`gpt-6.3-astra`). It gets [a card](owner.md) with what a real owner would know, and the chat. It sees no code, no files, and no screens, has no tools, and is not told which side it is on. |
| **Builder** | `claude-sonnet-5-6` in Claude Code, effort `high`, no personal settings, plugins, or memory, the same [note about the computer](computer.md) on both sides. |

- Both builders get the same [first message](first-message.md) with everything the basics need: menu, hours, six tables, one-hour bookings, a cancel link, a staff list.
- **The only difference:** with dev-ready, the message starts with "Use dev-ready.", and the session has the dev-ready 1.7.3 skill, as released.
- After that the owner answers questions from the card, says yes to going on, follows the instructions it gets (such as "open a new session in this folder and type …"), turns down extras, and gives no technical advice.
- It ends when the builder says that the basics are finished and running. The owner then reports no faults and asks for no changes.
- At most 150 minutes and $40 at list price per side. Both run at the same time. [`run.py`](run.py) carries the messages.

## What is checked

The same as in the last test, on fresh copies, by reviewers who are not told how the sites were made. Nothing is added up across the parts.

- **Works (12 points):** the [list of the last test](../three-details/README.md#what-is-checked). Point 2 also needs the ten menu items with the right prices.
- **Looks (40 points per judge):** two judges, the same four screens, labels swapped.
- **What else is in the folder (listed, no points).**
- **Time**, split into the AI's own work and waiting for downloads, builds, and tests. List-price cost, the number of messages the owner had to write, and what the guard stopped.

## Read the result with these in mind

- One try per side shows what happened once.
- With dev-ready the builder asks more, so the owner tells it more, for example about the look. That is part of what dev-ready does, but it means that the two builders do not know exactly the same.
- The owner, the judges, and the checker are AIs, not people.
