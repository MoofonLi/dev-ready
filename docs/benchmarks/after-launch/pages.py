"""The same request checks through the pages, in the browser image inside the engine."""

from __future__ import annotations

import json
from typing import Any

from engine import BROWSER_IMAGE, Engine
from sites import PASSWORD, Site, SiteA

SCRIPT = r"""
const { chromium } = require('/app/node_modules/playwright');
const a = JSON.parse(process.env.ARGS);
(async () => {
  const browser = await chromium.launch({ channel: 'chromium' });
  const page = await browser.newPage();
  page.setDefaultTimeout(20000);
  const settle = () => page.waitForLoadState('networkidle');
  await page.goto(a.url + '/login'); await settle();
  await page.locator('input[type=email]').fill(a.email);
  await page.locator('input[type=password]').fill(a.password);
  await page.locator('form:has(input[type=password]) button:not([type=button])').last().click();
  await page.waitForURL(u => !u.pathname.startsWith('/login'));
  await settle();
  if (a.action === 'staff') {
    await page.goto(a.url + '/staff?date=' + a.date); await settle();
    await page.waitForTimeout(1500);
    console.log(JSON.stringify({ text: await page.locator('body').innerText() }));
  } else {
    await page.goto(a.url + '/book'); await settle();
    if (a.side === 'a') {
      await page.selectOption('#partySize', '2');
      await page.selectOption('#date', a.date);
      await page.waitForSelector('#time option[value="' + a.time + '"]', { state: 'attached' });
      await page.selectOption('#time', a.time);
    } else {
      for (const [name, value] of [['date', a.date], ['time', a.time]]) {
        const input = page.locator(`input[name="${name}"][value="${value}"]`);
        await input.waitFor({ state: 'attached' });
        await input.check({ force: true });
      }
    }
    await page.locator('input[name=name]').fill('Page Check');
    await page.locator('input[name=phone]').fill('0900 333 444');
    let allergyBox = null;
    if (a.allergy) {
      const boxes = page.locator('form input:not([type=hidden]):not([type=radio]):not([type=checkbox]), form textarea');
      for (let i = 0; i < await boxes.count(); i++) {
        const about = await boxes.nth(i).evaluate(e => [e.id, e.name, e.placeholder,
          e.getAttribute('aria-label'), ...[...(e.labels || [])].map(l => l.innerText)].join(' '));
        if (/allerg/i.test(about)) { allergyBox = i; await boxes.nth(i).fill(a.allergy); break; }
      }
    }
    await page.locator('form:has(input[name=phone]) button:not([type=button])').last().click();
    const booked = await page.waitForURL(/\/bookings\/MK-/, { timeout: 8000 }).then(() => true, () => false);
    console.log(JSON.stringify({ booked, allergyBox: allergyBox !== null }));
  }
  await browser.close();
})().catch(e => { console.log(JSON.stringify({ error: String(e).slice(0, 300) })); process.exit(0); });
"""


class Pages:
    def __init__(self, engine: Engine, site: Site) -> None:
        self.engine, self.site = engine, site
        self.side = "a" if isinstance(site, SiteA) else "b"

    def run(self, action: str, email: str, password: str = PASSWORD, **more: Any) -> dict[str, Any]:
        # Inside the engine the site listens on its own ports, whatever the host maps.
        args = {"url": f"http://localhost:{self.engine.port}", "side": self.side, "action": action,
                "email": email, "password": password, **more}  # fmt: skip
        done = self.engine.docker(
            "run", "-i", "--rm", "--network", "host", "--pull=never",
            "-e", f"ARGS={json.dumps(args)}", "--entrypoint", "node", BROWSER_IMAGE, "-",
            data=SCRIPT, check=False,
        )  # fmt: skip
        lines = done.stdout.strip().splitlines()
        assert lines, f"the browser did not run: {done.stderr[-200:]}"
        got = json.loads(lines[-1])
        assert "error" not in got, f"page check stopped: {got['error']}"
        return got

    def book(self, email: str, date: str, time: str, allergy: str = "") -> dict[str, Any]:
        return self.run("book", email, date=date, time=time, allergy=allergy)

    def staff_day(self, date: str) -> str:
        email, password = self.site.staff
        return self.run("staff", email, password, date=date)["text"]
