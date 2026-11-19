"""CLI: python -m hotel_booking.importer.main [--config config.yaml] [--strict]."""

import argparse
import dataclasses
import logging
import sys
from pathlib import Path

from hotel_booking.importer.config import config_path_from_env, load_config
from hotel_booking.importer.exceptions import (
    ConfigurationError,
    DataSourceError,
    ExportError,
    RecordValidationError,
)
from hotel_booking.importer.logging_config import setup_logging
from hotel_booking.importer.services import run_import

logger = logging.getLogger("hotel_booking.importer")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Import hotel rooms from CSV to JSON")
    parser.add_argument("--config", type=Path, default=config_path_from_env())
    parser.add_argument("--strict", action="store_true", help="stop on the first invalid record")
    args = parser.parse_args(argv)
    try:
        config = load_config(args.config)
    except ConfigurationError as error:
        print(f"CONFIG ERROR: {error}", file=sys.stderr)
        return 2
    if args.strict:
        config = dataclasses.replace(config, skip_invalid=False)
    setup_logging(config.log_level, config.log_file)
    try:
        stats = run_import(config)
    except RecordValidationError as error:
        logger.error("Strict mode: import stopped (%s); cause: %r", error, error.__cause__)
        return 1
    except (DataSourceError, ExportError) as error:
        logger.critical("Import failed: %s", error)
        return 3
    print(f"Mode: {'tolerant' if config.skip_invalid else 'strict'}")
    print(f"Total: {stats.total}  valid: {stats.valid}  invalid: {stats.invalid}")
    print(f"By status: {dict(stats.by_status)}")
    print(f"Output: {config.output_path}  errors: {config.errors_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
