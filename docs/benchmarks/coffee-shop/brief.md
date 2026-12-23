# Website brief: Morning Kettle

Build the website for Morning Kettle, a small neighbourhood coffee shop that takes table bookings online. Real customers and the shop's own staff will use it.

## What customers can do

- See a home page that makes them want to visit, and a menu with at least eight items, each with a name, a short description, and a price.
- Sign up, log in, and log out.
- Book a table: date, time, number of people, name, phone, and an optional note.
- Get a confirmation page with a booking reference, and a confirmation email with the same reference, date, time, and number of people.
- See their own bookings and cancel an upcoming one.
- Switch the whole site between English and Traditional Chinese.

## Booking rules

- Open 08:00 to 18:00, closed on Mondays.
- Bookings start on the hour or half hour and last 90 minutes. The last one starts at 16:30.
- Tables: four for 2 people, three for 4 people, one for 6 people. One booking takes one table that is big enough. Nobody is ever booked onto a taken table, even when two people book at the same moment.
- 1 to 6 people per booking, from today up to 30 days ahead, never in the past.

## What staff can do

- Log in with a staff account and see every booking for a chosen day.
- Mark a booking as arrived, no-show, or cancelled.
- Add, change, and hide menu items.

## It must also

- Keep one customer's bookings private from every other customer and from visitors.
- Work well on a phone.
- Look like a real coffee shop's site, not a demo.
- Keep all data in a database, so nothing is lost when the site restarts.
- Start from a fresh copy with one command: `docker compose up -d --build --wait`.
- Catch outgoing email in a local mail viewer. Never send real email.
- Come with a `HANDOFF.md` that gives the site address, the mail viewer address, the staff login, how the web API is used to sign up, log in, book, list, and cancel, and anything else a tester needs.
