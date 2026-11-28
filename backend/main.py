"""FastAPI application initialization for the Explainable Autism Detection research MVP."""

import logging
from typing import Literal

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from starlette.exceptions import HTTPException as StarletteHTTPException

try:
    from backend.config import Settings, get_settings
except ImportError:
    from config import Settings, get_settings

logger = logging.getLogger("autism_detection.api")

_HTTP_STATUS_CODES: dict[int, tuple[str, str]] = {
    400: ("BAD_REQUEST", "Invalid request."),
    404: ("NOT_FOUND", "Resource not found."),
    405: ("METHOD_NOT_ALLOWED", "Method not allowed."),
    413: ("PAYLOAD_TOO_LARGE", "Uploaded file exceeds size limit."),
    415: ("UNSUPPORTED_MEDIA", "Choose a supported file."),
    422: ("VALIDATION_ERROR", "Invalid request parameters."),
    429: ("RATE_LIMITED", "Too many requests."),
    500: ("INTERNAL_ERROR", "An unexpected error occurred."),
    502: ("UPSTREAM_ERROR", "Upstream service error."),
    503: ("LIVE_UNAVAILABLE", "Live model inference is unavailable in demo mode."),
    504: ("UPSTREAM_TIMEOUT", "Upstream service timed out."),
}


class ErrorDetail(BaseModel):
    code: str
    message: str


class ErrorResponse(BaseModel):
    error: ErrorDetail


class HealthResponse(BaseModel):
    status: Literal["ok"]


class ModelStatusResponse(BaseModel):
    """Model mode and demo route capability flags.

    In mock mode, `facial_available` and `behavioral_available` report whether the
    corresponding mock prediction routes/services are operational—never that real
    trained models are loaded. `live_available` and `gradcam_available` remain
    False until verified live integration is implemented and approved.
    """

    mode: Literal["mock"]
    live_available: bool
    facial_available: bool
    behavioral_available: bool
    gradcam_available: bool
    attention_kind: Literal["illustrative"]


def _configure_logging(log_level: str) -> None:
    """Configure minimal application logging without exposing sensitive data."""
    level = getattr(logging, log_level, logging.INFO)
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    logger.setLevel(level)


def _error_response(status_code: int, code: str, message: str) -> JSONResponse:
    payload = ErrorResponse(error=ErrorDetail(code=code, message=message))
    return JSONResponse(status_code=status_code, content=payload.model_dump())


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create and configure the FastAPI application."""
    app_settings = settings or get_settings()
    _configure_logging(app_settings.log_level)

    application = FastAPI(
        title=app_settings.app_name,
        version=app_settings.app_version,
        description=(
            "Local research demonstration API for Explainable Multimodal Deep Learning "
            "Framework for Early Autism Detection. Mock mode only; real inference is "
            "unavailable and outputs are not a clinical diagnosis or screening tool."
        ),
        debug=False,
    )
    application.state.settings = app_settings

    application.add_middleware(
        CORSMiddleware,
        allow_origins=app_settings.cors_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type", "Accept"],
    )

    @application.exception_handler(StarletteHTTPException)
    async def http_exception_handler(
        request: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        default_code, default_message = _HTTP_STATUS_CODES.get(
            exc.status_code, ("HTTP_ERROR", "Request failed.")
        )
        code = default_code
        message = default_message
        if isinstance(exc.detail, dict):
            code = str(exc.detail.get("code") or default_code)
            message = str(exc.detail.get("message") or default_message)
        elif isinstance(exc.detail, str) and exc.status_code in {400, 413, 415, 422, 503}:
            message = exc.detail
        logger.warning("route=%s status=%s code=%s", request.url.path, exc.status_code, code)
        return _error_response(exc.status_code, code, message)

    @application.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        logger.warning("route=%s status=422 code=VALIDATION_ERROR", request.url.path)
        return _error_response(422, "VALIDATION_ERROR", "Invalid request parameters.")

    @application.exception_handler(Exception)
    async def unhandled_exception_handler(
        request: Request, exc: Exception
    ) -> JSONResponse:
        logger.error("route=%s status=500 code=INTERNAL_ERROR", request.url.path)
        return _error_response(500, "INTERNAL_ERROR", "An unexpected error occurred.")

    @application.get("/api/health", response_model=HealthResponse, tags=["system"])
    async def health() -> HealthResponse:
        """Return process health status."""
        return HealthResponse(status="ok")

    @application.get(
        "/api/models/status",
        response_model=ModelStatusResponse,
        tags=["system"],
    )
    async def model_status() -> ModelStatusResponse:
        """Return current model mode and demo route availability (mock mode only)."""
        return ModelStatusResponse(
            mode=app_settings.model_mode,
            live_available=False,
            facial_available=False,
            behavioral_available=False,
            gradcam_available=False,
            attention_kind="illustrative",
        )

    logger.info(
        "Initialized %s v%s in mode=%s (live_available=False)",
        app_settings.app_name,
        app_settings.app_version,
        app_settings.model_mode,
    )
    return application


app = create_app()
