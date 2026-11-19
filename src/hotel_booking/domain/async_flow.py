"""Asynchronous confirmation of a booking by an external gateway (channel manager)."""

from typing import Protocol

from hotel_booking.domain.models import Booking, Guest
from hotel_booking.domain.services import BookingService
from hotel_booking.domain.value_objects import DateRange


class AsyncBookingGateway(Protocol):
    async def confirm(self, room_number: int, stay: DateRange) -> str:
        """Return a confirmation code from the external booking system."""
        ...


async def reserve_with_confirmation(
    service: BookingService,
    gateway: AsyncBookingGateway,
    room_number: int,
    guest: Guest,
    stay: DateRange,
) -> tuple[Booking, str]:
    booking = service.reserve(room_number, guest, stay)
    try:
        code = await gateway.confirm(room_number, stay)
    except Exception:
        service.cancel(booking.id)  # compensation: do not keep an unconfirmed booking
        raise
    return booking, code
