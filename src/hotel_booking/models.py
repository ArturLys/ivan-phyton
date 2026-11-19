"""Data models of the hotel booking system."""

from dataclasses import dataclass

ROOM_TYPES: tuple[str, ...] = ("single", "double", "suite")
STATUS_FREE = "free"
STATUS_BOOKED = "booked"


@dataclass
class Room:
    """Hotel room: number, type, price per night and booking status."""

    number: int
    room_type: str
    price: float
    status: str = STATUS_FREE
    guest: str | None = None

    @property
    def is_free(self) -> bool:
        return self.status == STATUS_FREE
