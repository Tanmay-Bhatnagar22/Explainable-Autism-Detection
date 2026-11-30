"""Tests for Step 10.6: hosted upload rejection, capability discovery, demo routes, and rate limiting."""

from pathlib import Path
import socket
import tempfile
import urllib.request

from fastapi.testclient import TestClient
import httpx
import pytest

from backend.config import Settings
from backend.main import create_app
from backend.services.rate_limiter import BoundedRateLimiter


@pytest.fixture(scope="module")
def _hosted_dist_dir() -> Path:
    with tempfile.TemporaryDirectory(prefix="ead_dist_") as tmp:
        dist = Path(tmp) / "dist"
        dist.mkdir()
        (dist / "index.html").write_text("<html><body>Hosted Demo</body></html>", encoding="utf-8")
        yield dist


def _make_hosted_client(
    dist_dir: Path,
    *,
    app_env: str = "hosted",
    rate_limit_requests: int = 30,
    rate_limit_window: int = 60,
) -> TestClient:
    settings = Settings(
        _env_file=None,
        app_env=app_env,  # type: ignore[arg-type]
        demo_rate_limit_requests=rate_limit_requests,
        demo_rate_limit_window_seconds=rate_limit_window,
        frontend_dist_dir=dist_dir,
    )
    return TestClient(create_app(settings=settings), raise_server_exceptions=False)


def test_capability_discovery_reflects_local_and_hosted_profiles(_hosted_dist_dir: Path) -> None:
    """GET /api/models/status reports uploads_allowed=True locally and False in hosted mode."""
    local_client = TestClient(create_app(settings=Settings(_env_file=None)))
    local_status = local_client.get("/api/models/status").json()
    assert local_status["uploads_allowed"] is True
    assert local_status["sample_demo_available"] is True

    for env_name in ("hosted", "production"):
        hosted_client = _make_hosted_client(_hosted_dist_dir, app_env=env_name)
        hosted_status = hosted_client.get("/api/models/status").json()
        assert hosted_status == {
            "mode": "mock",
            "live_available": False,
            "facial_available": True,
            "behavioral_available": True,
            "gradcam_available": False,
            "attention_kind": "illustrative",
            "uploads_allowed": False,
            "sample_demo_available": True,
        }


@pytest.mark.parametrize(
    "path",
    [
        "/api/predict/facial",
        "/api/predict/facial/",
        "/api/predict//facial/",
        "/api/predict/behavioral",
        "/api/predict/behavioral/",
        "/api/predict/./behavioral/",
    ],
)
def test_hosted_uploads_rejected_before_multipart_parsing_and_media_processing(
    monkeypatch: pytest.MonkeyPatch, _hosted_dist_dir: Path, path: str
) -> None:
    """Hosted mode rejects /api/predict/* with 403 UPLOADS_DISABLED before parsing or decoding."""

    def _forbid(*args: object, **kwargs: object) -> None:
        raise AssertionError("Upload parsing, temp files, decoding, or mock service must not run")

    monkeypatch.setattr("backend.routes.predict.single_upload_file", _forbid)
    monkeypatch.setattr("backend.routes.predict.validate_image_upload", _forbid)
    monkeypatch.setattr("backend.routes.predict.validate_video_upload", _forbid)
    monkeypatch.setattr("backend.routes.predict.get_facial_mock_response", _forbid)
    monkeypatch.setattr("backend.routes.predict.get_behavioral_mock_response", _forbid)
    monkeypatch.setattr("tempfile.mkstemp", _forbid)

    client = _make_hosted_client(_hosted_dist_dir)
    response = client.post(
        path,
        files={"file": ("sample.jpg", b"not-even-parsed", "image/jpeg")},
        headers={"X-Allow-Uploads": "true"},
        params={"uploads": "true"},
    )
    assert response.status_code == 403
    assert response.json() == {
        "error": {
            "code": "UPLOADS_DISABLED",
            "message": "Arbitrary media uploads are disabled in hosted demonstration mode.",
        }
    }


def test_hosted_demo_endpoints_return_validated_mock_responses_without_network_or_decoding(
    monkeypatch: pytest.MonkeyPatch, _hosted_dist_dir: Path
) -> None:
    """POST /api/demo/facial and /api/demo/behavioral return mock fixtures with zero network or decoding."""

    def _forbid(*args: object, **kwargs: object) -> None:
        raise AssertionError("Network calls and media decoding are forbidden on /api/demo/*")

    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", _forbid)
    monkeypatch.setattr(httpx.AsyncHTTPTransport, "handle_async_request", _forbid)
    monkeypatch.setattr(urllib.request, "urlopen", _forbid)
    monkeypatch.setattr(socket, "create_connection", _forbid)
    monkeypatch.setattr("PIL.Image.open", _forbid)
    monkeypatch.setattr("cv2.VideoCapture", _forbid)

    client = _make_hosted_client(_hosted_dist_dir)

    facial = client.post("/api/demo/facial")
    assert facial.status_code == 200
    facial_data = facial.json()
    assert facial_data["mode"] == "mock"
    assert facial_data["is_simulated"] is True
    assert facial_data["branch"] == "facial"
    assert facial_data["explanation"]["kind"] == "unavailable"

    behavioral = client.post("/api/demo/behavioral")
    assert behavioral.status_code == 200
    behavioral_data = behavioral.json()
    assert behavioral_data["mode"] == "mock"
    assert behavioral_data["is_simulated"] is True
    assert behavioral_data["branch"] == "behavioral"
    assert behavioral_data["explanation"]["kind"] == "illustrative_attention"
    assert len(behavioral_data["explanation"]["weights"]) == 16


@pytest.mark.parametrize("path", ["/api/demo/facial", "/api/demo/behavioral"])
def test_demo_endpoints_reject_unexpected_and_oversized_payloads(
    _hosted_dist_dir: Path, path: str
) -> None:
    """Demo endpoints reject non-empty payloads (400) and oversized payloads (413)."""
    client = _make_hosted_client(_hosted_dist_dir)

    small_body = client.post(path, json={"image_url": "https://example.com/a.jpg"})
    assert small_body.status_code == 400
    assert small_body.json()["error"]["code"] == "INVALID_REQUEST"

    oversized_body = client.post(path, content=b"x" * 2048)
    assert oversized_body.status_code == 413
    assert oversized_body.json()["error"]["code"] == "PAYLOAD_TOO_LARGE"


def test_hosted_demo_rate_limiter_enforces_429_and_bounded_keys(
    _hosted_dist_dir: Path,
) -> None:
    """Hosted /api/demo/* enforces 429 RATE_LIMITED and BoundedRateLimiter caps stored keys."""
    client = _make_hosted_client(
        _hosted_dist_dir, rate_limit_requests=2, rate_limit_window=60
    )
    assert client.post("/api/demo/facial").status_code == 200
    assert client.post("/api/demo/behavioral").status_code == 200

    limited = client.post("/api/demo/facial")
    assert limited.status_code == 429
    assert limited.json()["error"]["code"] == "RATE_LIMITED"
    assert "retry-after" in {k.lower() for k in limited.headers.keys()}

    limiter = BoundedRateLimiter(max_requests=2, window_seconds=60, max_keys=3)
    for ip in ("10.0.0.1", "10.0.0.2", "10.0.0.3", "10.0.0.4"):
        allowed, _ = limiter.check(ip, now=100.0)
        assert allowed is True
    assert len(limiter._buckets) == 3
