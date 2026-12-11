from __future__ import annotations

from typing import Any

from global_economic_news_intelligence.application.repositories import (
    AnalysisRepository,
    EvidenceRepository,
    ReportRepository,
)
from global_economic_news_intelligence.domain.contracts import Page, UnitOfWork


class FakeEvidenceRepository:
    def get_by_id(self, evidence_id: str) -> dict[str, Any] | None:
        return None

    def append_evidence(
        self, evidence: dict[str, Any], uow: UnitOfWork
    ) -> dict[str, Any]:
        return evidence

    def list_for_subject(
        self, subject: object, query: object
    ) -> Page[dict[str, Any]]:
        return Page(items=())


class FakeAnalysisRepository:
    def get_by_id(self, analysis_id: str) -> dict[str, Any] | None:
        return None

    def append_analysis(
        self, command: object, uow: UnitOfWork
    ) -> dict[str, Any]:
        return {}

    def list_for_event(
        self, event_id: str, analysis_type: object, query: object
    ) -> Page[dict[str, Any]]:
        return Page(items=())


class FakeReportRepository:
    def get_by_id(self, report_id: str) -> dict[str, Any] | None:
        return None

    def get_latest_for_subject(self, subject: object) -> dict[str, Any] | None:
        return None

    def append_report_version(
        self, command: object, uow: UnitOfWork
    ) -> dict[str, Any]:
        return {}


def test_evidence_repository_port_is_structurally_implementable() -> None:
    repository: EvidenceRepository[dict[str, Any], object, object, object] = (
        FakeEvidenceRepository()
    )
    assert isinstance(repository, EvidenceRepository)


def test_analysis_repository_port_is_structurally_implementable() -> None:
    repository: AnalysisRepository[dict[str, Any], object, object, object] = (
        FakeAnalysisRepository()
    )
    assert isinstance(repository, AnalysisRepository)


def test_report_repository_port_is_structurally_implementable() -> None:
    repository: ReportRepository[dict[str, Any], object, object] = FakeReportRepository()
    assert isinstance(repository, ReportRepository)
