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
