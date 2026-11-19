"""Threads and processes for the CPU-bound conflict check; I/O-bound loading; Lock."""

import threading
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

from hotel_booking.perf.analytics import (
    DAYS,
    Report,
    conflicts_naive,
    daily_occupancy,
    group_by_room,
    total_revenue,
)
from hotel_booking.perf.data import Bookings, generate


def _conflicts_chunk(groups: list[list[tuple[int, int]]]) -> int:
    """Worker function: must be top-level to be picklable for processes."""
    return sum(conflicts_naive(g) for g in groups)


def _split(items: list[list[tuple[int, int]]], parts: int) -> list[list[list[tuple[int, int]]]]:
    return [items[i::parts] for i in range(parts)]


def report_with_executor(
    b: Bookings,
    executor_cls: type[ThreadPoolExecutor] | type[ProcessPoolExecutor],
    workers: int,
) -> Report:
    chunks = _split(list(group_by_room(b).values()), workers)
    with executor_cls(max_workers=workers) as executor:
        conflicts = sum(executor.map(_conflicts_chunk, chunks))
    occupancy = daily_occupancy(b)
    peak = max(range(DAYS), key=occupancy.__getitem__)
    return Report(conflicts, round(total_revenue(b), 2), peak, occupancy[peak])


def report_threads(b: Bookings, workers: int = 4) -> Report:
    return report_with_executor(b, ThreadPoolExecutor, workers)


def report_processes(b: Bookings, workers: int = 4) -> Report:
    return report_with_executor(b, ProcessPoolExecutor, workers)


# ---------------- I/O-bound: loading bookings from several channel managers --------
def load_source(source_id: int, latency: float = 0.15) -> int:
    time.sleep(latency)  # waiting for a remote API (simulated network latency)
    return len(generate(2_000, seed=source_id))


def load_sequential(sources: int) -> int:
    return sum(load_source(i) for i in range(sources))


def load_threaded(sources: int, workers: int = 8) -> int:
    with ThreadPoolExecutor(max_workers=workers) as executor:
        return sum(executor.map(load_source, range(sources)))


# ---------------- race condition on shared mutable state --------------------------
class NightsCounter:
    """In-memory counter of booked nights shared by several threads."""

    def __init__(self, use_lock: bool) -> None:
        self.value = 0
        self._lock = threading.Lock() if use_lock else None

    def add(self, nights: int) -> None:
        if self._lock is None:
            current = self.value  # read
            time.sleep(0)  # thread switch between read and write
            self.value = current + nights  # write -> lost update
        else:
            with self._lock:  # critical section
                current = self.value
                time.sleep(0)
                self.value = current + nights


def run_counter(use_lock: bool, threads: int = 8, updates: int = 500) -> int:
    counter = NightsCounter(use_lock)

    def worker() -> None:
        for _ in range(updates):
            counter.add(1)

    pool = [threading.Thread(target=worker) for _ in range(threads)]
    for t in pool:
        t.start()
    for t in pool:
        t.join()
    return counter.value
