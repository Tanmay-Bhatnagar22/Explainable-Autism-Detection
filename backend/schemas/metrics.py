"""Pydantic schemas for saved notebook research evaluation metrics."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

UnitMetric = Annotated[float, Field(ge=0.0, le=1.0, allow_inf_nan=False)]


class FacialMetrics(BaseModel):
    """Saved facial emotion evaluation metrics from the research notebook."""

    model_config = ConfigDict(extra="forbid")

    test_size: int = Field(..., gt=0)
    accuracy: UnitMetric
    macro_f1: UnitMetric


class BehavioralMetrics(BaseModel):
    """Saved behavioral (with temporal attention) evaluation metrics."""

    model_config = ConfigDict(extra="forbid")

    test_size: int = Field(..., gt=0)
    accuracy: UnitMetric
    roc_auc: UnitMetric
    asd_recall: UnitMetric


class BehavioralNoAttentionMetrics(BaseModel):
    """Saved behavioral ablation (without temporal attention) metrics."""

    model_config = ConfigDict(extra="forbid")

    test_size: int = Field(..., gt=0)
    accuracy: UnitMetric
    roc_auc: UnitMetric


class ResearchMetricsResponse(BaseModel):
    """Static saved notebook evaluation metrics (not independently reproduced)."""

    model_config = ConfigDict(extra="forbid")

    source: Literal["notebook_saved_outputs"]
    independently_verified: Literal[False]
    facial: FacialMetrics
    behavioral: BehavioralMetrics
    behavioral_no_attention: BehavioralNoAttentionMetrics
