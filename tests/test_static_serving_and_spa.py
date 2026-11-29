"""Tests for Step 10.7: hosted static serving, SPA fallback, security headers, and startup."""

from pathlib import Path

from fastapi.testclient import TestClient
import pytest

from backend import start
from backend.config import Settings
from backend.main import create_app


@pytest.fixture()
def isolated_dist(tmp_path: Path) -> Path:
    """Create an isolated temporary frontend dist directory."""
    dist = tmp_path / "dist"
    assets = dist / "assets"
    assets.mkdir(parents=True)
    (dist / "index.html").write_text(
        "<!doctype html><html><body><div id='root'>SPA</div></body></html>",
        encoding="utf-8",
    )
    (assets / "index-abc123.js").write_text("console.log('app');", encoding="utf-8")
    (assets / "index-def456.css").write_text("body{margin:0;}", encoding="utf-8")
    (assets / "sample-789.svg").write_text("<svg></svg>", encoding="utf-8")
    (dist / "favicon.ico").write_bytes(b"\x00\x00\x01\x00")
    return dist


def _make_hosted_spa_client(dist_dir: Path) -> TestClient:
    settings = Settings(
        _env_file=None,
        app_env="hosted",
        port=10000,
        frontend_dist_dir=dist_dir,
    )
    return TestClient(create_app(settings=settings), raise_server_exceptions=False)


def test_hosted_serves_root_and_spa_routes_with_no_cache_and_security_headers(
    isolated_dist: Path,
) -> None:
    """Root, SPA routes, and unknown frontend routes serve index.html with security headers."""
    client = _make_hosted_spa_client(isolated_dist)

    for route in ("/", "/facial", "/behavioral", "/research", "/about", "/unknown-spa-page"):
        resp = client.get(route, headers={"Accept": "text/html,application/xhtml+xml"})
        assert resp.status_code == 200
        assert "<div id='root'>SPA</div>" in resp.text
        assert resp.headers.get("cache-control") == "no-cache"
        assert resp.headers.get("x-content-type-options") == "nosniff"
        assert resp.headers.get("x-frame-options") == "DENY"
        assert resp.headers.get("referrer-policy") == "strict-origin-when-cross-origin"
        assert "script-src 'self'" in (resp.headers.get("content-security-policy") or "")


def test_hosted_serves_hashed_and_unhashed_static_assets_with_appropriate_caching(
    isolated_dist: Path,
) -> None:
    """Hashed /assets/* receive immutable caching; unhashed root files receive bounded caching."""
    client = _make_hosted_spa_client(isolated_dist)

    js_resp = client.get("/assets/index-abc123.js")
    assert js_resp.status_code == 200
    assert "console.log('app');" in js_resp.text
    assert js_resp.headers.get("cache-control") == "public, max-age=31536000, immutable"
    assert js_resp.headers.get("x-content-type-options") == "nosniff"

    css_resp = client.get("/assets/index-def456.css")
    assert css_resp.status_code == 200
    assert css_resp.headers.get("cache-control") == "public, max-age=31536000, immutable"

    svg_resp = client.get("/assets/sample-789.svg")
    assert svg_resp.status_code == 200
    assert svg_resp.headers.get("cache-control") == "public, max-age=31536000, immutable"

    ico_resp = client.get("/favicon.ico")
    assert ico_resp.status_code == 200
    assert ico_resp.headers.get("cache-control") == "public, max-age=3600"


def test_missing_static_assets_and_unknown_api_routes_return_404_json(
    isolated_dist: Path,
) -> None:
    """Missing assets and unknown /api/* routes return 404 JSON, never index.html."""
    client = _make_hosted_spa_client(isolated_dist)

    for path in ("/assets/missing.js", "/missing.css", "/api", "/api/does-not-exist"):
        resp = client.get(path)
        assert resp.status_code == 404
        assert resp.json()["error"]["code"] == "NOT_FOUND"
        assert "SPA" not in resp.text


def test_api_precedence_and_hosted_upload_restrictions_preserved(
    isolated_dist: Path,
) -> None:
    """API routes and hosted 403 upload restrictions retain precedence over SPA fallback."""
    client = _make_hosted_spa_client(isolated_dist)

    assert client.get("/api/health").json() == {"status": "ok"}
    assert client.get("/api/models/status").json()["uploads_allowed"] is False
    assert client.post("/api/demo/facial").status_code == 200
    assert client.post("/api/demo/behavioral").status_code == 200

    upload_resp = client.post(
        "/api/predict/facial",
        files={"file": ("sample.jpg", b"fake", "image/jpeg")},
    )
    assert upload_resp.status_code == 403
    assert upload_resp.json()["error"]["code"] == "UPLOADS_DISABLED"


def test_invalid_http_methods_on_spa_routes_return_405_json(
    isolated_dist: Path,
) -> None:
    """Invalid HTTP methods on SPA routes return 405 JSON, not index.html."""
    client = _make_hosted_spa_client(isolated_dist)

    for method, path in (("POST", "/facial"), ("PUT", "/about"), ("DELETE", "/")):
        resp = client.request(method, path)
        assert resp.status_code == 405
        assert resp.json()["error"]["code"] == "METHOD_NOT_ALLOWED"


@pytest.mark.parametrize(
    "path",
    [
        "/../backend/config.py",
        "/assets/../../backend/config.py",
        "/%2e%2e/backend/config.py",
        "/.env",
        "/.env.example",
        "/backend/config.py",
        "/notebooks/test.ipynb",
    ],
)
def test_path_traversal_and_sensitive_files_blocked(
    isolated_dist: Path, path: str
) -> None:
    """Directory traversal and sensitive repository paths return 404, never file contents."""
    client = _make_hosted_spa_client(isolated_dist)
    resp = client.get(path)
    assert resp.status_code == 404
    assert "Settings" not in resp.text


def test_hosted_startup_fails_when_frontend_artifacts_missing(tmp_path: Path) -> None:
    """Hosted mode fails startup clearly when frontend_dist_dir or index.html is missing."""
    missing_dir = tmp_path / "does-not-exist"
    with pytest.raises(RuntimeError, match="Frontend production build artifacts"):
        create_app(
            settings=Settings(
                _env_file=None, app_env="hosted", frontend_dist_dir=missing_dir
            )
        )

    empty_dir = tmp_path / "empty-dist"
    empty_dir.mkdir()
    with pytest.raises(RuntimeError, match="Frontend production build artifacts"):
        create_app(
            settings=Settings(
                _env_file=None, app_env="hosted", frontend_dist_dir=empty_dir
            )
        )


def test_local_development_starts_without_frontend_build_artifacts(
    tmp_path: Path,
) -> None:
    """Local development/test mode does not require frontend_dist_dir to exist."""
    missing_dir = tmp_path / "missing-dist"
    app = create_app(
        settings=Settings(
            _env_file=None, app_env="development", frontend_dist_dir=missing_dir
        )
    )
    client = TestClient(app)
    assert client.get("/api/health").json() == {"status": "ok"}


def test_production_startup_entrypoint_uses_validated_host_and_port(
    monkeypatch: pytest.MonkeyPatch, isolated_dist: Path
) -> None:
    """backend.start.main() passes validated Settings host, dynamic port, and workers=1 to uvicorn."""
    captured: dict[str, object] = {}

    def _fake_run(app: object, **kwargs: object) -> None:
        captured["app"] = app
        captured["kwargs"] = kwargs

    monkeypatch.setenv("APP_ENV", "hosted")
    monkeypatch.setenv("PORT", "10000")
    monkeypatch.setenv("FRONTEND_DIST_DIR", str(isolated_dist))
    start.get_settings.cache_clear()
    monkeypatch.setattr(start.uvicorn, "run", _fake_run)

    try:
        start.main()
    finally:
        start.get_settings.cache_clear()

    assert captured["kwargs"] == {
        "host": "0.0.0.0",
        "port": 10000,
        "workers": 1,
        "reload": False,
        "log_level": "info",
    }
