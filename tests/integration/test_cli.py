"""Lab 10: production CLI reads its configuration from environment variables."""

import json
from collections.abc import Iterator
from pathlib import Path

import pytest

from hotel_booking import __version__
from hotel_booking.cli import main
from hotel_booking.config import Settings, get_settings

pytestmark = pytest.mark.integration


@pytest.fixture(autouse=True)
def env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    db = tmp_path / "cli.db"
    monkeypatch.chdir(tmp_path)  # no .env from the project directory
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db.as_posix()}")
    monkeypatch.setenv("APP_ENV", "test")
    get_settings.cache_clear()
    yield db
    get_settings.cache_clear()


def test_version(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exit_info:
        main(["--version"])
    assert exit_info.value.code == 0
    assert __version__ in capsys.readouterr().out


def test_init_db_and_list_rooms_use_database_url(
    env: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["init-db", "--demo"]) == 0
    assert env.exists()
    assert main(["init-db", "--demo"]) == 0  # idempotent: rooms are not duplicated
    capsys.readouterr()
    assert main(["rooms", "--type", "suite"]) == 0
    assert capsys.readouterr().out.split() == ["301", "suite", "4200.00", "UAH"]
    assert main(["rooms", "--max-price", "100"]) == 0
    assert "No rooms." in capsys.readouterr().out


def test_config_masks_secret(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("PAYMENT_API_KEY", "real-secret")
    monkeypatch.setenv("LOG_LEVEL", "WARNING")
    assert main(["config"]) == 0
    out = capsys.readouterr().out
    data = json.loads(out)
    assert "real-secret" not in out
    assert data["payment_api_key"] == "***"
    assert data["app_env"] == "test" and data["log_level"] == "WARNING"


def test_environment_alias_and_reload(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("APP_ENV")
    monkeypatch.setenv("ENVIRONMENT", "production")
    settings = Settings(_env_file=None)  # type: ignore[call-arg]
    assert settings.is_production and not settings.reload
    monkeypatch.setenv("ENVIRONMENT", "development")
    assert Settings(_env_file=None).reload  # type: ignore[call-arg]
