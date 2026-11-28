"""Deterministic mock service returning validated demonstration fixtures."""

import logging
from pathlib import Path
from typing import TypeVar

from pydantic import BaseModel, ValidationError

try:
    from backend.schemas.analysis import (
        BehavioralAnalysisResponse,
        FacialAnalysisResponse,
    )
    from backend.schemas.metrics import ResearchMetricsResponse
except ImportError:
    from schemas.analysis import (
        BehavioralAnalysisResponse,
        FacialAnalysisResponse,
    )
    from schemas.metrics import ResearchMetricsResponse

MOCKS_DIR = Path(__file__).resolve().parent.parent / "mocks"
_logger = logging.getLogger("autism_detection.mock_service")

SchemaT = TypeVar("SchemaT", bound=BaseModel)


class MockServiceError(Exception):
    """Sanitized error raised when a mock fixture is missing or invalid."""


def _load_fixture(
    filename: str,
    schema: type[SchemaT],
    mocks_dir: Path | None = None,
) -> SchemaT:
    """Load and validate a JSON fixture, returning an independent model copy."""
    base_dir = mocks_dir if mocks_dir is not None else MOCKS_DIR
    fixture_path = base_dir / filename

    try:
        raw_text = fixture_path.read_text(encoding="utf-8")
        validated = schema.model_validate_json(raw_text)
    except OSError:
        _logger.error("Mock fixture unavailable: %s", filename)
        raise MockServiceError("Demonstration fixture is unavailable.") from None
    except (ValueError, ValidationError):
        _logger.error("Mock fixture failed schema validation: %s", filename)
        raise MockServiceError("Demonstration fixture is invalid.") from None

    return validated.model_copy(deep=True)


def get_facial_mock_response(
    mocks_dir: Path | None = None,
) -> FacialAnalysisResponse:
    """Return a validated, independent facial emotion demonstration response."""
    return _load_fixture("facial_response.json", FacialAnalysisResponse, mocks_dir)


def get_behavioral_mock_response(
    mocks_dir: Path | None = None,
) -> BehavioralAnalysisResponse:
    """Return a validated, independent behavioral demonstration response."""
    return _load_fixture(
        "behavioral_response.json", BehavioralAnalysisResponse, mocks_dir
    )


def get_research_metrics(
    mocks_dir: Path | None = None,
) -> ResearchMetricsResponse:
    """Return validated saved notebook evaluation metrics."""
    return _load_fixture(
        "research_metrics.json", ResearchMetricsResponse, mocks_dir
    )
