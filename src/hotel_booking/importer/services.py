"""Import service: streaming read -> validate -> export (+ statistics)."""

import logging
import time
from collections import Counter
from collections.abc import Iterator
from dataclasses import dataclass, field
from types import TracebackType
from typing import Any, Literal

from hotel_booking.importer.config import AppConfig
from hotel_booking.importer.exceptions import RecordValidationError
from hotel_booking.importer.exporters import export_json
from hotel_booking.importer.readers import stream_rows
from hotel_booking.importer.validators import validate_row

logger = logging.getLogger(__name__)


@dataclass
class ImportStats:
    total: int = 0
    valid: int = 0
    invalid: int = 0
    by_status: Counter[str] = field(default_factory=Counter)
    errors: list[dict[str, Any]] = field(default_factory=list)


class ImportSession:
    """Own context manager: measures duration and logs the result of the session."""

    def __init__(self, name: str) -> None:
        self.name = name
        self.stats = ImportStats()
        self._start = 0.0

    def __enter__(self) -> "ImportSession":
        self._start = time.perf_counter()
        logger.info("Session '%s' started", self.name)
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> Literal[False]:
        elapsed = time.perf_counter() - self._start
        if exc is None:
            logger.info(
                "Session '%s' finished in %.3f s: total=%d valid=%d invalid=%d",
                self.name,
                elapsed,
                self.stats.total,
                self.stats.valid,
                self.stats.invalid,
            )
        else:
            logger.error("Session '%s' aborted after %.3f s: %s", self.name, elapsed, exc)
        return False  # do not suppress exceptions


def valid_records(config: AppConfig, stats: ImportStats) -> Iterator[dict[str, Any]]:
    for line, row in stream_rows(config.input_path):
        stats.total += 1
        try:
            dto = validate_row(line, row, config.validation)
        except RecordValidationError as error:
            stats.invalid += 1
            stats.errors.append({"line": error.line, "field": error.field, "reason": error.reason})
            logger.warning("Invalid record: %s", error)
            if not config.skip_invalid:
                raise  # strict mode: the first error stops processing
            continue
        stats.valid += 1
        stats.by_status[dto.status] += 1
        yield dto.to_json()


def run_import(config: AppConfig) -> ImportStats:
    mode = "tolerant" if config.skip_invalid else "strict"
    with ImportSession(f"{config.input_path.name} ({mode})") as session:
        export_json(config.output_path, valid_records(config, session.stats))
        export_json(config.errors_path, session.stats.errors)
    return session.stats
