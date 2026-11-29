"""Safe bodyless demonstration routes for hosted and local mock showcases."""

from fastapi import APIRouter, HTTPException, Request

try:
    from backend.schemas.analysis import (
        BehavioralAnalysisResponse,
        FacialAnalysisResponse,
    )
    from backend.schemas.common import ErrorResponse
    from backend.services.mock_service import (
        get_behavioral_mock_response,
        get_facial_mock_response,
    )
except ImportError:
    from schemas.analysis import (
        BehavioralAnalysisResponse,
        FacialAnalysisResponse,
    )
    from schemas.common import ErrorResponse
    from services.mock_service import (
        get_behavioral_mock_response,
        get_facial_mock_response,
    )

router = APIRouter(prefix="/api/demo", tags=["demonstration"])

MAX_DEMO_BODY_BYTES = 1024

_DEMO_ERROR_RESPONSES = {
    400: {
        "model": ErrorResponse,
        "description": "Unexpected request body supplied to bodyless demo endpoint",
    },
    413: {
        "model": ErrorResponse,
        "description": "Request payload exceeds demonstration endpoint limit",
    },
    429: {
        "model": ErrorResponse,
        "description": "Too many demonstration requests",
    },
    500: {
        "model": ErrorResponse,
        "description": "Unexpected server or mock service error",
    },
}


async def _ensure_empty_body(request: Request) -> None:
    """Reject any non-empty request body on bodyless demonstration endpoints."""
    body = await request.body()
    if body:
        raise HTTPException(
            status_code=400,
            detail={
                "code": "INVALID_REQUEST",
                "message": "Demonstration endpoints do not accept request payloads or media.",
            },
        )


@router.post(
    "/facial",
    response_model=FacialAnalysisResponse,
    responses=_DEMO_ERROR_RESPONSES,
)
async def demo_facial(request: Request) -> FacialAnalysisResponse:
    """Return fixed simulated facial emotion demonstration output without upload."""
    await _ensure_empty_body(request)
    return get_facial_mock_response()


@router.post(
    "/behavioral",
    response_model=BehavioralAnalysisResponse,
    responses=_DEMO_ERROR_RESPONSES,
)
async def demo_behavioral(request: Request) -> BehavioralAnalysisResponse:
    """Return fixed simulated behavioral demonstration output without upload."""
    await _ensure_empty_body(request)
    return get_behavioral_mock_response()
