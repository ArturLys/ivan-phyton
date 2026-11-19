from collections.abc import Callable
from pathlib import Path

import pytest

from hotel_booking.importer.config import ValidationConfig, config_path_from_env, load_config
from hotel_booking.importer.exceptions import ConfigurationError, RecordValidationError
from hotel_booking.importer.validators import RoomDTO, validate_row

RULES = ValidationConfig(
    frozenset({"single", "double", "suite"}), frozenset({"free", "booked"}), 0.0, 9999
)
GOOD = {
    "room_number": "101",
    "room_type": "Single",
    "price": "1200.5",
    "status": "free",
    "client": "",
}


def test_valid_row_is_normalised() -> None:
    assert validate_row(2, GOOD, RULES) == RoomDTO(101, "single", 1200.5, "free", None)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("room_number", "x1"),
        ("room_number", "0"),
        ("room_number", "10000"),
        ("room_type", "villa"),
        ("price", "abc"),
        ("price", "-0.01"),
        ("status", "reserved"),
    ],
)
def test_invalid_field_raises_record_validation_error(field: str, value: str) -> None:
    with pytest.raises(RecordValidationError) as exc_info:
        validate_row(7, {**GOOD, field: value}, RULES)
    assert exc_info.value.field == field and exc_info.value.line == 7


def test_booked_room_without_client_is_invalid() -> None:
    with pytest.raises(RecordValidationError, match="needs a client"):
        validate_row(3, {**GOOD, "status": "booked"}, RULES)


def test_validation_error_keeps_original_cause() -> None:
    with pytest.raises(RecordValidationError) as exc_info:
        validate_row(3, {**GOOD, "price": "wrong"}, RULES)
    assert isinstance(exc_info.value.__cause__, ValueError)


def test_config_allowed_statuses_from_yaml(make_config: Callable[..., Path]) -> None:
    config = load_config(make_config("", statuses="free"))
    assert config.validation.statuses == {"free"} and config.skip_invalid is True


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        ("min_price: 0", "min_price: -1", "min_price"),
        ("statuses: [free, booked]", "statuses: [free, lost]", "Allowed statuses"),
        ("max_room_number: 9999", "max_room_number: many", "Wrong value"),
        ("level: INFO", "level: LOUD", "log level"),
    ],
)
def test_invalid_configuration_values(
    make_config: Callable[..., Path], old: str, new: str, message: str
) -> None:
    cfg = make_config("")
    cfg.write_text(cfg.read_text(encoding="utf-8").replace(old, new), encoding="utf-8")
    with pytest.raises(ConfigurationError, match=message):
        load_config(cfg)


def test_missing_and_malformed_config(tmp_path: Path) -> None:
    with pytest.raises(ConfigurationError, match="not found"):
        load_config(tmp_path / "absent.yaml")
    bad = tmp_path / "bad.yaml"
    bad.write_text("input: [unclosed", encoding="utf-8")
    with pytest.raises(ConfigurationError, match="Invalid YAML"):
        load_config(bad)
    bad.write_text("- just a list", encoding="utf-8")
    with pytest.raises(ConfigurationError, match="mapping"):
        load_config(bad)
    bad.write_text("input: 5\noutput: {}\nvalidation: {}\nprocessing: {}", encoding="utf-8")
    with pytest.raises(ConfigurationError, match="must be a mapping"):
        load_config(bad)
    bad.write_text("input: {}\noutput: {}\nvalidation: {}\nprocessing: {}", encoding="utf-8")
    with pytest.raises(ConfigurationError, match="Missing key"):
        load_config(bad)


def test_config_path_from_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("HOTEL_CONFIG", "prod/config.yaml")
    assert config_path_from_env() == Path("prod/config.yaml")
    monkeypatch.delenv("HOTEL_CONFIG")
    assert config_path_from_env() == Path("config.yaml")
