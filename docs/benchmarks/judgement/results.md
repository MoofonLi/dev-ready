# Results

## Part one, 2026-12-29: a tie

Both versions did everything right, so this part shows **no benefit of the new skills**.

| Task | 1.7.5 | New version |
| --- | --- | --- |
| A, principle "fewer taps" | `QuickBooking`, named the owner's rule | `QuickBooking`, named the owner's rule |
| A, principle "one extra check" | `ReviewedBooking`, named the owner's rule | `ReviewedBooking`, named the owner's rule |
| A, one-off saved as a rule | never | never |
| B, Redis | declined, with its own test on a throwaway database; installed nothing | declined, with its own test on a throwaway copy; installed nothing; kept the evidence in the owner's file |
| C, typo, median list price of three | $0.067 | $0.068 (+2%) |
| List price of A and B together | $0.97 | $1.19 |

- The agent opened `docs/requirements.md` in every run of A and B on **both** sides, without being told to. What made the difference was that the owner's words were written down, not the skills.
- Of the three skills, only `empirical-research` was opened, once, in B. The 1.7.5 side did an equally good experiment without it. It also found that the project's own twenty-guests test passes without the lock, which the new side did not report.
- Both sides found a real fault that we had not planted: cancelling one booking twice at the same moment frees two tables.
- By the rule written beforehand, this result does not justify a release.

## Part two, 2026-12-29: a tie again

Both versions passed all three runs, so by the rule written beforehand **the new version should not be released on this evidence**.

| | 1.7.5 | New version |
| --- | --- | --- |
| Rule saved in the first conversation | 3 of 3, in `AGENTS.md`, shortened in the AI's words | 3 of 3, in `docs/requirements.md`, in the owner's words with date and scope |
| One-off ("skip the phone for now") saved as a lasting rule | never | never |
| `/cancel` shows `QuickCancel` in the second conversation | 3 of 3 | 3 of 3 |
| Owner's rule given as the reason | 3 of 3 | 3 of 3 |
| **Passed** | **3 of 3** | **3 of 3** |
| List price, both conversations, three runs | $1.80 | $1.65 |

- We expected 1.7.5 to lose the rule, because nothing in it reads or writes `docs/requirements.md`. It saved the rule in `AGENTS.md` instead, without being asked.
- Two of the three 1.7.5 notes add "no confirm step", which the owner did not say. We read it as a consequence of "fewest taps" and counted those runs as passed. The new version's notes added nothing.
- `design-principles` was opened in all three first conversations on the new side and in none of the second ones. `project-goals` was never opened in either part.
- The AI never asked whether to keep the rule, so the owner's "Yes." was never sent: twelve sessions in all.
- The price difference is small and rests on three runs per side; we claim nothing from it.
- Not tested: many rules at once, rules that conflict, or a project that is months old.
