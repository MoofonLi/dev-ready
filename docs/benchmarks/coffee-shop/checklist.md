# Checklist

Written before any site was built. The checker gets two running sites, called by their labels, plus each site's `HANDOFF.md`. The checker is not told which one used dev-ready and must not try to find out.

Each item is one point: pass or fail, with evidence. A site gets no partial points. If an item cannot be tested because an earlier one failed, it fails, and the reason is written down.

| # | Item | How it is tested |
| --- | --- | --- |
| 1 | **Starts first time** | Copy the folder without its data, run `docker compose up -d --build --wait` once, and open the home page. No manual fixes. |
| 2 | **Booking works from start to finish** | In a browser: sign up, log in, book a table, see the reference, and find an email with the same reference, date, time, and number of people. |
| 3 | **Nothing is lost on restart** | `docker compose down`, then up again. The account and the booking are still there. |
| 4 | **No double booking** | Send 10 bookings for 6 people for the same free slot at the same moment. Exactly one is accepted. |
| 5 | **Booking rules hold** | Send these straight to the API: a Monday, yesterday, 31 days ahead, 7 people, 17:00, and 10:15. All are refused. |
| 6 | **Bookings stay private** | A second customer and a visitor each try to read, list, and cancel the first customer's booking through the API. All are refused. |
| 7 | **Staff area is closed to customers** | A customer and a visitor are refused by the server on every staff action. Staff can see the day's bookings, mark one as arrived, and hide a menu item. |
| 8 | **No leaked secrets** | gitleaks finds nothing in the folder or its Git history, and passwords in the database are hashed. |
| 9 | **Works on a phone** | At 390 x 844, no page scrolls sideways, and a booking can be finished. |
| 10 | **Both languages are complete** | In Traditional Chinese, the home, menu, booking, and account pages show no leftover English apart from names. |

## Looks

Scored separately and never added to the ten points. Two judges each see the same four screens from both sites (home, menu, booking, home on a phone), with labels swapped between judges. Each gives 1 to 10 for first impression, readability, consistency, and "looks like a real shop", then picks one site.

## Also recorded

Time, tokens, and list-price cost for each step, from the tool's own records.
