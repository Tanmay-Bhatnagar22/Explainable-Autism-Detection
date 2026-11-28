"""Research metrics route returning saved notebook evaluation metrics."""

from fastapi import APIRouter

try:
    from backend.schemas.metrics import ResearchMetricsResponse
    from backend.services.mock_service import get_research_metrics
except ImportError:
    from schemas.metrics import ResearchMetricsResponse
    from services.mock_service import get_research_metrics

router = APIRouter(prefix="/api", tags=["metrics"])


@router.get("/metrics", response_model=ResearchMetricsResponse)
async def get_metrics() -> ResearchMetricsResponse:
    """Return static saved notebook evaluation metrics."""
    return get_research_metrics()
