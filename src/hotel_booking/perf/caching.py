"""Caching of repeated availability queries with invalidation on every change."""

from functools import lru_cache

from hotel_booking.perf.analytics import overlaps


class AvailabilityIndex:
    def __init__(self, rooms: list[int]) -> None:
        self.rooms = rooms
        self.bookings: dict[int, list[tuple[int, int]]] = {r: [] for r in rooms}
        self._version = 0  # part of the cache key; changes invalidate old entries
        self._cached = lru_cache(maxsize=256)(self._compute)

    def _compute(self, version: int, start: int, end: int) -> tuple[int, ...]:
        return tuple(
            r
            for r in self.rooms
            if not any(overlaps(s, e, start, end) for s, e in self.bookings[r])
        )

    def free_rooms(self, start: int, end: int) -> tuple[int, ...]:
        return self._cached(self._version, start, end)

    def free_rooms_uncached(self, start: int, end: int) -> tuple[int, ...]:
        return self._compute(self._version, start, end)

    def book(self, room: int, start: int, end: int) -> None:
        self.bookings[room].append((start, end))
        self.invalidate()

    def cancel(self, room: int, start: int, end: int) -> None:
        self.bookings[room].remove((start, end))
        self.invalidate()

    def invalidate(self) -> None:
        self._version += 1
        self._cached.cache_clear()

    def cache_info(self) -> str:
        info = self._cached.cache_info()
        return f"hits={info.hits} misses={info.misses} size={info.currsize}"
