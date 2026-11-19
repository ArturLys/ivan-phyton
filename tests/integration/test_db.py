"""Integration tests of the persistence layer on a separate SQLite test database."""

from collections.abc import Iterator
from datetime import date
from pathlib import Path

import pytest
from sqlalchemy import Engine, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from hotel_booking.db.database import Base, make_engine, make_session_factory
from hotel_booking.db.dbapi import free_rooms
from hotel_booking.db.orm import GuestORM, ReservationORM, RoomORM
from hotel_booking.db.repositories import GuestRepository, RoomRepository
from hotel_booking.db.service import (
    BookingConflictError,
    BookingRequest,
    HotelDbService,
    NotFoundError,
)

pytestmark = pytest.mark.integration
CI, CO = date(2026, 12, 20), date(2026, 12, 23)


@pytest.fixture
def db_path(tmp_path: Path) -> Path:
    return tmp_path / "test_hotel.db"


@pytest.fixture
def engine(db_path: Path) -> Iterator[Engine]:
    engine = make_engine(f"sqlite:///{db_path.as_posix()}")
    Base.metadata.create_all(engine)  # creates tables + overlap trigger
    yield engine
    engine.dispose()


@pytest.fixture
def factory(engine: Engine) -> sessionmaker[Session]:
    return make_session_factory(engine)


@pytest.fixture
def service(factory: sessionmaker[Session]) -> HotelDbService:
    service = HotelDbService(factory)
    for number, room_type, price in [
        (101, "single", 1200),
        (102, "single", 1150),
        (301, "suite", 4200),
    ]:
        service.add_room(number, room_type, price)
    service.register_guest("Olena", "olena@example.com")
    service.register_guest("Taras", "taras@example.com")
    return service


def test_create_and_read_room(factory: sessionmaker[Session]) -> None:
    with factory.begin() as session:
        RoomRepository(session).add(201, "double", 1800)
    with factory() as session:
        room = RoomRepository(session).get_by_number(201)
        assert room is not None and (room.room_type, room.price, room.status) == (
            "double",
            1800,
            "free",
        )


def test_update_and_delete(service: HotelDbService, factory: sessionmaker[Session]) -> None:
    with factory.begin() as session:
        RoomRepository(session).update_price(101, 1300)
        GuestRepository(session).update_phone("taras@example.com", "+380501234567")
    with factory.begin() as session:
        repo = RoomRepository(session)
        assert repo.get_by_number(101).price == 1300  # type: ignore[union-attr]
        assert repo.delete(102) and not repo.delete(999)
        assert [r.number for r in repo.list_all()] == [101, 301]
        assert GuestRepository(session).get_by_email("taras@example.com").phone == "+380501234567"  # type: ignore[union-attr]


def test_guest_crud_and_unique_email(factory: sessionmaker[Session]) -> None:
    with factory.begin() as session:
        GuestRepository(session).add("Iryna", "iryna@example.com")
    with pytest.raises(IntegrityError), factory.begin() as session:
        GuestRepository(session).add("Copy", "iryna@example.com")
    with factory.begin() as session:
        repo = GuestRepository(session)
        assert [g.name for g in repo.list_all()] == ["Iryna"]
        assert repo.delete("iryna@example.com") and not repo.delete("x@x.ua")


def test_check_constraint_rejects_negative_price(factory: sessionmaker[Session]) -> None:
    with pytest.raises(IntegrityError), factory.begin() as session:
        RoomRepository(session).add(999, "single", -5)


def test_availability_filters(service: HotelDbService) -> None:
    assert [r.number for r in service.available(CI, CO)] == [102, 101, 301]
    assert [r.number for r in service.available(CI, CO, "single", 1180)] == [102]


def test_booking_and_cancel_change_availability(service: HotelDbService) -> None:
    rid = service.book(BookingRequest(301, "olena@example.com", CI, CO))
    assert 301 not in [r.number for r in service.available(date(2026, 12, 22), date(2026, 12, 24))]
    assert 301 in [r.number for r in service.available(CO, date(2026, 12, 25))]  # boundary
    service.cancel(rid)
    assert 301 in [r.number for r in service.available(CI, CO)]
    with pytest.raises(NotFoundError):
        service.cancel(rid)


def test_conflicting_booking_is_rolled_back(
    service: HotelDbService, factory: sessionmaker[Session]
) -> None:
    service.book(BookingRequest(301, "olena@example.com", CI, CO))
    with pytest.raises(BookingConflictError) as exc_info:
        service.book(
            BookingRequest(301, "taras@example.com", date(2026, 12, 21), date(2026, 12, 22))
        )
    assert isinstance(exc_info.value.__cause__, IntegrityError)
    with factory() as session:
        assert len(session.scalars(select(ReservationORM)).all()) == 1


def test_group_booking_rollback_keeps_database_unchanged(
    service: HotelDbService, factory: sessionmaker[Session]
) -> None:
    service.book(BookingRequest(301, "olena@example.com", CI, CO))
    with pytest.raises(BookingConflictError):
        service.book_many(
            [
                BookingRequest(101, "taras@example.com", CI, CO),
                BookingRequest(301, "taras@example.com", CI, CO),
            ]
        )
    with factory() as session:
        room_101 = session.scalar(select(RoomORM).where(RoomORM.number == 101))
        assert room_101 is not None and room_101.status == "free"
        assert (
            session.scalar(
                select(GuestORM).where(GuestORM.email == "taras@example.com")
            ).reservations
            == []
        )  # type: ignore[union-attr]


def test_unknown_guest_rolls_back(service: HotelDbService) -> None:
    with pytest.raises(NotFoundError):
        service.book_many(
            [
                BookingRequest(101, "olena@example.com", CI, CO),
                BookingRequest(102, "ghost@example.com", CI, CO),
            ]
        )
    assert 101 in [r.number for r in service.available(CI, CO)]


def test_revenue_cheapest_and_aggregates(service: HotelDbService) -> None:
    service.book(BookingRequest(301, "olena@example.com", CI, CO))
    service.book(BookingRequest(101, "taras@example.com", CI, date(2026, 12, 21)))
    assert service.revenue() == pytest.approx(4200 * 3 + 1200)
    assert service.potential_revenue(2) == pytest.approx((1200 + 1150 + 4200) * 2)
    assert service.cheapest(CI, CO).number == 102  # type: ignore[union-attr]
    assert service.stats() == [("single", 1, 1200.0), ("suite", 1, 12600.0)]
    assert len(service.history("olena@example.com")) == 1


def test_dbapi_parameterized_search(service: HotelDbService, db_path: Path) -> None:
    service.book(BookingRequest(301, "olena@example.com", CI, CO))
    assert free_rooms(str(db_path), CI, CO) == [(102, "single", 1150.0), (101, "single", 1200.0)]
    assert free_rooms(str(db_path), CI, CO, "single' OR '1'='1") == []
