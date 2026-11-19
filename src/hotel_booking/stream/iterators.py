"""Own iterable and iterator: room numbers of one floor."""

from collections.abc import Iterator


class FloorRooms:
    """Iterable: can be iterated many times, every time a new iterator."""

    def __init__(self, floor: int, rooms_per_floor: int) -> None:
        self.floor = floor
        self.rooms_per_floor = rooms_per_floor

    def __iter__(self) -> "FloorRoomsIterator":
        return FloorRoomsIterator(self.floor, self.rooms_per_floor)


class FloorRoomsIterator:
    """Iterator: keeps state (current position) and is exhausted once."""

    def __init__(self, floor: int, rooms_per_floor: int) -> None:
        self._next_number = floor * 100 + 1
        self._last_number = floor * 100 + rooms_per_floor

    def __iter__(self) -> "FloorRoomsIterator":
        return self

    def __next__(self) -> int:
        if self._next_number > self._last_number:
            raise StopIteration
        number = self._next_number
        self._next_number += 1
        return number


def hotel_room_numbers(floors: int, rooms_per_floor: int) -> Iterator[int]:
    """Generator with yield from: delegates to the iterator of every floor."""
    for floor in range(1, floors + 1):
        yield from FloorRooms(floor, rooms_per_floor)
