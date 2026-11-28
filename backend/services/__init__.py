"""Backend services package."""

try:
    from backend.services.mock_service import (
        MOCKS_DIR,
        MockServiceError,
        get_behavioral_mock_response,
        get_facial_mock_response,
        get_research_metrics,
    )
except ImportError:
    from services.mock_service import (
        MOCKS_DIR,
        MockServiceError,
        get_behavioral_mock_response,
        get_facial_mock_response,
        get_research_metrics,
    )

__all__ = [
    "MOCKS_DIR",
    "MockServiceError",
    "get_behavioral_mock_response",
    "get_facial_mock_response",
    "get_research_metrics",
]
