"""Generic in-memory repository."""

from collections.abc import Iterator
from typing import Generic, TypeVar

from hotel_booking.domain.protocols import HasId

T = TypeVar("T", bound=HasId)


class InMemoryRepository(Generic[T]):
    """One implementation for rooms, guests and bookings: Repository[T]."""

    def __init__(self) -> None:
        self._items: dict[int | str, T] = {}

    def add(self, item: T) -> T:
        if item.id in self._items:
            raise KeyError(f"Duplicate id: {item.id}")
        self._items[item.id] = item
        return item

    def get(self, item_id: int | str) -> T | None:
        return self._items.get(item_id)

    def list(self) -> list[T]:
        return list(self._items.values())

    def remove(self, item_id: int | str) -> None:
        del self._items[item_id]

    def __len__(self) -> int:
        return len(self._items)

    def __iter__(self) -> Iterator[T]:
        return iter(self._items.values())
