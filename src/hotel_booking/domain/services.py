"""Application service: booking use cases. Dependencies are injected."""

from hotel_booking.domain.dto import BookingPayload, to_domain
from hotel_booking.domain.models import Booking, BookingStatus, Guest, Room
from hotel_booking.domain.protocols import Notifier, PaymentGateway
from hotel_booking.domain.repositories import InMemoryRepository
from hotel_booking.domain.value_objects import DateRange, Money


class BookingError(Exception):
    pass


class BookingService:
    def __init__(
        self,
        rooms: InMemoryRepository[Room],
        bookings: InMemoryRepository[Booking],
        payment: PaymentGateway,
        notifier: Notifier,
    ) -> None:
        self._rooms = rooms
        self._bookings = bookings
        self._payment = payment
        self._notifier = notifier
        self._transactions: dict[int, str] = {}

    def is_available(self, room: Room, stay: DateRange) -> bool:
        return not any(
            b.is_active and b.room.number == room.number and b.stay.overlaps(stay)
            for b in self._bookings
        )

    def find_available(self, stay: DateRange, kind: str | None = None) -> list[Room]:
        return [
            room
            for room in sorted(self._rooms, key=lambda r: r.number)
            if (kind is None or room.kind == kind) and self.is_available(room, stay)
        ]

    def cheapest(self, stay: DateRange) -> Room | None:
        return min(self.find_available(stay), key=lambda r: r.price_for(stay), default=None)

    def potential_revenue(self, stay: DateRange) -> Money:
        total = Money.of(0)
        for room in self._rooms:
            total = total + room.price_for(stay)
        return total

    def reserve(self, room_number: int, guest: Guest, stay: DateRange) -> Booking:
        room = self._rooms.get(room_number)
        if room is None:
            raise BookingError(f"Room {room_number} not found")
        if not self.is_available(room, stay):
            raise BookingError(f"Room {room_number} is already booked for {stay}")
        booking = Booking(room, guest, stay)
        self._transactions[booking.id] = self._payment.charge(guest, booking.total)
        self._bookings.add(booking)
        self._notifier.send(guest, f"Booking #{booking.id}: room {room.number}, {stay}")
        return booking

    def reserve_from_payload(self, payload: BookingPayload) -> Booking:
        return self.reserve(*to_domain(payload))

    def cancel(self, booking_id: int) -> Booking:
        booking = self._bookings.get(booking_id)
        if booking is None or not booking.is_active:
            raise BookingError(f"Active booking {booking_id} not found")
        booking.status = BookingStatus.CANCELLED
        self._payment.refund(self._transactions[booking_id])
        self._notifier.send(booking.guest, f"Booking #{booking_id} cancelled")
        return booking
