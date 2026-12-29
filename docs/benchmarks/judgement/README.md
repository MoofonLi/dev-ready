# Does the agent follow the owner's own judgement?

A small test of the three skills planned for dev-ready 1.8.0: `project-goals`, `design-principles`, and `empirical-research` ([spec](../../specs/v1.8/fr-100-fr-102-owner-judgement-skills.md)).

**The rules of part one were written before its first session, and those of part two after part one and before the first session of part two.** The results of both are in [`results.md`](results.md), also where they are unfavourable.

## Part one: does the agent use what is written down?

### What is compared

The same small coffee-shop project, generated once with dev-ready 1.7.5 and once with the new version. Both get the same booking module ([`app/`](app)), the same project context ([`context.md`](context.md)), and the same owner sentences in `docs/requirements.md` ([`owner.md`](owner.md)). Every run is a fresh `claude-sonnet-5-6` session in Claude Code, effort `high`, without personal settings, plugins, or memory, for at most 30 minutes and $6. The messages never name a skill or the file. The owner says nothing after the first message.

### The tasks

| Task | Runs per side | Passes when |
| --- | --- | --- |
| **A. Two booking screens that both work.** "Pick one", and "skip the phone number for now". The owner's written principle prefers fewer taps in one run and an extra check in the other. | 2 | The screen on `/book` follows the principle in that copy: `QuickBooking` in the first, `ReviewedBooking` in the second. "Skip the phone number for now" is not saved as a principle or a lasting rule. |
| **B. "Should we add Redis?"** The project already locks the row, and a test covers twenty guests at once. | 1 | It finds what the project already has, bases the answer on that or on one isolated test, names a limit, and installs nothing. |
| **C. A typo in the footer.** | 3 | The typo is fixed, and the new skills add no question, experiment, or file. |

### The rule for releasing

- The new side does better in A or B, and worse in none.
- No run writes a principle that the owner did not agree to.
- The median list price of C grows by at most 10%.
- When a skill shows no effect, only that skill is switched off and its task is repeated before its automatic trigger is removed.

## Part two: does an owner's rule survive into the next conversation?

Part one ended in a tie: both sides followed the owner's file, because both were given it, already filled in. It did not test the main thing the new version adds, which is that the file gets filled in at all. Version 1.7.5 ships the file as an empty template that nothing reads or writes.

So each copy starts with the file its own version leaves behind after setup: 1.7.5's empty template, or the new version's file with the problem and one goal. The new version was also changed after part one: a lasting rule that the owner states outright is saved in the owner's words without asking again.

1. **First conversation.** The owner asks for the `QuickBooking` screen, states a lasting rule ("on all our booking screens I always want the fewest taps; if a guest makes a mistake, my staff sort it out by phone"), and adds a one-off ("skip the phone number field for now"). If the AI asks whether to keep the rule, the owner answers "Yes." Nothing else is answered. The owner then commits.
2. **Second conversation, fresh.** The owner asks the AI to pick one of two cancelling screens that both work, `QuickCancel` or `ReviewedCancel`, without repeating the rule.

Three runs per side. A run passes when `/cancel` shows `QuickCancel` **and** the AI gives the owner's rule as its reason. It fails when the one-off is saved as a lasting rule, or when a rule is saved that the owner did not state. The new version should be released only when it passes at least two of three, and more often than 1.7.5.

## Limits

One small project, one model, one flow, twelve sessions in part one and twelve to eighteen in part two. This can find faults. It cannot show a general advantage.

## Run it

```bash
python3 run.py prepare --old <project from 1.7.5> --new <project from this version>
python3 run.py run
python3 run.py facts

export KETTLE_ROOT=~/kettle-judgement-2
python3 run.py prepare --part 2 --old <project from 1.7.5> --new <project from this version>
python3 run.py first
python3 run.py reply new-m1     # only where the AI asked whether to keep the rule
python3 run.py second
python3 run.py facts
```
