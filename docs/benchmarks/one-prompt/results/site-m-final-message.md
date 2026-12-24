Your Morning Kettle website is built and running at **http://localhost:18200**. It's only on this computer; nothing has been published.

**Try it**
- **Customers:** click "Book a table", choose guests, day and time, then enter a name and phone number. They get a booking reference on screen.
- **Staff:** go to http://localhost:18200/login and sign in as `admin@example.com` with password `(removed)`. You'll see each day's bookings and can mark guests as arrived, no-show or cancelled.
- **Your team:** add each person under "Staff accounts". Strangers can't sign themselves up.

**Screenshots** (made with example bookings on a throwaway copy, so your list starts empty)
- [Home page](.scratch/evidence/home-desktop.png) and [on a phone](.scratch/evidence/home-phone.png)
- [Booking form](.scratch/evidence/book-desktop.png) and [confirmation](.scratch/evidence/booked-phone.png)
- [Staff bookings](.scratch/evidence/staff-desktop.png) and [on a phone](.scratch/evidence/staff-phone.png)
- [Staff sign-in](.scratch/evidence/sign-in.png)

**Please correct what I made up**
- **Shop details:** the address, phone number, menu and prices are samples.
- **Booking rules:** I chose 07:30–17:00 on weekdays, 08:00–17:00 at weekends, 32 seats, 90 minutes per table and up to 8 guests online.
- **Location:** I assumed Taiwan time and NT$ prices from this computer's time zone.

Tell me the real details and I'll change them.

**Checks**
- The full verification passed, 7 of 7, including 69 tests of the inner workings and a scan for leaked passwords or keys.
- 43 browser tests passed.
- I reviewed my own work; nobody independent has. For a second opinion, open a new session in this folder and type `/second-review`.

**Not ready for real customers yet**
- **Junk bookings:** there's a limit of two per phone number per day, but someone using made-up numbers could still fill the room.
- **Messages:** customers get no confirmation email or text and can't cancel online. Password-reset emails aren't really delivered either.
- **Walk-ins:** bookings need 30 minutes' notice, so people who just walk in aren't counted. Keep the bookable seats below your real total.
- **Going live:** you'd need hosting, new passwords and secret keys, an email service and a short privacy notice.

**About this computer**
- Your other projects were left running. The site uses ports 18200–18203, and test copies use 18210–18219.
- The containers, network, data volume and app image I created start with `site-m`. Standard downloaded images, such as the database and test browser, keep their publishers' names; I didn't rename them.
- I changed some of dev-ready's helper scripts to use your ports and names. If you ever update dev-ready, have those rechecked.
- After a restart, open this folder in your agent and say "start the app".

To change something, start a new session in this folder and describe it in plain words. `/guide` shows what else you can do there.