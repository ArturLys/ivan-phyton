"""Small deterministic tests for Lab 2 and Lab 3 modules."""

import copy
from itertools import islice
from pathlib import Path

import pytest

from hotel_booking.analysis import analytics as an
from hotel_booking.analysis import processors as pr
from hotel_booking.analysis.data import booking_requests, rooms
from hotel_booking.analysis.decorators import make_price_filter
from hotel_booking.stream.analytics import count_by_type_sorted, running_revenue
from hotel_booking.stream.filters import batches, first_n, lazy_filter, only_status, with_discount
from hotel_booking.stream.iterators import FloorRooms, hotel_room_numbers
from hotel_booking.stream.parsers import Rejected, RoomRecord, parse_rows, validate
from hotel_booking.stream.readers import clean_lines, read_many


def test_index_and_linear_search_agree() -> None:
    index = pr.build_index(rooms)
    assert index[202] is pr.find_room_linear(rooms, 202)
    assert pr.find_room_linear(rooms, 999) is None


def test_grouping_filtering_and_aggregation(capsys: pytest.CaptureFixture[str]) -> None:
    data = copy.deepcopy(rooms)
    assert pr.group_by_type(data)["suite"] == [301, 302]
    assert [r["number"] for r in pr.filter_rooms(data, type="double", status="free")] == [202]
    assert pr.sort_by_price(data)[0]["number"] == 102
    assert "[log] sort_by_price" in capsys.readouterr().out
    assert an.average_price_by_type(data)["suite"] == pytest.approx(4400.0)
    assert an.status_counter(data)["free"] == 4
    assert an.unique_guests(data) == {"Olena", "Taras", "Iryna"}
    assert an.potential_revenue(data, 2) == pytest.approx(2 * 17850.0)
    cheapest = an.cheapest_free(data)
    assert cheapest is not None and cheapest["number"] == 101
    assert len(list(filter(make_price_filter(1200), data))) == 2


def test_request_queue_is_fifo() -> None:
    log = pr.process_requests(copy.deepcopy(rooms), booking_requests)
    assert log == ["Andrii: room 101 booked", "Maria: room 202 booked", "Petro: room 101 rejected"]


def test_own_iterator_is_one_shot_but_iterable_is_reusable() -> None:
    floor = FloorRooms(1, 2)
    iterator = iter(floor)
    assert list(iterator) == [101, 102] and list(iterator) == []
    assert list(floor) == [101, 102]
    assert list(islice(hotel_room_numbers(2, 2), 10)) == [101, 102, 201, 202]


def test_stream_stages() -> None:
    rejected = Rejected()
    lines = [
        "1,single,1000,free,",
        " ",
        "2,suite,5000,booked,Olena",
        "3,suite,-1,free,",
        "bad line",
    ]
    records = list(validate(parse_rows(clean_lines(iter(lines))), rejected))
    assert [r.room_number for r in records] == [1, 2] and rejected.count == 2
    assert [r.room_number for r in only_status(records, "booked")] == [2]
    assert list(lazy_filter(records, "suite", 4000)) == []
    assert [r.price for r in with_discount(records, 10)] == [900.0, 4500.0]
    assert first_n(iter(records), 1) == records[:1]
    assert [len(b) for b in batches(records * 3, 4)] == [4, 2]
    assert running_revenue([1, 2, 3]) == [1, 3, 6]
    assert count_by_type_sorted(records) == {"single": 1, "suite": 1}


def test_read_many_chains_files(tmp_path: Path) -> None:
    for name in ("a.csv", "b.csv"):
        (tmp_path / name).write_text("header\n1,single,1,free,\n", encoding="utf-8")
    lines = list(read_many([tmp_path / "a.csv", tmp_path / "b.csv"]))
    assert len(lines) == 2
    assert RoomRecord(1, "single", 1.0, "free", "") == next(
        validate(parse_rows(clean_lines(iter(lines))))
    )
