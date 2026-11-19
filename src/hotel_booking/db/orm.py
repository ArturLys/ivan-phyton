"""ORM models: rooms 1-N reservations N-1 guests."""

from datetime import date, datetime

from sqlalchemy import (
    DDL,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Numeric,
    String,
    event,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from hotel_booking.db.database import Base


class RoomORM(Base):
    __tablename__ = "rooms"
    __table_args__ = (
        CheckConstraint("price > 0", name="ck_rooms_price_positive"),
        CheckConstraint("room_type IN ('single', 'double', 'suite')", name="ck_rooms_type"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    number: Mapped[int] = mapped_column(unique=True, index=True)
    room_type: Mapped[str] = mapped_column(String(20))
    price: Mapped[float] = mapped_column(Numeric(10, 2, asdecimal=False))
    status: Mapped[str] = mapped_column(String(10), default="free")

    reservations: Mapped[list["ReservationORM"]] = relationship(
        back_populates="room", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"Room({self.number}, {self.room_type}, {self.price:.2f}, {self.status})"


class GuestORM(Base):
    __tablename__ = "guests"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(255), unique=True)
    phone: Mapped[str | None] = mapped_column(String(20), nullable=True)  # added by migration

    reservations: Mapped[list["ReservationORM"]] = relationship(back_populates="guest")

    def __repr__(self) -> str:
        return f"Guest({self.name}, {self.email})"


class ReservationORM(Base):
    __tablename__ = "reservations"
    __table_args__ = (CheckConstraint("check_out > check_in", name="ck_reservation_dates"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    room_id: Mapped[int] = mapped_column(ForeignKey("rooms.id", ondelete="CASCADE"))
    guest_id: Mapped[int] = mapped_column(ForeignKey("guests.id", ondelete="RESTRICT"))
    check_in: Mapped[date] = mapped_column(Date)
    check_out: Mapped[date] = mapped_column(Date)
    total: Mapped[float] = mapped_column(Numeric(10, 2, asdecimal=False))
    status: Mapped[str] = mapped_column(String(10), default="active")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    room: Mapped[RoomORM] = relationship(back_populates="reservations")
    guest: Mapped[GuestORM] = relationship(back_populates="reservations")

    def __repr__(self) -> str:
        return (
            f"Reservation(#{self.id}, room={self.room.number}, {self.check_in}..{self.check_out}, "
            f"{self.status})"
        )


# Database-level guarantee: the same room cannot be booked twice for overlapping dates.
NO_OVERLAP_TRIGGER = DDL(  # type: ignore[no-untyped-call]
    """
CREATE TRIGGER IF NOT EXISTS trg_reservations_no_overlap
BEFORE INSERT ON reservations
WHEN NEW.status = 'active' AND EXISTS (
    SELECT 1 FROM reservations r
    WHERE r.room_id = NEW.room_id AND r.status = 'active'
      AND r.check_in < NEW.check_out AND NEW.check_in < r.check_out)
BEGIN
    SELECT RAISE(ABORT, 'room is already booked for these dates');
END
"""
)
event.listen(
    ReservationORM.__table__, "after_create", NO_OVERLAP_TRIGGER.execute_if(dialect="sqlite")
)
