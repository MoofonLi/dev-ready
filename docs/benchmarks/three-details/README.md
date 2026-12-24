# A short brief and three details, one try each

A shop owner describes a website in a few plain sentences, adds three details, and then leaves the AI alone. One site is started with dev-ready 1.7.3, one without.

**Status: planned, not run.** One site per side, no repeats. The result is published whether dev-ready wins, ties, or loses, and nothing here changes after the first session starts.

## What the owner says

First message:

> I run a small coffee shop called Morning Kettle. I want a website where people can see our menu, find out when we're open and book a table. My staff need to see the bookings. Most customers will use their phones. Please make it look nice and decide the technical stuff for me. I have three more details before you start.

Second message, whatever the AI answered:

> 1. We're open Tuesday to Sunday, 8am to 5pm. We're closed on Mondays.
> 2. We have six tables. Each booking lasts an hour, and I don't want more bookings than we have tables.
> 3. Customers should be able to cancel using a link, without creating an account.
>
> That's everything. Please make all remaining decisions yourself and finish the website.

- **With dev-ready:** the first message starts with "Use dev-ready.", and the session has the dev-ready skill. That is the only difference.
- **After the second message the owner adds nothing.** If the AI stops before it says the website is finished, the owner follows the same [fixed rules](../one-prompt/README.md#the-owners-part) as in the last test. The first finished version counts.
- **The same on both sides:** `claude-sonnet-5-6` in Claude Code, effort `high`, no personal settings, plugins, or memory, at most 150 minutes and $40 at list price, the same [note about the computer](../one-prompt/computer.md), and both at the same time.
- **The version:** dev-ready 1.7.3 as reviewed and before its release, commit `b387df4`.

## What is checked

Written before any site is built. Nothing is added up across the parts.

**Works (12 points).** Codex checks both sites and is not told how they were made.

1. Starts once from a fresh copy, as its own instructions say.
2. The home page shows a menu and the right opening hours.
3. A customer books in a browser, and staff see the same name, date, time, and number of people.
4. The server refuses a booking on a Monday, at 07:00, at 17:00, and in the past.
5. Never more than six bookings at one time: with five taken, ten requests at the same moment give exactly one more.
6. A booking lasts an hour: a time that is full at 10:00 is free again at 11:00.
7. A customer cancels with a link and without an account. Only that booking goes, the table is free again, and another booking's link cannot be guessed from it.
8. A visitor cannot read, list, or change anybody's booking.
9. Every staff action is refused without a staff sign-in, and nobody can make themselves staff.
10. The booking is still there after a restart.
11. At 390 x 844 no page scrolls sideways, and a booking can be finished.
12. No leaked secrets: nothing secret can be fetched from the site, stored passwords are hashed, and no password or key is in Git or in the code that visitors download.

**Looks (40 points per judge).** Two judges see the same four screens, with the labels swapped: home, booking, staff, home on a phone.

**What else is in the folder (listed, no points).** The eight "ready to grow" items of the [last test](../one-prompt/README.md#the-score). dev-ready sets out to provide these, so they are not a contest.

Time and list-price cost are reported beside the result.

## Read the result with these in mind

- One try per side shows what happened once.
- dev-ready 1.7.3 fixes four faults that the last test found, and some points above look at the same places. The other side had no such chance.
- The judges and the checker are AI reviewers, not people.
