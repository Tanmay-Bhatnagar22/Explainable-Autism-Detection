"""Application configuration for the Explainable Autism Detection research MVP."""

from functools import lru_cache
import logging
from pathlib import Path
from typing import Annotated, Literal
from urllib.parse import urlparse

from pydantic import Field, SecretStr, ValidationError, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent
REPO_ROOT = BACKEND_DIR.parent
DEFAULT_FRONTEND_DIST_DIR = REPO_ROOT / "frontend" / "dist"
ENV_FILE = BACKEND_DIR / ".env"
LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})
HOSTED_ENVS = frozenset({"hosted", "production"})
HOSTED_HOSTS = LOOPBACK_HOSTS | {"0.0.0.0"}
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
    app_env: Literal["development", "test", "hosted", "production"] = "development"
    debug: bool = False

    # Server configuration (loopback-only locally; 0.0.0.0 allowed in hosted environments)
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

    # Hosted demonstration rate limiting (bounded in-memory per-client window)
    demo_rate_limit_requests: int = Field(default=30, ge=1, le=1000)
    demo_rate_limit_window_seconds: int = Field(default=60, ge=1, le=3600)
    demo_rate_limit_max_keys: int = Field(default=1024, ge=16, le=10000)

    # Compiled frontend directory for hosted production static serving
    frontend_dist_dir: Path = Field(default=DEFAULT_FRONTEND_DIST_DIR)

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
    def _normalize_host(cls, value: object) -> str:
        if not isinstance(value, str):
            raise ValueError("HOST must be a string.")
        normalized = value.strip().lower()
        if not normalized:
            raise ValueError("HOST must not be empty.")
        return normalized

    @field_validator("port", mode="before")
    @classmethod
    def _validate_port(cls, value: object) -> object:
        if isinstance(value, bool):
            raise ValueError("PORT must be an integer between 1 and 65535.")
        if isinstance(value, str):
            stripped = value.strip()
            if not stripped:
                raise ValueError("PORT must not be empty.")
            return stripped
        return value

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
            raise ValueError("CORS_ORIGINS must include at least one valid origin.")

        validated: list[str] = []
        for origin in raw_items:
            if "*" in origin:
                raise ValueError("Wildcard '*' is not allowed in CORS_ORIGINS.")
            parsed = urlparse(origin)
            if (
                parsed.scheme not in {"http", "https"}
                or not parsed.netloc
                or parsed.path not in {"", "/"}
                or parsed.path == "/"
                or parsed.params
                or parsed.query
                or parsed.fragment
            ):
                raise ValueError(
                    f"Invalid CORS origin '{origin}'. Only exact scheme://host[:port] origins without paths are allowed."
                )
            validated.append(origin)
        return validated

    @model_validator(mode="after")
    def _validate_environment_profile(self) -> "Settings":
        is_hosted = self.app_env in HOSTED_ENVS
        if is_hosted:
            if "host" not in self.model_fields_set:
                self.host = "0.0.0.0"
            elif self.host not in HOSTED_HOSTS:
                raise ValueError(
                    "HOST must be 0.0.0.0 or a loopback address in hosted environments."
                )

            if self.debug:
                raise ValueError("DEBUG must be false in hosted environments.")

            if self.model_api_url is not None or self.model_api_key is not None:
                raise ValueError(
                    "External model API settings are not permitted in hosted mock-only mode."
                )

            if "cors_origins" not in self.model_fields_set:
                self.cors_origins = []
            else:
                for origin in self.cors_origins:
                    if urlparse(origin).scheme != "https":
                        raise ValueError(
                            f"Invalid hosted CORS origin '{origin}'. Hosted CORS_ORIGINS must use https://."
                        )
        else:
            if self.host not in LOOPBACK_HOSTS:
                raise ValueError(
                    "HOST must be a loopback address (127.0.0.1, localhost, or ::1)."
                )
            for origin in self.cors_origins:
                hostname = (urlparse(origin).hostname or "").lower()
                if hostname not in LOOPBACK_HOSTS:
                    raise ValueError(
                        f"Invalid CORS origin '{origin}'. Only exact local loopback origins without paths are allowed."
                    )
        return self

    @field_validator("log_level", mode="before")
    @classmethod
    def _normalize_log_level(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip().upper()
        return value

    @field_validator("frontend_dist_dir", mode="before")
    @classmethod
    def _resolve_frontend_dist_dir(cls, value: object) -> Path:
        if value is None or (isinstance(value, str) and not value.strip()):
            return DEFAULT_FRONTEND_DIST_DIR
        path = Path(value) if isinstance(value, str) else value
        if not isinstance(path, Path):
            raise ValueError("FRONTEND_DIST_DIR must be a valid filesystem path.")
        if not path.is_absolute():
            return (REPO_ROOT / path).resolve()
        return path.resolve()

    @property
    def max_image_bytes(self) -> int:
        """Maximum allowed image upload size in bytes (MiB-based)."""
        return self.max_image_size_mb * 1024 * 1024

    @property
    def max_video_bytes(self) -> int:
        """Maximum allowed video upload size in bytes (MiB-based)."""
        return self.max_video_size_mb * 1024 * 1024

    @property
    def is_hosted(self) -> bool:
        """Whether the application is running in a hosted/production profile."""
        return self.app_env in HOSTED_ENVS

    @property
    def uploads_allowed(self) -> bool:
        """Whether arbitrary media uploads are permitted (local development/test only)."""
        return not self.is_hosted


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached application settings loaded from backend/.env and environment."""
    try:
        return Settings()
    except ValidationError as exc:
        invalid_fields = [
            ".".join(str(part) for part in err.get("loc", ())) or "settings"
            for err in exc.errors()
        ]
        _logger.error("Invalid configuration for fields: %s", invalid_fields)
        raise RuntimeError(
            f"Invalid application configuration for fields: {', '.join(invalid_fields)}"
        ) from None
