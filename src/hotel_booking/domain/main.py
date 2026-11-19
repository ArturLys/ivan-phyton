"""Demonstration scenario of Lab 4 (composition root)."""

from datetime import date

from hotel_booking.domain.adapters import ConsoleNotifier, DemoPaymentGateway
from hotel_booking.domain.dto import BookingPayload
from hotel_booking.domain.models import Booking, Guest, Hotel, Room, StandardRoom, Suite
from hotel_booking.domain.protocols import PaymentError, PaymentGateway
from hotel_booking.domain.repositories import InMemoryRepository
from hotel_booking.domain.services import BookingError, BookingService
from hotel_booking.domain.value_objects import DateRange, Money


def build_service() -> BookingService:
    rooms: InMemoryRepository[Room] = InMemoryRepository()
    for room in (
        StandardRoom(101, Money.of(1200)),
        StandardRoom(102, Money.of(1150)),
        StandardRoom(201, Money.of(1800), beds=2),
        Suite(301, Money.of(4200), service_fee=Money.of(600)),
    ):
        rooms.add(room)
    return BookingService(
        rooms, InMemoryRepository[Booking](), DemoPaymentGateway(), ConsoleNotifier()
    )


def main() -> None:
    hotel = Hotel(
        "Lviv Central",
        [StandardRoom(101, Money.of(1200)), Suite(301, Money.of(4200), Money.of(600))],
    )
    print(hotel, "| len:", len(hotel), "| 301 in hotel:", 301 in hotel, "| rooms:", list(hotel))
    service = build_service()
    print("DemoPaymentGateway is PaymentGateway:", isinstance(DemoPaymentGateway(), PaymentGateway))
    stay = DateRange(date(2026, 12, 20), date(2026, 12, 23))
    print("Stay:", stay)
    print("Available:", [r.number for r in service.find_available(stay)])
    print("Cheapest:", service.cheapest(stay))
    print("Potential revenue:", service.potential_revenue(stay))
    guest = Guest("Olena Kovalenko", "olena@example.com")
    booking = service.reserve(301, guest, stay)
    print(f"Booked #{booking.id}: {booking.room!r}, total = {booking.total}")
    payload: BookingPayload = {
        "room_number": 101,
        "guest_name": "Taras Melnyk",
        "guest_email": "taras@example.com",
        "check_in": "2026-12-21",
        "check_out": "2026-12-22",
    }
    print("From TypedDict:", service.reserve_from_payload(payload).total)
    try:
        service.reserve(
            301,
            Guest("Iryna", "iryna@example.com"),
            DateRange(date(2026, 12, 22), date(2026, 12, 24)),
        )
    except BookingError as error:
        print("BookingError:", error)
    print("Available after booking:", [r.number for r in service.find_available(stay)])
    service.cancel(booking.id)
    print("Available after cancel:", [r.number for r in service.find_available(stay, "suite")])
    try:
        Money.of(-5)
    except ValueError as error:
        print("ValueError:", error)
    try:
        DemoPaymentGateway(Money.of(1000)).charge(guest, Money.of(4800))
    except PaymentError as error:
        print("PaymentError:", error)


if __name__ == "__main__":
    main()
