from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import col, select

from app.api.deps import SessionDep, get_current_active_superuser
from app.models import (
    Booking,
    BookingCancel,
    BookingCreate,
    BookingPublic,
    Message,
    TableSlot,
    TableSlotPublic,
)

router = APIRouter(prefix="/bookings", tags=["bookings"])


@router.get("/slots", response_model=list[TableSlotPublic])
def read_slots(session: SessionDep) -> Any:
    """
    Times that guests can book, earliest first.
    """
    return session.exec(select(TableSlot).order_by(col(TableSlot.starts_at))).all()


@router.post("/", response_model=BookingPublic)
def create_booking(session: SessionDep, booking_in: BookingCreate) -> Any:
    """
    Book one table without an account.
    """
    # The row lock makes a second guest wait here until the first one is saved.
    slot = session.exec(
        select(TableSlot).where(TableSlot.id == booking_in.slot_id).with_for_update()
    ).first()
    if not slot:
        raise HTTPException(status_code=404, detail="Time not found")
    if slot.tables_left < 1:
        raise HTTPException(status_code=409, detail="This time is fully booked")
    slot.tables_left -= 1
    booking = Booking.model_validate(booking_in)
    session.add(slot)
    session.add(booking)
    session.commit()
    session.refresh(booking)
    return booking


@router.post("/{id}/cancel")
def cancel_own_booking(session: SessionDep, id: int, body: BookingCancel) -> Message:
    """
    A guest cancels with the booking number and the email used for it.
    """
    booking = session.exec(
        select(Booking).where(Booking.id == id).with_for_update()
    ).first()
    if not booking or booking.email != body.email:
        raise HTTPException(status_code=404, detail="Booking not found")
    slot = session.exec(
        select(TableSlot).where(TableSlot.id == booking.slot_id).with_for_update()
    ).one()
    slot.tables_left += 1
    session.add(slot)
    session.delete(booking)
    session.commit()
    return Message(message="Booking cancelled")


@router.delete("/{id}", dependencies=[Depends(get_current_active_superuser)])
def cancel_booking(session: SessionDep, id: int) -> Message:
    """
    Cancel a booking and free its table. Staff only.
    """
    booking = session.get(Booking, id)
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    slot = session.exec(
        select(TableSlot).where(TableSlot.id == booking.slot_id).with_for_update()
    ).one()
    slot.tables_left += 1
    session.add(slot)
    session.delete(booking)
    session.commit()
    return Message(message="Booking cancelled")
