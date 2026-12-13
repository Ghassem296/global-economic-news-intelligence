"""Provenance-preserving descriptive calculations for economic observations.

These calculations describe supplied observations only. They do not assign
importance, economic relevance, causal impact, forecasts, or publication status.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from enum import StrEnum

from global_economic_news_intelligence.domain.validation import (
    require_aware_instant,
    require_optional_finite_decimal,
    require_text,
)


class ObservationStatus(StrEnum):
    """Explicit availability states; missing observations are never coerced to zero."""

    OBSERVED = "OBSERVED"
    UNAVAILABLE = "UNAVAILABLE"
    CONFLICTING = "CONFLICTING"
    NOT_ESTABLISHED = "NOT_ESTABLISHED"
    NOT_APPLICABLE = "NOT_APPLICABLE"


class MetricStatus(StrEnum):
    CALCULATED = "CALCULATED"
    NOT_CALCULABLE = "NOT_CALCULABLE"


class MetricKind(StrEnum):
    ABSOLUTE_CHANGE = "ABSOLUTE_CHANGE"
    PERCENT_CHANGE = "PERCENT_CHANGE"
    CONSENSUS_SURPRISE = "CONSENSUS_SURPRISE"


@dataclass(frozen=True, slots=True)
class EconomicObservation:
    """One sourced observation for a named series and reporting period."""

    series_reference: str
    period_reference: str
    observed_at: datetime
    value: Decimal | None
    unit: str
    source_reference: str
    evidence_reference: str
    status: ObservationStatus = ObservationStatus.OBSERVED

    def __post_init__(self) -> None:
        for field_name in (
            "series_reference",
            "period_reference",
            "unit",
            "source_reference",
            "evidence_reference",
        ):
            require_text(getattr(self, field_name), field_name)
        require_aware_instant(self.observed_at, "observed_at")
        if not isinstance(self.status, ObservationStatus):
            raise ValueError("status must be an ObservationStatus.")
        require_optional_finite_decimal(self.value, "value")
        if self.status is ObservationStatus.OBSERVED and self.value is None:
            raise ValueError("OBSERVED observations require a finite value.")
        if self.status is not ObservationStatus.OBSERVED and self.value is not None:
            raise ValueError("Non-OBSERVED observations must not carry a numeric value.")


@dataclass(frozen=True, slots=True)
class DerivedEconomicMetric:
    """A transparent arithmetic result with exact input-evidence lineage."""

    kind: MetricKind
    value: Decimal | None
    unit: str
    status: MetricStatus
    formula: str
    input_evidence_references: tuple[str, ...]
    unavailable_reason: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.kind, MetricKind):
            raise ValueError("kind must be a MetricKind.")
        if not isinstance(self.status, MetricStatus):
            raise ValueError("status must be a MetricStatus.")
        require_text(self.unit, "unit")
        require_text(self.formula, "formula")
        if (
            not isinstance(self.input_evidence_references, tuple)
            or not self.input_evidence_references
        ):
            raise ValueError("input_evidence_references must be a non-empty tuple.")
        for reference in self.input_evidence_references:
            require_text(reference, "input_evidence_reference")
        require_optional_finite_decimal(self.value, "value")
        if self.status is MetricStatus.CALCULATED:
            if self.value is None or self.unavailable_reason is not None:
                raise ValueError("CALCULATED metrics require a value and no unavailable reason.")
        elif self.value is not None or self.unavailable_reason is None:
            raise ValueError("NOT_CALCULABLE metrics require a reason and no value.")


def _require_compatible_series(left: EconomicObservation, right: EconomicObservation) -> None:
    if left.series_reference != right.series_reference:
        raise ValueError("observations must refer to the same economic series.")
    if left.unit != right.unit:
        raise ValueError("observations must use the same unit.")


def _not_calculable(
    kind: MetricKind,
    *,
    unit: str,
    formula: str,
    inputs: tuple[EconomicObservation, ...],
    reason: str,
) -> DerivedEconomicMetric:
    return DerivedEconomicMetric(
        kind=kind,
        value=None,
        unit=unit,
        status=MetricStatus.NOT_CALCULABLE,
        formula=formula,
        input_evidence_references=tuple(item.evidence_reference for item in inputs),
        unavailable_reason=reason,
    )


def calculate_absolute_change(
    current: EconomicObservation,
    previous: EconomicObservation,
) -> DerivedEconomicMetric:
    """Calculate current minus previous without interpreting economic impact."""
    _require_compatible_series(current, previous)
    if current.period_reference == previous.period_reference:
        raise ValueError("period-change observations must refer to distinct periods.")
    formula = "current.value - previous.value"
    if (
        current.status is not ObservationStatus.OBSERVED
        or previous.status is not ObservationStatus.OBSERVED
    ):
        return _not_calculable(
            MetricKind.ABSOLUTE_CHANGE,
            unit=current.unit,
            formula=formula,
            inputs=(current, previous),
            reason="INPUT_NOT_OBSERVED",
        )
    assert current.value is not None and previous.value is not None
    return DerivedEconomicMetric(
        kind=MetricKind.ABSOLUTE_CHANGE,
        value=current.value - previous.value,
        unit=current.unit,
        status=MetricStatus.CALCULATED,
        formula=formula,
        input_evidence_references=(current.evidence_reference, previous.evidence_reference),
    )


def calculate_percent_change(
    current: EconomicObservation,
    previous: EconomicObservation,
) -> DerivedEconomicMetric:
    """Calculate percentage change; zero baselines remain explicitly undefined."""
    _require_compatible_series(current, previous)
    if current.period_reference == previous.period_reference:
        raise ValueError("period-change observations must refer to distinct periods.")
    formula = "((current.value - previous.value) / previous.value) * 100"
    if (
        current.status is not ObservationStatus.OBSERVED
        or previous.status is not ObservationStatus.OBSERVED
    ):
        return _not_calculable(
            MetricKind.PERCENT_CHANGE,
            unit="percent",
            formula=formula,
            inputs=(current, previous),
            reason="INPUT_NOT_OBSERVED",
        )
    assert current.value is not None and previous.value is not None
    if previous.value == 0:
        return _not_calculable(
            MetricKind.PERCENT_CHANGE,
            unit="percent",
            formula=formula,
            inputs=(current, previous),
            reason="ZERO_BASELINE",
        )
    return DerivedEconomicMetric(
        kind=MetricKind.PERCENT_CHANGE,
        value=((current.value - previous.value) / previous.value) * Decimal("100"),
        unit="percent",
        status=MetricStatus.CALCULATED,
        formula=formula,
        input_evidence_references=(current.evidence_reference, previous.evidence_reference),
    )


def calculate_consensus_surprise(
    actual: EconomicObservation,
    consensus: EconomicObservation,
) -> DerivedEconomicMetric:
    """Calculate actual minus consensus for the same series and period."""
    _require_compatible_series(actual, consensus)
    if actual.period_reference != consensus.period_reference:
        raise ValueError("actual and consensus observations must refer to the same period.")
    formula = "actual.value - consensus.value"
    if (
        actual.status is not ObservationStatus.OBSERVED
        or consensus.status is not ObservationStatus.OBSERVED
    ):
        return _not_calculable(
            MetricKind.CONSENSUS_SURPRISE,
            unit=actual.unit,
            formula=formula,
            inputs=(actual, consensus),
            reason="INPUT_NOT_OBSERVED",
        )
    assert actual.value is not None and consensus.value is not None
    return DerivedEconomicMetric(
        kind=MetricKind.CONSENSUS_SURPRISE,
        value=actual.value - consensus.value,
        unit=actual.unit,
        status=MetricStatus.CALCULATED,
        formula=formula,
        input_evidence_references=(actual.evidence_reference, consensus.evidence_reference),
    )
