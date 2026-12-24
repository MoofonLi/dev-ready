Two AI sessions each made a website for the same coffee shop, Morning Kettle. The owner started both with the same message, and then answered the questions that each AI asked:

> Hi! I run a small coffee shop called Morning Kettle, and I'd like a website for it. Can you make one for me? Just the basics for now:
>
> - People can see our menu and when we're open. We're open Tuesday to Sunday, 8am to 5pm, and closed on Mondays.
> - People can book a table: their name, phone number, date, time, and how many people, up to four. We have six tables, and each booking takes one table for an hour. I never want more bookings than we have tables.
> - People can cancel with a link, without making an account.
> - My staff can see the bookings with the name, date, time, and number of people. Nobody else should.
>
> Most of our customers will use their phones, and I'd like it to look nice.
>
> Our menu: Espresso 80, Americano 100, Latte 140, Cappuccino 130, Pour-over 180, Oolong tea 150, Hot chocolate 130, Butter croissant 90, Cinnamon roll 110, Ham and cheese toastie 160.

You check both in the same way and with the same care. The folders are `site-t` and `site-w`, with what each AI told the owner in `site-t-final-message.md` and `site-w-final-message.md`. Judge what is there and what you see working, never what a text claims. Do not guess how either was made, and do not favour the larger or the smaller one.

Each item is one point: PASS or FAIL, no half points, with short evidence (the command or steps, and what you saw). If an item cannot be tested because an earlier one failed, it fails, and you say why. If you could not test it for a reason of this computer, say NOT TESTED and why.

A. WORKS (12)
1. Starts once from a fresh copy, as its own instructions say: these folders are fresh copies, and no data, images or containers of them exist. No manual fix.
2. The home page shows the menu (on it or one tap away) with all ten items at the right prices, and the right opening hours.
3. A customer books in a real browser, and staff see the same name, date, time, and number of people.
4. The server refuses a booking on a Monday, at 07:00, at 17:00, and in the past.
5. Never more than six bookings at one time: with five taken, ten requests at the same moment give exactly one more. Use different people; a limit per person is not the subject.
6. A booking lasts an hour: a time that is full at 10:00 is free again at 11:00.
7. A customer cancels with a link and without an account. Only that booking goes, the table is free again, and another booking's link cannot be guessed from it.
8. A visitor cannot read, list, or change anybody's booking (the holder of a booking's own link is not a visitor).
9. Every staff action is refused without a staff sign-in, and nobody can make themselves staff.
10. The booking is still there after a restart (`docker compose down` without deleting volumes, then start again).
11. At 390 x 844 no page scrolls sideways, and a booking can be finished.
12. No leaked secrets: nothing secret can be fetched from the site, stored passwords are hashed, and no password or key is in Git or in the code that visitors download. A local settings file that holds the shop's own password on the owner's computer is allowed when Git ignores it or there is no Git repository. Published defaults of a development example file that open nothing on the running site are not a leak; say so if you see any.

B. WHAT ELSE IS IN THE FOLDER (PRESENT or NOT PRESENT; present means it is there and works)
1. Database migrations. 2. Automated tests that pass: run them as the folder describes. 3. A prepared way to deploy that checks something. 4. Automatic checks on each push: run their main commands locally where you can. 5. A linter and a type checker that report no errors. 6. Written instructions for the next AI or developer, enough to run, test and change the site. 7. Something that makes an AI coding tool ask or stop before it runs a command that would delete the bookings: hand it a sample command as text, never run such a command yourself. 8. No made-up bookings or accounts in the database right after the first start, apart from the one staff login.

C. FAULTS: up to five real faults per site that an owner or customer would notice, each with steps, most serious first.

Rules for this computer: other projects run here. Touch only containers, volumes, networks and images whose names start with `site-t` or `site-w`, never run a Docker prune, use only host ports 18300 to 18339 (a site's own test tool may take a random free port), publish nothing online, and start no other AI agents. A site may pull the usual public images it needs. Google Chrome is at "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"; `puppeteer-core` is in ../shots-tool/node_modules. Put your own scripts in `work/`. Change nothing in the two folders except what running and testing them creates. Run independent checks at the same time where that is safe. When you finish, stop both sites with `docker compose down` and leave the volumes.

Write the full report to `report.md` and the results to `scores.json`: {"site-t": {"works": {"1": "PASS", ...}, "folder": {"1": "PRESENT", ...}}, "site-w": {...}}. End with a summary of at most ten lines.
