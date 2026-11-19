"""Filtering and transformation stages."""

from collections.abc import Iterable, Iterator
from itertools import islice

from hotel_booking.stream.parsers import RoomRecord


def only_status(records: Iterable[RoomRecord], status: str) -> Iterator[RoomRecord]:
    return (r for r in records if r.status == status)  # generator expression


def lazy_filter(records: Iterable[RoomRecord], room_type: str | None = None,
                max_price: float | None = None) -> Iterator[RoomRecord]:
    for record in records:
        if room_type is not None and record.room_type != room_type:
            continue
        if max_price is not None and record.price > max_price:
            continue
        yield record


def with_discount(records: Iterable[RoomRecord], percent: float) -> Iterator[RoomRecord]:
    """Transformation: price with a seasonal discount."""
    factor = 1 - percent / 100
    for r in records:
        yield RoomRecord(r.room_number, r.room_type, round(r.price * factor, 2), r.status, r.client)


def first_n(records: Iterable[RoomRecord], n: int) -> list[RoomRecord]:
    """islice: take only N records and stop reading the file (early termination)."""
    return list(islice(records, n))


def batches(records: Iterable[RoomRecord], size: int) -> Iterator[list[RoomRecord]]:
    iterator = iter(records)
    while batch := list(islice(iterator, size)):
        yield batch
