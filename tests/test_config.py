
import pytest

from event_processor.config import AppConfig


def test_default_configuration():
    config = AppConfig()

    assert config.max_line_bytes == 64 * 1024
    assert config.max_active_sessions == 10_000
    assert config.max_memory_mb == 256.0
    assert config.allowed_lateness_seconds == 120


def test_rejects_zero_active_sessions():
    with pytest.raises(ValueError):
        AppConfig(max_active_sessions=0)


def test_rejects_negative_memory_budget():
    with pytest.raises(ValueError):
        AppConfig(max_memory_mb=-10)


def test_rejects_zero_line_size():
    with pytest.raises(ValueError):
        AppConfig(max_line_bytes=0)


def test_rejects_negative_allowed_lateness():
    with pytest.raises(ValueError):
        AppConfig(allowed_lateness_seconds=-1)


def test_rejects_invalid_warning_threshold():
    with pytest.raises(ValueError):
        AppConfig(memory_warning_threshold=1.0)


def test_rejects_non_integer_limits():
    with pytest.raises(ValueError):
        AppConfig(max_active_sessions=1.5)


def test_from_env_uses_defaults(monkeypatch):
    monkeypatch.delenv("MAX_ACTIVE_SESSIONS", raising=False)
    monkeypatch.delenv("MAX_MEMORY_MB", raising=False)

    config = AppConfig.from_env()

    assert config.max_active_sessions == 10_000
    assert config.max_memory_mb == 256.0


def test_from_env_loads_custom_values(monkeypatch):
    monkeypatch.setenv("MAX_ACTIVE_SESSIONS", "500")
    monkeypatch.setenv("MAX_MEMORY_MB", "128")
    monkeypatch.setenv("INACTIVITY_TIMEOUT_SECONDS", "600")

    config = AppConfig.from_env()

    assert config.max_active_sessions == 500
    assert config.max_memory_mb == 128.0
    assert config.inactivity_timeout_seconds == 600


def test_from_env_rejects_invalid_integer(monkeypatch):
    monkeypatch.setenv("MAX_ACTIVE_SESSIONS", "many")

    with pytest.raises(ValueError, match="MAX_ACTIVE_SESSIONS"):
        AppConfig.from_env()


def test_from_env_rejects_invalid_configuration(monkeypatch):
    monkeypatch.setenv("MAX_ACTIVE_SESSIONS", "0")

    with pytest.raises(ValueError):
        AppConfig.from_env()
