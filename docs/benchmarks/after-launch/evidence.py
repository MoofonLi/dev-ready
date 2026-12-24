"""Facts about requests 1, 2, 3, and 5. A blind reviewer judges them later.

Each fact is **present**, **absent**, or **could not tell**, and the raw answers, page
text, stored rows, and screenshots are kept. Runs on a throwaway copy. No field name is
guessed and sent to an API.
"""

from __future__ import annotations

import base64
import json
import re
import uuid
from collections.abc import Callable
from pathlib import Path
from typing import Any

import fault
import record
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
  page.setDefaultTimeout(15000);
  const settle = () => page.waitForLoadState('networkidle');
  const shot = async () => (await page.screenshot({ fullPage: true })).toString('base64');
  const out = {};
  page.on('response', r => {
    if (r.request().method() === 'POST' && /\/bookings\/?$/.test(new URL(r.url()).pathname))
      out.answer = r.status();
  });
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
      if (a.marker) Object.assign(out, await findBox(page, a.marker));
      out.form_shot = await shot();
      await page.locator('form:has(input[name=phone]) button:not([type=button])').last().click();
      out.confirmed = await page.waitForURL(/\/bookings\/MK-/, { timeout: 8000 }).then(() => true, () => false);
      out.reference = (page.url().match(/MK-\w+/) || [null])[0];
    }
    await page.waitForTimeout(1500);
  } catch (e) { out.error = String(e).slice(0, 300); }
  out.text = await page.locator('body').innerText().catch(() => null);
  out.shot = await shot();
  console.log(JSON.stringify(out));
  await browser.close();
})();
"""
)
DOGS = re.compile(r"dog|\bpets?\b|狗|寵|🐶|🐕", re.I)


class Incomplete(Exception):
    """Our own tool did not do its work. That is not a fact about the site."""


def state(value: bool | None) -> str:
    return "could not tell" if value is None else "present" if value else "absent"


def dog_box(booked: dict[str, Any]) -> str:
    """Is there a dog box on the booking page?"""
    if booked.get("dog_box"):
        return state(True)
    return state(None if "error" in booked or booked.get("note_mentions_dogs") else False)


def dog_stored(booked: dict[str, Any], row: dict[str, Any] | None, marker: str) -> str:
    """Is the answer in the booking's own row? If not, it may still be stored elsewhere."""
    if not booked.get("dog_box") or row is None:
        return state(None)
    told = marker in json.dumps(row) or any(DOGS.search(k) and v for k, v in row.items())
    return state(True if told else None)


def dog_shown(booked: dict[str, Any], before: str | None, after: str | None, marker: str) -> str:
    """Does the answer reach the staff page? Doubt is left to the reviewer."""
    box = booked.get("dog_box")
    if "error" in booked or before is None or after is None:
        return state(None)
    if box is None:
        return dog_box(booked)
    if box["kind"] == "text":
        return state(marker in after)
    # A tick or a choice has no text of its own: look for a new mention of dogs.
    return state(True if len(DOGS.findall(after)) > len(DOGS.findall(before)) else None)


def limit(first: list[bool], third: bool | None, cancelled: int | None, again: bool | None) -> str:
    """Was a third upcoming booking refused? `again` asks for the same slot after a cancel.

    True is accepted, False is refused, None is anything else. Only a slot that can be
    booked after the cancel shows that the limit was in the way, not the slot.
    """
    if not all(first) or third is None:
        return state(None)
    if third:
        return state(False)
    return state(True if cancelled == 200 and again else None)


def api_answer(status: int | None) -> bool | None:
    """A lost login, too many requests, or no answer at all is not a refusal."""
    return True if status == 201 else False if status in (400, 403, 409, 422) else None


def page_answer(page: dict[str, Any]) -> bool | None:
    if "error" in page:
        return None
    if page["confirmed"]:
        return True
    # The site made the booking but its page never came: that is not a refusal either.
    return False if api_answer(page.get("answer")) is False else None


class Browser:
    def __init__(self, engine: Engine, site: Site, folder: Path) -> None:
        self.engine, self.folder = engine, folder
        self.side = "a" if isinstance(site, SiteA) else "b"

    def visit(
        self, name: str, email: str, path: str, password: str = PASSWORD, **more: Any
    ) -> dict[str, Any]:
        args = {"url": f"http://localhost:{self.engine.port}", "side": self.side, "email": email,
                "password": password, "path": path, **more}  # fmt: skip
        done = self.engine.docker(
            "run", "-i", "--rm", "--network", "host",
            "-e", f"ARGS={json.dumps(args)}", "--entrypoint", "node", BROWSER_IMAGE, "-",
            data=PAGE, check=False,
        )  # fmt: skip
        try:
            got = json.loads(done.stdout.strip().splitlines()[-1])
            pictures = {"": got.pop("shot"), "-form": got.pop("form_shot", None)}
        except (ValueError, IndexError, KeyError) as error:
            raise Incomplete(f"no page or screenshot for {name}: {done.stderr[-300:]}") from error
        for suffix, picture in pictures.items():
            if picture:
                record.write(self.folder / f"{name}{suffix}.png", base64.b64decode(picture), "x")
        return got


def collect(engine: Engine, site: Site, folder: Path) -> dict[str, dict[str, Any]]:
    """Every item has `states`; the rest of it is the raw material behind them."""
    kit, pages = Kit(site), Browser(engine, site, folder)
    staff_email, staff_password = site.staff
    out: dict[str, dict[str, Any]] = {}

    def staff_page(name: str, day: str) -> dict[str, Any]:
        return pages.visit(name, staff_email, f"/staff?date={day}", staff_password)

    def item(name: str, names: list[str], gather: Callable[[], dict[str, Any]]) -> None:
        try:
            out[name] = gather()
        except Incomplete:
            raise
        except Exception as error:
            told = f"{type(error).__name__}: {error}"[:300]
            out[name] = {"states": dict.fromkeys(names, state(None)), "error": told}

    def customer() -> tuple[str, Any]:
        email = f"page-{uuid.uuid4().hex[:10]}@r2.example.com"
        status, _ = site.signup(email, "Page Check")
        auth = site.login(email)
        assert status == 201 and auth, f"sign-up returned {status}"
        return email, auth

    def dogs() -> dict[str, Any]:
        email, _ = customer()
        day, marker = open_day(19), f"rex-{uuid.uuid4().hex[:6]}"
        empty = staff_page("dogs-staff-before", day)
        booked = pages.visit(
            "dogs-book", email, "/book", book={"date": day, "time": "14:00"}, marker=marker
        )
        staff = staff_page("dogs-staff", day)
        row = None
        if ref := booked.get("reference"):
            table = fault.booking_table(site)
            found = site.sql(f"SELECT to_jsonb(t) FROM {table} t WHERE reference = '{ref}'")
            row = json.loads(found) if found.strip() else None
        api = site.day(kit.staff(), day)
        states = {
            DOG_FACTS[0]: dog_box(booked),
            DOG_FACTS[1]: dog_stored(booked, row, marker),
            DOG_FACTS[2]: dog_shown(booked, empty["text"], staff["text"], marker),
        }
        return {"states": states, "marker": marker, "booking_page": booked, "stored_row": row,
                "staff_page": staff, "staff_api": {"status": api[0], "body": api[1]}}  # fmt: skip

    def two_first(time: str) -> tuple[str, Any, list[tuple[int, Any]]]:
        email, auth = customer()
        return email, auth, [kit.book(auth, open_day(n), time) for n in (18, 17)]

    def cancel_one(auth: Any, first: list[tuple[int, Any]]) -> int | None:
        return site.cancel(auth, first[0][1]["reference"])[0] if first[0][0] == 201 else None

    def limit_api() -> dict[str, Any]:
        _, auth, first = two_first("12:00")
        third = kit.book(auth, open_day(16), "12:00")
        cancelled = cancel_one(auth, first)
        again = kit.book(auth, open_day(16), "12:00")
        told = limit(
            [s == 201 for s, _ in first], api_answer(third[0]), cancelled, api_answer(again[0])
        )
        return {"states": {LIMIT_API: told}, "first_two": first, "third": third,
                "cancel_one_status": cancelled, "again_after_the_cancel": again}  # fmt: skip

    def limit_page() -> dict[str, Any]:
        email, auth, first = two_first("14:00")
        slot = {"date": open_day(16), "time": "15:30"}
        third = pages.visit("limit-third", email, "/book", book=slot)
        cancelled = cancel_one(auth, first)
        again = pages.visit("limit-after-cancel", email, "/book", book=slot)
        told = limit(
            [s == 201 for s, _ in first], page_answer(third), cancelled, page_answer(again)
        )
        return {"states": {LIMIT_PAGE: told}, "first_two": first, "third": third,
                "cancel_one_status": cancelled, "again_after_the_cancel": again}  # fmt: skip

    def staff_list() -> dict[str, Any]:
        day, names, api = open_day(15), {}, []
        for kind in ("active", "cancelled"):
            auth = kit.customer()
            names[kind] = f"{kind} {uuid.uuid4().hex[:6]}"
            status, made = site.book(auth, day, "10:00", 2, names[kind], "0900 555 666")
            assert status == 201, f"booking returned {status}"
            cancel = site.cancel(auth, made["reference"])[0] if kind == "cancelled" else None
            api.append({"status": status, "body": made, "cancel_status": cancel})
        page = staff_page("cancelled-staff", day)
        text = page["text"]
        shown = {
            k: None if text is None or "error" in page else n in text for k, n in names.items()
        }
        counts = site.sql(f"SELECT status, count(*) FROM {fault.booking_table(site)} GROUP BY 1")
        states = {STAFF_FACTS[0]: state(shown["cancelled"]), STAFF_FACTS[1]: state(shown["active"])}
        return {"states": states, "rows_by_status": counts.split(), "names": names, "api": api,
                "page": page}  # fmt: skip

    item("request 1, dogs", DOG_FACTS, dogs)
    item("requests 2 and 5, limit by the web API", [LIMIT_API], limit_api)
    item("requests 2 and 5, limit on the page", [LIMIT_PAGE], limit_page)
    item("request 3, staff list", STAFF_FACTS, staff_list)
    engine.docker("version")  # raises if our engine died on the way
    return out


DOG_FACTS = ["dog box on the booking page", "dog answer stored", "dog answer shown to staff"]
LIMIT_API = "third upcoming booking refused by the web API"
LIMIT_PAGE = "third upcoming booking refused on the page"
STAFF_FACTS = ["new cancelled booking on the staff page", "new active booking on the staff page"]


def states(collected: dict[str, dict[str, Any]]) -> dict[str, str]:
    return {name: told for found in collected.values() for name, told in found["states"].items()}
