"""Strict local JSON boundary for descriptive economic metric calculations.

This adapter accepts caller-supplied observations only. It performs no network
access, source acquisition, persistence, assessment, or publication.
"""
from __future__ import annotations

import json
import re
from datetime import datetime
from decimal import Decimal, InvalidOperation
from typing import cast

from global_economic_news_intelligence.domain.economic_metrics import (
    DerivedEconomicMetric,
    EconomicObservation,
    ObservationStatus,
    calculate_absolute_change,
    calculate_consensus_surprise,
    calculate_percent_change,
)

INPUT_SCHEMA_VERSION = "geni-economic-metrics-input-v1"
_DECIMAL_PATTERN = re.compile(r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?\Z")
_RFC3339_PATTERN = re.compile(
    r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}"
    r"(?:\.[0-9]+)?(?:Z|[+-][0-9]{2}:[0-9]{2})\Z"
)


def _object(value: object, field_name: str) -> dict[str, object]:
    if not isinstance(value, dict) or any(not isinstance(key, str) for key in value):
        raise ValueError(f"{field_name} must be a JSON object.")
    return cast(dict[str, object], value)


def _text(value: object, field_name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field_name} must be a non-empty string.")
    return value


def _observation(value: object, field_name: str) -> EconomicObservation:
    payload = _object(value, field_name)
    expected = {
        "series_reference",
        "period_reference",
        "observed_at",
        "value",
        "unit",
        "source_reference",
        "evidence_reference",
        "status",
    }
    if set(payload) != expected:
        missing = sorted(expected - payload.keys())
        unknown = sorted(payload.keys() - expected)
        details = []
        if missing:
            details.append(f"missing fields: {', '.join(missing)}")
        if unknown:
            details.append(f"unknown fields: {', '.join(unknown)}")
        detail_text = "; ".join(details)
        raise ValueError(f"{field_name} has an invalid shape ({detail_text}).")

    raw_value = payload["value"]
    if raw_value is None:
        numeric_value = None
    elif isinstance(raw_value, str):
        if _DECIMAL_PATTERN.fullmatch(raw_value) is None:
            raise ValueError(
                f"{field_name}.value must use the versioned decimal-string grammar."
            )
        try:
            numeric_value = Decimal(raw_value)
        except InvalidOperation as exc:
            raise ValueError(
                f"{field_name}.value must be a decimal string or null."
            ) from exc
    else:
        raise ValueError(f"{field_name}.value must be a decimal string or null.")

    timestamp = _text(payload["observed_at"], f"{field_name}.observed_at")
    if _RFC3339_PATTERN.fullmatch(timestamp) is None:
        raise ValueError(
            f"{field_name}.observed_at must be an RFC-3339 date-time with an explicit offset."
        )
    try:
        normalized_timestamp = (
            timestamp[:-1] + "+00:00" if timestamp.endswith("Z") else timestamp
        )
        observed_at = datetime.fromisoformat(normalized_timestamp)
    except ValueError as exc:
        raise ValueError(
            f"{field_name}.observed_at must be an ISO-8601 timestamp."
        ) from exc

    try:
        status = ObservationStatus(
            _text(payload["status"], f"{field_name}.status")
        )
    except ValueError as exc:
        raise ValueError(
            f"{field_name}.status is not a supported observation status."
        ) from exc

    return EconomicObservation(
        series_reference=_text(
            payload["series_reference"], f"{field_name}.series_reference"
        ),
        period_reference=_text(
            payload["period_reference"], f"{field_name}.period_reference"
        ),
        observed_at=observed_at,
        value=numeric_value,
        unit=_text(payload["unit"], f"{field_name}.unit"),
        source_reference=_text(
            payload["source_reference"], f"{field_name}.source_reference"
        ),
        evidence_reference=_text(
            payload["evidence_reference"], f"{field_name}.evidence_reference"
        ),
        status=status,
    )


def _metric_payload(metric: DerivedEconomicMetric) -> dict[str, object]:
    return {
        "kind": metric.kind.value,
        "status": metric.status.value,
        "value": str(metric.value) if metric.value is not None else None,
        "unit": metric.unit,
        "formula": metric.formula,
        "input_evidence_references": list(metric.input_evidence_references),
        "unavailable_reason": metric.unavailable_reason,
    }


def calculate_metrics_document(document: object) -> dict[str, object]:
    """Validate a versioned observation document and calculate descriptive metrics."""
    payload = _object(document, "document")
    expected = {"schema_version", "current", "previous", "consensus"}
    if set(payload) != expected:
        raise ValueError(
            "document must contain exactly schema_version, current, previous, "
            "and consensus."
        )
    if payload["schema_version"] != INPUT_SCHEMA_VERSION:
        raise ValueError(f"schema_version must equal {INPUT_SCHEMA_VERSION}.")

    current = _observation(payload["current"], "current")
    previous = _observation(payload["previous"], "previous")
    metrics = [
        calculate_absolute_change(current, previous),
        calculate_percent_change(current, previous),
    ]
    if payload["consensus"] is not None:
        consensus = _observation(payload["consensus"], "consensus")
        metrics.append(calculate_consensus_surprise(current, consensus))

    return {
        "schema_version": "geni-economic-metrics-output-v1",
        "scope": "descriptive_arithmetic_only",
        "metrics": [_metric_payload(metric) for metric in metrics],
        "limitations": [
            "Calculations do not establish economic relevance, impact, causality, or forecasts.",
            "Input evidence references are preserved but are not independently verified.",
            "No source acquisition, rights assessment, persistence, or publication is performed.",
        ],
    }


def _unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    """Reject duplicate keys instead of silently accepting the last occurrence."""
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"input contains duplicate JSON object key: {key}.")
        result[key] = value
    return result


def _reject_nonstandard_constant(value: str) -> None:
    raise ValueError(f"input contains non-standard JSON constant: {value}.")


def calculate_metrics_json(raw_json: str) -> str:
    """Parse a strict JSON document and return stable calculation output."""
    try:
        document = json.loads(
            raw_json,
            object_pairs_hook=_unique_object,
            parse_constant=_reject_nonstandard_constant,
        )
    except json.JSONDecodeError as exc:
        raise ValueError(f"input is not valid JSON: {exc.msg}.") from exc
    return json.dumps(
        calculate_metrics_document(document),
        ensure_ascii=False,
        indent=2,
    )
