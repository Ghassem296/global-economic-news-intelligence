"""Atomic orchestration for the bounded synthetic Evidence/Analysis/Report slice.

This service is deliberately fixture-only. It does not collect source material,
derive assessments, call an LLM, publish reports, or deliver content.
"""
from __future__ import annotations

import hashlib
import json
from contextlib import suppress
from dataclasses import dataclass
from typing import Protocol

from global_economic_news_intelligence.application.synthetic_report_ports import (
    AnalysisAppendDTO,
    AnalysisFixtureRepository,
    EvidenceAppendDTO,
    EvidenceFixtureRepository,
    ReportAppendDTO,
    ReportFixtureRepository,
)
from global_economic_news_intelligence.domain.contracts import (
    CommandMetadata,
    UnitOfWork,
    UnitOfWorkFactory,
)
from global_economic_news_intelligence.exceptions import ErrorCode, GeniError


@dataclass(frozen=True, slots=True)
class SyntheticReportAppendResult:
    """Identifiers acknowledged by one committed synthetic fixture transaction."""

    batch_id: str
    evidence_ids: tuple[str, ...]
    analysis_ids: tuple[str, ...]
    report_id: str


class SyntheticBatchAuthorization(Protocol):
    """Authorization seam compatible with the ArticleRevision application service."""

    def is_authorized(
        self,
        metadata: CommandMetadata,
        *,
        action: str,
        resource_reference: str,
        uow: UnitOfWork | None,
    ) -> bool: ...


class SyntheticBatchIdempotency(Protocol):
    """Idempotency claim/result port participating in the shared UnitOfWork."""

    def claim(
        self,
        *,
        scope: str,
        key: str,
        request_fingerprint: str,
        uow: UnitOfWork,
    ) -> str | None: ...

    def complete(
        self,
        *,
        scope: str,
        key: str,
        request_fingerprint: str,
        resource_id: str,
        uow: UnitOfWork,
    ) -> None: ...


class SyntheticReportAppendService:
    """Append fixture evidence, supplied analyses, and one report atomically."""

    ACTION = "synthetic.report-fixture.append"

    def __init__(
        self,
        *,
        evidence: EvidenceFixtureRepository,
        analyses: AnalysisFixtureRepository,
        reports: ReportFixtureRepository,
        authorization: SyntheticBatchAuthorization,
        idempotency: SyntheticBatchIdempotency,
        unit_of_work_factory: UnitOfWorkFactory,
    ) -> None:
        self._evidence = evidence
        self._analyses = analyses
        self._reports = reports
        self._authorization = authorization
        self._idempotency = idempotency
        self._uow_factory = unit_of_work_factory

    def execute(
        self,
        *,
        metadata: CommandMetadata,
        evidence: tuple[EvidenceAppendDTO, ...],
        analyses: tuple[AnalysisAppendDTO, ...],
        report: ReportAppendDTO,
    ) -> SyntheticReportAppendResult:
        """Commit all child aggregates together, or roll back the entire batch."""
        self._validate_batch(evidence, analyses, report)
        fingerprint = self._fingerprint(metadata, evidence, analyses, report)
        resource_reference = f"synthetic-report-batch:{fingerprint}"
        self._require_authorization(metadata, resource_reference, None)

        uow = self._uow_factory.begin()
        try:
            self._require_authorization(metadata, resource_reference, uow)
            replayed_resource = self._idempotency.claim(
                scope=f"{self.ACTION}:{metadata.idempotency_scope}",
                key=metadata.idempotency_key,
                request_fingerprint=fingerprint,
                uow=uow,
            )
            if replayed_resource is not None:
                uow.rollback()
                return self._result(replayed_resource, evidence, analyses, report)

            for evidence_item in evidence:
                self._evidence.append_evidence(evidence_item, uow=uow)
            for analysis_item in analyses:
                self._analyses.append_analysis(analysis_item, uow=uow)
            self._reports.append_report(report, uow=uow)
            self._idempotency.complete(
                scope=f"{self.ACTION}:{metadata.idempotency_scope}",
                key=metadata.idempotency_key,
                request_fingerprint=fingerprint,
                resource_id=metadata.command_id,
                uow=uow,
            )
            uow.commit()
            return self._result(metadata.command_id, evidence, analyses, report)
        except BaseException:
            with suppress(BaseException):
                uow.rollback()
            raise

    @staticmethod
    def _validate_batch(
        evidence: tuple[EvidenceAppendDTO, ...],
        analyses: tuple[AnalysisAppendDTO, ...],
        report: ReportAppendDTO,
    ) -> None:
        if not isinstance(evidence, tuple) or not all(
            isinstance(item, EvidenceAppendDTO) for item in evidence
        ):
            raise TypeError("evidence must be a tuple of EvidenceAppendDTO values")
        if not isinstance(analyses, tuple) or not all(
            isinstance(item, AnalysisAppendDTO) for item in analyses
        ):
            raise TypeError("analyses must be a tuple of AnalysisAppendDTO values")
        if not isinstance(report, ReportAppendDTO):
            raise TypeError("report must be a ReportAppendDTO")
        evidence_ids = tuple(item.evidence.evidence_id for item in evidence)
        analysis_ids = tuple(item.analysis.analysis_id for item in analyses)
        if len(evidence_ids) != len(set(evidence_ids)):
            raise ValueError("synthetic batch contains duplicate evidence IDs")
        if len(analysis_ids) != len(set(analysis_ids)):
            raise ValueError("synthetic batch contains duplicate analysis IDs")

    @staticmethod
    def _fingerprint(
        metadata: CommandMetadata,
        evidence: tuple[EvidenceAppendDTO, ...],
        analyses: tuple[AnalysisAppendDTO, ...],
        report: ReportAppendDTO,
    ) -> str:
        value = json.dumps(
            (
                "synthetic-report-batch-v1",
                metadata.schema_version,
                metadata.actor_reference,
                metadata.authorization_reference,
                metadata.expected_aggregate_version,
                tuple(item.fingerprint for item in evidence),
                tuple(item.fingerprint for item in analyses),
                report.fingerprint,
            ),
            ensure_ascii=False,
            separators=(",", ":"),
        )
        return hashlib.sha256(value.encode("utf-8")).hexdigest()

    def _require_authorization(
        self,
        metadata: CommandMetadata,
        resource_reference: str,
        uow: UnitOfWork | None,
    ) -> None:
        if not self._authorization.is_authorized(
            metadata,
            action=self.ACTION,
            resource_reference=resource_reference,
            uow=uow,
        ):
            raise GeniError(
                ErrorCode.AUTHORIZATION_DENIED,
                "Synthetic fixture report append is not authorized.",
                correlation_id=metadata.correlation_id,
            )

    @staticmethod
    def _result(
        batch_id: str,
        evidence: tuple[EvidenceAppendDTO, ...],
        analyses: tuple[AnalysisAppendDTO, ...],
        report: ReportAppendDTO,
    ) -> SyntheticReportAppendResult:
        return SyntheticReportAppendResult(
            batch_id=batch_id,
            evidence_ids=tuple(item.evidence.evidence_id for item in evidence),
            analysis_ids=tuple(item.analysis.analysis_id for item in analyses),
            report_id=report.report.report_id,
        )
