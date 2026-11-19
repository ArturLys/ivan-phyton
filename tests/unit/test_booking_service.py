from datetime import date
from unittest.mock import Mock

import pytest

from hotel_booking.domain.models import Booking, BookingStatus, Guest, Room
from hotel_booking.domain.protocols import PaymentError
from hotel_booking.domain.repositories import InMemoryRepository
from hotel_booking.domain.services import BookingError, BookingService
from hotel_booking.domain.value_objects import DateRange, Money


def test_all_rooms_are_available_initially(service: BookingService, stay: DateRange) -> None:
    assert [r.number for r in service.find_available(stay)] == [101, 102, 301]


def test_filter_available_by_kind(service: BookingService, stay: DateRange) -> None:
    assert [r.number for r in service.find_available(stay, "suite")] == [301]


def test_reservation_makes_room_unavailable(service: BookingService, guest: Guest,
                                            stay: DateRange) -> None:
    booking = service.reserve(101, guest, stay)
    assert booking.status is BookingStatus.ACTIVE
    assert 101 not in [r.number for r in service.find_available(stay)]


def test_duplicate_booking_for_overlapping_dates_is_rejected(
        service: BookingService, guest: Guest, stay: DateRange) -> None:
    service.reserve(301, guest, stay)
    with pytest.raises(BookingError) as exc_info:
        service.reserve(301, guest, DateRange(date(2026, 12, 22), date(2026, 12, 24)))
    assert "already booked" in str(exc_info.value)


def test_unknown_room_raises(service: BookingService, guest: Guest, stay: DateRange) -> None:
    with pytest.raises(BookingError, match="not found"):
        service.reserve(999, guest, stay)


def test_cancel_restores_availability_and_refunds(service: BookingService, guest: Guest,
                                                  stay: DateRange, payment: Mock) -> None:
    booking = service.reserve(301, guest, stay)
    service.cancel(booking.id)
    assert 301 in [r.number for r in service.find_available(stay)]
    payment.refund.assert_called_once_with("PAY-0001")


def test_cancel_twice_raises(service: BookingService, guest: Guest, stay: DateRange) -> None:
    booking = service.reserve(101, guest, stay)
    service.cancel(booking.id)
    with pytest.raises(BookingError):
        service.cancel(booking.id)


def test_cheapest_and_potential_revenue(service: BookingService, stay: DateRange) -> None:
    cheapest = service.cheapest(stay)
    assert cheapest is not None and cheapest.number == 102
    # (1200 + 1150 + 4200 + 600) * 3 nights
    assert float(service.potential_revenue(stay).amount) == pytest.approx(21450.0)


def test_payment_is_charged_with_booking_total(service: BookingService, guest: Guest,
                                               stay: DateRange, payment: Mock,
                                               notifier: Mock) -> None:
    service.reserve(101, guest, stay)
    payment.charge.assert_called_once_with(guest, Money.of(3600))   # interaction
    notifier.send.assert_called_once()
    assert "room 101" in notifier.send.call_args.args[1]


def test_payment_failure_does_not_create_booking_or_notify(
        service: BookingService, guest: Guest, stay: DateRange, payment: Mock,
        notifier: Mock) -> None:
    payment.charge.side_effect = PaymentError("card declined")
    with pytest.raises(PaymentError):
        service.reserve(301, guest, stay)
    notifier.send.assert_not_called()
    assert 301 in [r.number for r in service.find_available(stay)]


class FakeBookingRepository(InMemoryRepository[Booking]):
    """Fake: a working lightweight implementation (state testing)."""


def test_with_fake_repository_state_is_checked(rooms_repo: InMemoryRepository[Room],
                                               payment: Mock, notifier: Mock,
                                               guest: Guest, stay: DateRange) -> None:
    bookings = FakeBookingRepository()
    BookingService(rooms_repo, bookings, payment, notifier).reserve(102, guest, stay)
    assert len(bookings) == 1 and bookings.list()[0].room.number == 102
