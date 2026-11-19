"""Console output helpers (separated from business logic)."""

from hotel_booking.models import Room


def format_room(room: Room) -> str:
    guest = room.guest or "-"
    return (
        f"{room.number:>5} | {room.room_type:<7} | {room.price:>8.2f} | "
        f"{room.status:<6} | {guest}"
    )


def format_rooms(rooms: list[Room]) -> str:
    if not rooms:
        return "No rooms."
    header = "  No. | Type    |    Price | Status | Guest"
    lines = [header, "-" * len(header)]
    lines.extend(format_room(room) for room in rooms)
    return "\n".join(lines)
