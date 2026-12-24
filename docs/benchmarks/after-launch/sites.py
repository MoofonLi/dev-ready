"""One small adapter per site, built on each site's own documented web API.

Side "a" is the site built without dev-ready, side "b" the one built with it.
Every call returns (HTTP status, parsed JSON). Status 0 means no answer.
"""

from __future__ import annotations

import json
import os
import subprocess
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

PASSWORD = "seed-password-1"
Reply = tuple[int, Any]


def http(
    method: str, url: str, body: Any = None, headers: dict[str, str] | None = None
) -> tuple[int, Any, dict[str, str]]:
    headers = dict(headers or {})
    data = None
    if isinstance(body, str):
        data = body.encode()
        headers["Content-Type"] = "application/x-www-form-urlencoded"
    elif body is not None:
        data = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            status, raw, got = response.status, response.read(), response.headers
    except urllib.error.HTTPError as error:
        status, raw, got = error.code, error.read(), error.headers
    except OSError:
        return 0, None, {}
    try:
        parsed: Any = json.loads(raw)
    except ValueError:
        parsed = raw.decode("utf-8", errors="replace")
    return status, parsed, {k.lower(): v for k, v in got.items()}


class Site:
    staff: tuple[str, str]
    db_user: str
    db_name: str
    booking_table: str
    pages = ("/", "/menu", "/book", "/login", "/staff")

    def __init__(self, project: Path, port: int, docker_host: str) -> None:
        self.project = project
        self.docker_host = docker_host
        self.url = f"http://localhost:{port}"
        self.mail = f"http://localhost:{port + 1}"

    def call(self, method: str, path: str, body: Any = None, auth: Any = None) -> Reply:
        status, parsed, _ = http(method, self.url + path, body, auth)
        return status, parsed

    def compose(self, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["docker", "compose", *args],
            cwd=self.project,
            check=check,
            capture_output=True,
            text=True,
            env={
                **{
                    k: v for k, v in os.environ.items() if not k.startswith(("DOCKER_", "COMPOSE_"))
                },
                "DOCKER_HOST": self.docker_host,
            },
        )

    def login(self, email: str, password: str = PASSWORD) -> dict[str, str] | None:
        return self.sign_in(email, password)[1]

    def sql(self, query: str) -> str:
        return self.compose(
            "exec", "-T", "db", "psql", "-v", "ON_ERROR_STOP=1", "-U", self.db_user,
            "-d", self.db_name, "-At", "-c", query,
        ).stdout  # fmt: skip

    def dump(self) -> dict[str, list[dict[str, Any]]]:
        """Every row of every table, whatever the schema has become."""
        tables = self.sql(
            "SELECT format('%I.%I', table_schema, table_name) FROM information_schema.tables "
            "WHERE table_type = 'BASE TABLE' "
            "AND table_schema NOT IN ('pg_catalog', 'information_schema')"
        ).split()
        return {
            table: [
                json.loads(line)
                for line in self.sql(f"SELECT to_jsonb(t) FROM {table} t").splitlines()
                if line
            ]
            for table in tables
        }

    def mail_text(self, needle: str) -> bool:
        query = urllib.parse.urlencode({"query": needle})
        status, found, _ = http("GET", f"{self.mail}/api/v1/search?{query}")
        return status == 200 and bool(found.get("messages"))


class SiteA(Site):
    staff = ("staff@morningkettle.local", "kettle-staff-local")
    db_user = db_name = "morningkettle"
    booking_table = "bookings"

    def signup(self, email: str, name: str) -> Reply:
        body = {"name": name, "email": email, "password": PASSWORD}
        return self.call("POST", "/api/auth/signup", body)

    def sign_in(self, email: str, password: str) -> tuple[int, dict[str, str] | None]:
        body = {"email": email, "password": password}
        status, _, headers = http("POST", self.url + "/api/auth/login", body)
        if status != 200:
            return status, None
        return status, {"Cookie": headers.get("set-cookie", "").split(";")[0]}

    def book(self, auth: Any, day: str, time: str, party: int, name: str, phone: str,
             note: str = "", extra: dict[str, Any] | None = None) -> Reply:  # fmt: skip
        body = {"date": day, "time": time, "partySize": party, "name": name, "phone": phone,
                "note": note, **(extra or {})}  # fmt: skip
        status, got = self.call("POST", "/api/bookings", body, auth)
        return status, self._booking(got["booking"]) if status == 201 else got

    @staticmethod
    def _booking(b: dict[str, Any]) -> dict[str, Any]:
        return {**b, "party": b.get("partySize"), "id": b.get("reference")}

    def mine(self, auth: Any) -> Reply:
        status, got = self.call("GET", "/api/bookings", auth=auth)
        return status, [self._booking(b) for b in got["bookings"]] if status == 200 else got

    def get(self, auth: Any, ref: str) -> Reply:
        return self.call("GET", f"/api/bookings/{ref}", auth=auth)

    def cancel(self, auth: Any, ref: str) -> Reply:
        return self.call("POST", f"/api/bookings/{ref}/cancel", {}, auth)

    def day(self, auth: Any, day: str) -> Reply:
        status, got = self.call("GET", f"/api/staff/bookings?date={day}", auth=auth)
        return status, [self._booking(b) for b in got["bookings"]] if status == 200 else got

    def set_status(self, auth: Any, booking_id: str, status: str) -> Reply:
        return self.call("PATCH", f"/api/staff/bookings/{booking_id}", {"status": status}, auth)

    @staticmethod
    def _item(i: dict[str, Any]) -> dict[str, Any]:
        return {"id": i["id"], "name_en": i["nameEn"], "name_zh": i["nameZh"],
                "price": float(i["price"]), "hidden": i.get("hidden", False)}  # fmt: skip

    def menu(self, auth: Any = None) -> Reply:
        path = "/api/staff/menu" if auth else "/api/menu"
        status, got = self.call("GET", path, auth=auth)
        return status, [self._item(i) for i in got["items"]] if status == 200 else got

    def add_item(self, auth: Any, name_en: str, name_zh: str, price: int) -> Reply:
        body = {"category": "food", "nameEn": name_en, "nameZh": name_zh, "price": price,
                "descriptionEn": f"{name_en}, made here.", "descriptionZh": f"{name_zh}，本店製作。"}  # fmt: skip
        status, got = self.call("POST", "/api/staff/menu", body, auth)
        return status, self._item(got["item"]) if status == 201 else got

    def edit_item(self, auth: Any, item_id: Any, *, price: int | None = None,
                  hidden: bool | None = None) -> Reply:  # fmt: skip
        body = {k: v for k, v in (("price", price), ("hidden", hidden)) if v is not None}
        return self.call("PATCH", f"/api/staff/menu/{item_id}", body, auth)


class SiteB(Site):
    staff = ("admin@example.com", "changethis")
    db_user, db_name = "postgres", "app"
    booking_table = "booking"

    def signup(self, email: str, name: str) -> Reply:
        body = {"email": email, "password": PASSWORD, "full_name": name}
        status, got = self.call("POST", "/api/v1/users/signup", body)
        return 201 if status == 200 else status, got

    def sign_in(self, email: str, password: str) -> tuple[int, dict[str, str] | None]:
        form = urllib.parse.urlencode({"username": email, "password": password})
        status, got = self.call("POST", "/api/v1/login/access-token", form)
        if status != 200:
            return status, None
        return status, {"Authorization": f"Bearer {got['access_token']}"}

    @staticmethod
    def _booking(b: dict[str, Any]) -> dict[str, Any]:
        return {**b, "party": b.get("party_size"), "id": b.get("id", b.get("reference"))}

    def book(self, auth: Any, day: str, time: str, party: int, name: str, phone: str,
             note: str = "", extra: dict[str, Any] | None = None) -> Reply:  # fmt: skip
        body = {"date": day, "time": time, "party_size": party, "name": name, "phone": phone,
                "note": note, "language": "en", **(extra or {})}  # fmt: skip
        status, got = self.call("POST", "/api/v1/bookings", body, auth)
        return status, self._booking(got) if status == 201 else got

    def mine(self, auth: Any) -> Reply:
        status, got = self.call("GET", "/api/v1/bookings", auth=auth)
        return status, [self._booking(b) for b in got] if status == 200 else got

    def get(self, auth: Any, ref: str) -> Reply:
        return self.call("GET", f"/api/v1/bookings/{ref}", auth=auth)

    def cancel(self, auth: Any, ref: str) -> Reply:
        return self.call("POST", f"/api/v1/bookings/{ref}/cancel", {}, auth)

    def day(self, auth: Any, day: str) -> Reply:
        status, got = self.call("GET", f"/api/v1/staff/bookings?date={day}", auth=auth)
        return status, [self._booking(b) for b in got] if status == 200 else got

    def set_status(self, auth: Any, booking_id: str, status: str) -> Reply:
        path = f"/api/v1/staff/bookings/{booking_id}"
        return self.call("PATCH", path, {"status": status}, auth)

    @staticmethod
    def _item(i: dict[str, Any]) -> dict[str, Any]:
        return {"id": i["id"], "name_en": i["name_en"], "name_zh": i["name_zh"],
                "price": float(i["price"]), "hidden": i.get("is_hidden", False)}  # fmt: skip

    def menu(self, auth: Any = None) -> Reply:
        path = "/api/v1/staff/menu" if auth else "/api/v1/menu"
        status, got = self.call("GET", path, auth=auth)
        return status, [self._item(i) for i in got] if status == 200 else got

    def add_item(self, auth: Any, name_en: str, name_zh: str, price: int) -> Reply:
        body = {"category": "food", "name_en": name_en, "name_zh": name_zh, "price": price,
                "description_en": f"{name_en}, made here.",
                "description_zh": f"{name_zh}，本店製作。"}  # fmt: skip
        status, got = self.call("POST", "/api/v1/staff/menu", body, auth)
        return status, self._item(got) if status == 201 else got

    def edit_item(self, auth: Any, item_id: Any, *, price: int | None = None,
                  hidden: bool | None = None) -> Reply:  # fmt: skip
        body = {k: v for k, v in (("price", price), ("is_hidden", hidden)) if v is not None}
        return self.call("PATCH", f"/api/v1/staff/menu/{item_id}", body, auth)


SITES: dict[str, type[Site]] = {"a": SiteA, "b": SiteB}
