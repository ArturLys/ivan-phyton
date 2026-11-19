"""JSON export with atomic write."""

import json
import logging
import os
from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import IO, Any

from hotel_booking.importer.exceptions import ExportError

logger = logging.getLogger(__name__)


@contextmanager
def atomic_write(path: Path) -> Iterator[IO[str]]:
    """Write to <name>.tmp and replace the target only after success."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    try:
        with tmp.open("w", encoding="utf-8") as file:
            yield file
            file.flush()
            os.fsync(file.fileno())
        os.replace(tmp, path)  # atomic on the same file system
    except BaseException:
        tmp.unlink(missing_ok=True)
        logger.error("Export to %s failed, temporary file removed", path)
        raise


def export_json(path: Path, items: Iterable[dict[str, Any]]) -> int:
    count = 0
    try:
        with atomic_write(path) as file:
            file.write("[\n")
            for item in items:
                file.write(
                    ("" if count == 0 else ",\n") + "  " + json.dumps(item, ensure_ascii=False)
                )
                count += 1
            file.write("\n]\n")
    except OSError as error:
        raise ExportError(f"Cannot write {path}: {error}") from error
    logger.info("Exported %d records to %s", count, path)
    return count
