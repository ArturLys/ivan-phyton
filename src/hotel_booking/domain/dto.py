"""External payload (JSON from a web form) separated from domain objects."""

from datetime import date
from typing import NotRequired, TypedDict

from hotel_booking.domain.models import Guest
from hotel_booking.domain.value_objects import DateRange


class BookingPayload(TypedDict):
    room_number: int
    guest_name: str
    guest_email: str
    check_in: str  # ISO date "2026-12-01"
    check_out: str
    comment: NotRequired[str]


def to_domain(payload: BookingPayload) -> tuple[int, Guest, DateRange]:
    guest = Guest(payload["guest_name"], payload["guest_email"])
    stay = DateRange(
        date.fromisoformat(payload["check_in"]), date.fromisoformat(payload["check_out"])
    )
    return payload["room_number"], guest, stay
