"""Focused tests for FastAPI initialization, health, status, CORS, and error handling."""

import socket
import urllib.request

import httpx
import pytest
from fastapi.testclient import TestClient

from backend.config import Settings
from backend.main import create_app


def _make_client(secret: str | None = None) -> TestClient:
    settings = Settings(
        _env_file=None,
        model_api_key=secret,  # type: ignore[arg-type]
        model_api_url="https://model.example.invalid/v1" if secret else None,
    )
    app = create_app(settings=settings)
    return TestClient(app, raise_server_exceptions=False)


def test_health_endpoint_exact_contract() -> None:
    """GET /api/health returns exact API_SPEC payload."""
    client = _make_client()
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_model_status_endpoint_exact_contract() -> None:
    """GET /api/models/status accurately reports operational mock routes."""
    client = _make_client()
    response = client.get("/api/models/status")
    assert response.status_code == 200
    assert response.json() == {
        "mode": "mock",
        "live_available": False,
        "facial_available": True,
        "behavioral_available": True,
        "gradcam_available": False,
        "attention_kind": "illustrative",
        "uploads_allowed": True,
        "sample_demo_available": True,
    }


def test_model_status_reports_unavailable_when_fixtures_fail(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """GET /api/models/status sets branch availability False if fixtures fail."""
    from backend.services.mock_service import MockServiceError

    def _fail() -> None:
        raise MockServiceError("fixture unavailable")

    monkeypatch.setattr("backend.main.get_facial_mock_response", _fail)
    monkeypatch.setattr("backend.main.get_behavioral_mock_response", _fail)

    client = _make_client()
    response = client.get("/api/models/status")
    assert response.status_code == 200
    assert response.json() == {
        "mode": "mock",
        "live_available": False,
        "facial_available": False,
        "behavioral_available": False,
        "gradcam_available": False,
        "attention_kind": "illustrative",
        "uploads_allowed": True,
        "sample_demo_available": False,
    }


def test_cors_allows_configured_local_origin_and_blocks_unknown() -> None:
    """CORS allows configured loopback origins and omits headers for unknown origins."""
    client = _make_client()

    allowed = client.get(
        "/api/health",
        headers={"Origin": "http://localhost:5173"},
    )
    assert allowed.status_code == 200
    assert allowed.headers.get("access-control-allow-origin") == "http://localhost:5173"

    blocked = client.get(
        "/api/health",
        headers={"Origin": "https://untrusted.example"},
    )
    assert blocked.status_code == 200
    assert "access-control-allow-origin" not in blocked.headers


def test_not_found_returns_sanitized_error_envelope() -> None:
    """Unknown routes return the standardized error envelope."""
    client = _make_client()
    response = client.get("/api/does-not-exist")
    assert response.status_code == 404
    assert response.json() == {
        "error": {
            "code": "NOT_FOUND",
            "message": "Resource not found.",
        }
    }


def test_unhandled_exception_returns_sanitized_500_without_secrets() -> None:
    """Unhandled exceptions return sanitized 500 envelope without tracebacks or secrets."""
    secret = "test-secret-must-not-leak"
    settings = Settings(
        _env_file=None,
        model_api_key=secret,  # type: ignore[arg-type]
        model_api_url="https://model.example.invalid/v1",
    )
    app = create_app(settings=settings)

    @app.get("/api/_test_boom")
    async def _boom() -> None:
        raise RuntimeError(f"internal failure with {secret}")

    client = TestClient(app, raise_server_exceptions=False)
    response = client.get("/api/_test_boom")
    assert response.status_code == 500
    assert response.json() == {
        "error": {
            "code": "INTERNAL_ERROR",
            "message": "An unexpected error occurred.",
        }
    }
    assert secret not in response.text
    assert "Traceback" not in response.text


def test_credentials_never_appear_in_status_or_error_responses() -> None:
    """Configured credentials and URLs never appear in API responses."""
    secret = "test-secret-never-expose"
    client = _make_client(secret=secret)

    for path in ("/api/health", "/api/models/status", "/api/unknown"):
        response = client.get(path)
        assert secret not in response.text
        assert "model.example.invalid" not in response.text


def test_startup_failure_never_exposes_credentials(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """Application startup failure on invalid config does not expose MODEL_API_KEY."""
    from backend.config import get_settings

    secret = "startup-secret-must-not-leak"
    monkeypatch.setenv("MODEL_API_KEY", secret)
    monkeypatch.setenv("MODEL_MODE", "live")
    get_settings.cache_clear()

    with pytest.raises(Exception) as exc_info:
        create_app()

    assert secret not in str(exc_info.value)
    assert secret not in caplog.text
    get_settings.cache_clear()


def test_no_outbound_model_api_requests_occur(monkeypatch: pytest.MonkeyPatch) -> None:
    """App startup and status endpoints make zero outbound network requests."""

    def _forbid_network(*args: object, **kwargs: object) -> None:
        raise AssertionError("Outbound network call is forbidden in mock mode")

    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", _forbid_network)
    monkeypatch.setattr(
        httpx.AsyncHTTPTransport, "handle_async_request", _forbid_network
    )
    monkeypatch.setattr(urllib.request, "urlopen", _forbid_network)
    monkeypatch.setattr(socket, "create_connection", _forbid_network)

    client = _make_client()
    assert client.get("/api/health").status_code == 200
    assert client.get("/api/models/status").status_code == 200


def test_hosted_app_same_origin_and_explicit_https_cors(tmp_path) -> None:
    """Hosted profile runs mock-only endpoints with same-origin default or explicit HTTPS CORS."""
    dist_dir = tmp_path / "dist"
    dist_dir.mkdir()
    (dist_dir / "index.html").write_text("<html><body>Demo</body></html>", encoding="utf-8")

    same_origin_settings = Settings(
        _env_file=None, app_env="hosted", port=10000, frontend_dist_dir=dist_dir
    )
    same_origin_client = TestClient(
        create_app(settings=same_origin_settings), raise_server_exceptions=False
    )
    assert same_origin_client.get("/api/health").json() == {"status": "ok"}
    assert same_origin_client.get("/api/models/status").json()["mode"] == "mock"

    cross_origin_resp = same_origin_client.get(
        "/api/health", headers={"Origin": "https://other.example"}
    )
    assert cross_origin_resp.status_code == 200
    assert "access-control-allow-origin" not in cross_origin_resp.headers

    explicit_cors_settings = Settings(
        _env_file=None,
        app_env="hosted",
        port=10000,
        cors_origins="https://autism-demo.onrender.com",  # type: ignore[arg-type]
        frontend_dist_dir=dist_dir,
    )
    explicit_client = TestClient(
        create_app(settings=explicit_cors_settings), raise_server_exceptions=False
    )
    allowed = explicit_client.get(
        "/api/health", headers={"Origin": "https://autism-demo.onrender.com"}
    )
    assert (
        allowed.headers.get("access-control-allow-origin")
        == "https://autism-demo.onrender.com"
    )
    blocked = explicit_client.get(
        "/api/health", headers={"Origin": "https://untrusted.example"}
    )
    assert "access-control-allow-origin" not in blocked.headers
