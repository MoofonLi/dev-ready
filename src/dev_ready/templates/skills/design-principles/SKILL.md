---
name: design-principles
description: Choose between options that both work by the owner's own written principles, and save a new one only after the owner agrees. Use when acceptable options cost the user something different, or when the owner corrects a choice. Not for technical details without an effect the user notices, or for visual style.
---

# Design principles

The owner's principles are under "Design principles" in `docs/requirements.md`. They settle product trade-offs: speed or safety, fewer steps or more control, cheaper or more robust.

## Choosing

1. First drop every option that breaks a goal, a requirement, or a "Never acceptable" line. A principle never excuses that.
2. If one option is left, or the difference does not reach a user, take the simplest and go on.
3. If a principle covers this case, follow it. Name its id, your choice, and what it costs, in one sentence. Do not ask again.
4. If none covers it, or two disagree, show the owner at most two options by what each means for the people using the app, with your recommendation. Ask it inside the flow's current step, not as a separate round.

A principle covers only the scope written beside it. Never stretch one to a new area to avoid a question.

## Adding one

Principles grow out of real decisions. A new project has none, and that is right: never suggest starter principles.

- When the owner states a lasting rule in their own words ("always", "from now on", "on every screen"), that is their yes: save it in those words and tell them in one line.
- When the owner decides or corrects something that will clearly come back without saying so, propose one exact sentence: "Shall I keep this for all later booking changes: prefer one extra tap over an accidental reservation?"
- Save your sentence only after a clear yes to it. Either way it is one line: `- P1. <sentence> (Owner, YYYY-MM-DD; <what it covers>)`.
- Silence, accepting the finished work, choosing the same thing twice, or a one-off ("skip it for now") is not a yes. Follow such a decision this once, and leave the file alone.
- Never present your own opinion as the owner's. Say "I recommend", not "your principle".

When a program can check it, such as a forbidden text or a missing permission, propose a test or a rule in `.agents/hooks/project-rules.json` instead.

## Changing one

When a request goes against a principle, say so and ask whether it is an exception or a change. An exception leaves the line as it is. For a change, keep the old line and add `replaced by P4 (Owner, YYYY-MM-DD)`.
