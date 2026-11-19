"""Streaming and eager CSV readers."""

import csv
from collections.abc import Iterator
from pathlib import Path

from hotel_booking.importer.exceptions import DataSourceError

FIELDS = ["room_number", "room_type", "price", "status", "client"]


def stream_rows(path: Path) -> Iterator[tuple[int, dict[str, str]]]:
    """Yield (line number, row) one by one; memory does not depend on file size."""
    try:
        with path.open(encoding="utf-8", newline="") as file:
            reader = csv.DictReader(file)
            if reader.fieldnames != FIELDS:
                raise DataSourceError(f"Unexpected CSV header: {reader.fieldnames}")
            for row in reader:
                yield reader.line_num, row
    except FileNotFoundError as error:
        raise DataSourceError(f"Input file not found: {path}") from error
    except UnicodeDecodeError as error:
        raise DataSourceError(f"{path} is not valid UTF-8") from error


def eager_rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))
