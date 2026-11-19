"""Shared fixtures (pytest finds them automatically, no import needed)."""

from collections.abc import Iterator
from datetime import date
from pathlib import Path
from unittest.mock import Mock

import pytest

from hotel_booking.domain.models import Booking, Guest, Room, StandardRoom, Suite
from hotel_booking.domain.protocols import Notifier, PaymentGateway
from hotel_booking.domain.repositories import InMemoryRepository
from hotel_booking.domain.services import BookingService
from hotel_booking.domain.value_objects import DateRange, Money

CONFIG_TEMPLATE = """\
input: {{path: "{input}"}}
output: {{path: "{output}", errors_path: "{errors}"}}
validation:
  room_types: [single, double, suite]
  statuses: [{statuses}]
  min_price: 0
  max_room_number: 9999
processing: {{skip_invalid: {skip}}}
logging: {{level: INFO, file: "{log}"}}
"""


@pytest.fixture
def stay() -> DateRange:
    return DateRange(date(2026, 12, 20), date(2026, 12, 23))  # 3 nights


@pytest.fixture
def guest() -> Guest:
    return Guest("Olena Kovalenko", "olena@example.com")


@pytest.fixture
def rooms_repo() -> InMemoryRepository[Room]:
    repo: InMemoryRepository[Room] = InMemoryRepository()
    repo.add(StandardRoom(101, Money.of(1200)))
    repo.add(StandardRoom(102, Money.of(1150)))
    repo.add(Suite(301, Money.of(4200), service_fee=Money.of(600)))
    return repo


@pytest.fixture
def payment() -> Mock:
    gateway = Mock(spec=PaymentGateway)
    gateway.charge.return_value = "PAY-0001"
    return gateway


@pytest.fixture
def notifier() -> Mock:
    return Mock(spec=Notifier)


@pytest.fixture
def service(rooms_repo: InMemoryRepository[Room], payment: Mock, notifier: Mock) -> BookingService:
    return BookingService(rooms_repo, InMemoryRepository[Booking](), payment, notifier)


@pytest.fixture
def make_config(tmp_path: Path) -> Iterator[object]:
    """Fixture factory with yield: writes config.yaml into tmp_path; teardown checks .tmp files."""

    def factory(csv_text: str, skip_invalid: bool = True, statuses: str = "free, booked") -> Path:
        csv_path = tmp_path / "rooms.csv"
        csv_path.write_text(csv_text, encoding="utf-8")
        cfg = tmp_path / "config.yaml"
        cfg.write_text(
            CONFIG_TEMPLATE.format(
                input=csv_path.as_posix(),
                output=(tmp_path / "out" / "rooms.json").as_posix(),
                errors=(tmp_path / "out" / "errors.json").as_posix(),
                statuses=statuses,
                skip=str(skip_invalid).lower(),
                log=(tmp_path / "import.log").as_posix(),
            ),
            encoding="utf-8",
        )
        return cfg

    yield factory
    assert not list(tmp_path.rglob("*.tmp")), "atomic export left a temporary file"
