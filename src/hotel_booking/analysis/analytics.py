"""Aggregation: revenue, average price, statistics."""

from collections import Counter
from statistics import mean

from hotel_booking.analysis.data import Record


def total_price(*prices: float) -> float:
    """*args: any number of prices -> their sum."""
    return sum(prices)


def potential_revenue(rooms: list[Record], nights: int = 1) -> float:
    """Revenue if every room is booked for `nights` nights."""
    return total_price(*(room["price"] for room in rooms)) * nights


def average_price_by_type(rooms: list[Record]) -> dict[str, float]:
    types = {room["type"] for room in rooms}  # set comprehension
    return {
        room_type: round(mean(r["price"] for r in rooms if r["type"] == room_type), 2)
        for room_type in sorted(types)
    }


def status_counter(rooms: list[Record]) -> Counter[str]:
    return Counter(room["status"] for room in rooms)


def cheapest_free(rooms: list[Record]) -> Record | None:
    free = [room for room in rooms if room["status"] == "free"]
    return min(free, key=lambda room: room["price"], default=None)


def unique_guests(rooms: list[Record]) -> set[str]:
    return {room["guest"] for room in rooms if room["guest"]}
