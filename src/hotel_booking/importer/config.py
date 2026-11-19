"""Loading and validation of config.yaml."""

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from hotel_booking.importer.exceptions import ConfigurationError


@dataclass(frozen=True)
class ValidationConfig:
    room_types: frozenset[str]
    statuses: frozenset[str]
    min_price: float
    max_room_number: int


@dataclass(frozen=True)
class AppConfig:
    input_path: Path
    output_path: Path
    errors_path: Path
    skip_invalid: bool
    validation: ValidationConfig
    log_level: str
    log_file: Path


def _section(data: dict[str, Any], key: str) -> dict[str, Any]:
    try:
        value = data[key]
    except KeyError as error:
        raise ConfigurationError(f"Missing section '{key}' in configuration") from error
    if not isinstance(value, dict):
        raise ConfigurationError(f"Section '{key}' must be a mapping")
    return value


def config_path_from_env() -> Path:
    """HOTEL_CONFIG environment variable overrides the default config.yaml."""
    return Path(os.environ.get("HOTEL_CONFIG", "config.yaml"))


def load_config(path: Path) -> AppConfig:
    try:
        with path.open(encoding="utf-8") as file:
            data = yaml.safe_load(file)
    except FileNotFoundError as error:
        raise ConfigurationError(f"Configuration file not found: {path}") from error
    except yaml.YAMLError as error:
        raise ConfigurationError(f"Invalid YAML in {path}: {error}") from error
    if not isinstance(data, dict):
        raise ConfigurationError("Configuration root must be a mapping")

    try:
        inp, out = _section(data, "input"), _section(data, "output")
        val, proc = _section(data, "validation"), _section(data, "processing")
        log = data.get("logging", {})
        validation = ValidationConfig(
            room_types=frozenset(val["room_types"]),
            statuses=frozenset(val["statuses"]),
            min_price=float(val["min_price"]),
            max_room_number=int(val["max_room_number"]),
        )
        config = AppConfig(
            input_path=Path(inp["path"]),
            output_path=Path(out["path"]),
            errors_path=Path(out["errors_path"]),
            skip_invalid=bool(proc["skip_invalid"]),
            validation=validation,
            log_level=str(log.get("level", "INFO")).upper(),
            log_file=Path(log.get("file", "logs/import.log")),
        )
    except KeyError as error:
        raise ConfigurationError(f"Missing key {error} in configuration") from error
    except (TypeError, ValueError) as error:
        raise ConfigurationError(f"Wrong value type in configuration: {error}") from error

    if config.validation.min_price < 0:
        raise ConfigurationError("validation.min_price must be >= 0")
    if config.validation.max_room_number <= 0:
        raise ConfigurationError("validation.max_room_number must be positive")
    if not config.validation.statuses <= {"free", "booked"}:
        raise ConfigurationError("Allowed statuses are only 'free' and 'booked'")
    if config.log_level not in {"DEBUG", "INFO", "WARNING", "ERROR"}:
        raise ConfigurationError(f"Unknown log level {config.log_level}")
    return config
