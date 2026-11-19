"""Tests of the Lab 1 functional services."""

import pytest

from hotel_booking.main import demo_rooms
from hotel_booking.services import (
    BookingError,
    add_room,
    available_rooms,
    book_room,
    cancel_booking,
    cheapest_available,
    create_room,
    current_revenue,
    potential_revenue,
    price_category,
)


@pytest.mark.parametrize(
    ("number", "room_type", "price", "message"),
    [(0, "single", 100, "positive"), (1, "villa", 100, "Unknown room type"),
     (1, "single", 0, "greater than zero")],
    ids=["number-zero", "bad-type", "price-zero"],
)
def test_create_room_rejects_invalid_values(number: int, room_type: str, price: float,
                                            message: str) -> None:
    with pytest.raises(BookingError, match=message):
        create_room(number, room_type, price)


def test_book_and_cancel_cycle() -> None:
    rooms = demo_rooms()
    book_room(rooms, 201, "  Olena ")
    assert rooms[2].guest == "Olena" and not rooms[2].is_free
    with pytest.raises(BookingError, match="already booked"):
        book_room(rooms, 201, "Taras")
    cancel_booking(rooms, 201)
    with pytest.raises(BookingError, match="not booked"):
        cancel_booking(rooms, 201)


def test_book_errors() -> None:
    rooms = demo_rooms()
    with pytest.raises(BookingError, match="not found"):
        book_room(rooms, 999, "X")
    with pytest.raises(BookingError, match="empty"):
        book_room(rooms, 101, "   ")
    with pytest.raises(BookingError, match="not found"):
        cancel_booking(rooms, 999)
    with pytest.raises(BookingError, match="already exists"):
        add_room(rooms, create_room(101, "single", 1))


def test_revenue_and_cheapest() -> None:
    rooms = demo_rooms()
    book_room(rooms, 102, "Olena")
    assert potential_revenue(rooms, 2) == pytest.approx(20600.0)
    assert current_revenue(rooms, 2) == pytest.approx(2300.0)
    cheapest = cheapest_available(rooms)
    assert cheapest is not None and cheapest.number == 101
    assert [r.number for r in available_rooms(rooms, "double")] == [201, 202]
    with pytest.raises(BookingError):
        potential_revenue(rooms, 0)


def test_cheapest_is_none_when_hotel_is_full() -> None:
    rooms = demo_rooms()
    for room in rooms:
        book_room(rooms, room.number, "Guest")
    assert cheapest_available(rooms) is None


@pytest.mark.parametrize(("price", "category"),
                         [(1499.99, "budget"), (1500, "standard"), (2999.99, "standard"),
                          (3000, "premium")])
def test_price_category_boundaries(price: float, category: str) -> None:
    assert price_category(price) == category
