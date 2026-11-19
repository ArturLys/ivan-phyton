"""Business logic: searching, booking and revenue calculation."""

from hotel_booking.models import ROOM_TYPES, STATUS_BOOKED, STATUS_FREE, Room


class BookingError(Exception):
    """Raised when a booking operation cannot be performed."""


def create_room(number: int, room_type: str, price: float) -> Room:
    """Validate input values and create a free room."""
    if number <= 0:
        raise BookingError("Room number must be positive")
    if room_type not in ROOM_TYPES:
        raise BookingError(f"Unknown room type: {room_type}")
    if price <= 0:
        raise BookingError("Price must be greater than zero")
    return Room(number, room_type, price)


def add_room(rooms: list[Room], room: Room) -> None:
    if find_room(rooms, room.number) is not None:
        raise BookingError(f"Room {room.number} already exists")
    rooms.append(room)


def find_room(rooms: list[Room], number: int) -> Room | None:
    for room in rooms:
        if room.number == number:
            return room
    return None


def available_rooms(rooms: list[Room], room_type: str | None = None) -> list[Room]:
    """Return free rooms, optionally of a given type, sorted by number."""
    result = [
        room
        for room in rooms
        if room.is_free and (room_type is None or room.room_type == room_type)
    ]
    return sorted(result, key=lambda room: room.number)


def book_room(rooms: list[Room], number: int, guest: str) -> Room:
    room = find_room(rooms, number)
    if room is None:
        raise BookingError(f"Room {number} not found")
    if not room.is_free:
        raise BookingError(f"Room {number} is already booked")
    if not guest.strip():
        raise BookingError("Guest name must not be empty")
    room.status = STATUS_BOOKED
    room.guest = guest.strip()
    return room


def cancel_booking(rooms: list[Room], number: int) -> Room:
    room = find_room(rooms, number)
    if room is None:
        raise BookingError(f"Room {number} not found")
    if room.is_free:
        raise BookingError(f"Room {number} is not booked")
    room.status = STATUS_FREE
    room.guest = None
    return room


def cheapest_available(rooms: list[Room]) -> Room | None:
    free = available_rooms(rooms)
    return min(free, key=lambda room: room.price) if free else None


def potential_revenue(rooms: list[Room], nights: int = 1) -> float:
    """Revenue if every room of the hotel is booked for `nights` nights."""
    if nights <= 0:
        raise BookingError("Number of nights must be positive")
    return sum(room.price for room in rooms) * nights


def current_revenue(rooms: list[Room], nights: int = 1) -> float:
    """Revenue from rooms that are booked now."""
    return sum(room.price for room in rooms if not room.is_free) * nights


def price_category(price: float) -> str:
    """Category of a room by its price per night."""
    if price >= 3000:
        return "premium"
    if price >= 1500:
        return "standard"
    return "budget"
