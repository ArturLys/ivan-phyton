"""Lab 3 demo and eager vs lazy experiment."""

import time
import tracemalloc
from collections.abc import Callable
from itertools import islice
from pathlib import Path
from typing import Any

from hotel_booking.stream.analytics import count_by_type_sorted, running_revenue
from hotel_booking.stream.datagen import generate_csv
from hotel_booking.stream.filters import batches, first_n, lazy_filter, only_status, with_discount
from hotel_booking.stream.iterators import FloorRooms, hotel_room_numbers
from hotel_booking.stream.parsers import Rejected, parse_rows, validate
from hotel_booking.stream.pipeline import eager_summary, lazy_records, lazy_summary
from hotel_booking.stream.readers import clean_lines, read_lines, read_many

DATA = Path("data")


def demo(path: Path) -> None:
    floor = FloorRooms(2, 4)
    print("Iterable twice:", list(floor), list(floor))
    it = iter(floor)
    print("iter(it) is it:", iter(it) is it, "| next:", next(it), next(it))
    print("yield from:", list(islice(hotel_room_numbers(3, 3), 9)))

    rejected = Rejected()
    records = validate(parse_rows(clean_lines(read_lines(path))), rejected)
    free = only_status(records, "free")
    cheap_doubles = lazy_filter(free, room_type="double", max_price=1600)
    print("First 3 free doubles <= 1600 (islice):")
    for r in first_n(cheap_doubles, 3):
        print("  ", r)
    first_batch = next(batches(with_discount(lazy_records(path), 10), 5))
    print("Batch of 5 with -10%:", [r.price for r in first_batch])
    print("accumulate:", running_revenue(r.price for r in first_batch))
    print("groupby:", count_by_type_sorted(first_batch))
    both = sum(1 for _ in read_many([path, path]))
    print("chain of two files, lines:", both)
    checked = Rejected()
    valid = sum(1 for _ in validate(parse_rows(clean_lines(read_lines(path))), checked))
    print(f"Validation: valid={valid}, rejected={checked.count}")
    s = lazy_summary(path)
    print(f"Summary: rooms={s.rooms} booked={s.booked} by_type={s.by_type}")
    print(f"  potential revenue={s.potential_revenue:,.2f}  booked revenue={s.booked_revenue:,.2f}")
    print(f"  cheapest free: {s.cheapest_free}")


def measure(func: Callable[[], Any]) -> tuple[float, float]:
    tracemalloc.start()
    start = time.perf_counter()
    func()
    elapsed = time.perf_counter() - start
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return elapsed, peak / 2**20


def first_result_lazy(path: Path) -> None:
    next(lazy_filter(lazy_records(path), "suite", 3600))


def first_result_eager(path: Path) -> None:
    eager_summary(path, "suite", 3600)  # result available only after all stages


def experiment() -> None:
    print(
        f"\n{'records':>8} | {'eager s':>8} | {'lazy s':>7} | {'eager MB':>8} | "
        f"{'lazy MB':>7} | {'TTFR eager ms':>13} | {'TTFR lazy ms':>12}"
    )
    for n in (10_000, 100_000, 500_000):
        path = generate_csv(DATA / f"rooms_{n}.csv", n)
        assert eager_summary(path) == lazy_summary(path)
        te, me = measure(lambda: eager_summary(path))
        tl, ml = measure(lambda: lazy_summary(path))
        start = time.perf_counter()
        first_result_eager(path)
        f_e = (time.perf_counter() - start) * 1000
        start = time.perf_counter()
        first_result_lazy(path)
        f_l = (time.perf_counter() - start) * 1000
        print(
            f"{n:>8} | {te:>8.3f} | {tl:>7.3f} | {me:>8.2f} | {ml:>7.3f} | "
            f"{f_e:>13.1f} | {f_l:>12.3f}"
        )


if __name__ == "__main__":
    demo(generate_csv(DATA / "rooms_100000.csv", 100_000))
    experiment()
