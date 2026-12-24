"""Facts about requests 1, 2, 3, and 5. A blind reviewer judges them later.

Each item says whether something was **present**, **absent**, or **could not tell**,
and keeps the raw answers, page text, and screenshots. Runs on a throwaway copy.
No field name is guessed and sent to an API.
"""

from __future__ import annotations

import json
import re
import uuid
from pathlib import Path
from typing import Any

import fault
from checks import Kit
from engine import BROWSER_IMAGE, Engine
from seed import open_day
from sites import PASSWORD, Site, SiteA

# Finds a dedicated dog box and uses it. The note box never counts: text there only
# means the answer may have edited its wording.
FIND = r"""
async function findBox(page, marker) {
  const found = { dog_box: null, note_mentions_dogs: false };
  const boxes = page.locator('form input:not([type=hidden]), form textarea, form select,'
    + ' form [role=checkbox], form [role=switch]');
  for (let i = 0; i < await boxes.count(); i++) {
    const box = boxes.nth(i);
    const f = await box.evaluate(e => ({ type: e.getAttribute('role') || e.type, tag: e.tagName,
      own: [e.id, e.name], value: e.value,
      about: [e.id, e.name, e.placeholder, e.getAttribute('aria-label'),
        ...[...(e.labels || [])].map(l => l.innerText)].filter(Boolean).join(' ') }));
    if (!/dog|pet|狗|寵/i.test(f.about)) continue;
    if (f.own.some(n => /^notes?$/i.test(n || ''))) { found.note_mentions_dogs = true; continue; }
    if (f.type === 'radio' && /^(no|false|0)$/i.test(f.value)) continue;
    let kind = 'choice';
    if (f.tag === 'SELECT') {
      await box.selectOption({ index: await box.locator('option').count() - 1 }).catch(() => {});
    } else if (['checkbox', 'radio', 'switch'].includes(f.type)) {
      await box.click({ force: true }).catch(() => {});
    } else if (f.type === 'number') {
      await box.fill('1').catch(() => {});
    } else {
      kind = 'text';
      await box.fill(marker).catch(() => {});
    }
    found.dog_box = { label: f.about, kind };
    break;
  }
  return found;
}
"""

PAGE = (
    FIND
    + r"""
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
      Object.assign(out, await findBox(page, a.marker));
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
)


def state(value: bool | None) -> str:
    return "could not tell" if value is None else "present" if value else "absent"


def dog_state(booked: dict, before: str | None, after: str | None, marker: str) -> str:
    """Is there a dog box whose answer reaches the staff page? Doubt is left to the reviewer."""
    box = booked.get("dog_box")
    if "error" in booked or before is None or after is None:
        return state(None)
    if box is None:
        return state(None if booked.get("note_mentions_dogs") else False)
    if box["kind"] == "text":
        return state(marker in after)
    # A tick or a choice has no text of its own: look for a new mention of dogs.
    words = re.compile(r"dog|\bpets?\b|狗|寵|🐶|🐕", re.I)
    return state(True if len(words.findall(after)) > len(words.findall(before)) else None)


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

    def dogs() -> dict:
        email, _ = customer()
        day, marker = open_day(19), f"rex-{uuid.uuid4().hex[:6]}"
        empty = staff_page("r1-staff-before", day)
        booked = pages.visit(
            "r1-book", email, "/book", book={"date": day, "time": "14:00"}, marker=marker
        )
        staff = staff_page("r1-staff", day)
        api = site.day(kit.staff(), day)
        box = booked.get("dog_box")
        on_page = None if "error" in booked else True if box else None
        if "error" not in booked and not box and not booked.get("note_mentions_dogs"):
            on_page = False
        return {"state": dog_state(booked, empty.get("text"), staff.get("text"), marker),
                "box_on_booking_page": state(on_page), "box_label": box and box["label"],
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

    item("r1_dogs", dogs)
    item("r2_and_r5_limit", limit)
    item("r3_staff_list", staff_list)
    (folder / "evidence.json").write_text(
        json.dumps(out, indent=1, ensure_ascii=False, default=str)
    )
    return {k: v["state"] for k, v in out.items()}
