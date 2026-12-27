"""Append DTOs and repository ports for the bounded synthetic report slice.

These contracts accept only dataclass-backed fixture records with explicit synthetic
provenance. They are not production Evidence/Analysis/Report schemas and must not be
used by ingestion, LLM execution, publication, or delivery workflows.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field, is_dataclass
from datetime import datetime
from typing import Protocol, runtime_checkable

from global_economic_news_intelligence.domain.contracts import UnitOfWork

EVIDENCE_APPEND_SCHEMA = "fixture-evidence-append-v1"
ANALYSIS_APPEND_SCHEMA = "fixture-analysis-append-v1"
REPORT_APPEND_SCHEMA = "fixture-report-append-v1"


class EvidenceFixtureRecord(Protocol):
    evidence_id: str
    source_reference: str
    origin: str
    rights_assessment_reference: str


class AnalysisFixtureRecord(Protocol):
    analysis_id: str


class ReportFixtureRecord(Protocol):
    report_id: str


def _canonical_fingerprint(kind: str, schema_version: str, value: object) -> str:
    if not is_dataclass(value) or isinstance(value, type):
        raise TypeError("synthetic append payload must be a dataclass instance")

    def encode(item: object) -> str:
        if isinstance(item, datetime):
            if item.utcoffset() is None:
                raise ValueError("fingerprint datetimes must be timezone-aware")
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


def _required_text(value: object, field_name: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field_name} must be a non-empty string")


@dataclass(frozen=True, slots=True)
class EvidenceAppendDTO:
    evidence: EvidenceFixtureRecord
    schema_version: str = EVIDENCE_APPEND_SCHEMA
    fingerprint: str = field(init=False)

    def __post_init__(self) -> None:
        _required_text(getattr(self.evidence, "evidence_id", None), "evidence_id")
        source = getattr(self.evidence, "source_reference", None)
        origin = getattr(self.evidence, "origin", None)
        rights = getattr(self.evidence, "rights_assessment_reference", None)
        _required_text(source, "source_reference")
        _required_text(origin, "origin")
        _required_text(rights, "rights_assessment_reference")
        if not isinstance(source, str) or not isinstance(rights, str):
            raise ValueError("synthetic evidence provenance fields must be strings")
        if not source.startswith("synthetic://fixture/"):
            raise ValueError("source_reference must use synthetic://fixture/")
        if origin != "SYNTHETIC_FIXTURE":
            raise ValueError("origin must be SYNTHETIC_FIXTURE")
        if not rights.startswith("fixture-rights:"):
            raise ValueError("rights_assessment_reference must use fixture-rights:")
        if self.schema_version != EVIDENCE_APPEND_SCHEMA:
            raise ValueError("unsupported evidence append schema_version")
        object.__setattr__(
            self,
            "fingerprint",
            _canonical_fingerprint("EVIDENCE", self.schema_version, self.evidence),
        )


@dataclass(frozen=True, slots=True)
class AnalysisAppendDTO:
    analysis: AnalysisFixtureRecord
    schema_version: str = ANALYSIS_APPEND_SCHEMA
    fingerprint: str = field(init=False)

    def __post_init__(self) -> None:
        _required_text(getattr(self.analysis, "analysis_id", None), "analysis_id")
        if self.schema_version != ANALYSIS_APPEND_SCHEMA:
            raise ValueError("unsupported analysis append schema_version")
        object.__setattr__(
            self,
            "fingerprint",
            _canonical_fingerprint("ANALYSIS", self.schema_version, self.analysis),
        )


@dataclass(frozen=True, slots=True)
class ReportAppendDTO:
    report: ReportFixtureRecord
    schema_version: str = REPORT_APPEND_SCHEMA
    fingerprint: str = field(init=False)

    def __post_init__(self) -> None:
        _required_text(getattr(self.report, "report_id", None), "report_id")
        if self.schema_version != REPORT_APPEND_SCHEMA:
            raise ValueError("unsupported report append schema_version")
        object.__setattr__(
            self,
            "fingerprint",
            _canonical_fingerprint("REPORT", self.schema_version, self.report),
        )


@runtime_checkable
class EvidenceFixtureRepository(Protocol):
    def append_evidence(
        self, command: EvidenceAppendDTO, *, uow: UnitOfWork
    ) -> EvidenceFixtureRecord: ...


@runtime_checkable
class AnalysisFixtureRepository(Protocol):
    def append_analysis(
        self, command: AnalysisAppendDTO, *, uow: UnitOfWork
    ) -> AnalysisFixtureRecord: ...


@runtime_checkable
class ReportFixtureRepository(Protocol):
    def append_report(
        self, command: ReportAppendDTO, *, uow: UnitOfWork
    ) -> ReportFixtureRecord: ...
