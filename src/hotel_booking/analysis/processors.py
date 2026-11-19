"""Search, filtering, sorting and grouping of rooms."""

from collections import defaultdict, deque
from collections.abc import Iterable
from typing import Any

from hotel_booking.analysis.data import Record
from hotel_booking.analysis.decorators import log_call


def build_index(rooms: list[Record]) -> dict[int, Record]:
    """Dict comprehension: number -> room. O(n) to build, O(1) lookup."""
    return {room["number"]: room for room in rooms}


def find_room_linear(rooms: list[Record], number: int) -> Record | None:
    """O(n): sequential search in a list."""
    for room in rooms:
        if room["number"] == number:
            return room
    return None


def free_rooms(rooms: list[Record]) -> list[Record]:
    """List comprehension with a condition."""
    return [room for room in rooms if room["status"] == "free"]


def filter_rooms(rooms: list[Record], **criteria: Any) -> list[Record]:
    """**kwargs: filter_rooms(rooms, type="double", status="free")."""
    return [
        room
        for room in rooms
        if all(room.get(key) == value for key, value in criteria.items())
    ]


@log_call
def sort_by_price(rooms: list[Record], descending: bool = False) -> list[Record]:
    """O(n log n): Timsort with a lambda key."""
    return sorted(rooms, key=lambda room: (room["price"], room["number"]), reverse=descending)


def group_by_type(rooms: Iterable[Record]) -> dict[str, list[int]]:
    """defaultdict(list) groups room numbers by room type."""
    groups: defaultdict[str, list[int]] = defaultdict(list)
    for room in rooms:
        groups[room["type"]].append(room["number"])
    return dict(groups)


def process_requests(rooms: list[Record], requests: Iterable[tuple[int, str]]) -> list[str]:
    """deque as a FIFO queue of booking requests; O(1) popleft()."""
    index = build_index(rooms)
    queue: deque[tuple[int, str]] = deque(requests)
    log: list[str] = []
    while queue:
        number, guest = queue.popleft()
        room = index.get(number)
        if room is None or room["status"] != "free":
            log.append(f"{guest}: room {number} rejected")
            continue
        room["status"], room["guest"] = "booked", guest
        log.append(f"{guest}: room {number} booked")
    return log
