"""Engine and Session factory."""

from typing import Any

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from hotel_booking.config import Settings

DEFAULT_URL = "sqlite:///hotel.db"


class Base(DeclarativeBase):
    pass


def database_url() -> str:
    """DATABASE_URL from the environment or .env (via Settings)."""
    return Settings().database_url


def make_engine(url: str | None = None, echo: bool = False) -> Engine:
    engine = create_engine(url or database_url(), echo=echo)
    if engine.dialect.name == "sqlite":

        @event.listens_for(engine, "connect")
        def _enable_foreign_keys(dbapi_connection: Any, _record: Any) -> None:
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys = ON")  # SQLite checks FK only when enabled
            cursor.close()

    return engine


def make_session_factory(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(bind=engine, expire_on_commit=False)
