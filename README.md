# Hotel booking system

Laboratory work for the course "Professional Python", variant 8.

A console application for a small hotel. Each room has a number, a type
(single / double / suite), a price per night and a booking status.

Features:

- list of all rooms and free rooms (optionally by type);
- adding a room with validation;
- booking and cancellation;
- cheapest free room;
- potential and current revenue for N nights.

## Install

    python -m venv .venv
    .venv\Scripts\activate
    python -m pip install -e .

## Run

    python -m hotel_booking.main

## Author

Germanovych I. I., group FEP-31s

## Database (Lab 7)

    alembic upgrade head              # creates hotel.db (rooms, guests, reservations)
    python -m hotel_booking.db.main   # persistence demo
    pytest tests/integration/test_db.py -v

The database URL is read from `DATABASE_URL` (default `sqlite:///hotel.db`).
