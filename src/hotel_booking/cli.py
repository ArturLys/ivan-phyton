"""Production command line: ``hotel-booking <command>``.

All commands read their configuration (DATABASE_URL, APP_ENV, LOG_LEVEL, HOST, PORT)
from the environment or ``.env`` through :class:`hotel_booking.config.Settings`.
"""

import argparse
import json
import logging
from collections.abc import Sequence

from hotel_booking import __version__
from hotel_booking.config import Settings, get_settings
from hotel_booking.db.database import Base, make_engine, make_session_factory
from hotel_booking.db.service import HotelDbService
from hotel_booking.logging_setup import configure_logging

logger = logging.getLogger("hotel_booking.cli")

DEMO_ROOMS = [
    (101, "single", 1200.0),
    (102, "single", 1150.0),
    (201, "double", 1800.0),
    (202, "double", 1950.0),
    (301, "suite", 4200.0),
]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="hotel-booking", description="Hotel booking system (variant 8)."
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("config", help="show the effective configuration (secrets masked)")
    init_db = commands.add_parser("init-db", help="create the database schema")
    init_db.add_argument("--demo", action="store_true", help="also add demo rooms")
    rooms = commands.add_parser("rooms", help="list rooms stored in the database")
    rooms.add_argument("--type", dest="room_type", choices=["single", "double", "suite"])
    rooms.add_argument("--max-price", type=float)
    commands.add_parser("serve", help="run the REST API (uvicorn)")
    commands.add_parser("menu", help="interactive console menu from Lab 1")
    return parser


def show_config(settings: Settings) -> dict[str, object]:
    """Effective settings as JSON-friendly data; the secret is never revealed."""
    data: dict[str, object] = settings.model_dump(exclude={"payment_api_key"})
    data["payment_api_key"] = "***" if settings.payment_api_key else None
    return data


def init_db(settings: Settings, demo: bool) -> int:
    engine = make_engine(settings.database_url)
    Base.metadata.create_all(engine)
    added = 0
    if demo:
        service = HotelDbService(make_session_factory(engine))
        existing = {room.number for room in service.list_rooms()}
        for number, room_type, price in DEMO_ROOMS:
            if number not in existing:
                service.add_room(number, room_type, price)
                added += 1
    engine.dispose()
    logger.info("Database ready (%d demo rooms added)", added)
    return added


def list_rooms(settings: Settings, room_type: str | None, max_price: float | None) -> list[str]:
    engine = make_engine(settings.database_url)
    try:
        service = HotelDbService(make_session_factory(engine))
        rooms = service.list_rooms(room_type, max_price)
    finally:
        engine.dispose()
    return [f"{r.number:>5}  {r.room_type:<7} {r.price:>9.2f} UAH" for r in rooms]


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    settings = get_settings()
    configure_logging(settings.log_level)
    logger.debug("Command %s, env=%s", args.command, settings.app_env)

    if args.command == "config":
        print(json.dumps(show_config(settings), indent=2))
    elif args.command == "init-db":
        init_db(settings, args.demo)
    elif args.command == "rooms":
        lines = list_rooms(settings, args.room_type, args.max_price)
        print("\n".join(lines) if lines else "No rooms.")
    elif args.command == "serve":  # pragma: no cover - starts a blocking server
        from hotel_booking.api import run

        run()
    elif args.command == "menu":  # pragma: no cover - interactive
        from hotel_booking.main import main as menu

        menu()
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
