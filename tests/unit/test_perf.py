"""Optimised implementations must give exactly the same results as the baseline."""

import pytest

from hotel_booking.perf.analytics import (
    Report,
    conflicts_naive,
    conflicts_sweep,
    report_baseline,
    report_numpy,
)
from hotel_booking.perf.caching import AvailabilityIndex
from hotel_booking.perf.data import Bookings, generate
from hotel_booking.perf.parallel import load_threaded, report_processes, report_threads, run_counter
from hotel_booking.perf.profiling import measure, peak_memory_mb, profile


@pytest.fixture(scope="module")
def bookings() -> Bookings:
    return generate(3_000, per_room=60)


def test_small_known_example() -> None:
    b = Bookings(room=[1, 1, 1, 2], start=[0, 2, 5, 0], end=[3, 4, 6, 1],
                 price=[100.0, 100.0, 100.0, 50.0])
    expected = Report(conflicts=1, revenue=650.0, peak_day=0, peak_occupancy=2)
    assert report_baseline(b) == expected == report_numpy(b)


@pytest.mark.parametrize("intervals", [[], [(0, 1)], [(0, 5), (1, 2), (4, 9), (5, 6)]])
def test_sweep_equals_naive(intervals: list[tuple[int, int]]) -> None:
    assert conflicts_sweep(intervals) == conflicts_naive(intervals)


def test_all_implementations_agree(bookings: Bookings) -> None:
    expected = report_baseline(bookings)
    assert report_numpy(bookings) == expected
    assert report_threads(bookings, 3) == expected
    assert report_processes(bookings, 2) == expected


def test_lock_prevents_lost_updates() -> None:
    assert run_counter(use_lock=True, threads=4, updates=200) == 800


def test_cache_hits_and_invalidation() -> None:
    index = AvailabilityIndex([1, 2])
    assert index.free_rooms(0, 3) == (1, 2)
    assert index.free_rooms(0, 3) == (1, 2)
    assert "hits=1" in index.cache_info()
    index.book(1, 2, 4)
    assert index.free_rooms(0, 3) == (2,)  # stale result is not returned
    index.cancel(1, 2, 4)
    assert index.free_rooms(0, 3) == (1, 2)


def test_io_and_profiling_helpers() -> None:
    assert load_threaded(2) == 4000
    result, text = profile(lambda: sum(range(10)))
    assert result == 45 and "function calls" in text
    value, times = measure(lambda: 1, repeats=2)
    assert value == 1 and len(times) == 2
    assert peak_memory_mb(lambda: [0] * 10_000) > 0
