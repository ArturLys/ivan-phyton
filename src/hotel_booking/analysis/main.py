"""Demo of Lab 2 + benchmark list search vs dict search."""

import copy
import random
import timeit

from hotel_booking.analysis import analytics as an
from hotel_booking.analysis import processors as pr
from hotel_booking.analysis.data import ROOM_TYPES, booking_requests, rooms
from hotel_booking.analysis.decorators import make_price_filter


def demo() -> None:
    data = copy.deepcopy(rooms)
    index = pr.build_index(data)
    print("Room 202 via dict index:", index[202])
    print("Free rooms:", [r["number"] for r in pr.free_rooms(data)])
    print(
        "Free doubles (**kwargs):",
        [r["number"] for r in pr.filter_rooms(data, type="double", status="free")],
    )
    affordable = make_price_filter(1800)
    print("Price <= 1800 (closure):", [r["number"] for r in filter(affordable, data)])
    print("Sorted by price:", [(r["number"], r["price"]) for r in pr.sort_by_price(data)])
    print("Grouped by type:", pr.group_by_type(data))
    print("Average price by type:", an.average_price_by_type(data))
    print("Statuses (Counter):", dict(an.status_counter(data)))
    print("Unique guests (set):", sorted(an.unique_guests(data)))
    print("total_price(*args):", an.total_price(1200, 1800, 4200))
    print("Potential revenue, 7 nights:", an.potential_revenue(data, nights=7))
    cheapest = an.cheapest_free(data)
    print("Cheapest free room:", cheapest["number"] if cheapest else None)
    print("Room types (tuple):", ROOM_TYPES)
    print("Requests queue (deque):", pr.process_requests(data, booking_requests))


def benchmark() -> None:
    print(f"\n{'records':>8} | {'list search, us':>15} | {'dict search, us':>15} | ratio")
    for size in (1_000, 10_000, 100_000):
        data = [
            {"number": n, "price": 1000.0, "type": "single", "status": "free"}
            for n in range(1, size + 1)
        ]
        index = pr.build_index(data)
        targets = [random.randint(1, size) for _ in range(200)]
        t_list = (
            timeit.timeit(lambda: [pr.find_room_linear(data, t) for t in targets], number=5)
            / (5 * len(targets))
            * 1e6
        )
        t_dict = (
            timeit.timeit(lambda: [index.get(t) for t in targets], number=5)
            / (5 * len(targets))
            * 1e6
        )
        print(f"{size:>8} | {t_list:>15.2f} | {t_dict:>15.3f} | {t_list / t_dict:>6.0f}x")


if __name__ == "__main__":
    random.seed(8)
    demo()
    benchmark()
