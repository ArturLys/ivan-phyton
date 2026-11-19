from datetime import date
from pathlib import Path

import pytest

from hotel_booking.domain.adapters import ConsoleNotifier, DemoPaymentGateway
from hotel_booking.domain.main import build_service
from hotel_booking.domain.models import Guest
from hotel_booking.domain.protocols import PaymentError
from hotel_booking.domain.services import BookingError
from hotel_booking.domain.value_objects import DateRange, Money
from hotel_booking.stream.datagen import generate_csv
from hotel_booking.stream.pipeline import eager_summary, lazy_summary

pytestmark = pytest.mark.integration


def test_reservation_flow_with_real_adapters(capsys: pytest.CaptureFixture[str]) -> None:
    service = build_service()
    stay = DateRange(date(2027, 1, 10), date(2027, 1, 12))
    guest = Guest("Taras", "taras@example.com")
    booking = service.reserve_from_payload(
        {
            "room_number": 301,
            "guest_name": "Taras",
            "guest_email": "taras@example.com",
            "check_in": "2027-01-10",
            "check_out": "2027-01-12",
        }
    )
    assert booking.total == Money.of(9600)
    with pytest.raises(BookingError):
        service.reserve(301, guest, stay)
    service.cancel(booking.id)
    assert service.find_available(stay, "suite")[0].number == 301
    assert "cancelled" in capsys.readouterr().out


def test_demo_gateway_limit_and_notifier(capsys: pytest.CaptureFixture[str]) -> None:
    gateway = DemoPaymentGateway(limit=Money.of(100))
    with pytest.raises(PaymentError):
        gateway.charge(Guest("A", "a@a.ua"), Money.of(101))
    gateway.refund("PAY-1")
    assert gateway.refunded == ["PAY-1"]
    ConsoleNotifier().send(Guest("A", "a@a.ua"), "hello")
    assert "a@a.ua" in capsys.readouterr().out


def test_lazy_and_eager_pipelines_give_same_result(tmp_path: Path) -> None:
    path = generate_csv(tmp_path / "rooms.csv", 2_000)
    lazy, eager = lazy_summary(path, "double"), eager_summary(path, "double")
    assert lazy == eager and lazy.rooms > 0 and set(lazy.by_type) == {"double"}
