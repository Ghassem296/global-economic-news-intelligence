from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal

import pytest

from global_economic_news_intelligence.domain.economic_metrics import (
    EconomicObservation,
    MetricKind,
    MetricStatus,
    ObservationStatus,
    calculate_absolute_change,
    calculate_consensus_surprise,
    calculate_percent_change,
)


def observation(
    *,
    period: str = "2026-Q4",
    value: Decimal | None = Decimal("105"),
    status: ObservationStatus = ObservationStatus.OBSERVED,
    series: str = "series:gdp-growth",
    unit: str = "percent",
    evidence: str = "evidence:1",
    observed_at: datetime = datetime(2026, 12, 1, tzinfo=UTC),
) -> EconomicObservation:
    return EconomicObservation(
        series_reference=series,
        period_reference=period,
        observed_at=observed_at,
        value=value,
        unit=unit,
        source_reference="source:official-statistics",
        evidence_reference=evidence,
        status=status,
    )


def test_absolute_change_preserves_exact_decimal_and_evidence_lineage() -> None:
    current = observation(value=Decimal("105.25"), evidence="evidence:current")
    previous = observation(period="2026-Q3", value=Decimal("104.75"), evidence="evidence:previous")

    result = calculate_absolute_change(current, previous)

    assert result.kind is MetricKind.ABSOLUTE_CHANGE
    assert result.status is MetricStatus.CALCULATED
    assert result.value == Decimal("0.50")
    assert result.unit == "percent"
    assert result.input_evidence_references == ("evidence:current", "evidence:previous")


def test_percent_change_uses_explicit_previous_value_denominator() -> None:
    current = observation(value=Decimal("110"))
    previous = observation(period="2026-Q3", value=Decimal("100"))

    result = calculate_percent_change(current, previous)

    assert result.status is MetricStatus.CALCULATED
    assert result.value == Decimal("10")
    assert result.formula == "((current.value - previous.value) / previous.value) * 100"


def test_percent_change_does_not_invent_result_for_zero_baseline() -> None:
    current = observation(value=Decimal("1"))
    previous = observation(period="2026-Q3", value=Decimal("0"))

    result = calculate_percent_change(current, previous)

    assert result.status is MetricStatus.NOT_CALCULABLE
    assert result.value is None
    assert result.unavailable_reason == "ZERO_BASELINE"


@pytest.mark.parametrize(
    "status",
    [
        ObservationStatus.UNAVAILABLE,
        ObservationStatus.CONFLICTING,
        ObservationStatus.NOT_ESTABLISHED,
        ObservationStatus.NOT_APPLICABLE,
    ],
)
def test_missing_or_conflicting_input_is_not_coerced_to_zero(status: ObservationStatus) -> None:
    current = observation(value=None, status=status)
    previous = observation(period="2026-Q3", value=Decimal("100"))

    result = calculate_absolute_change(current, previous)

    assert result.status is MetricStatus.NOT_CALCULABLE
    assert result.value is None
    assert result.unavailable_reason == "INPUT_NOT_OBSERVED"
    assert result.input_evidence_references == ("evidence:1", "evidence:1")


def test_consensus_surprise_is_actual_minus_consensus() -> None:
    actual = observation(value=Decimal("3.2"), evidence="evidence:actual")
    consensus = observation(value=Decimal("3.0"), evidence="evidence:consensus")

    result = calculate_consensus_surprise(actual, consensus)

    assert result.kind is MetricKind.CONSENSUS_SURPRISE
    assert result.value == Decimal("0.2")
    assert result.input_evidence_references == ("evidence:actual", "evidence:consensus")


@pytest.mark.parametrize(
    ("left", "right", "message"),
    [
        (observation(series="series:a"), observation(series="series:b"), "same economic series"),
        (observation(unit="index"), observation(unit="percent"), "same unit"),
        (observation(), observation(), "distinct periods"),
    ],
)
def test_period_change_rejects_incompatible_observations(
    left: EconomicObservation,
    right: EconomicObservation,
    message: str,
) -> None:
    with pytest.raises(ValueError, match=message):
        calculate_absolute_change(left, right)


def test_consensus_surprise_requires_same_reporting_period() -> None:
    with pytest.raises(ValueError, match="same period"):
        calculate_consensus_surprise(
            observation(period="2026-Q4"),
            observation(period="2026-Q3"),
        )


@pytest.mark.parametrize(
    ("status", "value"),
    [
        (ObservationStatus.OBSERVED, None),
        (ObservationStatus.UNAVAILABLE, Decimal("0")),
    ],
)
def test_observation_status_and_value_must_agree(
    status: ObservationStatus,
    value: Decimal | None,
) -> None:
    with pytest.raises(ValueError):
        observation(status=status, value=value)


def test_observation_rejects_non_finite_value() -> None:
    with pytest.raises(ValueError, match="finite Decimal"):
        observation(value=Decimal("NaN"))


def test_observation_requires_timezone_aware_timestamp() -> None:
    with pytest.raises(ValueError, match="timezone-aware"):
        observation(observed_at=datetime(2026, 12, 1))


def test_derived_metric_rejects_missing_lineage() -> None:
    from global_economic_news_intelligence.domain.economic_metrics import DerivedEconomicMetric

    with pytest.raises(ValueError, match="non-empty tuple"):
        DerivedEconomicMetric(
            kind=MetricKind.ABSOLUTE_CHANGE,
            value=Decimal("1"),
            unit="index-points",
            status=MetricStatus.CALCULATED,
            formula="current - previous",
            input_evidence_references=(),
        )
