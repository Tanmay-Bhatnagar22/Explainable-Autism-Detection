"""Prediction routes for facial emotion and behavioral mock demonstrations."""

from fastapi import APIRouter, HTTPException, Request

try:
    from backend.config import Settings
    from backend.schemas.analysis import (
        BehavioralAnalysisResponse,
        FacialAnalysisResponse,
    )
    from backend.schemas.common import ErrorResponse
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
    from schemas.common import ErrorResponse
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

_UPLOAD_OPENAPI_EXTRA = {
    "requestBody": {
        "required": True,
        "content": {
            "multipart/form-data": {
                "schema": {
                    "type": "object",
                    "required": ["file"],
                    "properties": {
                        "file": {
                            "type": "string",
                            "format": "binary",
                            "description": "Media file to validate.",
                        }
                    },
                }
            }
        },
    }
}

_UPLOAD_ERROR_RESPONSES = {
    400: {"model": ErrorResponse, "description": "Empty, corrupt, or malformed upload"},
    413: {"model": ErrorResponse, "description": "Uploaded payload exceeds size limit"},
    415: {"model": ErrorResponse, "description": "Unsupported media format or mismatch"},
    422: {"model": ErrorResponse, "description": "Missing field or out-of-policy bounds"},
    500: {"model": ErrorResponse, "description": "Unexpected server or mock service error"},
}


@router.post(
    "/facial",
    response_model=FacialAnalysisResponse,
    responses=_UPLOAD_ERROR_RESPONSES,
    openapi_extra=_UPLOAD_OPENAPI_EXTRA,
)
async def predict_facial(request: Request) -> FacialAnalysisResponse:
    """Validate uploaded JPEG/PNG image and return fixed facial demonstration output."""
    settings: Settings = request.app.state.settings
    if not settings.uploads_allowed:
        raise HTTPException(
            status_code=403,
            detail={
                "code": "UPLOADS_DISABLED",
                "message": "Arbitrary media uploads are disabled in hosted demonstration mode.",
            },
        )
    async with single_upload_file(request) as upload:
        await validate_image_upload(upload, settings)
    return get_facial_mock_response()


@router.post(
    "/behavioral",
    response_model=BehavioralAnalysisResponse,
    responses=_UPLOAD_ERROR_RESPONSES,
    openapi_extra=_UPLOAD_OPENAPI_EXTRA,
)
async def predict_behavioral(request: Request) -> BehavioralAnalysisResponse:
    """Validate uploaded MP4 video and return fixed behavioral demonstration output."""
    settings: Settings = request.app.state.settings
    if not settings.uploads_allowed:
        raise HTTPException(
            status_code=403,
            detail={
                "code": "UPLOADS_DISABLED",
                "message": "Arbitrary media uploads are disabled in hosted demonstration mode.",
            },
        )
    async with single_upload_file(request) as upload:
        await validate_video_upload(upload, settings)
    return get_behavioral_mock_response()
