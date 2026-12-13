from __future__ import annotations

import pytest

from global_economic_news_intelligence.application.economic_metrics_cli import (
    calculate_metrics_document,
    calculate_metrics_json,
)


def observation(
    *,
    period: str,
    value: str | None,
    evidence: str,
    status: str = "OBSERVED",
) -> dict[str, object]:
    return {
        "series_reference": "series:gdp",
        "period_reference": period,
        "observed_at": "2026-12-01T10:00:00Z",
        "value": value,
        "unit": "index-points",
        "source_reference": "source:fixture",
        "evidence_reference": evidence,
        "status": status,
    }


def document() -> dict[str, object]:
    return {
        "schema_version": "geni-economic-metrics-input-v1",
        "current": observation(
            period="2026-Q4", value="105.25", evidence="evidence:current"
        ),
        "previous": observation(
            period="2026-Q3", value="100", evidence="evidence:previous"
        ),
        "consensus": observation(
            period="2026-Q4", value="104.5", evidence="evidence:consensus"
        ),
    }


def test_calculate_metrics_document_returns_all_three_metrics_and_lineage() -> None:
    result = calculate_metrics_document(document())
    assert result["scope"] == "descriptive_arithmetic_only"
    metrics = result["metrics"]
    assert isinstance(metrics, list)
    assert [item["kind"] for item in metrics] == [
        "ABSOLUTE_CHANGE",
        "PERCENT_CHANGE",
        "CONSENSUS_SURPRISE",
    ]
    assert [item["value"] for item in metrics] == ["5.25", "5.2500", "0.75"]
    assert metrics[0]["input_evidence_references"] == [
        "evidence:current",
        "evidence:previous",
    ]


def test_calculate_metrics_document_omits_consensus_metric_when_not_supplied() -> None:
    payload = document()
    payload["consensus"] = None
    result = calculate_metrics_document(payload)
    assert len(result["metrics"]) == 2


def test_calculate_metrics_document_preserves_unavailable_inputs() -> None:
    payload = document()
    payload["current"] = observation(
        period="2026-Q4",
        value=None,
        evidence="evidence:missing",
        status="UNAVAILABLE",
    )
    result = calculate_metrics_document(payload)
    metric = result["metrics"][0]
    assert metric["status"] == "NOT_CALCULABLE"
    assert metric["value"] is None
    assert metric["unavailable_reason"] == "INPUT_NOT_OBSERVED"


@pytest.mark.parametrize(
    "mutation",
    [
        lambda payload: payload.update(extra="not-allowed"),
        lambda payload: payload.update(schema_version="future-version"),
        lambda payload: payload.update(current={"value": "1"}),
    ],
)
def test_calculate_metrics_document_rejects_unknown_or_incomplete_shapes(
    mutation,
) -> None:
    payload = document()
    mutation(payload)
    with pytest.raises(ValueError):
        calculate_metrics_document(payload)


def test_calculate_metrics_document_rejects_numeric_json_values() -> None:
    payload = document()
    current = payload["current"]
    assert isinstance(current, dict)
    current["value"] = 105.25
    with pytest.raises(ValueError, match="decimal string or null"):
        calculate_metrics_document(payload)


def test_calculate_metrics_json_rejects_invalid_json() -> None:
    with pytest.raises(ValueError, match="not valid JSON"):
        calculate_metrics_json("{")


def test_calculate_metrics_json_rejects_duplicate_object_keys() -> None:
    with pytest.raises(ValueError, match="duplicate JSON object key"):
        calculate_metrics_json(
            '{"schema_version":"geni-economic-metrics-input-v1",'
            '"schema_version":"geni-economic-metrics-input-v1",'
            '"current":{},"previous":{},"consensus":null}'
        )


@pytest.mark.parametrize("constant", ["NaN", "Infinity", "-Infinity"])
def test_calculate_metrics_json_rejects_nonstandard_numeric_constants(
    constant: str,
) -> None:
    with pytest.raises(ValueError, match="non-standard JSON constant"):
        calculate_metrics_json(
            '{"schema_version":"geni-economic-metrics-input-v1",'
            '"current":' + constant + ',"previous":{},"consensus":null}'
        )



def test_input_schema_declares_observation_status_value_consistency() -> None:
    import json
    from pathlib import Path

    schema_path = (
        Path(__file__).resolve().parents[2]
        / "schemas"
        / "economic-metrics-input-v1.schema.json"
    )
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    observation_schema = schema["$defs"]["observation"]
    conditions = observation_schema["allOf"]
    assert len(conditions) == 1
    condition = conditions[0]
    assert condition["if"]["properties"]["status"]["const"] == "OBSERVED"
    assert condition["then"]["properties"]["value"]["type"] == "string"
    assert condition["else"]["properties"]["value"]["type"] == "null"


@pytest.mark.parametrize(
    "status",
    [
        "UNAVAILABLE",
        "CONFLICTING",
        "NOT_ESTABLISHED",
        "NOT_APPLICABLE",
    ],
)
def test_non_observed_statuses_require_null_values(status: str) -> None:
    payload = document()
    payload["current"] = observation(
        period="2026-Q4",
        value=None,
        evidence="evidence:non-observed",
        status=status,
    )
    result = calculate_metrics_document(payload)
    metrics = result["metrics"]
    assert isinstance(metrics, list)
    assert [item["status"] for item in metrics] == [
        "NOT_CALCULABLE",
        "NOT_CALCULABLE",
        "NOT_CALCULABLE",
    ] if payload["consensus"] is not None else [
        "NOT_CALCULABLE",
        "NOT_CALCULABLE",
    ]


@pytest.mark.parametrize(
    "status",
    [
        "UNAVAILABLE",
        "CONFLICTING",
        "NOT_ESTABLISHED",
        "NOT_APPLICABLE",
    ],
)
def test_non_observed_statuses_reject_numeric_values(status: str) -> None:
    payload = document()
    payload["current"] = observation(
        period="2026-Q4",
        value="105.25",
        evidence="evidence:invalid",
        status=status,
    )
    with pytest.raises(ValueError, match="Non-OBSERVED observations"):
        calculate_metrics_document(payload)


def test_observed_status_rejects_null_value() -> None:
    payload = document()
    payload["current"] = observation(
        period="2026-Q4",
        value=None,
        evidence="evidence:invalid-observed",
    )
    with pytest.raises(ValueError, match="OBSERVED observations require"):
        calculate_metrics_document(payload)

def test_calculate_metrics_document_rejects_naive_timestamps() -> None:
    payload = document()
    current = payload["current"]
    assert isinstance(current, dict)
    current["observed_at"] = "2026-12-01T10:00:00"
    with pytest.raises(ValueError, match="RFC-3339"):
        calculate_metrics_document(payload)


def test_calculate_metrics_document_rejects_cross_period_consensus() -> None:
    payload = document()
    consensus = payload["consensus"]
    assert isinstance(consensus, dict)
    consensus["period_reference"] = "2026-Q3"
    with pytest.raises(ValueError, match="same period"):
        calculate_metrics_document(payload)


@pytest.mark.parametrize(
    "value",
    ["+1", "01", "1_000", " 1 ", "1.", ".1", "NaN", "Infinity"],
)
def test_calculate_metrics_document_rejects_non_schema_decimal_lexemes(
    value: str,
) -> None:
    payload = document()
    current = payload["current"]
    assert isinstance(current, dict)
    current["value"] = value
    with pytest.raises(ValueError, match="decimal-string grammar"):
        calculate_metrics_document(payload)


@pytest.mark.parametrize(
    "timestamp",
    [
        "2026-12-01 10:00:00Z",
        "2026-12-01T10:00:00+0000",
        "2026-12-01T10:00:00",
    ],
)
def test_calculate_metrics_document_requires_rfc3339_timestamp(
    timestamp: str,
) -> None:
    payload = document()
    current = payload["current"]
    assert isinstance(current, dict)
    current["observed_at"] = timestamp
    with pytest.raises(ValueError, match="RFC-3339"):
        calculate_metrics_document(payload)
