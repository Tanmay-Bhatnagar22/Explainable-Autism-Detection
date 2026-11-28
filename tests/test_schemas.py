"""Focused tests for backend Pydantic schemas."""

import math
from typing import Any

import pytest
from pydantic import ValidationError

from backend.schemas.analysis import (
    BehavioralAnalysisResponse,
    FacialAnalysisResponse,
    IllustrativeAttentionExplanation,
)
from backend.schemas.metrics import ResearchMetricsResponse


def _valid_facial_payload() -> dict[str, Any]:
    return {
        "mode": "mock",
        "is_simulated": True,
        "branch": "facial",
        "message": "Fixed example; not derived from uploaded media.",
        "prediction": "joy",
        "scores": {
            "Natural": 0.12,
            "anger": 0.02,
            "fear": 0.03,
            "joy": 0.72,
            "sadness": 0.04,
            "surprise": 0.07,
        },
        "model_score": 0.72,
        "explanation": {
            "kind": "unavailable",
            "reason": "Grad-CAM is not available in demo mode",
        },
    }


def _valid_behavioral_payload() -> dict[str, Any]:
    return {
        "mode": "mock",
        "is_simulated": True,
        "branch": "behavioral",
        "message": "Fixed example; not derived from uploaded media.",
        "prediction": "TD",
        "scores": {"TD": 0.6, "ASD": 0.4},
        "model_score": 0.6,
        "explanation": {
            "kind": "illustrative_attention",
            "weights": [
                0.04,
                0.04,
                0.05,
                0.05,
                0.06,
                0.07,
                0.08,
                0.10,
                0.09,
                0.08,
                0.07,
                0.06,
                0.06,
                0.05,
                0.05,
                0.05,
            ],
        },
    }


def test_valid_facial_response_validation() -> None:
    """Valid facial payload passes schema validation."""
    model = FacialAnalysisResponse.model_validate(_valid_facial_payload())
    assert model.mode == "mock"
    assert model.is_simulated is True
    assert model.branch == "facial"
    assert model.prediction == "joy"
    assert model.explanation.kind == "unavailable"


def test_valid_behavioral_response_validation() -> None:
    """Valid behavioral payload passes schema validation."""
    model = BehavioralAnalysisResponse.model_validate(_valid_behavioral_payload())
    assert model.mode == "mock"
    assert model.is_simulated is True
    assert model.branch == "behavioral"
    assert model.prediction == "TD"
    assert model.explanation.kind == "illustrative_attention"
    assert len(model.explanation.weights) == 16


def test_invalid_facial_class_labels_rejected() -> None:
    """Wrong case, missing, extra, or invalid emotion labels are rejected."""
    payload = _valid_facial_payload()
    payload["scores"] = {
        "natural": 0.12,  # wrong case
        "anger": 0.02,
        "fear": 0.03,
        "joy": 0.72,
        "sadness": 0.04,
        "surprise": 0.07,
    }
    with pytest.raises(ValidationError):
        FacialAnalysisResponse.model_validate(payload)

    missing_payload = _valid_facial_payload()
    del missing_payload["scores"]["Natural"]
    missing_payload["scores"]["joy"] = 0.84
    missing_payload["model_score"] = 0.84
    with pytest.raises(ValidationError):
        FacialAnalysisResponse.model_validate(missing_payload)

    bad_pred = _valid_facial_payload()
    bad_pred["prediction"] = "happy"
    with pytest.raises(ValidationError):
        FacialAnalysisResponse.model_validate(bad_pred)


def test_invalid_behavioral_class_labels_rejected() -> None:
    """Invalid behavioral class labels or mismatched prediction are rejected."""
    payload = _valid_behavioral_payload()
    payload["scores"] = {"Control": 0.6, "ASD": 0.4}
    with pytest.raises(ValidationError):
        BehavioralAnalysisResponse.model_validate(payload)

    mismatch = _valid_behavioral_payload()
    mismatch["prediction"] = "ASD"
    with pytest.raises(ValidationError):
        BehavioralAnalysisResponse.model_validate(mismatch)


@pytest.mark.parametrize("bad_score", [-0.1, 1.1])
def test_invalid_probability_ranges_rejected(bad_score: float) -> None:
    """Probabilities outside [0.0, 1.0] are rejected."""
    payload = _valid_behavioral_payload()
    payload["scores"]["ASD"] = bad_score
    with pytest.raises(ValidationError):
        BehavioralAnalysisResponse.model_validate(payload)


def test_invalid_probability_totals_rejected() -> None:
    """Probability distributions not summing to 1.0 (within 1e-5) are rejected."""
    facial = _valid_facial_payload()
    facial["scores"]["joy"] = 0.70  # total 0.98
    facial["model_score"] = 0.70
    with pytest.raises(ValidationError):
        FacialAnalysisResponse.model_validate(facial)

    behavioral = _valid_behavioral_payload()
    behavioral["scores"]["ASD"] = 0.45  # total 1.05
    with pytest.raises(ValidationError):
        BehavioralAnalysisResponse.model_validate(behavioral)


@pytest.mark.parametrize("non_finite", [math.nan, math.inf, -math.inf])
def test_non_finite_numeric_values_rejected(non_finite: float) -> None:
    """NaN and infinity values are rejected across scores, weights, and metrics."""
    facial = _valid_facial_payload()
    facial["scores"]["Natural"] = non_finite
    with pytest.raises(ValidationError):
        FacialAnalysisResponse.model_validate(facial)

    behavioral = _valid_behavioral_payload()
    behavioral["model_score"] = non_finite
    with pytest.raises(ValidationError):
        BehavioralAnalysisResponse.model_validate(behavioral)

    with pytest.raises(ValidationError):
        IllustrativeAttentionExplanation(
            kind="illustrative_attention",
            weights=[non_finite] + [0.0] * 15,
        )

    metrics_payload = {
        "source": "notebook_saved_outputs",
        "independently_verified": False,
        "facial": {"test_size": 900, "accuracy": non_finite, "macro_f1": 0.26},
        "behavioral": {
            "test_size": 200,
            "accuracy": 0.64,
            "roc_auc": 0.74,
            "asd_recall": 0.45,
        },
        "behavioral_no_attention": {
            "test_size": 200,
            "accuracy": 0.54,
            "roc_auc": 0.66,
        },
    }
    with pytest.raises(ValidationError):
        ResearchMetricsResponse.model_validate(metrics_payload)


def test_invalid_attention_frame_counts_and_sums_rejected() -> None:
    """Attention weights must contain exactly 16 values summing to 1.0."""
    with pytest.raises(ValidationError):
        IllustrativeAttentionExplanation(
            kind="illustrative_attention",
            weights=[1.0 / 15.0] * 15,
        )

    with pytest.raises(ValidationError):
        IllustrativeAttentionExplanation(
            kind="illustrative_attention",
            weights=[1.0 / 17.0] * 17,
        )

    with pytest.raises(ValidationError):
        IllustrativeAttentionExplanation(
            kind="illustrative_attention",
            weights=[0.1] * 16,  # sum 1.6
        )


def test_mock_mode_must_be_simulated_and_gradcam_unavailable() -> None:
    """Mock responses must set is_simulated=True and facial Grad-CAM unavailable."""
    facial = _valid_facial_payload()
    facial["is_simulated"] = False
    with pytest.raises(ValidationError):
        FacialAnalysisResponse.model_validate(facial)

    facial_gradcam = _valid_facial_payload()
    facial_gradcam["explanation"] = {
        "kind": "illustrative_attention",
        "weights": [1.0 / 16.0] * 16,
    }
    with pytest.raises(ValidationError):
        FacialAnalysisResponse.model_validate(facial_gradcam)
