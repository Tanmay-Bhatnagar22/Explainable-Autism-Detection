"""Focused tests for backend application configuration."""

from pathlib import Path

import pytest
from pydantic import ValidationError

from backend.config import BACKEND_DIR, ENV_FILE, Settings, get_settings


def test_settings_defaults(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Default configuration uses mock mode, loopback host, and security-aligned limits."""
    for key in (
        "APP_NAME",
        "APP_VERSION",
        "APP_ENV",
        "DEBUG",
        "HOST",
        "PORT",
        "MODEL_MODE",
        "MODEL_API_URL",
        "MODEL_API_KEY",
        "MODEL_API_TIMEOUT",
        "CORS_ORIGINS",
        "MAX_IMAGE_SIZE_MB",
        "MAX_VIDEO_SIZE_MB",
        "MAX_VIDEO_DURATION_SECONDS",
        "LOG_LEVEL",
    ):
        monkeypatch.delenv(key, raising=False)

    monkeypatch.chdir(tmp_path)
    settings = Settings(_env_file=None)

    assert settings.model_mode == "mock"
    assert settings.host == "127.0.0.1"
    assert settings.port == 8000
    assert settings.cors_origins == ["http://localhost:5173", "http://127.0.0.1:5173"]
    assert settings.max_image_size_mb == 5
    assert settings.max_video_size_mb == 25
    assert settings.max_video_duration_seconds == 30
    assert settings.max_image_bytes == 5 * 1024 * 1024
    assert settings.max_video_bytes == 25 * 1024 * 1024
    assert settings.model_api_url is None
    assert settings.model_api_key is None


def test_env_file_path_is_resolved_from_backend_dir() -> None:
    """ENV_FILE always points to backend/.env regardless of current working directory."""
    assert ENV_FILE == BACKEND_DIR / ".env"
    assert ENV_FILE.is_absolute()


@pytest.mark.parametrize("mode", ["live", "LIVE", "unknown", ""])
def test_invalid_or_live_model_mode_fails_closed(mode: str) -> None:
    """Live mode and unknown modes are rejected."""
    with pytest.raises(ValidationError):
        Settings(_env_file=None, model_mode=mode)  # type: ignore[arg-type]


@pytest.mark.parametrize("host", ["0.0.0.0", "192.168.1.10", "example.com"])
def test_non_loopback_host_rejected(host: str) -> None:
    """Non-loopback bind hosts are rejected."""
    with pytest.raises(ValidationError):
        Settings(_env_file=None, host=host)


@pytest.mark.parametrize(
    "origins",
    [
        "*",
        "http://localhost:5173,*",
        "https://example.com",
        "http://localhost:5173/app",
        "ftp://localhost:5173",
        "",
    ],
)
def test_invalid_cors_origins_rejected(origins: str) -> None:
    """Wildcard, remote, path-bearing, or empty CORS origins are rejected."""
    with pytest.raises(ValidationError):
        Settings(_env_file=None, cors_origins=origins)  # type: ignore[arg-type]


def test_cors_origins_parses_comma_separated_local_origins() -> None:
    """Comma-separated local loopback origins are parsed and preserved."""
    settings = Settings(
        _env_file=None,
        cors_origins="http://localhost:5173, http://127.0.0.1:4173",  # type: ignore[arg-type]
    )
    assert settings.cors_origins == [
        "http://localhost:5173",
        "http://127.0.0.1:4173",
    ]


def test_non_https_model_api_url_rejected() -> None:
    """Non-HTTPS external model URLs are rejected."""
    with pytest.raises(ValidationError):
        Settings(_env_file=None, model_api_url="http://api.example.com/v1")


def test_api_key_is_masked_in_repr_and_str() -> None:
    """API credentials must not appear in string representations."""
    secret = "test-placeholder-secret-value"
    settings = Settings(_env_file=None, model_api_key=secret)  # type: ignore[arg-type]
    assert secret not in repr(settings)
    assert secret not in str(settings)
    assert settings.model_api_key is not None
    assert settings.model_api_key.get_secret_value() == secret


def test_get_settings_cache_returns_settings() -> None:
    """get_settings returns a valid Settings instance."""
    get_settings.cache_clear()
    settings = get_settings()
    assert isinstance(settings, Settings)
    assert settings.model_mode == "mock"
