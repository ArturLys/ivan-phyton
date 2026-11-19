"""Validation of one CSV record -> RoomDTO."""

from dataclasses import asdict, dataclass
from typing import Any

from hotel_booking.importer.config import ValidationConfig
from hotel_booking.importer.exceptions import RecordValidationError


@dataclass(frozen=True, slots=True)
class RoomDTO:
    room_number: int
    room_type: str
    price: float
    status: str
    client: str | None

    def to_json(self) -> dict[str, Any]:
        return asdict(self)


def validate_row(line: int, row: dict[str, str], rules: ValidationConfig) -> RoomDTO:
    raw_number = (row.get("room_number") or "").strip()
    try:
        number = int(raw_number)
    except ValueError as error:
        raise RecordValidationError(line, "room_number", raw_number, "not an integer") from error
    if not 0 < number <= rules.max_room_number:
        raise RecordValidationError(line, "room_number", number, "out of range")

    room_type = (row.get("room_type") or "").strip().lower()
    if room_type not in rules.room_types:
        raise RecordValidationError(line, "room_type", room_type, "type is not allowed")

    raw_price = (row.get("price") or "").strip()
    try:
        price = float(raw_price)
    except ValueError as error:
        raise RecordValidationError(line, "price", raw_price, "not a number") from error
    if price < rules.min_price:
        raise RecordValidationError(line, "price", price, f"must be >= {rules.min_price}")

    status = (row.get("status") or "").strip().lower()
    if status not in rules.statuses:
        raise RecordValidationError(line, "status", status, "status is not allowed")

    client = (row.get("client") or "").strip() or None
    if status == "booked" and client is None:
        raise RecordValidationError(line, "client", client, "booked room needs a client")
    return RoomDTO(number, room_type, price, status, client)
