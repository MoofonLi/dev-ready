Your website is built and running at **http://localhost:18260**.

**What it does**
- **Customers** can see the menu and opening hours, book a table and cancel with a link, without an account.
- **Bookings** never exceed your six tables in any hour. When 30 people tried for the same hour at once, exactly six got in.
- **Staff** go to http://localhost:18260/staff (or tap "Staff" at the bottom of any page) to see each day's bookings, with names and phone numbers, and cancel them if needed. The password is in the `.env` file in your `site-r` folder, on the `STAFF_PASSWORD` line. It's a hidden file, so `cat .env` in that folder will show it.

I tried booking, cancelling and the staff page in a phone-sized browser, and all 18 automated tests passed. A test booking also survived a restart, and I removed it afterwards.

**Please check these**
- **The menu is made up.** The items and NT$ prices are samples, and the page says so. Put your real ones in `content/shop.json`.
- **Holidays:** the site treats today, 25 December, as a normal open Friday. Add any days off to `closed_dates` in the same file.
- **Choices I made:** bookings start on the hour from 8am to 4pm, for 1–4 people, up to 30 days ahead. Customers give a name and phone number. Times are Taipei time.
- **Cancel links:** the site sends no emails or texts. Customers see the link after booking and can copy it or add it to their calendar. If they lose it, staff can find it under "Options" on the booking.
- **Walk-ins** aren't counted. To hold a table for a phone booking, staff tap "Add a booking", but it can't be for an hour that has already started.

**Customers can't reach it yet.** It only works on this computer, not even on your phone, and I haven't published anything. To go live it needs hosting with a secure (https) address, backups and protection against fake bookings, since anyone could otherwise fill all your tables. `README.md` lists what's needed, and I can prepare it when you're ready.