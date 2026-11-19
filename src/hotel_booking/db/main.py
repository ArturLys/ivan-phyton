"""Demo of the persistence layer. Run `alembic upgrade head` first."""

from datetime import date

from sqlalchemy.engine import make_url

from hotel_booking.db.database import database_url, make_engine, make_session_factory
from hotel_booking.db.dbapi import free_rooms
from hotel_booking.db.service import BookingConflictError, BookingRequest, HotelDbService

ROOMS = [
    (101, "single", 1200),
    (102, "single", 1150),
    (201, "double", 1800),
    (202, "double", 1950),
    (301, "suite", 4200),
]


def main() -> None:
    url = database_url()
    service = HotelDbService(make_session_factory(make_engine(url)))
    if not service.available(date(2000, 1, 1), date(2000, 1, 2)):
        for number, room_type, price in ROOMS:
            service.add_room(number, room_type, price)
        service.register_guest("Olena Kovalenko", "olena@example.com", "+380671112233")
        service.register_guest("Taras Melnyk", "taras@example.com")
    ci, co = date(2026, 12, 20), date(2026, 12, 23)
    print("Free rooms 20-23.12:", service.available(ci, co))
    print("Free doubles <= 1900:", service.available(ci, co, "double", 1900))
    first = service.book(BookingRequest(301, "olena@example.com", ci, co))
    print("Booked reservation id:", first)
    try:
        service.book(
            BookingRequest(301, "taras@example.com", date(2026, 12, 22), date(2026, 12, 24))
        )
    except BookingConflictError as error:
        print("Conflict -> rollback:", error, "| cause:", type(error.__cause__).__name__)
    try:
        service.book_many(
            [
                BookingRequest(101, "taras@example.com", ci, co),
                BookingRequest(301, "taras@example.com", ci, co),
            ]
        )
    except BookingConflictError as error:
        print("Group booking:", error)
    print("Room 101 still free:", any(r.number == 101 for r in service.available(ci, co)))
    print("Cheapest free:", service.cheapest(ci, co))
    print("Potential revenue (3 nights):", service.potential_revenue(3))
    print("Actual revenue:", service.revenue())
    print("Stats by type (GROUP BY):", service.stats())
    db_path = make_url(url).database or "hotel.db"
    print("DB-API free suites:", free_rooms(db_path, ci, co, "suite"))
    print("DB-API injection attempt:", free_rooms(db_path, ci, co, "suite' OR '1'='1"))
    service.cancel(first)
    print("After cancel, DB-API free suites:", free_rooms(db_path, ci, co, "suite"))
    print("History:", *service.history(), sep="\n  ")


if __name__ == "__main__":
    main()
