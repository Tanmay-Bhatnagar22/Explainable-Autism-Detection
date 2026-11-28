"""Backend Pydantic schemas package."""

try:
    from backend.schemas.analysis import (
        ATTENTION_FRAME_COUNT,
        BEHAVIORAL_CLASS_LABELS,
        FACIAL_EMOTION_LABELS,
        SCORE_SUM_TOLERANCE,
        BehavioralAnalysisResponse,
        BehavioralClassLabel,
        Explanation,
        FacialAnalysisResponse,
        FacialEmotionLabel,
        IllustrativeAttentionExplanation,
        UnavailableExplanation,
    )
    from backend.schemas.common import (
        ErrorDetail,
        ErrorResponse,
        HealthResponse,
        ModelStatusResponse,
    )
    from backend.schemas.metrics import (
        BehavioralMetrics,
        BehavioralNoAttentionMetrics,
        FacialMetrics,
        ResearchMetricsResponse,
    )
except ImportError:
    from schemas.analysis import (
        ATTENTION_FRAME_COUNT,
        BEHAVIORAL_CLASS_LABELS,
        FACIAL_EMOTION_LABELS,
        SCORE_SUM_TOLERANCE,
        BehavioralAnalysisResponse,
        BehavioralClassLabel,
        Explanation,
        FacialAnalysisResponse,
        FacialEmotionLabel,
        IllustrativeAttentionExplanation,
        UnavailableExplanation,
    )
    from schemas.common import (
        ErrorDetail,
        ErrorResponse,
        HealthResponse,
        ModelStatusResponse,
    )
    from schemas.metrics import (
        BehavioralMetrics,
        BehavioralNoAttentionMetrics,
        FacialMetrics,
        ResearchMetricsResponse,
    )

__all__ = [
    "ATTENTION_FRAME_COUNT",
    "BEHAVIORAL_CLASS_LABELS",
    "FACIAL_EMOTION_LABELS",
    "SCORE_SUM_TOLERANCE",
    "BehavioralAnalysisResponse",
    "BehavioralClassLabel",
    "BehavioralMetrics",
    "BehavioralNoAttentionMetrics",
    "ErrorDetail",
    "ErrorResponse",
    "Explanation",
    "FacialAnalysisResponse",
    "FacialEmotionLabel",
    "FacialMetrics",
    "HealthResponse",
    "IllustrativeAttentionExplanation",
    "ModelStatusResponse",
    "ResearchMetricsResponse",
    "UnavailableExplanation",
]
