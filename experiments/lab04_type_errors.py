"""Lab 4: three intentional type errors for mypy (see report)."""

from hotel_booking.domain.models import Guest, Room, StandardRoom
from hotel_booking.domain.repositories import InMemoryRepository
from hotel_booking.domain.value_objects import Money

# Error 1: str assigned to int
room_number: int = "101"


# Error 2: wrong return type
def total_nights() -> int:
    return "3"


# Error 3: Guest added to a repository of rooms
repository: InMemoryRepository[Room] = InMemoryRepository()
repository.add(StandardRoom(101, Money.of(1200)))
repository.add(Guest("Olena", "olena@example.com"))
