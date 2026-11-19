"""Console entry point of the hotel booking application."""

from hotel_booking.formatting import format_room, format_rooms
from hotel_booking.models import Room
from hotel_booking.services import (
    BookingError,
    add_room,
    available_rooms,
    book_room,
    cancel_booking,
    cheapest_available,
    create_room,
    current_revenue,
    potential_revenue,
)

MENU = """
1 - Show all rooms        5 - Cancel booking
2 - Show free rooms       6 - Cheapest free room
3 - Add room              7 - Revenue
4 - Book room             0 - Exit"""


def demo_rooms() -> list[Room]:
    return [
        create_room(101, "single", 1200.0),
        create_room(102, "single", 1150.0),
        create_room(201, "double", 1800.0),
        create_room(202, "double", 1950.0),
        create_room(301, "suite", 4200.0),
    ]


def handle(command: str, rooms: list[Room]) -> None:
    if command == "1":
        print(format_rooms(rooms))
    elif command == "2":
        room_type = input("Type (empty = any): ").strip() or None
        print(format_rooms(available_rooms(rooms, room_type)))
    elif command == "3":
        number = int(input("Number: "))
        room_type = input("Type (single/double/suite): ").strip()
        price = float(input("Price per night: "))
        add_room(rooms, create_room(number, room_type, price))
        print("Room added.")
    elif command == "4":
        room = book_room(rooms, int(input("Room number: ")), input("Guest: "))
        print("Booked:", format_room(room))
    elif command == "5":
        room = cancel_booking(rooms, int(input("Room number: ")))
        print("Cancelled:", format_room(room))
    elif command == "6":
        cheapest = cheapest_available(rooms)
        print(format_room(cheapest) if cheapest else "No free rooms.")
    elif command == "7":
        nights = int(input("Nights: "))
        print(f"Potential revenue: {potential_revenue(rooms, nights):.2f} UAH")
        print(f"Current revenue:   {current_revenue(rooms, nights):.2f} UAH")
    else:
        print("Unknown command.")


def main() -> None:
    rooms = demo_rooms()
    print("Hotel booking system (variant 8)")
    while True:
        print(MENU)
        command = input("Command: ").strip()
        if command == "0":
            print("Goodbye.")
            break
        try:
            handle(command, rooms)
        except (BookingError, ValueError) as error:
            print(f"Error: {error}")


if __name__ == "__main__":
    main()
