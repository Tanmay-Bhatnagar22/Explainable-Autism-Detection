"""Bounded media upload validation for JPEG/PNG images and MP4 videos."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from io import BytesIO
import logging
import math
import os
from pathlib import Path, PurePosixPath
import tempfile
import warnings

import cv2
from fastapi import Request, UploadFile
from PIL import Image, UnidentifiedImageError
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import UploadFile as StarletteUploadFile

try:
    from backend.config import Settings
except ImportError:
    from config import Settings

_logger = logging.getLogger("autism_detection.upload_validation")

CHUNK_SIZE_BYTES = 64 * 1024
MULTIPART_OVERHEAD_BYTES = 64 * 1024
MAX_IMAGE_PIXELS = 16_000_000
MAX_VIDEO_WIDTH = 4096
MAX_VIDEO_HEIGHT = 4096
MAX_VIDEO_FPS = 240.0
MAX_VIDEO_PROBE_FRAMES = 5

ALLOWED_IMAGE_EXTENSIONS = frozenset({".jpg", ".jpeg", ".png"})
ALLOWED_IMAGE_MIMES = frozenset({"image/jpeg", "image/jpg", "image/png"})
ALLOWED_VIDEO_EXTENSIONS = frozenset({".mp4"})
ALLOWED_VIDEO_MIMES = frozenset({"video/mp4"})
ALLOWED_MP4_MAJOR_BRANDS = frozenset(
    {
        b"isom",
        b"iso2",
        b"iso3",
        b"iso4",
        b"iso5",
        b"iso6",
        b"mp41",
        b"mp42",
        b"avc1",
        b"M4V ",
        b"M4A ",
        b"f4v ",
        b"dash",
    }
)


class RequestBodyTooLargeError(Exception):
    """Sentinel raised by ASGI middleware when streamed request bytes exceed the cap."""


class UploadValidationError(Exception):
    """Sanitized upload validation error mapped to an HTTP status and error code."""

    def __init__(self, status_code: int, code: str, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message


def _extract_extension(filename: str | None) -> str:
    """Safely extract lowercase file extension without using client path components."""
    if not filename:
        return ""
    normalized = filename.replace("\\", "/")
    basename = PurePosixPath(normalized).name
    return Path(basename).suffix.lower()


def _detect_image_format_from_bytes(header: bytes) -> str | None:
    """Detect JPEG or PNG from magic bytes."""
    if header.startswith(b"\xff\xd8\xff"):
        return "JPEG"
    if header.startswith(b"\x89PNG\r\n\x1a\n"):
        return "PNG"
    return None


def _is_valid_mp4_container(file_path: Path) -> bool:
    """Verify ISO Base Media File Format (MP4) ftyp box and major brand."""
    try:
        with open(file_path, "rb") as handle:
            header = handle.read(32)
    except OSError:
        return False

    if len(header) < 12:
        return False
    box_size = int.from_bytes(header[0:4], "big")
    box_type = header[4:8]
    major_brand = header[8:12]
    if box_type != b"ftyp" or (box_size < 12 and box_size != 1):
        return False
    return major_brand in ALLOWED_MP4_MAJOR_BRANDS


@asynccontextmanager
async def single_upload_file(request: Request) -> AsyncIterator[UploadFile]:
    """Parse multipart form, enforce one 'file' field, and close form on exit."""
    content_type = (request.headers.get("content-type") or "").lower()
    if not content_type.startswith("multipart/form-data"):
        raise UploadValidationError(
            422,
            "VALIDATION_ERROR",
            "Request must be multipart/form-data with a 'file' field.",
        )

    try:
        form = await request.form()
    except RequestBodyTooLargeError:
        raise
    except Exception:
        raise UploadValidationError(
            400,
            "INVALID_MULTIPART",
            "Malformed multipart upload request.",
        ) from None

    try:
        items = list(form.multi_items())
        if not items:
            raise UploadValidationError(
                422,
                "VALIDATION_ERROR",
                "Missing required 'file' upload field.",
            )

        if (
            len(items) != 1
            or items[0][0] != "file"
            or not isinstance(items[0][1], StarletteUploadFile)
        ):
            raise UploadValidationError(
                422,
                "VALIDATION_ERROR",
                "Exactly one 'file' upload field is required.",
            )

        yield items[0][1]
    finally:
        await form.close()


def _validate_image_bytes(
    data: bytes,
    extension: str,
    declared_mime: str,
) -> None:
    """Validate image magic bytes, format consistency, pixel bounds, and Pillow decode."""
    detected_format = _detect_image_format_from_bytes(data[:16])
    if detected_format is None:
        raise UploadValidationError(
            415, "UNSUPPORTED_MEDIA", "Choose a supported JPEG or PNG file."
        )

    if extension == ".png" and detected_format != "PNG":
        raise UploadValidationError(
            415, "UNSUPPORTED_MEDIA", "File extension does not match image content."
        )
    if extension in {".jpg", ".jpeg"} and detected_format != "JPEG":
        raise UploadValidationError(
            415, "UNSUPPORTED_MEDIA", "File extension does not match image content."
        )

    if declared_mime == "image/png" and detected_format != "PNG":
        raise UploadValidationError(
            415, "UNSUPPORTED_MEDIA", "Declared MIME type does not match image content."
        )
    if declared_mime in {"image/jpeg", "image/jpg"} and detected_format != "JPEG":
        raise UploadValidationError(
            415, "UNSUPPORTED_MEDIA", "Declared MIME type does not match image content."
        )

    previous_max_pixels = Image.MAX_IMAGE_PIXELS
    Image.MAX_IMAGE_PIXELS = MAX_IMAGE_PIXELS
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            bio = BytesIO(data)
            with Image.open(bio) as img:
                if img.format != detected_format:
                    raise UploadValidationError(
                        415, "UNSUPPORTED_MEDIA", "Unsupported image format."
                    )
                width, height = img.size
                if width <= 0 or height <= 0:
                    raise UploadValidationError(
                        400, "CORRUPT_MEDIA", "Uploaded image has invalid dimensions."
                    )
                if width * height > MAX_IMAGE_PIXELS:
                    raise UploadValidationError(
                        422,
                        "IMAGE_TOO_LARGE_DIMENSIONS",
                        "Image dimensions exceed the maximum 16 megapixel limit.",
                    )
                img.verify()

            bio.seek(0)
            with Image.open(bio) as img_decoded:
                img_decoded.load()
    except UploadValidationError:
        raise
    except (Image.DecompressionBombError, Image.DecompressionBombWarning):
        raise UploadValidationError(
            422,
            "IMAGE_TOO_LARGE_DIMENSIONS",
            "Image dimensions exceed the maximum allowed pixel count.",
        ) from None
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError, EOFError):
        raise UploadValidationError(
            400, "CORRUPT_MEDIA", "Uploaded image is corrupt or unreadable."
        ) from None
    finally:
        Image.MAX_IMAGE_PIXELS = previous_max_pixels


async def validate_image_upload(upload: UploadFile, settings: Settings) -> None:
    """Validate a JPEG/PNG upload with bounded chunked reading and Pillow decoding."""
    extension = _extract_extension(upload.filename)
    if extension not in ALLOWED_IMAGE_EXTENSIONS:
        raise UploadValidationError(
            415, "UNSUPPORTED_MEDIA", "Choose a supported JPEG or PNG file."
        )

    declared_mime = (upload.content_type or "").split(";")[0].strip().lower()
    if declared_mime and declared_mime not in ALLOWED_IMAGE_MIMES:
        raise UploadValidationError(
            415, "UNSUPPORTED_MEDIA", "Choose a supported JPEG or PNG file."
        )

    max_bytes = settings.max_image_bytes
    chunks: list[bytes] = []
    total_bytes = 0

    try:
        while True:
            chunk = await upload.read(CHUNK_SIZE_BYTES)
            if not chunk:
                break
            total_bytes += len(chunk)
            if total_bytes > max_bytes:
                raise UploadValidationError(
                    413,
                    "PAYLOAD_TOO_LARGE",
                    "Uploaded image exceeds the maximum allowed size.",
                )
            chunks.append(chunk)
    finally:
        await upload.close()

    if total_bytes == 0:
        raise UploadValidationError(
            400, "EMPTY_MEDIA", "Uploaded image file is empty."
        )

    data = b"".join(chunks)
    await run_in_threadpool(_validate_image_bytes, data, extension, declared_mime)


def _validate_video_file(
    temp_path: Path, max_duration_seconds: int
) -> None:
    """Validate MP4 container, stream metadata, duration, and bounded frame decode."""
    if not _is_valid_mp4_container(temp_path):
        raise UploadValidationError(
            415, "UNSUPPORTED_MEDIA", "Choose a supported MP4 video file."
        )

    cap = cv2.VideoCapture(str(temp_path))
    try:
        if not cap.isOpened():
            raise UploadValidationError(
                400, "CORRUPT_MEDIA", "Uploaded video could not be opened."
            )

        fps = float(cap.get(cv2.CAP_PROP_FPS))
        frame_count = float(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        width = float(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = float(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

        if (
            not math.isfinite(fps)
            or not math.isfinite(frame_count)
            or not math.isfinite(width)
            or not math.isfinite(height)
            or fps <= 0.0
            or fps > MAX_VIDEO_FPS
            or frame_count <= 0.0
            or width <= 0.0
            or height <= 0.0
        ):
            raise UploadValidationError(
                400,
                "CORRUPT_MEDIA",
                "Video duration or stream metadata could not be verified.",
            )

        if (
            width > MAX_VIDEO_WIDTH
            or height > MAX_VIDEO_HEIGHT
            or (width * height) > MAX_IMAGE_PIXELS
        ):
            raise UploadValidationError(
                422,
                "VIDEO_DIMENSIONS_EXCEEDED",
                "Video resolution exceeds maximum allowed dimensions.",
            )

        duration = frame_count / fps
        if not math.isfinite(duration) or duration <= 0.0:
            raise UploadValidationError(
                400,
                "CORRUPT_MEDIA",
                "Video duration could not be verified.",
            )
        if duration > float(max_duration_seconds):
            raise UploadValidationError(
                422,
                "VIDEO_DURATION_EXCEEDED",
                "Video duration exceeds the maximum allowed limit.",
            )

        frames_to_probe = min(int(frame_count), MAX_VIDEO_PROBE_FRAMES)
        decoded_frames = 0
        for _ in range(max(1, frames_to_probe)):
            ret, frame = cap.read()
            if not ret or frame is None or frame.size == 0:
                break
            decoded_frames += 1

        if decoded_frames == 0:
            raise UploadValidationError(
                400, "CORRUPT_MEDIA", "Uploaded video contains no decodable frames."
            )
    finally:
        cap.release()


async def validate_video_upload(upload: UploadFile, settings: Settings) -> None:
    """Validate an MP4 upload using bounded temp-file streaming and OpenCV."""
    extension = _extract_extension(upload.filename)
    if extension not in ALLOWED_VIDEO_EXTENSIONS:
        raise UploadValidationError(
            415, "UNSUPPORTED_MEDIA", "Choose a supported MP4 video file."
        )

    declared_mime = (upload.content_type or "").split(";")[0].strip().lower()
    if declared_mime and declared_mime not in ALLOWED_VIDEO_MIMES:
        raise UploadValidationError(
            415, "UNSUPPORTED_MEDIA", "Choose a supported MP4 video file."
        )

    max_bytes = settings.max_video_bytes
    total_bytes = 0
    temp_fd, temp_name = tempfile.mkstemp(prefix="ead_vid_", suffix=".mp4")
    temp_path = Path(temp_name)

    try:
        try:
            with os.fdopen(temp_fd, "wb") as handle:
                temp_fd = -1
                while True:
                    chunk = await upload.read(CHUNK_SIZE_BYTES)
                    if not chunk:
                        break
                    total_bytes += len(chunk)
                    if total_bytes > max_bytes:
                        raise UploadValidationError(
                            413,
                            "PAYLOAD_TOO_LARGE",
                            "Uploaded video exceeds the maximum allowed size.",
                        )
                    handle.write(chunk)
        finally:
            if temp_fd != -1:
                os.close(temp_fd)
            await upload.close()

        if total_bytes == 0:
            raise UploadValidationError(
                400, "EMPTY_MEDIA", "Uploaded video file is empty."
            )

        await run_in_threadpool(
            _validate_video_file, temp_path, settings.max_video_duration_seconds
        )
    finally:
        try:
            if temp_path.exists():
                temp_path.unlink()
        except OSError:
            _logger.warning("Failed to remove temporary validation file.")
