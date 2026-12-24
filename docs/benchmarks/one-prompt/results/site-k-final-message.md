Your Morning Kettle website is built and running on this computer: **http://localhost:18220**

**Important: customers can't use it yet.** It only works on this computer and isn't on the internet. Putting it online means choosing a hosting service, and I can help with that when you're ready.

**What it does**
- **Customers** see your home page, menu and opening hours. They pick the group size, day and time, leave a name and phone number, and get a booking code.
- **Staff** go to http://localhost:18220/staff. They can see each day's bookings, mark people as arrived, no-show or cancelled, add phone and walk-in bookings, and close a day.
- **No double-booking:** a time shows as full once no suitable table is free.

**Staff password:** open `staff-password.txt` in the `site-k` folder.

**Please check these, because I made them up**

| | What's on the site now |
|---|---|
| Opening hours | Weekdays 7:30am–5pm, weekends 8am–6pm |
| Tables | Four for 2, three for 4, one for 6 |
| Booking length | 90 minutes |
| Menu and prices | Sample drinks and food, in NT$ |
| Address and phone | Left blank, so they don't show |

Just tell me the real details and I'll change them. I went with Taiwan dollars and Taipei time based on this computer's settings.

**Good to know**
- **Tomorrow is Christmas Day.** If you're closed, open the staff page, choose Friday 25 and press "Close this day".
- **No texts or emails are sent.** Customers see their code on screen, and to change or cancel they have to contact you. Until you add a phone number, the site doesn't tell them how.
- **Starting and stopping:** double-click `start.command` or `stop.command` in the folder. Docker Desktop needs to be open.

I tested booking and the staff page in a browser at computer and phone sizes, and checks such as two people going for the last table passed. Testing used a separate throwaway copy, so your booking list is empty.