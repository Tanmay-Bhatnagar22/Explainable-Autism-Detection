"""FastAPI application initialization for the Explainable Autism Detection research MVP."""

import logging
from pathlib import Path
import posixpath

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.types import ASGIApp, Message, Receive, Scope, Send

try:
    from backend.config import Settings, get_settings
    from backend.routes.demo import MAX_DEMO_BODY_BYTES, router as demo_router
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
    from backend.services.rate_limiter import BoundedRateLimiter
    from backend.services.upload_validation import (
        MULTIPART_OVERHEAD_BYTES,
        RequestBodyTooLargeError,
        UploadValidationError,
    )
except ImportError:
    from config import Settings, get_settings
    from routes.demo import MAX_DEMO_BODY_BYTES, router as demo_router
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
    from services.rate_limiter import BoundedRateLimiter
    from services.upload_validation import (
        MULTIPART_OVERHEAD_BYTES,
        RequestBodyTooLargeError,
        UploadValidationError,
    )

logger = logging.getLogger("autism_detection.api")

_HTTP_STATUS_CODES: dict[int, tuple[str, str]] = {
    400: ("BAD_REQUEST", "Invalid request."),
    403: ("FORBIDDEN", "Request is not permitted."),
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


def _normalize_path(path: str) -> str:
    """Normalize URL paths for consistent middleware policy matching."""
    collapsed = "/" + (path or "/").lstrip("/")
    normalized = posixpath.normpath(collapsed)
    return normalized.rstrip("/") or "/"


class HostedUploadPolicyMiddleware:
    """Reject arbitrary upload requests in hosted mode before multipart parsing."""

    def __init__(self, app: ASGIApp, settings: Settings) -> None:
        self.app = app
        self.settings = settings

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if (
            not self.settings.uploads_allowed
            and scope["type"] == "http"
            and scope.get("method") in {"POST", "PUT", "PATCH"}
        ):
            norm_path = _normalize_path(scope.get("path", ""))
            if norm_path == "/api/predict" or norm_path.startswith("/api/predict/"):
                logger.warning("route=%s status=403 code=UPLOADS_DISABLED", norm_path)
                response = _error_response(
                    403,
                    "UPLOADS_DISABLED",
                    "Arbitrary media uploads are disabled in hosted demonstration mode.",
                )
                await response(scope, receive, send)
                return

        await self.app(scope, receive, send)


class BoundedDemoRateLimitMiddleware:
    """Apply a bounded in-memory rate limit to hosted demonstration endpoints."""

    def __init__(self, app: ASGIApp, settings: Settings) -> None:
        self.app = app
        self.settings = settings
        self.limiter = BoundedRateLimiter(
            max_requests=settings.demo_rate_limit_requests,
            window_seconds=settings.demo_rate_limit_window_seconds,
            max_keys=settings.demo_rate_limit_max_keys,
        )

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if (
            self.settings.is_hosted
            and scope["type"] == "http"
            and scope.get("method") == "POST"
        ):
            norm_path = _normalize_path(scope.get("path", ""))
            if norm_path in {"/api/demo/facial", "/api/demo/behavioral"}:
                client = scope.get("client")
                client_ip = (
                    str(client[0])
                    if isinstance(client, (tuple, list)) and client
                    else "unknown"
                )
                allowed, retry_after = self.limiter.check(client_ip)
                if not allowed:
                    logger.warning("route=%s status=429 code=RATE_LIMITED", norm_path)
                    response = _error_response(
                        429,
                        "RATE_LIMITED",
                        "Too many demonstration requests. Please wait before trying again.",
                    )
                    response.headers["Retry-After"] = str(retry_after)
                    await response(scope, receive, send)
                    return

        await self.app(scope, receive, send)


class BoundedUploadSizeMiddleware:
    """Pure ASGI middleware enforcing total request body limits before multipart buffering."""

    def __init__(self, app: ASGIApp, settings: Settings) -> None:
        self.app = app
        self.route_limits = {
            "/api/predict/facial": settings.max_image_bytes + MULTIPART_OVERHEAD_BYTES,
            "/api/predict/behavioral": settings.max_video_bytes + MULTIPART_OVERHEAD_BYTES,
            "/api/demo/facial": MAX_DEMO_BODY_BYTES,
            "/api/demo/behavioral": MAX_DEMO_BODY_BYTES,
        }

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or scope.get("method") != "POST":
            await self.app(scope, receive, send)
            return

        max_bytes = self.route_limits.get(_normalize_path(scope.get("path", "")))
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


_STATIC_CSP = (
    "default-src 'self'; "
    "script-src 'self'; "
    "style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data: blob:; "
    "media-src 'self' blob:; "
    "font-src 'self'; "
    "connect-src 'self'; "
    "object-src 'none'; "
    "base-uri 'self'; "
    "frame-ancestors 'none'; "
    "form-action 'self'"
)


def _apply_static_security_headers(response: Response, cache_control: str) -> Response:
    """Attach security and cache-control headers to static frontend responses."""
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Content-Security-Policy"] = _STATIC_CSP
    response.headers["Cache-Control"] = cache_control
    return response


def _resolve_safe_dist_file(dist_dir: Path, raw_path: str) -> Path | None:
    """Resolve a relative path inside `dist_dir`, blocking traversal and dotfiles."""
    rel = raw_path.lstrip("/")
    if not rel or "\\" in rel or "\x00" in rel:
        return None
    parts = [part for part in rel.split("/") if part]
    if not parts or any(part in {".", ".."} or part.startswith(".") for part in parts):
        return None
    candidate = (dist_dir / Path(*parts)).resolve()
    if not candidate.is_relative_to(dist_dir) or not candidate.is_file():
        return None
    return candidate


def _accepts_html_navigation(request: Request) -> bool:
    """Return True when the request Accept header permits an HTML SPA document."""
    accept = (request.headers.get("accept") or "").lower()
    if not accept:
        return True
    return "text/html" in accept or "*/*" in accept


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
    application.add_middleware(BoundedDemoRateLimitMiddleware, settings=app_settings)
    application.add_middleware(HostedUploadPolicyMiddleware, settings=app_settings)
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
    application.include_router(demo_router)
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
        facial_ok = _is_facial_demo_available()
        behavioral_ok = _is_behavioral_demo_available()
        return ModelStatusResponse(
            mode=app_settings.model_mode,
            live_available=False,
            facial_available=facial_ok,
            behavioral_available=behavioral_ok,
            gradcam_available=False,
            attention_kind="illustrative",
            uploads_allowed=app_settings.uploads_allowed,
            sample_demo_available=facial_ok and behavioral_ok,
        )

    logger.info(
        "Initialized %s v%s in mode=%s (live_available=False)",
        app_settings.app_name,
        app_settings.app_version,
        app_settings.model_mode,
    )

    if app_settings.is_hosted:
        dist_dir = app_settings.frontend_dist_dir.resolve()
        index_file = (dist_dir / "index.html").resolve()
        if (
            not dist_dir.is_dir()
            or not index_file.is_relative_to(dist_dir)
            or not index_file.is_file()
        ):
            logger.error("Hosted frontend build artifacts are missing or invalid.")
            raise RuntimeError(
                "Frontend production build artifacts are missing or invalid in hosted mode."
            )

        @application.api_route("/", methods=["GET", "HEAD"], include_in_schema=False)
        async def serve_spa_root() -> FileResponse:
            response = FileResponse(index_file, media_type="text/html")
            _apply_static_security_headers(response, "no-cache")
            return response

        @application.api_route(
            "/{full_path:path}", methods=["GET", "HEAD"], include_in_schema=False
        )
        async def serve_static_or_spa(
            request: Request, full_path: str
        ) -> FileResponse:
            if full_path == "api" or full_path.startswith("api/"):
                raise StarletteHTTPException(status_code=404)

            if "\\" in full_path or "\x00" in full_path:
                raise StarletteHTTPException(status_code=404)

            parts = [part for part in full_path.split("/") if part]
            if any(part in {".", ".."} or part.startswith(".") for part in parts):
                raise StarletteHTTPException(status_code=404)

            normalized = "/".join(parts)
            is_file_like = normalized.startswith("assets/") or bool(
                posixpath.splitext(normalized)[1]
            )
            if is_file_like:
                safe_file = _resolve_safe_dist_file(dist_dir, normalized)
                if safe_file is None:
                    raise StarletteHTTPException(status_code=404)
                if normalized == "index.html":
                    cache_control = "no-cache"
                elif normalized.startswith("assets/"):
                    cache_control = "public, max-age=31536000, immutable"
                else:
                    cache_control = "public, max-age=3600"
                response = FileResponse(safe_file)
                _apply_static_security_headers(response, cache_control)
                return response

            if not _accepts_html_navigation(request):
                raise StarletteHTTPException(status_code=404)

            response = FileResponse(index_file, media_type="text/html")
            _apply_static_security_headers(response, "no-cache")
            return response

    return application


app = create_app()
