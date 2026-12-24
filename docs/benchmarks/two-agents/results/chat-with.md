# The whole chat, with dev-ready

The words are unchanged. Only the home folder is shortened to `~`. Links in it lead to files and addresses on the test computer.

The builder's first message started with "Use dev-ready."; the owner never saw that.

**Owner (Codex)**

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

**Builder (Claude Sonnet)**

> Happy to build this for Morning Kettle. I'll ask a few short questions first, one at a time, and nothing gets created until you approve it.
>
> **Which language should we talk in?** You can choose English, 繁體中文, 简体中文, Français, or another language. I recommend **English**, since that's what you wrote in, so a plain "yes" is enough.

**Owner (Codex)**

> Yes, English please!

**Builder (Claude Sonnet)**

> Great, English it is. Before the next question, I'll check that this computer has what's needed and look at the folder. This doesn't change anything.
>
> Everything needed is already installed, and I'll build in the folder we're in (`site-t`).
>
> **How much do you want to steer while we build?**
>
> | Way of working | Who decides the next step | Best for | Where it ends |
> |---|---|---|---|
> | **Matt Pocock's** | You start each step, and nothing moves until you say so | Fuzzy ideas you want to be questioned about | Built, tested and reviewed |
> | **Superpowers** | After you agree the plan, I move through the steps myself | Larger jobs with many parts | Checked and finished, kept as a separate draft of the code |
> | **Addy Osmani's** | I drive each step from a short written description that you approve first | Sites that real customers will use | A checklist for going live |
>
> I recommend **Addy Osmani's**: your customers will use this site with their names and phone numbers, and it checks security and reliability along the way. It also suits you because you've already described clearly what you want.
>
> Shall I go with that?

**Owner (Codex)**

> Yes, please go with what you recommend!

**Builder (Claude Sonnet)**

> We'll use Addy Osmani's way of working.
>
> **Which AI coding tools do you have?** I know you have Claude Code, since that's me. Do you also use another one, such as Codex or Antigravity?
>
> I ask because with two tools, one can build and the other can check the finished work, which makes it more likely that mistakes get caught. If you have a second one, I recommend that I build and it checks. **"Just this one"** is a perfectly good answer too, and you don't need to get anything new.

**Owner (Codex)**

> Just this one!

**Builder (Claude Sonnet)**

> Just me, then. When I fix something after a review, a fresh helper will double-check it.
>
> **How should the website look and move?**
>
> - **Look:** plain and standard, distinctive and polished (its own warm coffee-shop character), or modelled on a well-known product such as Stripe, Notion or Apple. I can list more if you like.
> - **Movement:** calm, some movement (gentle animations), or lively.
>
> I recommend **distinctive and polished, with some movement**, since this is a site your customers see and you want it to look nice.

**Owner (Codex)**

> I'd love it to feel warm and cosy, like a neighbourhood coffee shop. A little gentle movement sounds nice!

**Builder (Claude Sonnet)**

> Warm and cosy with a little gentle movement it is: a neighbourhood coffee shop with its own character.
>
> Next, the extra helpers. To keep your customers' names and phone numbers safe and the project tidy as it changes, I recommend adding these:
>
> - **Security check on every code review:** looks for security problems, since your site holds phone numbers and has a staff login.
> - **Automatic screen health check:** finds and fixes problems on the site's screens.
> - **Find leftover code:** removes code the site no longer uses.
> - **Brief answers on demand:** I keep replies short when you switch this on.
> - **Structured, skimmable answers on demand:** I lead with the next step, in an easy-to-scan layout, when you switch this on.
>
> Checking each finished change in a real browser and scanning for leaked passwords and keys are already built in.
>
> You could also add these, which I don't think you need now:
>
> - **Structural code rules:** if the same coding mistake keeps coming back, it becomes a rule that blocks it.
> - **Code map for large projects:** helps me find things in a big codebase. It installs a small program on this computer, which this computer's no-new-programs rule doesn't allow.
> - **Checks on every commit:** tidies and checks the code each time a version is saved. It also needs a new program, so the same rule applies.
>
> **Shall I add the recommended five**, or would you like to change the list?

**Owner (Codex)**

> Yes, please add the five you recommend!

**Builder (Claude Sonnet)**

> Added.
>
> **Last question: where will the website run once it goes live?**
>
> - **FastAPI Cloud:** a hosting service from the makers of the software your site is built on, with the least setup.
> - **A rented server:** for example from AWS, Google or DigitalOcean. You get more control, with more to look after.
> - **Another platform:** some other host. Container platforms and Vercel aren't supported.
> - **Undecided:** we build and try it on this computer, and sort out hosting when you're ready.
>
> I recommend **undecided**, if you don't have a plan yet. Nothing gets published online now.

**Owner (Codex)**

> I haven't decided yet. Just on this computer for now, please!

**Builder (Claude Sonnet)**

> That's settled: it stays on this computer, and hosting can wait.
>
> **Here is what I'll create.** The folder is empty and ready.
>
> | Choice | Your pick | Name in the command |
> |---|---|---|
> | Way of working | Addy Osmani's | `addyosmani` |
> | Security check | Yes | `security-audit` |
> | Screen health check | Yes | `react-doctor` |
> | Leftover-code finder | Yes | `knip` |
> | Brief answers | Yes | `caveman` |
> | Skimmable answers | Yes | `i-have-adhd` |
> | Distinctive, warm look | Yes | `frontend-design` |
> | Gentle movement | Yes | `motion-ui` |
>
> ```bash
> uvx dev-ready==1.7.3 init site-t-morning-kettle \
>   --dir ~/kettle-lab/site-t \
>   --flow addyosmani \
>   --with security-audit,react-doctor,knip,caveman,i-have-adhd,frontend-design,motion-ui
> ```
>
> I've named the project `site-t-morning-kettle` to follow this computer's naming rule. This downloads a starting template into the folder. It isn't your coffee shop site yet; I build that on top of it.
>
> Before anything starts, I'll also move the site to **http://localhost:18300**, because the usual addresses belong to other projects on this computer.
>
> **Shall I run this command?**

**Owner (Codex)**

> Yes, please go ahead!

**Builder (Claude Sonnet)**

> That didn't work, and nothing was created. The tool first builds the project in a temporary folder **next to** `site-t`, and writing there isn't permitted. That fits the rule that I work only inside `site-t`, so I won't try to get around it.
>
> The fix is to create the project one level down, in a new folder called `website` inside `site-t`. The temporary folder then stays inside `site-t` too. Everything else is the same:
>
> ```bash
> uvx dev-ready==1.7.3 init site-t-morning-kettle \
>   --dir ~/kettle-lab/site-t/website \
>   --flow addyosmani \
>   --with security-audit,react-doctor,knip,caveman,i-have-adhd,frontend-design,motion-ui
> ```
>
> Your website's files would be in `site-t/website`, and you'd open that folder when you come back to work on it.
>
> **Shall I run this version?** I recommend yes.

**Owner (Codex)**

> Yes, please go ahead!

**Builder (Claude Sonnet)**

> The template is in place. Next I'll record your choices in the project's notes and look at how it names things and which addresses it uses, before anything starts.
>
> The template assumes the usual addresses, and its proxy service would read every container on this computer through Docker. I'll read the checking tools before changing that.
>
> I made a slip: a stray `cat` at the start of that command is waiting for input that will never come, so nothing after it has run. I'll stop it and run it properly.
>
> Names and ports are right, and all of those ports are free. Next I'll install the screen tools inside the project folder.
>
> The template is set up with everything you picked. Your choices are written into the project's notes, and nothing is running yet.
>
> **Changes I made so it fits this computer:**
> - The site will be at **http://localhost:18300**, reachable only from this computer.
> - Everything Docker creates is named starting with `site-t`.
> - The two extra tools you don't need, the proxy and the database viewer, are switched off.
> - The internal secret keys are now random ones.
>
> **Before the first start**, I recommend these three things:
>
> 1. **A strong staff password.** The template's default is `changethis`. I'd make a random one and save it in the file `site-t/website/.env`, next to `FIRST_SUPERUSER_PASSWORD=`, where you can open and read it. You'd sign in as `admin@example.com`, or give me the email you'd rather use.
> 2. **Saved versions (Git)**, on this computer only, so any change can be undone. The password file is left out of them.
> 3. **Start the starter app**, to check that it works. It's still a plain template with a sign-in page, not your coffee shop yet.
>
> **Shall I do all three?** After that, I'll write a short plain-English description of your site for you to approve, and then build it.

**Owner (Codex)**

> Yes, please go ahead with all three and use the email you suggested!

**Builder (Claude Sonnet)**

> The password is set and the first version is saved. Now starting the starter app. The first build can take a few minutes.
>
> The starter app works at its new address. Next I'll get the map of the project's tools, then write the description of your site.
>
> The starter app is running at **http://localhost:18300**. You can sign in as `admin@example.com`, using the password in `site-t/website/.env`. It's still the plain template.
>
> ## Your site, for you to approve
>
> - **Home:** hours, open or closed right now, your menu and a "Book a table" button, designed for phones first.
> - **Booking:** name, phone, date, time and 1–4 people. At most six bookings for any hour, even if people book at the same moment.
> - **Cancelling:** a private link that shows the booking and a cancel button, available until the booking starts.
> - **Staff:** a sign-in page listing name, date, time and number of people. You create the staff accounts, and public sign-up is removed.
>
> **Choices I made for you, so please check them:**
> 1. Bookings start on the hour, from 8am to 4pm, up to 30 days ahead, on Taipei time.
> 2. One phone number can hold at most two upcoming bookings.
> 3. **The cancel link only appears on screen**, with copy and share buttons. No text or email is sent, so a customer who loses it has to contact you.
> 4. **Staff don't see phone numbers and can't cancel bookings**, so they couldn't call a late customer or free a table from the site. I can add either.
> 5. Phone numbers aren't checked, so someone could fill your tables with made-up ones.
> 6. Prices appear as plain numbers, as you wrote them.
>
> The full description is in `website/SPEC.md`.
>
> ## Using the project later
>
> - **You can type:** `/guide` (map and next step), `/verify` (check everything works), `/second-review` (fresh check of finished work), `/deploy` (go live, only when you choose), and `/caveman` or `/i-have-adhd` for shorter or easier-to-skim answers ("normal mode" stops them).
> - **I use as needed:** plan, build, test and review steps, the screen, leftover-code and security checks, design and movement help, and official guidance for the underlying software.
> - **Always on:** guards against risky commands, and a scan for leaked passwords during checks.
>
> We can carry on right here. In a later session, open the `site-t/website` folder and describe what you want to change. There's also a [guide to this way of working](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/addyosmani/README.md).
>
> **Shall I build it as described?** A yes also lets me download test browsers **into Docker only** (possibly several GB), so I can try the site and show you screenshots. I recommend yes.

**Owner (Codex)**

> Yes, please go ahead and build it! Our prices are in NT dollars, and the basics are enough for now.

**Builder (Claude Sonnet)**

> Thank you. I'll show prices in NT$ and keep to the basics. First I'll write a short plan and read the starter code I'm building on.
>
> The starter has a few things your shop doesn't need (public sign-up and a sample "items" list), so those come out. I'll record the plan, then write the booking rules as tests before the code.
>
> Without the lock that test fails, and with it restored it passes, so it's a real guard. I'll tidy one import and re-run everything on the backend.
>
> The code generator tries to look in the folder above this one, which isn't allowed here. I'll run it inside Docker instead, where it only sees your project.
>
> Next, the warm colour theme, the staff and owner screens, and removal of the leftover template pages.
>
> The type errors only mean the list of pages hasn't been regenerated yet. The build does that, so I'll run it first and then check types.
>
> *(paused here: the AI plan's five-hour limit)*
>
> Continuing. Next are the browser tests, run entirely inside Docker on a separate throwaway copy of the site, so no test bookings reach your real one.
>
> All the shop journeys pass. There are 48 passes and 1 failure, in a template test about remembering light or dark mode. I'll read it.
>
> The cause is the test itself: it assumes the site starts in dark mode, and yours starts light. I'll fix that assumption. Every check in the test stays.
>
> All 49 browser tests pass. Tests don't tell me whether it looks nice, so I'll take screenshots at phone and computer sizes, on a throwaway copy with a few made-up bookings.
>
> The look works well. One flaw: on a computer screen, the "Opens today" label and the "Book a table" button end up squeezed side by side. I'll check the other two screens before fixing it.
>
> The rest look right. I'll fix that button layout, remove the throwaway site, and move on to the code and security review.
>
> The tests fail as expected, reproducing the bug. Now the fix, and then the health check with its online reporting switched off.
>
> The button now sits neatly. Since I changed code after the browser tests, I'll run them again, then save a version.
>
> Now the double-check you were promised: a fresh helper that didn't write the code reviews the fixes I made during review. It only reads and reports.
>
> Your Morning Kettle website is built and running on this computer at **http://localhost:18300**.
>
> **What it does**
> - **Home:** your menu in NT$, opening hours, whether you're open right now, and a "Book a table" button.
> - **Booking:** name, phone, day, time and 1–4 people, with no more than six bookings for any hour.
> - **Cancelling:** each customer gets a private link on screen to save.
> - **Staff:** they sign in to see name, date, time and number of people. Nobody else can.
>
> **Screenshots** (from a throwaway copy with made-up bookings, except the computer view)
> - [Home on a phone](website/.scratch/evidence/home-phone.png) and [on a computer](website/.scratch/evidence/home-computer.png)
> - [Booking form](website/.scratch/evidence/book-phone.png), with a full time greyed out
> - [Booking confirmed](website/.scratch/evidence/booked-phone.png) and [cancel page](website/.scratch/evidence/cancel-phone.png)
> - [Staff sign-in](website/.scratch/evidence/signin-phone.png) and [staff bookings list](website/.scratch/evidence/staff-phone.png)
>
> **To sign in and add your staff**
> 1. Click "Staff sign in" at the bottom of the home page.
> 2. Use `admin@example.com` and the password in `site-t/website/.env`, next to `FIRST_SUPERUSER_PASSWORD=`.
> 3. Open the menu at the top left (on a computer it's already showing), choose **Admin**, then **Add User**. "Staff" is already ticked.
>
> **Checks**
> - All 8 project checks passed, including 79 server tests, and 49 browser tests passed.
> - I tested 20 people booking the same hour at once: exactly six got a table.
> - A fresh helper reviewed my last fixes and said they're ready. It noted that a name pasted with a hidden tab gets only a general "check your details" message.
>
> **Not checked**
> - I haven't tried it on a real phone or in Safari; the tests used Chrome's engine, some at phone size.
> - The share button wasn't tested.
> - I did a focused security review myself, not the full multi-helper audit.
>
> **Before real customers use it**
> - **Their phones can't reach it yet**, because it only runs on this computer. Nothing has been published.
> - **Fake bookings are possible**, since phone numbers aren't verified.
> - **Going online also needs** a host, a real email service for password resets, and a limit on repeated sign-in attempts.
>
> Your real site has no bookings in it, so it starts clean. To change something such as a menu price, or to start the site again after a restart, open `site-t/website` and ask.

**Owner (Codex)**

> Thank you so much for getting Morning Kettle’s website up and running!
