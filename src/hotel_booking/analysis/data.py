"""Input data: rooms of the hotel as a list of dicts."""

from typing import Any

# tuple: fixed, immutable set of allowed room types (order matters for reports)
ROOM_TYPES: tuple[str, ...] = ("single", "double", "suite")

Record = dict[str, Any]

rooms: list[Record] = [
    {"number": 101, "type": "single", "price": 1200.0, "status": "free", "guest": None},
    {"number": 102, "type": "single", "price": 1150.0, "status": "booked", "guest": "Olena"},
    {"number": 103, "type": "single", "price": 1250.0, "status": "free", "guest": None},
    {"number": 201, "type": "double", "price": 1800.0, "status": "booked", "guest": "Taras"},
    {"number": 202, "type": "double", "price": 1950.0, "status": "free", "guest": None},
    {"number": 203, "type": "double", "price": 1700.0, "status": "booked", "guest": "Olena"},
    {"number": 301, "type": "suite", "price": 4200.0, "status": "free", "guest": None},
    {"number": 302, "type": "suite", "price": 4600.0, "status": "booked", "guest": "Iryna"},
]

# incoming booking requests as immutable tuples (room number, guest);
# they are processed in FIFO order through collections.deque
booking_requests: list[tuple[int, str]] = [(101, "Andrii"), (202, "Maria"), (101, "Petro")]
