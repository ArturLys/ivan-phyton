"""Production logging: one line per event, level from LOG_LEVEL."""

import logging
import sys

FORMAT = "%(asctime)s | %(levelname)-7s | %(name)s | %(message)s"


def configure_logging(level: str) -> None:
    handler = logging.StreamHandler(sys.stdout)  # containers collect stdout
    handler.setFormatter(logging.Formatter(FORMAT))
    root = logging.getLogger()
    root.handlers[:] = [handler]
    root.setLevel(level)
