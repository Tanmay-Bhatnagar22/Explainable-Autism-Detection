"""Pydantic schemas for facial and behavioral analysis responses and explanations."""

import math
from typing import Annotated, Literal, Union

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

FACIAL_EMOTION_LABELS: tuple[str, ...] = (
    "Natural",
    "anger",
    "fear",
    "joy",
    "sadness",
    "surprise",
)
BEHAVIORAL_CLASS_LABELS: tuple[str, ...] = ("TD", "ASD")
ATTENTION_FRAME_COUNT = 16
SCORE_SUM_TOLERANCE = 1e-5

FacialEmotionLabel = Literal[
    "Natural", "anger", "fear", "joy", "sadness", "surprise"
]
BehavioralClassLabel = Literal["TD", "ASD"]
UnitProbability = Annotated[
    float, Field(ge=0.0, le=1.0, allow_inf_nan=False)
]


def _validate_probability_distribution(
    scores: dict[str, float],
    expected_labels: tuple[str, ...],
    prediction: str,
    model_score: float,
) -> None:
    """Validate exact class keys, finite [0, 1] values, sum-to-1, and max match."""
    expected_set = set(expected_labels)
    actual_set = set(scores.keys())
    if actual_set != expected_set:
        missing = sorted(expected_set - actual_set)
        extra = sorted(actual_set - expected_set)
        raise ValueError(
            f"Scores must contain exact keys {expected_labels}; missing={missing}, extra={extra}."
        )

    for label, value in scores.items():
        if not math.isfinite(value) or value < 0.0 or value > 1.0:
            raise ValueError(
                f"Score for '{label}' must be a finite number in [0.0, 1.0]."
            )

    total = sum(scores.values())
    if not math.isfinite(total) or abs(total - 1.0) > SCORE_SUM_TOLERANCE:
        raise ValueError(
            f"Scores must sum to 1.0 within {SCORE_SUM_TOLERANCE}; got {total}."
        )

    max_score = max(scores.values())
    predicted_score = scores[prediction]
    if abs(predicted_score - max_score) > SCORE_SUM_TOLERANCE:
        raise ValueError(
            f"Prediction '{prediction}' must match the highest-scoring class."
        )
    if abs(model_score - predicted_score) > SCORE_SUM_TOLERANCE:
        raise ValueError(
            "model_score must match the score of the predicted class."
        )


class UnavailableExplanation(BaseModel):
    """Explanation state when genuine explainability (e.g., Grad-CAM) is unavailable."""

    model_config = ConfigDict(extra="forbid")

    kind: Literal["unavailable"]
    reason: str = Field(..., min_length=1)


class IllustrativeAttentionExplanation(BaseModel):
    """Illustrative 16-frame temporal attention weights for behavioral demonstration."""

    model_config = ConfigDict(extra="forbid")

    kind: Literal["illustrative_attention"]
    weights: list[UnitProbability] = Field(
        ..., min_length=ATTENTION_FRAME_COUNT, max_length=ATTENTION_FRAME_COUNT
    )

    @field_validator("weights")
    @classmethod
    def _validate_weights_sum(cls, weights: list[float]) -> list[float]:
        for weight in weights:
            if not math.isfinite(weight) or weight < 0.0 or weight > 1.0:
                raise ValueError("Attention weights must be finite numbers in [0.0, 1.0].")
        total = sum(weights)
        if not math.isfinite(total) or abs(total - 1.0) > SCORE_SUM_TOLERANCE:
            raise ValueError(
                f"Attention weights must sum to 1.0 within {SCORE_SUM_TOLERANCE}; got {total}."
            )
        return weights


Explanation = Annotated[
    Union[UnavailableExplanation, IllustrativeAttentionExplanation],
    Field(discriminator="kind"),
]


class _BaseAnalysisResponse(BaseModel):
    """Shared fields and mode/simulation invariants for branch analysis responses."""

    model_config = ConfigDict(extra="forbid")

    mode: Literal["mock", "live"]
    is_simulated: bool
    message: str = Field(..., min_length=1)
    model_score: UnitProbability

    @model_validator(mode="after")
    def _validate_mode_simulation_flag(self) -> "_BaseAnalysisResponse":
        if self.mode == "mock" and not self.is_simulated:
            raise ValueError("Mock mode responses must set is_simulated=True.")
        if self.mode == "live" and self.is_simulated:
            raise ValueError("Live mode responses must set is_simulated=False.")
        return self


class FacialAnalysisResponse(_BaseAnalysisResponse):
    """Facial emotion branch response (six emotion categories; not an autism label)."""

    branch: Literal["facial"]
    prediction: FacialEmotionLabel
    scores: dict[FacialEmotionLabel, UnitProbability]
    explanation: Explanation

    @model_validator(mode="after")
    def _validate_facial_payload(self) -> "FacialAnalysisResponse":
        _validate_probability_distribution(
            scores=self.scores,
            expected_labels=FACIAL_EMOTION_LABELS,
            prediction=self.prediction,
            model_score=self.model_score,
        )
        if self.mode == "mock" and self.explanation.kind != "unavailable":
            raise ValueError(
                "Facial mock mode must mark Grad-CAM explanation as unavailable."
            )
        return self


class BehavioralAnalysisResponse(_BaseAnalysisResponse):
    """Behavioral ASD/TD branch response with illustrative temporal attention."""

    branch: Literal["behavioral"]
    prediction: BehavioralClassLabel
    scores: dict[BehavioralClassLabel, UnitProbability]
    explanation: Explanation

    @model_validator(mode="after")
    def _validate_behavioral_payload(self) -> "BehavioralAnalysisResponse":
        _validate_probability_distribution(
            scores=self.scores,
            expected_labels=BEHAVIORAL_CLASS_LABELS,
            prediction=self.prediction,
            model_score=self.model_score,
        )
        if self.mode == "mock" and self.explanation.kind != "illustrative_attention":
            raise ValueError(
                "Behavioral mock mode must provide illustrative_attention explanation."
            )
        return self
