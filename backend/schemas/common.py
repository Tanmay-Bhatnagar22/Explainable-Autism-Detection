"""Shared status and error response schemas."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ErrorDetail(BaseModel):
    """Sanitized error detail payload."""

    model_config = ConfigDict(extra="forbid")

    code: str = Field(..., min_length=1)
    message: str = Field(..., min_length=1)


class ErrorResponse(BaseModel):
    """Standardized API error envelope."""

    model_config = ConfigDict(extra="forbid")

    error: ErrorDetail


class HealthResponse(BaseModel):
    """Process health response."""

    model_config = ConfigDict(extra="forbid")

    status: Literal["ok"]


class ModelStatusResponse(BaseModel):
    """Model mode and demo route capability flags.

    In mock mode, `facial_available` and `behavioral_available` report whether the
    corresponding mock prediction routes/services are operational—never that real
    trained models are loaded. `live_available` and `gradcam_available` remain
    False until verified live integration is implemented and approved.
    `uploads_allowed` is True only in local development/test profiles and False
    in hosted/production profiles.
    """

    model_config = ConfigDict(extra="forbid")

    mode: Literal["mock"]
    live_available: bool
    facial_available: bool
    behavioral_available: bool
    gradcam_available: bool
    attention_kind: Literal["illustrative"]
    uploads_allowed: bool
    sample_demo_available: bool
