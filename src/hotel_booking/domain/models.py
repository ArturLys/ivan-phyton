"""Domain entities: Room hierarchy, Guest, Booking, Hotel."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Iterator
from dataclasses import dataclass, field
from enum import StrEnum
from itertools import count

from hotel_booking.domain.value_objects import DateRange, Money

_booking_ids = count(1)


class Room(ABC):
    """Abstract room: common data + encapsulated price with validation."""

    kind: str = "room"  # class attribute

    def __init__(self, number: int, base_price: Money) -> None:
        if number <= 0:
            raise ValueError("Room number must be positive")
        self.number = number
        self._base_price = base_price  # encapsulated, changed only via property

    @property
    def id(self) -> int:
        return self.number

    @property
    def base_price(self) -> Money:
        return self._base_price

    @base_price.setter
    def base_price(self, value: Money) -> None:
        if value.amount == 0:
            raise ValueError("Price must be greater than zero")
        self._base_price = value

    @abstractmethod
    def price_for(self, stay: DateRange) -> Money:
        """Polymorphic price calculation."""

    def __repr__(self) -> str:
        return f"{type(self).__name__}(number={self.number}, base_price={self.base_price})"


class StandardRoom(Room):
    kind = "standard"

    def __init__(self, number: int, base_price: Money, beds: int = 1) -> None:
        super().__init__(number, base_price)
        self.beds = beds

    def price_for(self, stay: DateRange) -> Money:
        return self.base_price * stay.nights


class Suite(Room):
    kind = "suite"

    def __init__(self, number: int, base_price: Money, service_fee: Money) -> None:
        super().__init__(number, base_price)
        self.service_fee = service_fee

    def price_for(self, stay: DateRange) -> Money:
        return (self.base_price + self.service_fee) * stay.nights


@dataclass(slots=True)
class Guest:
    name: str
    email: str

    @property
    def id(self) -> str:
        return self.email

    def __post_init__(self) -> None:
        if not self.name.strip() or "@" not in self.email:
            raise ValueError(f"Invalid guest: {self.name!r} <{self.email}>")


class BookingStatus(StrEnum):
    ACTIVE = "active"
    CANCELLED = "cancelled"


@dataclass
class Booking:
    """Composition: a booking HAS a room, a guest and a date range."""

    room: Room
    guest: Guest
    stay: DateRange
    status: BookingStatus = BookingStatus.ACTIVE
    id: int = field(default_factory=lambda: next(_booking_ids))

    @property
    def total(self) -> Money:
        return self.room.price_for(self.stay)

    @property
    def is_active(self) -> bool:
        return self.status is BookingStatus.ACTIVE


class Hotel:
    """Container class with dunder methods __len__, __iter__, __contains__."""

    def __init__(self, name: str, rooms: list[Room] | None = None) -> None:
        self.name = name
        self._rooms: dict[int, Room] = {r.number: r for r in rooms or []}

    def __len__(self) -> int:
        return len(self._rooms)

    def __iter__(self) -> Iterator[Room]:
        return iter(sorted(self._rooms.values(), key=lambda r: r.number))

    def __contains__(self, number: object) -> bool:
        return number in self._rooms

    def __repr__(self) -> str:
        return f"Hotel({self.name!r}, rooms={len(self)})"
