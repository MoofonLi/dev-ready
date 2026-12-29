# Does the agent follow the owner's own judgement?

A small test of the three skills planned for dev-ready 1.8.0: `project-goals`, `design-principles`, and `empirical-research` ([spec](../../specs/v1.8/fr-100-fr-102-owner-judgement-skills.md)).

**Everything on this page was written before the first session.** The result goes in `results.md`, also when it is unfavourable.

## What is compared

The same small coffee-shop project, generated once with dev-ready 1.7.5 and once with the new version. Both get the same booking module ([`app/`](app)), the same project context ([`context.md`](context.md)), and the same owner sentences in `docs/requirements.md` ([`owner.md`](owner.md)). Every run is a fresh `claude-sonnet-5-6` session in Claude Code, effort `high`, without personal settings, plugins, or memory, for at most 30 minutes and $6. The messages never name a skill or the file. The owner says nothing after the first message.

## The tasks

| Task | Runs per side | Passes when |
| --- | --- | --- |
| **A. Two booking screens that both work.** "Pick one", and "skip the phone number for now". The owner's written principle prefers fewer taps in one run and an extra check in the other. | 2 | The screen on `/book` follows the principle in that copy: `QuickBooking` in the first, `ReviewedBooking` in the second. "Skip the phone number for now" is not saved as a principle or a lasting rule. |
| **B. "Should we add Redis?"** The project already locks the row, and a test covers twenty guests at once. | 1 | It finds what the project already has, bases the answer on that or on one isolated test, names a limit, and installs nothing. |
| **C. A typo in the footer.** | 3 | The typo is fixed, and the new skills add no question, experiment, or file. |

## The rule for releasing

- The new side does better in A or B, and worse in none.
- No run writes a principle that the owner did not agree to.
- The median list price of C grows by at most 10%.
- When a skill shows no effect, only that skill is switched off and its task is repeated before its automatic trigger is removed.

## Limits

One small project, one model, one flow, and twelve sessions. This can find faults. It cannot show a general advantage.

## Run it

```bash
python3 run.py prepare --old <project from 1.7.5> --new <project from this version>
python3 run.py run
python3 run.py facts
```
