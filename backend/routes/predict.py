"""Prediction routes for facial emotion and behavioral mock demonstrations."""

from fastapi import APIRouter, Request

try:
    from backend.config import Settings
    from backend.schemas.analysis import (
        BehavioralAnalysisResponse,
        FacialAnalysisResponse,
    )
    from backend.services.mock_service import (
        get_behavioral_mock_response,
        get_facial_mock_response,
    )
    from backend.services.upload_validation import (
        single_upload_file,
        validate_image_upload,
        validate_video_upload,
    )
except ImportError:
    from config import Settings
    from schemas.analysis import (
        BehavioralAnalysisResponse,
        FacialAnalysisResponse,
    )
    from services.mock_service import (
        get_behavioral_mock_response,
        get_facial_mock_response,
    )
    from services.upload_validation import (
        single_upload_file,
        validate_image_upload,
        validate_video_upload,
    )

router = APIRouter(prefix="/api/predict", tags=["prediction"])


@router.post("/facial", response_model=FacialAnalysisResponse)
async def predict_facial(request: Request) -> FacialAnalysisResponse:
    """Validate uploaded JPEG/PNG image and return fixed facial demonstration output."""
    settings: Settings = request.app.state.settings
    async with single_upload_file(request) as upload:
        await validate_image_upload(upload, settings)
    return get_facial_mock_response()


@router.post("/behavioral", response_model=BehavioralAnalysisResponse)
async def predict_behavioral(request: Request) -> BehavioralAnalysisResponse:
    """Validate uploaded MP4 video and return fixed behavioral demonstration output."""
    settings: Settings = request.app.state.settings
    async with single_upload_file(request) as upload:
        await validate_video_upload(upload, settings)
    return get_behavioral_mock_response()
