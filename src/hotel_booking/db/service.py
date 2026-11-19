"""Service layer over repositories; owns transaction boundaries."""

from dataclasses import dataclass
from datetime import date

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from hotel_booking.db.orm import ReservationORM, RoomORM
from hotel_booking.db.repositories import GuestRepository, ReservationRepository, RoomRepository


class BookingConflictError(Exception):
    """The room is already booked for an overlapping period."""


class NotFoundError(Exception):
    pass


@dataclass(frozen=True)
class BookingRequest:
    room_number: int
    guest_email: str
    check_in: date
    check_out: date


class HotelDbService:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self.session_factory = session_factory

    def add_room(self, number: int, room_type: str, price: float) -> RoomORM:
        with self.session_factory.begin() as session:  # commit on success, rollback on error
            return RoomRepository(session).add(number, room_type, price)

    def register_guest(self, name: str, email: str, phone: str | None = None) -> int:
        try:
            with self.session_factory.begin() as session:
                return GuestRepository(session).add(name, email, phone).id
        except IntegrityError as error:
            raise BookingConflictError(f"Guest {email} already exists") from error

    def available(
        self,
        check_in: date,
        check_out: date,
        room_type: str | None = None,
        max_price: float | None = None,
    ) -> list[RoomORM]:
        with self.session_factory() as session:
            return RoomRepository(session).available(check_in, check_out, room_type, max_price)

    def list_rooms(
        self, room_type: str | None = None, max_price: float | None = None
    ) -> list[RoomORM]:
        with self.session_factory() as session:
            rooms = RoomRepository(session).list_all(room_type)
        return [r for r in rooms if max_price is None or r.price <= max_price]

    def update_price(self, number: int, price: float) -> RoomORM:
        with self.session_factory.begin() as session:
            room = RoomRepository(session).update_price(number, price)
            if room is None:
                raise NotFoundError(f"Room {number} not found")
            return room

    def is_available(self, number: int, check_in: date, check_out: date) -> bool:
        with self.session_factory() as session:
            if RoomRepository(session).get_by_number(number) is None:
                raise NotFoundError(f"Room {number} not found")
            rooms = RoomRepository(session).available(check_in, check_out)
            return any(r.number == number for r in rooms)

    def get_reservation(self, reservation_id: int) -> dict[str, object]:
        with self.session_factory() as session:
            r = ReservationRepository(session).get(reservation_id)
            if r is None:
                raise NotFoundError(f"Reservation {reservation_id} not found")
            return {
                "id": r.id,
                "room_number": r.room.number,
                "guest_email": r.guest.email,
                "check_in": r.check_in,
                "check_out": r.check_out,
                "total": r.total,
                "status": r.status,
            }

    def cheapest(self, check_in: date, check_out: date) -> RoomORM | None:
        rooms = self.available(check_in, check_out)
        return rooms[0] if rooms else None

    def potential_revenue(self, nights: int) -> float:
        with self.session_factory() as session:
            return RoomRepository(session).total_price_per_night() * nights

    def _book(self, session: Session, request: BookingRequest) -> ReservationORM:
        room = RoomRepository(session).get_by_number(request.room_number)
        guest = GuestRepository(session).get_by_email(request.guest_email)
        if room is None or guest is None:
            raise NotFoundError(
                f"Room {request.room_number} or guest {request.guest_email} not found"
            )
        reservation = ReservationRepository(session).add(
            room, guest, request.check_in, request.check_out
        )
        room.status = "booked"
        return reservation

    def book(self, request: BookingRequest) -> int:
        """One transaction: INSERT reservation + UPDATE room status."""
        try:
            with self.session_factory.begin() as session:
                return self._book(session, request).id
        except IntegrityError as error:  # raised by the trigger -> transaction rolled back
            raise BookingConflictError(
                f"Room {request.room_number} is already booked for "
                f"{request.check_in}..{request.check_out}"
            ) from error

    def book_many(self, requests: list[BookingRequest]) -> list[int]:
        """Group booking: either all rooms are booked or none (atomicity)."""
        session = self.session_factory()
        try:
            ids = [self._book(session, request).id for request in requests]
            session.commit()
            return ids
        except IntegrityError as error:
            session.rollback()
            raise BookingConflictError("Group booking rejected, transaction rolled back") from error
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    def cancel(self, reservation_id: int) -> None:
        with self.session_factory.begin() as session:
            reservation = ReservationRepository(session).get(reservation_id)
            if reservation is None or reservation.status != "active":
                raise NotFoundError(f"Active reservation {reservation_id} not found")
            reservation.status = "cancelled"
            room = reservation.room
            if not any(r.status == "active" for r in room.reservations):
                room.status = "free"

    def revenue(self) -> float:
        with self.session_factory() as session:
            return ReservationRepository(session).revenue()

    def history(self, guest_email: str | None = None) -> list[str]:
        with self.session_factory() as session:
            return [repr(r) for r in ReservationRepository(session).history(guest_email)]

    def stats(self) -> list[tuple[str, int, float]]:
        with self.session_factory() as session:
            return ReservationRepository(session).stats_by_room_type()
