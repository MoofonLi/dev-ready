# Round 1: one site without dev-ready, one with it

Built on 2026-12-24 by `claude-sonnet-5-6` in Claude Code, with dev-ready 1.7.0. **One site per side**, so this shows what happened once, not what usually happens.

![The two home pages](../../../../media/compare-home.png)

| | Without dev-ready (`site-a`) | With dev-ready (`site-b`) |
| --- | --- | --- |
| [Checklist](checklist-report.md) | 10 of 10 | 10 of 10 |
| Looks, judge 1 | 31 of 40 | **36 of 40** |
| Looks, judge 2 | 31 of 40 | **36 of 40** |
| AI working time | 38.9 min | 36.2 min |
| AI usage at API list price | **$3.47** | $7.85 |

## What it shows

- **Function: a tie.** Both sites started first time, refused double bookings, kept customers' data private, and worked on a phone and in both languages.
- **Looks: both judges picked the site made with dev-ready.** They liked its booking page, menu layout, and phone layout more. They also noted a date card cut off at the edge.
- **Cost: dev-ready used about 2.3 times as much.** The AI read more instructions and took more steps. A subscription does not bill this amount, but the work uses up its limit faster.

![The two booking pages, same area of each](../../../../media/compare-booking.png)

## Why to be careful with this

- **One run per side.** Another run could turn out differently.
- **The dev-ready side was told more about the look.** Its setup prompt answered dev-ready's look question with "distinctive and polished, with some movement". The other side got only the brief, which asks for a site that looks "like a real coffee shop's site, not a demo". Part of the looks gap may come from that sentence.
- **The judges were two AI reviewers, not people.** They saw only screenshots, with the labels swapped between them. Their scores were identical, so count them as less than two independent opinions.
- **The checklist was too easy to separate the two.** Both got full marks, so it cannot show which one is stronger.
- **The build was paused once on both sides**, when a usage limit was reached, and then continued. See [sessions.md](sessions.md) for this and every other irregularity.

## Files

- [checklist-report.md](checklist-report.md) and [checklist-scores.json](checklist-scores.json): evidence for each item, by a checker who did not know which site was which.
- [looks.json](looks.json): both judges' scores and reasons.
- [sessions.md](sessions.md): time, tokens, and cost for each step.
