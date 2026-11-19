"""Lab 4: the same code after corrections."""

from hotel_booking.domain.models import Guest, Room, StandardRoom
from hotel_booking.domain.repositories import InMemoryRepository
from hotel_booking.domain.value_objects import Money

room_number: int = 101


def total_nights() -> int:
    return 3


repository: InMemoryRepository[Room] = InMemoryRepository()
repository.add(StandardRoom(101, Money.of(1200)))
guests: InMemoryRepository[Guest] = InMemoryRepository()
guests.add(Guest("Olena", "olena@example.com"))
