"""Application configuration for the Explainable Autism Detection research MVP."""

from functools import lru_cache
import logging
from pathlib import Path
from typing import Annotated, Literal
from urllib.parse import urlparse

from pydantic import Field, SecretStr, ValidationError, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent
ENV_FILE = BACKEND_DIR / ".env"
LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})
_logger = logging.getLogger("autism_detection.config")


class Settings(BaseSettings):
    """Typed environment settings with fail-closed security defaults."""

    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
        hide_input_in_errors=True,
    )

    # Application metadata
    app_name: str = Field(default="Explainable Autism Detection", min_length=1)
    app_version: str = Field(default="0.1.0", min_length=1)
    app_env: Literal["development", "test", "production"] = "development"
    debug: bool = False

    # Server configuration (loopback-only for local research MVP)
    host: str = "127.0.0.1"
    port: int = Field(default=8000, ge=1, le=65535)

    # Model configuration (mock-only; live mode fails closed until approved)
    model_mode: Literal["mock"] = "mock"

    # Future external model API integration (unused in mock mode)
    model_api_url: str | None = None
    model_api_key: SecretStr | None = None
    model_api_timeout: int = Field(default=60, ge=1, le=300)

    # Frontend CORS configuration (exact local loopback origins only)
    cors_origins: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["http://localhost:5173", "http://127.0.0.1:5173"]
    )

    # Upload restrictions (aligned with SECURITY.md and docs/API_SPEC.md;
    # MAX_IMAGE_SIZE_MB and MAX_VIDEO_SIZE_MB are interpreted as MiB)
    max_image_size_mb: int = Field(default=5, ge=1, le=50)
    max_video_size_mb: int = Field(default=25, ge=1, le=100)
    max_video_duration_seconds: int = Field(default=30, ge=1, le=300)

    # Logging
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"

    @field_validator("app_name", "app_version", mode="before")
    @classmethod
    def _strip_non_empty(cls, value: object) -> object:
        if isinstance(value, str):
            stripped = value.strip()
            if not stripped:
                raise ValueError("Configuration value must not be empty.")
            return stripped
        return value

    @field_validator("app_env", mode="before")
    @classmethod
    def _normalize_app_env(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip().lower()
        return value

    @field_validator("host", mode="before")
    @classmethod
    def _validate_loopback_host(cls, value: object) -> str:
        if not isinstance(value, str):
            raise ValueError("HOST must be a string.")
        normalized = value.strip().lower()
        if normalized not in LOOPBACK_HOSTS:
            raise ValueError(
                "HOST must be a loopback address (127.0.0.1, localhost, or ::1)."
            )
        return normalized

    @field_validator("model_mode", mode="before")
    @classmethod
    def _validate_model_mode(cls, value: object) -> str:
        if not isinstance(value, str):
            raise ValueError("MODEL_MODE must be a string.")
        normalized = value.strip().lower()
        if normalized == "live":
            raise ValueError(
                "Live model mode is unavailable until external API integration is implemented and approved."
            )
        if normalized != "mock":
            raise ValueError("Unsupported MODEL_MODE. Only 'mock' is permitted.")
        return normalized

    @field_validator("model_api_url", mode="before")
    @classmethod
    def _validate_model_api_url(cls, value: object) -> str | None:
        if value is None:
            return None
        if not isinstance(value, str):
            raise ValueError("MODEL_API_URL must be a string.")
        stripped = value.strip()
        if not stripped:
            return None
        parsed = urlparse(stripped)
        if parsed.scheme != "https" or not parsed.netloc:
            raise ValueError("MODEL_API_URL must be a valid https:// URL when set.")
        return stripped

    @field_validator("model_api_key", mode="before")
    @classmethod
    def _normalize_model_api_key(cls, value: object) -> object:
        if value is None or isinstance(value, SecretStr):
            return value
        if not isinstance(value, str):
            raise ValueError("MODEL_API_KEY must be a string.")
        stripped = value.strip()
        return stripped if stripped else None

    @field_validator("cors_origins", mode="before")
    @classmethod
    def _parse_and_validate_cors_origins(cls, value: object) -> list[str]:
        if isinstance(value, str):
            raw_items = [item.strip() for item in value.split(",") if item.strip()]
        elif isinstance(value, (list, tuple)):
            raw_items = [str(item).strip() for item in value if str(item).strip()]
        else:
            raise ValueError("CORS_ORIGINS must be a comma-separated string or list.")

        if not raw_items:
            raise ValueError("CORS_ORIGINS must include at least one local origin.")

        validated: list[str] = []
        for origin in raw_items:
            if origin == "*":
                raise ValueError("Wildcard '*' is not allowed in CORS_ORIGINS.")
            parsed = urlparse(origin)
            hostname = (parsed.hostname or "").lower()
            if (
                parsed.scheme not in {"http", "https"}
                or not parsed.netloc
                or parsed.path not in {"", "/"}
                or parsed.path == "/"
                or parsed.params
                or parsed.query
                or parsed.fragment
                or hostname not in LOOPBACK_HOSTS
            ):
                raise ValueError(
                    f"Invalid CORS origin '{origin}'. Only exact local loopback origins without paths are allowed."
                )
            validated.append(origin)
        return validated

    @field_validator("log_level", mode="before")
    @classmethod
    def _normalize_log_level(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip().upper()
        return value

    @property
    def max_image_bytes(self) -> int:
        """Maximum allowed image upload size in bytes (MiB-based)."""
        return self.max_image_size_mb * 1024 * 1024

    @property
    def max_video_bytes(self) -> int:
        """Maximum allowed video upload size in bytes (MiB-based)."""
        return self.max_video_size_mb * 1024 * 1024


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached application settings loaded from backend/.env and environment."""
    try:
        return Settings()
    except ValidationError as exc:
        invalid_fields = [
            ".".join(str(part) for part in err.get("loc", ())) for err in exc.errors()
        ]
        _logger.error("Invalid configuration for fields: %s", invalid_fields)
        raise RuntimeError(
            f"Invalid application configuration for fields: {', '.join(invalid_fields)}"
        ) from None
