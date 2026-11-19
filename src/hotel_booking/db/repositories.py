"""Repository Pattern: all SQL access is hidden behind these classes."""

from datetime import date

from sqlalchemy import and_, exists, func, select
from sqlalchemy.orm import Session

from hotel_booking.db.orm import GuestORM, ReservationORM, RoomORM


class RoomRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def add(self, number: int, room_type: str, price: float) -> RoomORM:
        room = RoomORM(number=number, room_type=room_type, price=price, status="free")
        self.session.add(room)
        self.session.flush()  # get id, still inside the transaction
        return room

    def get_by_number(self, number: int) -> RoomORM | None:
        return self.session.scalar(select(RoomORM).where(RoomORM.number == number))

    def list_all(self, room_type: str | None = None) -> list[RoomORM]:
        query = select(RoomORM).order_by(RoomORM.number)
        if room_type:
            query = query.where(RoomORM.room_type == room_type)
        return list(self.session.scalars(query))

    def update_price(self, number: int, price: float) -> RoomORM | None:
        room = self.get_by_number(number)
        if room is not None:
            room.price = price
        return room

    def delete(self, number: int) -> bool:
        room = self.get_by_number(number)
        if room is None:
            return False
        self.session.delete(room)
        return True

    def available(
        self,
        check_in: date,
        check_out: date,
        room_type: str | None = None,
        max_price: float | None = None,
    ) -> list[RoomORM]:
        busy = exists().where(
            and_(
                ReservationORM.room_id == RoomORM.id,
                ReservationORM.status == "active",
                ReservationORM.check_in < check_out,
                check_in < ReservationORM.check_out,
            )
        )
        query = select(RoomORM).where(~busy).order_by(RoomORM.price, RoomORM.number)
        if room_type:
            query = query.where(RoomORM.room_type == room_type)
        if max_price is not None:
            query = query.where(RoomORM.price <= max_price)
        return list(self.session.scalars(query))

    def total_price_per_night(self) -> float:
        return float(self.session.scalar(select(func.coalesce(func.sum(RoomORM.price), 0))) or 0)


class GuestRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def add(self, name: str, email: str, phone: str | None = None) -> GuestORM:
        guest = GuestORM(name=name, email=email, phone=phone)
        self.session.add(guest)
        self.session.flush()
        return guest

    def get_by_email(self, email: str) -> GuestORM | None:
        return self.session.scalar(select(GuestORM).where(GuestORM.email == email))

    def list_all(self) -> list[GuestORM]:
        return list(self.session.scalars(select(GuestORM).order_by(GuestORM.name)))

    def update_phone(self, email: str, phone: str) -> GuestORM | None:
        guest = self.get_by_email(email)
        if guest is not None:
            guest.phone = phone
        return guest

    def delete(self, email: str) -> bool:
        guest = self.get_by_email(email)
        if guest is None:
            return False
        self.session.delete(guest)
        return True


class ReservationRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def add(
        self, room: RoomORM, guest: GuestORM, check_in: date, check_out: date
    ) -> ReservationORM:
        nights = (check_out - check_in).days
        reservation = ReservationORM(
            room=room,
            guest=guest,
            check_in=check_in,
            check_out=check_out,
            total=room.price * nights,
        )
        self.session.add(reservation)
        self.session.flush()  # the overlap trigger fires here
        return reservation

    def get(self, reservation_id: int) -> ReservationORM | None:
        return self.session.get(ReservationORM, reservation_id)

    def history(self, guest_email: str | None = None) -> list[ReservationORM]:
        query = select(ReservationORM).join(ReservationORM.guest).order_by(ReservationORM.id)
        if guest_email:
            query = query.where(GuestORM.email == guest_email)
        return list(self.session.scalars(query))

    def revenue(self) -> float:
        total = self.session.scalar(
            select(func.coalesce(func.sum(ReservationORM.total), 0)).where(
                ReservationORM.status == "active"
            )
        )
        return float(total or 0)

    def stats_by_room_type(self) -> list[tuple[str, int, float]]:
        rows = self.session.execute(
            select(RoomORM.room_type, func.count(ReservationORM.id), func.sum(ReservationORM.total))
            .join(ReservationORM.room)
            .where(ReservationORM.status == "active")
            .group_by(RoomORM.room_type)
            .order_by(RoomORM.room_type)
        )
        return [(t, int(c), float(s)) for t, c, s in rows]
