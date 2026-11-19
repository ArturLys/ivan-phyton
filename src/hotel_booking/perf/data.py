"""Synthetic dataset: imported bookings of a hotel chain (day numbers 0..364)."""

import random
from dataclasses import dataclass


@dataclass(frozen=True)
class Bookings:
    room: list[int]
    start: list[int]   # check-in day
    end: list[int]     # check-out day (exclusive)
    price: list[float]  # price per night

    def __len__(self) -> int:
        return len(self.room)


def generate(n: int, per_room: int = 50, seed: int = 8) -> Bookings:
    """About `per_room` bookings for every room, stays of 1-7 nights."""
    rng = random.Random(seed)
    rooms = max(1, n // per_room)
    room, start, end, price = [], [], [], []
    base_price = [rng.choice((1150.0, 1200.0, 1800.0, 1950.0, 4200.0)) for _ in range(rooms)]
    for _ in range(n):
        r = rng.randrange(rooms)
        s = rng.randrange(0, 358)
        room.append(r)
        start.append(s)
        end.append(s + rng.randint(1, 7))
        price.append(base_price[r])
    return Bookings(room, start, end, price)
