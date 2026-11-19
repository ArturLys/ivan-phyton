"""Aggregation stage (sink): one pass, O(1) memory."""

from collections.abc import Iterable
from dataclasses import dataclass, field
from itertools import accumulate, groupby

from hotel_booking.stream.parsers import RoomRecord


@dataclass
class Summary:
    rooms: int = 0
    booked: int = 0
    potential_revenue: float = 0.0
    booked_revenue: float = 0.0
    cheapest_free: RoomRecord | None = None
    by_type: dict[str, int] = field(default_factory=dict)


def aggregate(records: Iterable[RoomRecord]) -> Summary:
    s = Summary()
    for r in records:
        s.rooms += 1
        s.potential_revenue += r.price
        s.by_type[r.room_type] = s.by_type.get(r.room_type, 0) + 1
        if r.status == "booked":
            s.booked += 1
            s.booked_revenue += r.price
        elif s.cheapest_free is None or r.price < s.cheapest_free.price:
            s.cheapest_free = r
    return s


def running_revenue(prices: Iterable[float]) -> list[float]:
    """itertools.accumulate: cumulative revenue of a batch."""
    return [round(x, 2) for x in accumulate(prices)]


def count_by_type_sorted(records: list[RoomRecord]) -> dict[str, int]:
    """itertools.groupby requires data sorted by the same key."""
    ordered = sorted(records, key=lambda r: r.room_type)
    return {
        key: sum(1 for _ in group) for key, group in groupby(ordered, key=lambda r: r.room_type)
    }
