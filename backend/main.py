"""FastAPI application initialization for the Explainable Autism Detection research MVP."""

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.types import ASGIApp, Message, Receive, Scope, Send

try:
    from backend.config import Settings, get_settings
    from backend.routes.metrics import router as metrics_router
    from backend.routes.predict import router as predict_router
    from backend.schemas.common import (
        ErrorDetail,
        ErrorResponse,
        HealthResponse,
        ModelStatusResponse,
    )
    from backend.services.mock_service import (
        MockServiceError,
        get_behavioral_mock_response,
        get_facial_mock_response,
    )
    from backend.services.upload_validation import (
        MULTIPART_OVERHEAD_BYTES,
        RequestBodyTooLargeError,
        UploadValidationError,
    )
except ImportError:
    from config import Settings, get_settings
    from routes.metrics import router as metrics_router
    from routes.predict import router as predict_router
    from schemas.common import (
        ErrorDetail,
        ErrorResponse,
        HealthResponse,
        ModelStatusResponse,
    )
    from services.mock_service import (
        MockServiceError,
        get_behavioral_mock_response,
        get_facial_mock_response,
    )
    from services.upload_validation import (
        MULTIPART_OVERHEAD_BYTES,
        RequestBodyTooLargeError,
        UploadValidationError,
    )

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


class BoundedUploadSizeMiddleware:
    """Pure ASGI middleware enforcing total request body limits before multipart buffering."""

    def __init__(self, app: ASGIApp, settings: Settings) -> None:
        self.app = app
        self.route_limits = {
            "/api/predict/facial": settings.max_image_bytes + MULTIPART_OVERHEAD_BYTES,
            "/api/predict/behavioral": settings.max_video_bytes + MULTIPART_OVERHEAD_BYTES,
        }

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or scope.get("method") != "POST":
            await self.app(scope, receive, send)
            return

        max_bytes = self.route_limits.get(scope.get("path", ""))
        if max_bytes is None:
            await self.app(scope, receive, send)
            return

        for header_name, header_value in scope.get("headers", []):
            if header_name.lower() == b"content-length":
                try:
                    content_length = int(header_value.decode("ascii"))
                except (UnicodeDecodeError, ValueError):
                    response = _error_response(
                        400, "INVALID_REQUEST", "Invalid Content-Length header."
                    )
                    await response(scope, receive, send)
                    return
                if content_length < 0:
                    response = _error_response(
                        400, "INVALID_REQUEST", "Invalid Content-Length header."
                    )
                    await response(scope, receive, send)
                    return
                if content_length > max_bytes:
                    response = _error_response(
                        413,
                        "PAYLOAD_TOO_LARGE",
                        "Uploaded request exceeds the maximum allowed size.",
                    )
                    await response(scope, receive, send)
                    return

        bytes_received = 0
        response_started = False

        async def bounded_receive() -> Message:
            nonlocal bytes_received
            message = await receive()
            if message["type"] == "http.request":
                bytes_received += len(message.get("body", b""))
                if bytes_received > max_bytes:
                    raise RequestBodyTooLargeError()
            return message

        async def tracked_send(message: Message) -> None:
            nonlocal response_started
            if message["type"] == "http.response.start":
                response_started = True
            await send(message)

        try:
            await self.app(scope, bounded_receive, tracked_send)
        except RequestBodyTooLargeError:
            logger.warning(
                "route=%s status=413 code=PAYLOAD_TOO_LARGE", scope.get("path", "")
            )
            if not response_started:
                response = _error_response(
                    413,
                    "PAYLOAD_TOO_LARGE",
                    "Uploaded request exceeds the maximum allowed size.",
                )
                await response(scope, receive, send)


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


def _is_facial_demo_available() -> bool:
    try:
        get_facial_mock_response()
        return True
    except MockServiceError:
        return False


def _is_behavioral_demo_available() -> bool:
    try:
        get_behavioral_mock_response()
        return True
    except MockServiceError:
        return False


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

    application.add_middleware(BoundedUploadSizeMiddleware, settings=app_settings)
    application.add_middleware(
        CORSMiddleware,
        allow_origins=app_settings.cors_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type", "Accept"],
    )

    @application.exception_handler(UploadValidationError)
    async def upload_validation_exception_handler(
        request: Request, exc: UploadValidationError
    ) -> JSONResponse:
        logger.warning(
            "route=%s status=%s code=%s", request.url.path, exc.status_code, exc.code
        )
        return _error_response(exc.status_code, exc.code, exc.message)

    @application.exception_handler(MockServiceError)
    async def mock_service_exception_handler(
        request: Request, exc: MockServiceError
    ) -> JSONResponse:
        logger.error("route=%s status=500 code=MOCK_SERVICE_ERROR", request.url.path)
        return _error_response(
            500, "MOCK_SERVICE_ERROR", "Demonstration service is unavailable."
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

    application.include_router(predict_router)
    application.include_router(metrics_router)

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
            facial_available=_is_facial_demo_available(),
            behavioral_available=_is_behavioral_demo_available(),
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
