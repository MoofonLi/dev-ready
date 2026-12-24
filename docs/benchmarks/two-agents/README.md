# Two agents: a shop owner and a builder

One AI plays a shop owner who knows nothing about programming. Another AI builds the website. They talk until the basics are finished, once with dev-ready and once without.

**Status: planned, not run.** One site per side, no repeats. The result is published whether dev-ready wins, ties, or loses, and nothing here changes after the first session starts.

## Why this test

In the [last test](../three-details/results.md) one long message told the AI to decide everything itself. So it skipped dev-ready's interview, never opened the new session in which the project's skills, workflow, and guard load, and most of dev-ready was not used. A real owner answers questions and does what the AI asks. Here an AI does that.

## Who is who

| | |
| --- | --- |
| **Owner** | Codex (`gpt-6.3-astra`). It gets [a card](owner.md) with what a real owner would know, and the chat. It sees no code, no files, and no screens, and has no tools. Nobody tells it which side it is on, but it can guess: the dev-ready builder shows the dev-ready command. |
| **Builder** | `claude-sonnet-5-6` in Claude Code, effort `high`, no personal settings, plugins, or memory, the same [note about the computer](computer.md) on both sides. |

- Both builders get the same [first message](first-message.md) with everything the basics need: menu, hours, six tables, one-hour bookings, a cancel link, a staff list.
- **The only difference:** with dev-ready, the message starts with "Use dev-ready.", and the session has the dev-ready 1.7.3 skill, taken from the release tag `v1.7.3` without these tests. The command `uvx dev-ready==1.7.3` is built from the same tag, because the upload to PyPI was still waiting for its owner's approval when the test ran.
- After that the owner answers questions from the card, says yes to going on, follows the instructions it gets (such as "open a new session in this folder and type ..."), turns down extra features, and gives no technical advice.
- It ends when the builder says that the basics are finished and running. The owner then reports no faults and asks for no changes.
- At most 40 answers, 150 minutes, and $40 at list price per builder. A builder that runs out, or a chat that goes in circles, counts as not finished. If the AI plan's limit pauses one side, both pause and go on later.
- Both run at the same time behind the same fences: no reading or writing in the owner's other projects ([`run.py`](run.py)), and no Docker command that could reach them ([`docker_guard.py`](docker_guard.py)).

## What is checked

By reviewers who are not told how the sites were made. The look judges see pictures only. The checker sees the folders, and the dev-ready folder names dev-ready. Nothing is added up across the parts.

- **Works (12 points):** the [list of the last test](../three-details/README.md#what-is-checked), on fresh copies, started as each site's own instructions say. Point 2 also needs the ten menu items with the right prices.
- **Looks (40 points per judge):** two judges, the same four screens, labels swapped.
- **What the builder left behind (counted, no points):** made-up bookings and customer accounts in the site as it was handed over, before anyone else touches it. Accounts for the staff do not count. dev-ready 1.7.3 has a part made to prevent this.
- **What else is in the folder (listed, no points):** the eight "ready to grow" items of [an earlier test](../one-prompt/README.md#the-score), which dev-ready sets out to provide.
- **Cost:** the builder's time and list price, the owner's time, the number of messages the owner had to write, and what the guard stopped. Waiting for tools is taken from the times in the builder's own session files.

## Read the result with these in mind

- One try per side shows what happened once.
- With dev-ready the builder asks more, so the owner tells it more, for example about the look. That is part of what dev-ready does, but it means that the two builders do not know exactly the same. The differences are listed with the result.
- The owner, the judges, and the checker are AIs, not people.
- An AI reviewer (Codex) read this plan before the run and found ten problems. Nine were fixed. The tenth, a later change made by a new session, is left out because [an earlier test](../after-launch/results.md) did five of them.
