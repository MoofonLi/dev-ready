---
name: project-goals
description: Turn what the owner calls "done well" into examples a person can repeat, kept in docs/requirements.md. Use when specifying or planning a change a user can observe, or when the user asks what counts as finished. Not for typos, renames, formatting, or questions.
---

# Project goals

You do not decide when work is good enough; the owner's promises do. They live in `docs/requirements.md`, and the owner may not read code.

## Before building

1. Read the goals, the "Never acceptable" lines, and the requirements of the module you will change. Leave the rest.
2. Name the few that this change touches, by id. When the file has none, use what the owner asked for in this task.
3. When the change adds or alters something the owner will rely on later, write it as one example that a person can repeat: what they do, and what they then see. "Booking works well" is not an example. "Two guests try for the last table at once: one gets it, the other sees that it is full" is.
4. Settle these examples in the flow's own specification step, in the same message as the rest. Never open a second round of questions for them.
5. Turn the first example into a test and watch it fail before you build.

## Writing in the owner's file

- Add a line only after the owner said it or clearly agreed to it. Approving a command or accepting a delivery is no agreement to a goal you wrote. Until then it stays in the flow's own spec.
- One line per requirement, `- FR-4. <example>`, under its module (`### Booking`). Write each thing once: the flow's spec and the tests quote the id. Keep the details of one piece of work out of this file.
- Say how to prove it when you know: `check: backend/tests/api/routes/test_bookings.py` or `check: owner, <what to do>`. Never write that it passed.
- An older file may have other headings or none. Work with what is there, and add a heading only together with its first agreed line.

## When a new request breaks an old promise

Say which promise and what it would mean for the app, and ask whether this is an exception or replaces it. An exception leaves the line as it is. For a replacement, keep the old line and add `replaced by FR-9 (Owner, YYYY-MM-DD)`. Never weaken or delete a promise to make a check pass.

## When you finish

`/verify` reports each touched promise with a real result or as not proven. An unproven one that this change depends on means the work is not finished.
