"""Baseline (pure Python) and optimised implementations of the booking report."""

from bisect import bisect_left
from collections import defaultdict
from dataclasses import dataclass

import numpy as np

from hotel_booking.perf.data import Bookings

DAYS = 366


@dataclass(frozen=True)
class Report:
    conflicts: int  # pairs of bookings of the same room with overlapping dates
    revenue: float  # sum of price * nights
    peak_day: int  # day with the highest occupancy
    peak_occupancy: int


def overlaps(a_start: int, a_end: int, b_start: int, b_end: int) -> bool:
    return a_start < b_end and b_start < a_end


def group_by_room(b: Bookings) -> dict[int, list[tuple[int, int]]]:
    groups: defaultdict[int, list[tuple[int, int]]] = defaultdict(list)
    for r, s, e in zip(b.room, b.start, b.end, strict=True):
        groups[r].append((s, e))
    return groups


# ---------------- baseline -------------------------------------------------
def conflicts_naive(intervals: list[tuple[int, int]]) -> int:
    """O(k^2): every pair of bookings of one room is compared."""
    count = 0
    for i in range(len(intervals)):
        a_start, a_end = intervals[i]
        for j in range(i + 1, len(intervals)):
            b_start, b_end = intervals[j]
            if overlaps(a_start, a_end, b_start, b_end):
                count += 1
    return count


def count_conflicts(b: Bookings) -> int:
    return sum(conflicts_naive(group) for group in group_by_room(b).values())


def daily_occupancy(b: Bookings) -> list[int]:
    occupancy = [0] * DAYS
    for s, e in zip(b.start, b.end, strict=True):
        for day in range(s, e):
            occupancy[day] += 1
    return occupancy


def total_revenue(b: Bookings) -> float:
    return sum(p * (e - s) for p, s, e in zip(b.price, b.start, b.end, strict=True))


def report_baseline(b: Bookings) -> Report:
    occupancy = daily_occupancy(b)
    peak = max(range(DAYS), key=occupancy.__getitem__)
    return Report(count_conflicts(b), round(total_revenue(b), 2), peak, occupancy[peak])


# ---------------- algorithmic optimisation (still pure Python) ---------------
def conflicts_sweep(intervals: list[tuple[int, int]]) -> int:
    """O(k log k): after sorting by start, j overlaps i iff start_j < end_i."""
    intervals = sorted(intervals)
    starts = [s for s, _ in intervals]
    return sum(bisect_left(starts, e, i + 1) - (i + 1) for i, (_, e) in enumerate(intervals))


# ---------------- NumPy vectorisation ---------------------------------------
def report_numpy(b: Bookings) -> Report:
    room = np.asarray(b.room, dtype=np.int64)
    start = np.asarray(b.start, dtype=np.int64)
    end = np.asarray(b.end, dtype=np.int64)
    price = np.asarray(b.price, dtype=np.float64)
    # conflicts: sort by (room, start); compare composite keys room*K + day
    order = np.lexsort((start, room))
    key_start = room[order] * 1000 + start[order]
    key_end = room[order] * 1000 + end[order]
    position = np.arange(len(order))
    conflicts = int((np.searchsorted(key_start, key_end, side="left") - position - 1).sum())
    # occupancy: difference array + cumulative sum instead of a loop over days
    diff = np.zeros(DAYS + 1, dtype=np.int64)
    np.add.at(diff, start, 1)
    np.add.at(diff, end, -1)
    occupancy = np.cumsum(diff)[:DAYS]
    peak = int(np.argmax(occupancy))
    revenue = round(float((price * (end - start)).sum()), 2)
    return Report(conflicts, revenue, peak, int(occupancy[peak]))
