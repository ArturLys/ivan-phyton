"""Lazy and eager variants of the same pipeline."""

from collections.abc import Iterator
from pathlib import Path

from hotel_booking.stream.analytics import Summary, aggregate
from hotel_booking.stream.filters import lazy_filter
from hotel_booking.stream.parsers import RoomRecord, parse_rows, validate
from hotel_booking.stream.readers import clean_lines, read_lines


def lazy_records(path: Path) -> Iterator[RoomRecord]:
    """CSV -> read_lines -> clean -> parse -> validate (nothing runs until next())."""
    return validate(parse_rows(clean_lines(read_lines(path))))


def lazy_summary(path: Path, room_type: str | None = None,
                 max_price: float | None = None) -> Summary:
    return aggregate(lazy_filter(lazy_records(path), room_type, max_price))


def eager_summary(path: Path, room_type: str | None = None,
                  max_price: float | None = None) -> Summary:
    """Every stage builds a full list in memory."""
    lines = path.read_text(encoding="utf-8").splitlines()[1:]
    cleaned = [line.strip() for line in lines if line.strip()]
    rows = list(parse_rows(iter(cleaned)))
    records = list(validate(iter(rows)))
    filtered = list(lazy_filter(records, room_type, max_price))
    return aggregate(filtered)
