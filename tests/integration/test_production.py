"""Lab 10: health endpoint and environment-based configuration."""

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from hotel_booking import __version__
from hotel_booking.api import app
from hotel_booking.config import Settings, get_settings

pytestmark = pytest.mark.integration


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{(tmp_path / 'h.db').as_posix()}")
    monkeypatch.setenv("APP_ENV", "test")
    get_settings.cache_clear()
    with TestClient(app) as test_client:
        yield test_client
    get_settings.cache_clear()


def test_health_reports_version_and_environment(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "version": __version__, "environment": "test"}


def test_health_returns_503_when_database_is_down(client: TestClient) -> None:
    client.app.state.engine.dispose()  # type: ignore[attr-defined]
    client.app.state.engine = type(  # type: ignore[attr-defined]
        "Broken", (), {"connect": lambda self: (_ for _ in ()).throw(OSError("db down"))}
    )()
    assert client.get("/health").status_code == 503


def test_settings_read_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("LOG_LEVEL", "WARNING")
    monkeypatch.setenv("PAYMENT_API_KEY", "test-secret-value")
    settings = Settings(_env_file=None)  # type: ignore[call-arg]
    assert settings.is_production and settings.log_level == "WARNING"
    assert "test-secret-value" not in repr(settings)  # SecretStr is masked
    assert settings.payment_api_key is not None
    assert settings.payment_api_key.get_secret_value() == "test-secret-value"


def test_invalid_environment_value_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APP_ENV", "staging-42")
    with pytest.raises(ValueError):
        Settings(_env_file=None)  # type: ignore[call-arg]
