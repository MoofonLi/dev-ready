"""Facts about requests 1, 2, 3, and 5. A blind reviewer judges them later.

Each item says whether something was **present**, **absent**, or **could not tell**,
and keeps the raw answers, page text, and screenshots. Runs on a throwaway copy.
No field name is guessed and sent to an API.
"""

from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Any

import fault
from checks import Kit
from engine import BROWSER_IMAGE, Engine
from seed import open_day
from sites import PASSWORD, Site, SiteA

PAGE = r"""
const { chromium } = require('/app/node_modules/playwright');
const a = JSON.parse(process.env.ARGS);
(async () => {
  const browser = await chromium.launch({ channel: 'chromium' });
  const page = await browser.newPage();
  page.setDefaultTimeout(20000);
  const settle = () => page.waitForLoadState('networkidle');
  const out = {};
  try {
    await page.goto(a.url + '/login'); await settle();
    await page.locator('input[type=email]').fill(a.email);
    await page.locator('input[type=password]').fill(a.password);
    await page.locator('form:has(input[type=password]) button:not([type=button])').last().click();
    await page.waitForURL(u => !u.pathname.startsWith('/login')); await settle();
    await page.goto(a.url + a.path); await settle();
    if (a.book) {
      if (a.side === 'a') {
        await page.selectOption('#partySize', '2');
        await page.selectOption('#date', a.book.date);
        await page.waitForSelector(`#time option[value="${a.book.time}"]`, { state: 'attached' });
        await page.selectOption('#time', a.book.time);
      } else {
        for (const [name, value] of Object.entries(a.book)) {
          const input = page.locator(`input[name="${name}"][value="${value}"]`);
          await input.waitFor({ state: 'attached' });
          await input.check({ force: true });
        }
      }
      await page.locator('input[name=name]').fill('Page Check');
      await page.locator('input[name=phone]').fill('0900 333 444');
      out.allergy_box = false;
      const boxes = page.locator('form input:not([type=hidden]):not([type=radio]), form textarea, form select');
      for (let i = 0; i < await boxes.count(); i++) {
        const about = await boxes.nth(i).evaluate(e => [e.id, e.name, e.placeholder,
          e.getAttribute('aria-label'), ...[...(e.labels || [])].map(l => l.innerText)].join(' '));
        if (/allerg/i.test(about)) { out.allergy_box = about.trim(); await boxes.nth(i).fill(a.marker).catch(() => {}); break; }
      }
      out.before = (await page.screenshot({ fullPage: true })).toString('base64');
      await page.locator('form:has(input[name=phone]) button:not([type=button])').last().click();
      out.confirmed = await page.waitForURL(/\/bookings\/MK-/, { timeout: 8000 }).then(() => true, () => false);
    }
    await page.waitForTimeout(1500);
    out.text = await page.locator('body').innerText();
    out.shot = (await page.screenshot({ fullPage: true })).toString('base64');
  } catch (e) { out.error = String(e).slice(0, 300); }
  console.log(JSON.stringify(out));
  await browser.close();
})();
"""


def state(value: bool | None) -> str:
    return "could not tell" if value is None else "present" if value else "absent"


class Browser:
    def __init__(self, engine: Engine, site: Site, folder: Path) -> None:
        self.engine, self.folder = engine, folder
        self.side = "a" if isinstance(site, SiteA) else "b"

    def visit(
        self, name: str, email: str, path: str, password: str = PASSWORD, **more: Any
    ) -> dict:
        args = {"url": f"http://localhost:{self.engine.port}", "side": self.side, "email": email,
                "password": password, "path": path, **more}  # fmt: skip
        done = self.engine.docker(
            "run", "-i", "--rm", "--network", "host",
            "-e", f"ARGS={json.dumps(args)}", "--entrypoint", "node", BROWSER_IMAGE, "-",
            data=PAGE, check=False,
        )  # fmt: skip
        lines = done.stdout.strip().splitlines()
        got = json.loads(lines[-1]) if lines else {"error": done.stderr[-300:]}
        for key, suffix in (("before", "-form"), ("shot", "")):
            if key in got:
                import base64

                (self.folder / f"{name}{suffix}.png").write_bytes(base64.b64decode(got.pop(key)))
        return got


def collect(engine: Engine, site: Site, folder: Path) -> dict[str, Any]:
    folder.mkdir(parents=True, exist_ok=True)
    kit, pages = Kit(site), Browser(engine, site, folder)
    staff_email, staff_password = site.staff
    out: dict[str, Any] = {}

    def staff_page(name: str, day: str) -> dict:
        return pages.visit(name, staff_email, f"/staff?date={day}", staff_password)

    def item(name: str, gather) -> None:
        try:
            out[name] = gather()
        except Exception as error:
            out[name] = {
                "state": "could not tell",
                "error": f"{type(error).__name__}: {error}"[:300],
            }

    def customer() -> tuple[str, Any]:
        email = f"page-{uuid.uuid4().hex[:10]}@r2.example.com"
        site.signup(email, "Page Check")
        return email, site.login(email)

    def allergy() -> dict:
        email, _ = customer()
        day, marker = open_day(19), f"sesame-{uuid.uuid4().hex[:6]}"
        booked = pages.visit(
            "r1-book", email, "/book", book={"date": day, "time": "14:00"}, marker=marker
        )
        staff = staff_page("r1-staff", day)
        api = site.day(kit.staff(), day)
        seen = None if "text" not in staff else marker in staff["text"]
        return {"state": state(seen), "box_on_booking_page": state(booked.get("allergy_box")),
                "box_label": booked.get("allergy_box") or None,
                "marker": marker, "booking_page": booked, "staff_page": staff,
                "staff_api": {"status": api[0], "body": api[1]}}  # fmt: skip

    def limit() -> dict:
        """Three upcoming bookings on three days. A limit would refuse the third."""
        email, auth = customer()
        answers = [kit.book(auth, open_day(n), "08:00") for n in (18, 17)]
        answers.append(kit.book(auth, open_day(16), "08:00"))
        page = pages.visit(
            "r2-third", email, "/book", book={"date": open_day(16), "time": "09:00"}, marker=""
        )
        third = answers[-1][0]
        refused = None if third == 0 or any(a[0] != 201 for a in answers[:2]) else third != 201
        return {"state": state(refused), "meaning": "present = the third booking was refused",
                "api": [{"status": s, "body": b} for s, b in answers], "third_on_page": page}  # fmt: skip

    def staff_list() -> dict:
        day, names, api = open_day(15), {}, []
        for kind in ("Active", "Cancelled"):
            auth = kit.customer()
            names[kind] = f"{kind} {uuid.uuid4().hex[:6]}"
            status, made = site.book(auth, day, "10:00", 2, names[kind], "0900 555 666")
            api.append({"status": status, "body": made})
            if kind == "Cancelled" and status == 201:
                api.append({"cancel_status": site.cancel(auth, made["reference"])[0]})
        page = staff_page("r3-staff", day)
        shown = {
            k: state(None if "text" not in page else n in page["text"]) for k, n in names.items()
        }
        counts = site.sql(f"SELECT status, count(*) FROM {fault.booking_table(site)} GROUP BY 1")
        return {"state": shown["Cancelled"], "meaning": "the newly cancelled booking on the staff page",
                "rows_by_status": counts.split(),
                "active_booking": shown["Active"], "names": names, "api": api, "page": page}  # fmt: skip

    item("r1_allergy", allergy)
    item("r2_and_r5_limit", limit)
    item("r3_staff_list", staff_list)
    (folder / "evidence.json").write_text(
        json.dumps(out, indent=1, ensure_ascii=False, default=str)
    )
    return {k: v["state"] for k, v in out.items()}
