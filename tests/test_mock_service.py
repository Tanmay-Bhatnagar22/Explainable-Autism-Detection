"""Focused tests for deterministic mock service and JSON fixtures."""

import socket
import urllib.request
from pathlib import Path

import httpx
import pytest

from backend.services.mock_service import (
    MOCKS_DIR,
    MockServiceError,
    get_behavioral_mock_response,
    get_facial_mock_response,
    get_research_metrics,
)


def test_mock_responses_are_deterministic_regardless_of_cwd(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Mock service returns identical validated fixtures regardless of working directory."""
    monkeypatch.chdir(tmp_path)

    facial_1 = get_facial_mock_response()
    facial_2 = get_facial_mock_response()
    assert facial_1 == facial_2
    assert facial_1.mode == "mock"
    assert facial_1.is_simulated is True
    assert facial_1.explanation.kind == "unavailable"

    behavioral_1 = get_behavioral_mock_response()
    behavioral_2 = get_behavioral_mock_response()
    assert behavioral_1 == behavioral_2
    assert behavioral_1.mode == "mock"
    assert behavioral_1.is_simulated is True
    assert behavioral_1.explanation.kind == "illustrative_attention"
    assert len(behavioral_1.explanation.weights) == 16
    assert sum(behavioral_1.explanation.weights) == pytest.approx(1.0, abs=1e-5)

    metrics_1 = get_research_metrics()
    metrics_2 = get_research_metrics()
    assert metrics_1 == metrics_2


def test_mock_service_returns_independent_objects() -> None:
    """Mutating a returned response object does not affect subsequent calls."""
    facial_1 = get_facial_mock_response()
    facial_1.scores["joy"] = 0.0
    facial_2 = get_facial_mock_response()
    assert facial_2.scores["joy"] == pytest.approx(0.72)

    behavioral_1 = get_behavioral_mock_response()
    assert behavioral_1.explanation.kind == "illustrative_attention"
    behavioral_1.explanation.weights[0] = 0.99
    behavioral_2 = get_behavioral_mock_response()
    assert behavioral_2.explanation.kind == "illustrative_attention"
    assert behavioral_2.explanation.weights[0] == pytest.approx(0.04)


def test_research_metrics_match_documented_notebook_values() -> None:
    """Saved notebook evaluation metrics match docs/API_SPEC.md and docs/PRD.md."""
    metrics = get_research_metrics()
    assert metrics.source == "notebook_saved_outputs"
    assert metrics.independently_verified is False

    assert metrics.facial.test_size == 900
    assert metrics.facial.accuracy == pytest.approx(0.41333333333333333)
    assert metrics.facial.macro_f1 == pytest.approx(0.2689333403470871)

    assert metrics.behavioral.test_size == 200
    assert metrics.behavioral.accuracy == pytest.approx(0.64)
    assert metrics.behavioral.roc_auc == pytest.approx(0.7434895833333334)
    assert metrics.behavioral.asd_recall == pytest.approx(0.4519)

    assert metrics.behavioral_no_attention.test_size == 200
    assert metrics.behavioral_no_attention.accuracy == pytest.approx(0.54)
    assert metrics.behavioral_no_attention.roc_auc == pytest.approx(0.6612580128205129)


def test_missing_or_malformed_fixtures_raise_sanitized_error(
    tmp_path: Path,
) -> None:
    """Missing or invalid fixtures raise MockServiceError without leaking paths."""
    missing_dir = tmp_path / "nonexistent_mocks"
    with pytest.raises(MockServiceError) as missing_exc:
        get_facial_mock_response(mocks_dir=missing_dir)
    assert str(missing_dir) not in str(missing_exc.value)
    assert "nonexistent_mocks" not in str(missing_exc.value)

    bad_json_dir = tmp_path / "bad_json"
    bad_json_dir.mkdir()
    (bad_json_dir / "behavioral_response.json").write_text(
        "{not valid json", encoding="utf-8"
    )
    with pytest.raises(MockServiceError) as json_exc:
        get_behavioral_mock_response(mocks_dir=bad_json_dir)
    assert str(bad_json_dir) not in str(json_exc.value)

    invalid_schema_dir = tmp_path / "invalid_schema"
    invalid_schema_dir.mkdir()
    (invalid_schema_dir / "research_metrics.json").write_text(
        '{"source": "wrong"}', encoding="utf-8"
    )
    with pytest.raises(MockServiceError) as schema_exc:
        get_research_metrics(mocks_dir=invalid_schema_dir)
    assert str(invalid_schema_dir) not in str(schema_exc.value)


def test_mock_service_makes_no_outbound_network_calls(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Mock service never performs outbound network requests."""

    def _forbid_network(*args: object, **kwargs: object) -> None:
        raise AssertionError("Outbound network call is forbidden in mock mode")

    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", _forbid_network)
    monkeypatch.setattr(
        httpx.AsyncHTTPTransport, "handle_async_request", _forbid_network
    )
    monkeypatch.setattr(urllib.request, "urlopen", _forbid_network)
    monkeypatch.setattr(socket, "create_connection", _forbid_network)

    assert MOCKS_DIR.is_dir()
    assert get_facial_mock_response().mode == "mock"
    assert get_behavioral_mock_response().mode == "mock"
    assert get_research_metrics().source == "notebook_saved_outputs"
