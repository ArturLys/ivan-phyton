"""Parsing and validation stages."""

from collections.abc import Iterator
from dataclasses import dataclass

ROOM_TYPES = frozenset({"single", "double", "suite"})
STATUSES = frozenset({"free", "booked"})


@dataclass(frozen=True, slots=True)
class RoomRecord:
    room_number: int
    room_type: str
    price: float
    status: str
    client: str


@dataclass
class Rejected:
    """Counter of invalid rows (shared between the stages)."""

    count: int = 0


def parse_rows(lines: Iterator[str]) -> Iterator[list[str]]:
    for line in lines:
        yield [part.strip() for part in line.split(",")]


def validate(rows: Iterator[list[str]], rejected: Rejected | None = None) -> Iterator[RoomRecord]:
    """Streaming validation of numbers, types, prices and clients."""
    for row in rows:
        try:
            number_s, room_type, price_s, status, client = row
            number, price = int(number_s), float(price_s)
        except ValueError:  # wrong number of fields or not a number
            if rejected:
                rejected.count += 1
            continue
        valid = (
            number > 0
            and room_type in ROOM_TYPES
            and price > 0
            and status in STATUSES
            and (status == "free" or client != "")
        )
        if valid:
            yield RoomRecord(number, room_type, price, status, client)
        elif rejected:
            rejected.count += 1
