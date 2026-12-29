from collections.abc import Generator
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, delete, select

from app.core.config import settings
from app.models import Booking, TableSlot

URL = f"{settings.API_V1_STR}/bookings"


@pytest.fixture
def last_table(db: Session) -> Generator[int]:
    slot = TableSlot(starts_at=datetime(2030, 1, 4, 15, tzinfo=UTC), tables_left=1)
    db.add(slot)
    db.commit()
    db.refresh(slot)
    assert slot.id is not None
    yield slot.id
    db.exec(delete(Booking))
    db.exec(delete(TableSlot))
    db.commit()


def guest(slot_id: int, number: int = 1) -> dict[str, str | int]:
    return {"slot_id": slot_id, "name": f"G{number}", "email": f"g{number}@example.com"}


def test_a_guest_books_without_an_account(client: TestClient, last_table: int) -> None:
    response = client.post(f"{URL}/", json=guest(last_table))
    assert response.status_code == 200
    assert client.get(f"{URL}/slots").json()[0]["tables_left"] == 0


def test_twenty_guests_at_once_get_one_last_table(
    client: TestClient, db: Session, last_table: int
) -> None:
    def book(number: int) -> int:
        return client.post(f"{URL}/", json=guest(last_table, number)).status_code

    with ThreadPoolExecutor(20) as pool:
        answers = sorted(pool.map(book, range(20)))

    assert answers == [200] + [409] * 19
    assert len(db.exec(select(Booking)).all()) == 1


def test_only_staff_cancel(
    client: TestClient, last_table: int, superuser_token_headers: dict[str, str]
) -> None:
    booking = client.post(f"{URL}/", json=guest(last_table)).json()["id"]
    assert client.delete(f"{URL}/{booking}").status_code == 401
    done = client.delete(f"{URL}/{booking}", headers=superuser_token_headers)
    assert done.status_code == 200
    assert client.get(f"{URL}/slots").json()[0]["tables_left"] == 1


def test_an_unknown_time_or_booking_is_not_found(
    client: TestClient, superuser_token_headers: dict[str, str]
) -> None:
    assert client.post(f"{URL}/", json=guest(999999)).status_code == 404
    gone = client.delete(f"{URL}/999999", headers=superuser_token_headers)
    assert gone.status_code == 404


def test_a_guest_cancels_only_their_own_booking(
    client: TestClient, last_table: int
) -> None:
    booking = client.post(f"{URL}/", json=guest(last_table)).json()["id"]
    url = f"{URL}/{booking}/cancel"
    assert client.post(url, json={"email": "other@example.com"}).status_code == 404
    assert client.post(url, json={"email": "g1@example.com"}).status_code == 200
    assert client.get(f"{URL}/slots").json()[0]["tables_left"] == 1
