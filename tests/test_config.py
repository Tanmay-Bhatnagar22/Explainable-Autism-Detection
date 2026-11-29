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
    """API credentials must not appear in string or serialized representations."""
    secret = "test-placeholder-secret-value"
    settings = Settings(_env_file=None, model_api_key=secret)  # type: ignore[arg-type]
    assert secret not in repr(settings)
    assert secret not in str(settings)
    assert secret not in str(settings.model_dump())
    assert secret not in settings.model_dump_json()
    assert settings.model_api_key is not None
    assert settings.model_api_key.get_secret_value() == secret


def test_env_example_matches_default_upload_limits_and_mode() -> None:
    """backend/.env.example values match Settings defaults for mode and upload limits."""
    env_example = BACKEND_DIR / ".env.example"
    example_settings = Settings(_env_file=env_example)
    default_settings = Settings(_env_file=None)

    assert example_settings.model_mode == default_settings.model_mode == "mock"
    assert example_settings.max_image_size_mb == default_settings.max_image_size_mb == 5
    assert example_settings.max_video_size_mb == default_settings.max_video_size_mb == 25
    assert (
        example_settings.max_video_duration_seconds
        == default_settings.max_video_duration_seconds
        == 30
    )
    assert example_settings.max_image_bytes == 5 * 1024 * 1024
    assert example_settings.max_video_bytes == 25 * 1024 * 1024


def test_upload_limit_env_vars_override_and_compute_mib_bytes(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """MAX_IMAGE_SIZE_MB, MAX_VIDEO_SIZE_MB, and MAX_VIDEO_DURATION_SECONDS load and scale as MiB."""
    monkeypatch.setenv("MAX_IMAGE_SIZE_MB", "4")
    monkeypatch.setenv("MAX_VIDEO_SIZE_MB", "12")
    monkeypatch.setenv("MAX_VIDEO_DURATION_SECONDS", "20")

    settings = Settings(_env_file=None)
    assert settings.max_image_size_mb == 4
    assert settings.max_video_size_mb == 12
    assert settings.max_video_duration_seconds == 20
    assert settings.max_image_bytes == 4 * 1024 * 1024
    assert settings.max_video_bytes == 12 * 1024 * 1024


def test_validation_errors_never_expose_api_key(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """Configuration failures and get_settings() logs never leak MODEL_API_KEY."""
    secret = "super-secret-do-not-leak-in-errors"
    monkeypatch.setenv("MODEL_API_KEY", secret)
    monkeypatch.setenv("MODEL_MODE", "live")
    get_settings.cache_clear()

    with pytest.raises(RuntimeError) as exc_info:
        get_settings()

    assert secret not in str(exc_info.value)
    assert exc_info.value.__cause__ is None
    assert secret not in caplog.text

    monkeypatch.delenv("MODEL_MODE", raising=False)
    monkeypatch.delenv("MODEL_API_KEY", raising=False)

    with pytest.raises(ValidationError) as key_exc_info:
        Settings(_env_file=None, model_api_key=12345)  # type: ignore[arg-type]

    assert "12345" not in str(key_exc_info.value)
    assert "12345" not in repr(key_exc_info.value.errors(include_input=False))

    get_settings.cache_clear()


def test_get_settings_cache_returns_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    """get_settings returns a valid Settings instance."""
    monkeypatch.delenv("MODEL_MODE", raising=False)
    monkeypatch.delenv("MODEL_API_KEY", raising=False)
    get_settings.cache_clear()
    settings = get_settings()
    assert isinstance(settings, Settings)
    assert settings.model_mode == "mock"


@pytest.mark.parametrize("env_name", ["hosted", "HOSTED", "production"])
def test_hosted_profile_defaults_and_limits(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, env_name: str
) -> None:
    """Hosted profile binds 0.0.0.0, disables debug, enforces mock, and defaults to same-origin CORS."""
    for key in (
        "HOST",
        "PORT",
        "DEBUG",
        "MODEL_MODE",
        "MODEL_API_URL",
        "MODEL_API_KEY",
        "CORS_ORIGINS",
    ):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.chdir(tmp_path)

    settings = Settings(_env_file=None, app_env=env_name)  # type: ignore[arg-type]

    assert settings.app_env == env_name.lower()
    assert settings.host == "0.0.0.0"
    assert settings.port == 8000
    assert settings.debug is False
    assert settings.model_mode == "mock"
    assert settings.cors_origins == []
    assert settings.max_image_size_mb == 5
    assert settings.max_video_size_mb == 25
    assert settings.max_video_duration_seconds == 30


def test_hosted_profile_supports_dynamic_port_and_explicit_https_cors(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Hosted profile accepts Render's dynamic PORT and explicit https:// CORS origins."""
    monkeypatch.setenv("APP_ENV", "hosted")
    monkeypatch.setenv("PORT", "10000")
    monkeypatch.setenv("CORS_ORIGINS", "https://autism-demo.onrender.com")

    settings = Settings(_env_file=None)

    assert settings.app_env == "hosted"
    assert settings.host == "0.0.0.0"
    assert settings.port == 10000
    assert settings.cors_origins == ["https://autism-demo.onrender.com"]


@pytest.mark.parametrize("bad_port", ["0", "-1", "65536", "notaport", "", True])
def test_invalid_port_rejected(bad_port: object) -> None:
    """Out-of-range, empty, boolean, or non-integer PORT values are rejected."""
    with pytest.raises(ValidationError):
        Settings(_env_file=None, app_env="hosted", port=bad_port)  # type: ignore[arg-type]


@pytest.mark.parametrize("env_name", ["hosted", "production"])
def test_hosted_debug_mode_rejected(env_name: str) -> None:
    """DEBUG=true is rejected in hosted/production profiles."""
    with pytest.raises(ValidationError):
        Settings(_env_file=None, app_env=env_name, debug=True)  # type: ignore[arg-type]


@pytest.mark.parametrize("env_name", ["hosted", "production"])
@pytest.mark.parametrize("mode", ["live", "LIVE", "unknown", ""])
def test_hosted_mock_only_enforced(env_name: str, mode: str) -> None:
    """Hosted profiles reject live or unknown MODEL_MODE values."""
    with pytest.raises(ValidationError):
        Settings(_env_file=None, app_env=env_name, model_mode=mode)  # type: ignore[arg-type]


@pytest.mark.parametrize("env_name", ["hosted", "production"])
def test_hosted_rejects_external_model_api_settings_without_leaking_secret(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture, env_name: str
) -> None:
    """Hosted profiles reject MODEL_API_URL and MODEL_API_KEY without leaking credentials."""
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            app_env=env_name,  # type: ignore[arg-type]
            model_api_url="https://model.example.invalid/v1",
        )

    secret = "hosted-secret-must-never-leak"
    monkeypatch.setenv("APP_ENV", env_name)
    monkeypatch.setenv("MODEL_API_KEY", secret)
    get_settings.cache_clear()

    with pytest.raises(RuntimeError) as exc_info:
        get_settings()

    assert secret not in str(exc_info.value)
    assert secret not in caplog.text
    get_settings.cache_clear()


@pytest.mark.parametrize(
    "bad_host",
    ["192.168.1.10", "example.com", ""],
)
def test_hosted_rejects_arbitrary_non_bind_hosts(bad_host: str) -> None:
    """Hosted profile rejects arbitrary hostnames/IPs outside 0.0.0.0 and loopback."""
    with pytest.raises(ValidationError):
        Settings(_env_file=None, app_env="hosted", host=bad_host)


@pytest.mark.parametrize(
    "origins",
    [
        "*",
        "https://*.onrender.com",
        "http://localhost:5173",
        "http://autism-demo.onrender.com",
        "https://autism-demo.onrender.com/app",
        "",
    ],
)
def test_hosted_invalid_cors_origins_rejected(origins: str) -> None:
    """Hosted profile rejects wildcards, non-HTTPS origins, paths, and empty CORS_ORIGINS."""
    with pytest.raises(ValidationError):
        Settings(_env_file=None, app_env="hosted", cors_origins=origins)  # type: ignore[arg-type]


def test_local_backward_compatibility_rejects_hosted_only_values() -> None:
    """Local development defaults remain strict: 0.0.0.0 and remote CORS remain rejected."""
    with pytest.raises(ValidationError):
        Settings(_env_file=None, app_env="development", host="0.0.0.0")
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            app_env="development",
            cors_origins="https://autism-demo.onrender.com",  # type: ignore[arg-type]
        )
