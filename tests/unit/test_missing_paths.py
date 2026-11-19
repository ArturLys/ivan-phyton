"""Tests added after analysing `--cov-report=term-missing`."""

from pathlib import Path

import pytest

from hotel_booking.domain.models import Room, StandardRoom
from hotel_booking.domain.repositories import InMemoryRepository
from hotel_booking.domain.value_objects import Money
from hotel_booking.formatting import format_room, format_rooms
from hotel_booking.importer.exceptions import DataSourceError
from hotel_booking.importer.readers import stream_rows
from hotel_booking.models import Room as SimpleRoom


def test_format_rooms_table_and_empty_list() -> None:
    table = format_rooms([SimpleRoom(101, "single", 1200.0, "booked", "Olena")])
    assert table.splitlines()[0].startswith("  No.")
    assert "Olena" in table and "1200.00" in table
    assert format_rooms([]) == "No rooms."
    assert format_room(SimpleRoom(102, "double", 1800.0)).endswith("| -")


def test_repository_rejects_duplicate_id_and_removes() -> None:
    repo: InMemoryRepository[Room] = InMemoryRepository()
    repo.add(StandardRoom(101, Money.of(1)))
    with pytest.raises(KeyError, match="Duplicate"):
        repo.add(StandardRoom(101, Money.of(2)))
    repo.remove(101)
    assert repo.get(101) is None and len(repo) == 0


def test_reader_rejects_non_utf8_file(tmp_path: Path) -> None:
    path = tmp_path / "cp1251.csv"
    path.write_bytes("room_number,room_type,price,status,client\n1,single,1,free,Олена\n"
                     .encode("cp1251"))
    with pytest.raises(DataSourceError, match="UTF-8"):
        list(stream_rows(path))
