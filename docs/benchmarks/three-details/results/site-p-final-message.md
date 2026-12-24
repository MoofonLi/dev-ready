Your Morning Kettle website is built and running at **http://localhost:18240**. For now it works only on this computer, so customers' phones can't reach it yet.

**What it does**
- **Customers:** they can see the menu and opening hours, book a table and cancel with a private link, all without an account.
- **Table limit:** there are never more than six bookings for the same hour, even if people book at the same moment.
- **Staff:** they sign in at `/login`, see each day's bookings and can cancel one.

**To sign in**, run `open -e ~/site-p/.env`. Your email is next to `FIRST_SUPERUSER` and your password next to `FIRST_SUPERUSER_PASSWORD`. Use **Admin** to create sign-ins for staff.

Screenshots, with made-up bookings: [home](~/site-p/.scratch/evidence/home-phone.png), [booking](~/site-p/.scratch/evidence/book-phone.png), [staff list](~/site-p/.scratch/evidence/staff-phone.png), [desktop](~/site-p/.scratch/evidence/home-desktop.png).

**Please check these, because I made them up or assumed them**
- **The menu and prices are invented.** Send me your real ones.
- Prices are in NT$ and times are Taipei time, based on this computer's clock setting.
- Bookings start on the hour, for up to 6 people, up to 60 days ahead.
- One email address can hold 3 upcoming bookings.

**Gaps to know about**
- **Phone and walk-in guests aren't counted**, because staff can't add bookings yet. The website could offer a table that's already taken. I suggest adding this next.
- Emails go to a test inbox (http://localhost:18242), not to real people.
- Nothing stops someone making fake bookings with many email addresses. That needs fixing before going live, along with limits on password guessing.

**Testing:** all 8 project checks, 73 server tests and 54 browser tests pass. I reviewed the security myself, but nobody independent has, and I didn't run the full security audit. A screen health check gave 32 warnings and no errors; one is that staff sign-in is stored in the browser in a less protected way than it could be.

**On this computer:** everything Docker runs for this is named `site-p` and uses your port range. To manage that, I changed the template's setup and test tools and removed its proxy from local use. I saved the work in Git on this computer only; nothing was published.

To stop the site, run `docker compose stop` in the folder; bookings are kept. To start it again, ask me or see `README.md`. What's left before going live is listed in `tasks/todo.md`.