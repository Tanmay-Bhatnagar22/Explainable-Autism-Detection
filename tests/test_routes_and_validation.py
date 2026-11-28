"""Focused security and functional tests for prediction, metrics, and upload validation."""

from io import BytesIO
import math
import os
from pathlib import Path
import socket
import tempfile
import urllib.request

import cv2
from fastapi.testclient import TestClient
import httpx
import numpy as np
from PIL import Image
import pytest

from backend.config import Settings
from backend.main import create_app
from backend.services import upload_validation


def _make_client(
    max_image_size_mb: int = 5,
    max_video_size_mb: int = 25,
    max_video_duration_seconds: int = 30,
) -> TestClient:
    settings = Settings(
        _env_file=None,
        max_image_size_mb=max_image_size_mb,
        max_video_size_mb=max_video_size_mb,
        max_video_duration_seconds=max_video_duration_seconds,
    )
    return TestClient(create_app(settings=settings), raise_server_exceptions=False)


def _make_image_bytes(fmt: str, size: tuple[int, int] = (32, 32), color: str = "blue") -> bytes:
    buf = BytesIO()
    Image.new("RGB", size, color=color).save(buf, format=fmt)
    return buf.getvalue()


def _make_mp4_bytes(
    fps: float = 10.0,
    frame_count: int = 10,
    size: tuple[int, int] = (64, 64),
) -> bytes:
    fd, temp_name = tempfile.mkstemp(prefix="ead_test_", suffix=".mp4")
    os.close(fd)
    temp_path = Path(temp_name)
    try:
        writer = cv2.VideoWriter(
            str(temp_path),
            cv2.VideoWriter_fourcc(*"mp4v"),
            fps,
            size,
        )
        assert writer.isOpened(), "Failed to open cv2.VideoWriter for synthetic MP4"
        for idx in range(frame_count):
            frame = np.full((size[1], size[0], 3), (idx * 20) % 255, dtype=np.uint8)
            writer.write(frame)
        writer.release()
        data = temp_path.read_bytes()
        assert len(data) > 0, "Synthetic MP4 fixture generation produced empty file"
        return data
    finally:
        if temp_path.exists():
            temp_path.unlink()


def test_valid_jpeg_and_png_uploads_return_deterministic_mock_response() -> None:
    """Valid JPEG and PNG uploads succeed and return identical fixed mock responses."""
    client = _make_client()
    jpeg_bytes = _make_image_bytes("JPEG", size=(32, 32), color="red")
    png_bytes = _make_image_bytes("PNG", size=(48, 48), color="green")

    res_jpeg = client.post(
        "/api/predict/facial",
        files={"file": ("sample.jpg", jpeg_bytes, "image/jpeg")},
    )
    res_png = client.post(
        "/api/predict/facial",
        files={"file": ("sample.png", png_bytes, "image/png")},
    )

    assert res_jpeg.status_code == 200
    assert res_png.status_code == 200
    assert res_jpeg.json() == res_png.json()

    body = res_jpeg.json()
    assert body["mode"] == "mock"
    assert body["is_simulated"] is True
    assert body["branch"] == "facial"
    assert body["message"] == "Fixed example; not derived from uploaded media."
    assert body["explanation"] == {
        "kind": "unavailable",
        "reason": "Grad-CAM is not available in demo mode",
    }


def test_valid_mp4_upload_returns_deterministic_mock_response() -> None:
    """Valid synthetic MP4 uploads succeed with deterministic illustrative attention."""
    client = _make_client()
    mp4_1 = _make_mp4_bytes(fps=10.0, frame_count=10, size=(64, 64))
    mp4_2 = _make_mp4_bytes(fps=10.0, frame_count=15, size=(80, 60))

    res_1 = client.post(
        "/api/predict/behavioral",
        files={"file": ("clip1.mp4", mp4_1, "video/mp4")},
    )
    res_2 = client.post(
        "/api/predict/behavioral",
        files={"file": ("clip2.mp4", mp4_2, "video/mp4")},
    )

    assert res_1.status_code == 200
    assert res_2.status_code == 200
    assert res_1.json() == res_2.json()

    body = res_1.json()
    assert body["mode"] == "mock"
    assert body["is_simulated"] is True
    assert body["branch"] == "behavioral"
    assert body["explanation"]["kind"] == "illustrative_attention"
    assert len(body["explanation"]["weights"]) == 16
    assert sum(body["explanation"]["weights"]) == pytest.approx(1.0, abs=1e-5)


def test_research_metrics_endpoint_returns_documented_values() -> None:
    """GET /api/metrics returns static saved notebook metrics."""
    client = _make_client()
    res = client.get("/api/metrics")
    assert res.status_code == 200
    body = res.json()
    assert body["source"] == "notebook_saved_outputs"
    assert body["independently_verified"] is False
    assert body["facial"]["test_size"] == 900
    assert body["facial"]["accuracy"] == pytest.approx(0.41333333333333333)
    assert body["behavioral"]["test_size"] == 200
    assert body["behavioral"]["roc_auc"] == pytest.approx(0.7434895833333334)
    assert body["behavioral"]["asd_recall"] == pytest.approx(0.4519)
    assert body["behavioral_no_attention"]["accuracy"] == pytest.approx(0.54)


def test_missing_file_and_extra_fields_rejected() -> None:
    """Missing file, non-multipart, and extra upload fields return 422."""
    client = _make_client()

    res_json = client.post("/api/predict/facial", json={"not": "multipart"})
    assert res_json.status_code == 422
    assert res_json.json()["error"]["code"] == "VALIDATION_ERROR"

    res_empty_form = client.post("/api/predict/facial", data={"other": "value"})
    assert res_empty_form.status_code == 422
    assert res_empty_form.json()["error"]["code"] == "VALIDATION_ERROR"

    jpeg_bytes = _make_image_bytes("JPEG")
    res_extra = client.post(
        "/api/predict/facial",
        files=[
            ("file", ("a.jpg", jpeg_bytes, "image/jpeg")),
            ("extra", ("b.jpg", jpeg_bytes, "image/jpeg")),
        ],
    )
    assert res_extra.status_code == 422
    assert res_extra.json()["error"]["code"] == "VALIDATION_ERROR"


def test_malformed_multipart_rejected() -> None:
    """Malformed multipart payload returns sanitized 400 error."""
    client = _make_client()
    res = client.post(
        "/api/predict/facial",
        content=b"not-a-valid-multipart-body",
        headers={"Content-Type": "multipart/form-data; boundary=missingboundary"},
    )
    assert res.status_code == 400
    assert res.json()["error"]["code"] == "INVALID_MULTIPART"


def test_empty_file_rejected_for_both_branches() -> None:
    """Zero-byte image and video uploads return 400 EMPTY_MEDIA."""
    client = _make_client()

    res_img = client.post(
        "/api/predict/facial",
        files={"file": ("empty.jpg", b"", "image/jpeg")},
    )
    assert res_img.status_code == 400
    assert res_img.json()["error"]["code"] == "EMPTY_MEDIA"

    res_vid = client.post(
        "/api/predict/behavioral",
        files={"file": ("empty.mp4", b"", "video/mp4")},
    )
    assert res_vid.status_code == 400
    assert res_vid.json()["error"]["code"] == "EMPTY_MEDIA"


def test_unsupported_extension_mime_and_content_mismatch_rejected() -> None:
    """Unsupported extensions, MIME types, and content mismatches return 415."""
    client = _make_client()
    jpeg_bytes = _make_image_bytes("JPEG")
    png_bytes = _make_image_bytes("PNG")
    mp4_bytes = _make_mp4_bytes()

    # Unsupported extension
    res_ext = client.post(
        "/api/predict/facial",
        files={"file": ("anim.gif", jpeg_bytes, "image/jpeg")},
    )
    assert res_ext.status_code == 415
    assert res_ext.json()["error"]["code"] == "UNSUPPORTED_MEDIA"

    # Unsupported MIME
    res_mime = client.post(
        "/api/predict/facial",
        files={"file": ("image.jpg", jpeg_bytes, "text/plain")},
    )
    assert res_mime.status_code == 415
    assert res_mime.json()["error"]["code"] == "UNSUPPORTED_MEDIA"

    # PNG bytes disguised as JPEG
    res_mismatch_img = client.post(
        "/api/predict/facial",
        files={"file": ("fake.jpg", png_bytes, "image/jpeg")},
    )
    assert res_mismatch_img.status_code == 415
    assert res_mismatch_img.json()["error"]["code"] == "UNSUPPORTED_MEDIA"

    # Unsupported video extension
    res_vid_ext = client.post(
        "/api/predict/behavioral",
        files={"file": ("clip.avi", mp4_bytes, "video/mp4")},
    )
    assert res_vid_ext.status_code == 415
    assert res_vid_ext.json()["error"]["code"] == "UNSUPPORTED_MEDIA"

    # Non-MP4 container bytes disguised as .mp4
    fake_avi = b"RIFF\x00\x00\x00\x00AVI LIST" + b"\x00" * 64
    res_vid_mismatch = client.post(
        "/api/predict/behavioral",
        files={"file": ("fake.mp4", fake_avi, "video/mp4")},
    )
    assert res_vid_mismatch.status_code == 415
    assert res_vid_mismatch.json()["error"]["code"] == "UNSUPPORTED_MEDIA"


def test_corrupted_image_and_corrupted_video_rejected() -> None:
    """Corrupted JPEG and corrupted MP4 return 400 CORRUPT_MEDIA."""
    client = _make_client()

    corrupt_jpeg = b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01corrupted-bytes"
    res_img = client.post(
        "/api/predict/facial",
        files={"file": ("bad.jpg", corrupt_jpeg, "image/jpeg")},
    )
    assert res_img.status_code == 400
    assert res_img.json()["error"]["code"] == "CORRUPT_MEDIA"

    corrupt_mp4 = b"\x00\x00\x00\x1cftypisom\x00\x00\x02\x00" + b"\xff" * 128
    res_vid = client.post(
        "/api/predict/behavioral",
        files={"file": ("bad.mp4", corrupt_mp4, "video/mp4")},
    )
    assert res_vid.status_code == 400
    assert res_vid.json()["error"]["code"] == "CORRUPT_MEDIA"


def test_oversized_image_and_video_rejected_and_content_length_not_trusted() -> None:
    """Oversized uploads fail with 413 even when Content-Length is omitted or forged."""
    import asyncio
    import json as _json

    client = _make_client(max_image_size_mb=1, max_video_size_mb=1)

    # > 1 MiB payload (just over 1 MiB + 64 KiB multipart overhead)
    oversized_img = b"\xff\xd8\xff" + b"\x00" * (1024 * 1024 + 128 * 1024)
    res_img = client.post(
        "/api/predict/facial",
        files={"file": ("big.jpg", oversized_img, "image/jpeg")},
    )
    assert res_img.status_code == 413
    assert res_img.json()["error"]["code"] == "PAYLOAD_TOO_LARGE"

    # Streamed ASGI request with forged small Content-Length (100) and > 1 MiB body
    settings = Settings(_env_file=None, max_video_size_mb=1)
    app = create_app(settings=settings)
    first_chunk = (
        b"--testboundary\r\n"
        b'Content-Disposition: form-data; name="file"; filename="big.mp4"\r\n'
        b"Content-Type: video/mp4\r\n\r\n"
        + b"\x00" * (256 * 1024)
    )
    chunk = b"\x00" * (256 * 1024)
    chunks = [first_chunk, chunk, chunk, chunk, chunk]  # > 1 MiB + 64 KiB

    async def _run_asgi_forged_content_length() -> tuple[int, dict[str, object]]:
        sent_messages: list[dict[str, object]] = []
        idx = 0

        async def receive() -> dict[str, object]:
            nonlocal idx
            if idx < len(chunks):
                body = chunks[idx]
                idx += 1
                return {"type": "http.request", "body": body, "more_body": idx < len(chunks)}
            return {"type": "http.request", "body": b"", "more_body": False}

        async def send(message: dict[str, object]) -> None:
            sent_messages.append(message)

        scope = {
            "type": "http",
            "asgi": {"version": "3.0"},
            "http_version": "1.1",
            "method": "POST",
            "scheme": "http",
            "path": "/api/predict/behavioral",
            "query_string": b"",
            "server": ("127.0.0.1", 8000),
            "headers": [
                (b"content-length", b"100"),
                (b"content-type", b"multipart/form-data; boundary=testboundary"),
            ],
        }
        await app(scope, receive, send)
        status = int(sent_messages[0]["status"])  # type: ignore[arg-type]
        body = _json.loads(sent_messages[1]["body"])  # type: ignore[arg-type]
        return status, body

    status, body = asyncio.run(_run_asgi_forged_content_length())
    assert status == 413
    assert body["error"]["code"] == "PAYLOAD_TOO_LARGE"  # type: ignore[index]


def test_video_exceeding_duration_limit_rejected() -> None:
    """MP4 exceeding configured max_video_duration_seconds returns 422."""
    client = _make_client(max_video_duration_seconds=1)
    two_second_mp4 = _make_mp4_bytes(fps=10.0, frame_count=20)

    res = client.post(
        "/api/predict/behavioral",
        files={"file": ("long.mp4", two_second_mp4, "video/mp4")},
    )
    assert res.status_code == 422
    assert res.json()["error"]["code"] == "VIDEO_DURATION_EXCEEDED"


def test_invalid_or_unreliable_video_metadata_rejected(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Unavailable, zero, or NaN video metadata fails closed with 400."""

    class _BadCapture:
        def isOpened(self) -> bool:
            return True

        def get(self, prop: int) -> float:
            if prop == cv2.CAP_PROP_FPS:
                return math.nan
            return 10.0

        def read(self) -> tuple[bool, None]:
            return False, None

        def release(self) -> None:
            return None

    monkeypatch.setattr(upload_validation.cv2, "VideoCapture", lambda _: _BadCapture())

    client = _make_client()
    mp4_bytes = _make_mp4_bytes()
    res = client.post(
        "/api/predict/behavioral",
        files={"file": ("nan_fps.mp4", mp4_bytes, "video/mp4")},
    )
    assert res.status_code == 400
    assert res.json()["error"]["code"] == "CORRUPT_MEDIA"


def test_image_decompression_bomb_protection(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Images exceeding the pixel limit trigger 422 decompression-bomb protection."""
    monkeypatch.setattr(upload_validation, "MAX_IMAGE_PIXELS", 100)
    client = _make_client()
    img_bytes = _make_image_bytes("PNG", size=(20, 20))  # 400 pixels > 100

    res = client.post(
        "/api/predict/facial",
        files={"file": ("bomb.png", img_bytes, "image/png")},
    )
    assert res.status_code == 422
    assert res.json()["error"]["code"] == "IMAGE_TOO_LARGE_DIMENSIONS"


def test_path_traversal_filenames_ignored_and_not_exposed() -> None:
    """Client path traversal filenames never touch the filesystem or appear in responses."""
    client = _make_client()
    jpeg_bytes = _make_image_bytes("JPEG")

    res_ok = client.post(
        "/api/predict/facial",
        files={"file": ("../../etc/passwd.jpg", jpeg_bytes, "image/jpeg")},
    )
    assert res_ok.status_code == 200
    assert "passwd" not in res_ok.text

    res_bad = client.post(
        "/api/predict/facial",
        files={"file": ("../../etc/passwd", jpeg_bytes, "image/jpeg")},
    )
    assert res_bad.status_code == 415
    assert "passwd" not in res_bad.text
    assert "/etc/" not in res_bad.text


def test_temporary_files_cleaned_up_on_success_validation_failure_and_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Temporary files created during video validation are deleted in all outcomes."""
    created_paths: list[Path] = []
    real_mkstemp = tempfile.mkstemp

    def _tracking_mkstemp(*args: object, **kwargs: object) -> tuple[int, str]:
        fd, name = real_mkstemp(*args, **kwargs)  # type: ignore[arg-type]
        created_paths.append(Path(name))
        return fd, name

    client = _make_client(max_video_duration_seconds=1)
    valid_mp4 = _make_mp4_bytes(fps=10.0, frame_count=5)
    long_mp4 = _make_mp4_bytes(fps=10.0, frame_count=20)

    monkeypatch.setattr(upload_validation.tempfile, "mkstemp", _tracking_mkstemp)

    # 1. Success
    assert client.post(
        "/api/predict/behavioral",
        files={"file": ("ok.mp4", valid_mp4, "video/mp4")},
    ).status_code == 200

    # 2. Validation failure
    assert client.post(
        "/api/predict/behavioral",
        files={"file": ("long.mp4", long_mp4, "video/mp4")},
    ).status_code == 422

    # 3. Unexpected internal failure during validation
    def _boom(*args: object, **kwargs: object) -> None:
        raise RuntimeError("unexpected decoder crash")

    monkeypatch.setattr(upload_validation, "_validate_video_file", _boom)
    res_err = client.post(
        "/api/predict/behavioral",
        files={"file": ("err.mp4", valid_mp4, "video/mp4")},
    )
    assert res_err.status_code == 500
    assert res_err.json()["error"]["code"] == "INTERNAL_ERROR"
    assert "unexpected decoder crash" not in res_err.text

    assert len(created_paths) == 3
    for path in created_paths:
        assert not path.exists(), f"Temporary file was not cleaned up: {path}"


def test_prediction_and_metrics_routes_make_no_outbound_network_calls(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Prediction, metrics, health, and status endpoints make zero outbound network calls."""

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
    assert client.get("/api/metrics").status_code == 200
    assert (
        client.post(
            "/api/predict/facial",
            files={"file": ("ok.jpg", _make_image_bytes("JPEG"), "image/jpeg")},
        ).status_code
        == 200
    )
    assert client.post(
        "/api/predict/behavioral",
        files={"file": ("ok.mp4", _make_mp4_bytes(), "video/mp4")},
    ).status_code == 200


def test_openapi_documents_multipart_upload_and_error_responses() -> None:
    """OpenAPI schema exposes multipart/form-data binary 'file' upload and error responses."""
    client = _make_client()
    openapi_res = client.get("/openapi.json")
    assert openapi_res.status_code == 200
    schema = openapi_res.json()

    for path in ("/api/predict/facial", "/api/predict/behavioral"):
        post_spec = schema["paths"][path]["post"]
        request_body = post_spec["requestBody"]
        assert request_body["required"] is True
        multipart_schema = request_body["content"]["multipart/form-data"]["schema"]
        assert multipart_schema["required"] == ["file"]
        assert multipart_schema["properties"]["file"]["type"] == "string"
        assert multipart_schema["properties"]["file"]["format"] == "binary"
        for err_status in ("400", "413", "415", "422", "500"):
            assert err_status in post_spec["responses"]

    docs_res = client.get("/docs")
    assert docs_res.status_code == 200
    assert "SwaggerUIBundle" in docs_res.text


def test_video_exceeding_resolution_limit_rejected(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Videos exceeding 4096x4096 or 16 MP fail with 422 VIDEO_DIMENSIONS_EXCEEDED."""

    class _HugeVideoCapture:
        def isOpened(self) -> bool:
            return True

        def get(self, prop: int) -> float:
            if prop == cv2.CAP_PROP_FPS:
                return 10.0
            if prop == cv2.CAP_PROP_FRAME_COUNT:
                return 10.0
            if prop in (cv2.CAP_PROP_FRAME_WIDTH, cv2.CAP_PROP_FRAME_HEIGHT):
                return 5000.0
            return 0.0

        def release(self) -> None:
            return None

    monkeypatch.setattr(upload_validation.cv2, "VideoCapture", lambda _: _HugeVideoCapture())
    client = _make_client()
    res = client.post(
        "/api/predict/behavioral",
        files={"file": ("huge.mp4", _make_mp4_bytes(), "video/mp4")},
    )
    assert res.status_code == 422
    assert res.json()["error"]["code"] == "VIDEO_DIMENSIONS_EXCEEDED"


def test_cors_headers_preserved_on_rejected_uploads() -> None:
    """Allowed local origin receives CORS header even on 413/415 rejected uploads."""
    client = _make_client(max_image_size_mb=1)
    oversized_img = b"\xff\xd8\xff" + b"\x00" * (1024 * 1024 + 128 * 1024)

    res_allowed = client.post(
        "/api/predict/facial",
        files={"file": ("big.jpg", oversized_img, "image/jpeg")},
        headers={"Origin": "http://localhost:5173"},
    )
    assert res_allowed.status_code == 413
    assert (
        res_allowed.headers.get("access-control-allow-origin")
        == "http://localhost:5173"
    )

    res_blocked = client.post(
        "/api/predict/facial",
        files={"file": ("big.jpg", oversized_img, "image/jpeg")},
        headers={"Origin": "https://evil.example"},
    )
    assert res_blocked.status_code == 413
    assert "access-control-allow-origin" not in res_blocked.headers


def test_absent_content_length_and_cancelled_upload_cleanup(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Absent Content-Length enforces 413 and client cancellation cleans up temp files."""
    import asyncio
    import json as _json

    settings = Settings(_env_file=None, max_video_size_mb=1)
    app = create_app(settings=settings)
    first_chunk = (
        b"--testboundary\r\n"
        b'Content-Disposition: form-data; name="file"; filename="big.mp4"\r\n'
        b"Content-Type: video/mp4\r\n\r\n"
        + b"\x00" * (256 * 1024)
    )
    chunk = b"\x00" * (256 * 1024)
    chunks = [first_chunk, chunk, chunk, chunk, chunk]

    async def _run_absent_content_length() -> tuple[int, dict[str, object]]:
        sent_messages: list[dict[str, object]] = []
        idx = 0

        async def receive() -> dict[str, object]:
            nonlocal idx
            if idx < len(chunks):
                body = chunks[idx]
                idx += 1
                return {"type": "http.request", "body": body, "more_body": idx < len(chunks)}
            return {"type": "http.request", "body": b"", "more_body": False}

        async def send(message: dict[str, object]) -> None:
            sent_messages.append(message)

        scope = {
            "type": "http",
            "asgi": {"version": "3.0"},
            "http_version": "1.1",
            "method": "POST",
            "scheme": "http",
            "path": "/api/predict/behavioral",
            "query_string": b"",
            "server": ("127.0.0.1", 8000),
            "headers": [
                (b"content-type", b"multipart/form-data; boundary=testboundary"),
            ],
        }
        await app(scope, receive, send)
        return (
            int(sent_messages[0]["status"]),  # type: ignore[arg-type]
            _json.loads(sent_messages[1]["body"]),  # type: ignore[arg-type]
        )

    status, body = asyncio.run(_run_absent_content_length())
    assert status == 413
    assert body["error"]["code"] == "PAYLOAD_TOO_LARGE"  # type: ignore[index]

    # Cancellation during video validation cleans up temp file
    created_paths: list[Path] = []
    real_mkstemp = tempfile.mkstemp

    def _tracking_mkstemp(*args: object, **kwargs: object) -> tuple[int, str]:
        fd, name = real_mkstemp(*args, **kwargs)  # type: ignore[arg-type]
        created_paths.append(Path(name))
        return fd, name

    valid_mp4 = _make_mp4_bytes(fps=10.0, frame_count=5)
    monkeypatch.setattr(upload_validation.tempfile, "mkstemp", _tracking_mkstemp)

    def _cancel(*args: object, **kwargs: object) -> None:
        raise asyncio.CancelledError()

    monkeypatch.setattr(upload_validation, "_validate_video_file", _cancel)

    client = _make_client()
    res_cancel = client.post(
        "/api/predict/behavioral",
        files={"file": ("cancel.mp4", valid_mp4, "video/mp4")},
    )
    assert res_cancel.status_code == 500
    assert len(created_paths) == 1
    assert not created_paths[0].exists()
