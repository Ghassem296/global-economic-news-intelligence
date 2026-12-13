"""Typed append contracts and repository ports for synthetic report fixtures.

These contracts are test-only. They do not define production persistence,
authorization, publication, or delivery capabilities.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field
from datetime import datetime
from typing import Protocol, runtime_checkable

from fixture_report_slice import (
    AnalysisFixture,
    EvidenceFixture,
    ReportVersionFixture,
)

from global_economic_news_intelligence.domain.contracts import UnitOfWork

EVIDENCE_APPEND_SCHEMA = "fixture-evidence-append-v1"
ANALYSIS_APPEND_SCHEMA = "fixture-analysis-append-v1"
REPORT_APPEND_SCHEMA = "fixture-report-append-v1"


def _canonical_fingerprint(kind: str, schema_version: str, value: object) -> str:
    def encode(item: object) -> str:
        if isinstance(item, datetime):
            return item.isoformat()
        raise TypeError(f"unsupported fingerprint value: {type(item).__name__}")

    payload = {
        "kind": kind,
        "schema_version": schema_version,
        "value": asdict(value),
    }
    encoded = json.dumps(
        payload,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
        default=encode,
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


@dataclass(frozen=True, slots=True)
class EvidenceAppendDTO:
    evidence: EvidenceFixture
    schema_version: str = EVIDENCE_APPEND_SCHEMA
    fingerprint: str = field(init=False)

    def __post_init__(self) -> None:
        if not isinstance(self.evidence, EvidenceFixture):
            raise TypeError("evidence must be an EvidenceFixture")
        if self.schema_version != EVIDENCE_APPEND_SCHEMA:
            raise ValueError("unsupported evidence append schema_version")
        object.__setattr__(
            self, "fingerprint",
            _canonical_fingerprint("EVIDENCE", self.schema_version, self.evidence),
        )


@dataclass(frozen=True, slots=True)
class AnalysisAppendDTO:
    analysis: AnalysisFixture
    schema_version: str = ANALYSIS_APPEND_SCHEMA
    fingerprint: str = field(init=False)

    def __post_init__(self) -> None:
        if not isinstance(self.analysis, AnalysisFixture):
            raise TypeError("analysis must be an AnalysisFixture")
        if self.schema_version != ANALYSIS_APPEND_SCHEMA:
            raise ValueError("unsupported analysis append schema_version")
        object.__setattr__(
            self, "fingerprint",
            _canonical_fingerprint("ANALYSIS", self.schema_version, self.analysis),
        )


@dataclass(frozen=True, slots=True)
class ReportAppendDTO:
    report: ReportVersionFixture
    schema_version: str = REPORT_APPEND_SCHEMA
    fingerprint: str = field(init=False)

    def __post_init__(self) -> None:
        if not isinstance(self.report, ReportVersionFixture):
            raise TypeError("report must be a ReportVersionFixture")
        if self.schema_version != REPORT_APPEND_SCHEMA:
            raise ValueError("unsupported report append schema_version")
        object.__setattr__(
            self, "fingerprint",
            _canonical_fingerprint("REPORT", self.schema_version, self.report),
        )


@runtime_checkable
class EvidenceFixtureRepository(Protocol):
    def append_evidence(
        self, command: EvidenceAppendDTO, *, uow: UnitOfWork
    ) -> EvidenceFixture: ...


@runtime_checkable
class AnalysisFixtureRepository(Protocol):
    def append_analysis(
        self, command: AnalysisAppendDTO, *, uow: UnitOfWork
    ) -> AnalysisFixture: ...


@runtime_checkable
class ReportFixtureRepository(Protocol):
    def append_report(
        self, command: ReportAppendDTO, *, uow: UnitOfWork
    ) -> ReportVersionFixture: ...
