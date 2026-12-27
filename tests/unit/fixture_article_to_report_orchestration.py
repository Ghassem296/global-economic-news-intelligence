"""Atomic, synthetic-only ArticleRevision -> Evidence -> Analysis -> Report flow.

This helper deliberately uses in-memory fixture repositories and a rollback-capable
UnitOfWork wrapper. It is not a production persistence adapter or publication workflow.
"""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum

from fixture_report_ports import (
    AnalysisAppendDTO,
    EvidenceAppendDTO,
    ReportAppendDTO,
)
from fixture_report_slice import (
    AnalysisFixture,
    EvidenceFixture,
    ReportRequest,
    ReportVersionFixture,
    build_fixture_report,
)

from global_economic_news_intelligence.application.article_revision_commands import (
    PersistArticleRevisionCommand,
)
from global_economic_news_intelligence.application.article_revision_service import (
    ArticleRevisionService,
)
from global_economic_news_intelligence.domain.contracts import (
    CommandMetadata,
    CommitResult,
    UnitOfWork,
)


class FixtureAuthorizationDecision(StrEnum):
    ALLOW = "ALLOW"
    DENY = "DENY"
    REQUIRES_REVIEW = "REQUIRES_REVIEW"


class FixtureAuthorizationAdapter:
    """Test-only policy seam; review-required decisions fail closed."""

    def __init__(self, decision: FixtureAuthorizationDecision) -> None:
        self.decision = decision
        self.calls: list[tuple[str, str, UnitOfWork | None]] = []

    def is_authorized(
        self,
        metadata: CommandMetadata,
        *,
        action: str,
        resource_reference: str,
        uow: UnitOfWork | None,
    ) -> bool:
        self.calls.append((action, resource_reference, uow))
        return self.decision is FixtureAuthorizationDecision.ALLOW


@dataclass(frozen=True, slots=True)
class FixtureOrchestrationResult:
    article_id: str
    revision_id: str
    report: ReportVersionFixture


class FixtureReportStore:
    """In-memory child aggregate store participating in the fixture transaction."""

    def __init__(self) -> None:
        self.evidence: dict[str, EvidenceFixture] = {}
        self.analyses: dict[str, AnalysisFixture] = {}
        self.reports: dict[str, ReportVersionFixture] = {}

    def append_evidence(
        self, command: EvidenceAppendDTO, *, uow: UnitOfWork
    ) -> EvidenceFixture:
        if not isinstance(uow, FixtureAtomicUnitOfWork):
            raise TypeError("fixture evidence append requires the shared fixture UnitOfWork")
        item = command.evidence
        if item.evidence_id in self.evidence:
            raise ValueError(f"duplicate fixture evidence: {item.evidence_id}")
        self.evidence[item.evidence_id] = item
        return item

    def append_analysis(
        self, command: AnalysisAppendDTO, *, uow: UnitOfWork
    ) -> AnalysisFixture:
        if not isinstance(uow, FixtureAtomicUnitOfWork):
            raise TypeError("fixture analysis append requires the shared fixture UnitOfWork")
        item = command.analysis
        if item.analysis_id in self.analyses:
            raise ValueError(f"duplicate fixture analysis: {item.analysis_id}")
        self.analyses[item.analysis_id] = item
        return item

    def append_report(
        self, command: ReportAppendDTO, *, uow: UnitOfWork
    ) -> ReportVersionFixture:
        if not isinstance(uow, FixtureAtomicUnitOfWork):
            raise TypeError("fixture report append requires the shared fixture UnitOfWork")
        item = command.report
        if item.report_id in self.reports:
            raise ValueError(f"duplicate fixture report: {item.report_id}")
        self.reports[item.report_id] = item
        return item


class FixtureAtomicUnitOfWork:
    """Rollback adapter for legacy in-memory fakes that mutate eagerly."""

    def __init__(self, delegate: UnitOfWork, dependencies: dict[str, object],
                 report_store: FixtureReportStore) -> None:
        self._delegate = delegate
        self._dependencies = dependencies
        self._report_store = report_store
        self._snapshot = self._capture()
        self._finished = False

    @staticmethod
    def _state(value: object) -> dict[str, object]:
        # Repository values are immutable fixture records; copy mutable containers
        # without attempting to deepcopy MappingProxyType fields inside records.
        state: dict[str, object] = {}
        for key, item in value.__dict__.items():
            if isinstance(item, dict):
                state[key] = dict(item)
            elif isinstance(item, list):
                state[key] = list(item)
            else:
                state[key] = item
        return state

    def _capture(self) -> dict[str, object]:
        names = ("articles", "revisions", "idempotency", "ids")
        captured = {name: self._state(self._dependencies[name]) for name in names}
        captured["report_store"] = self._state(self._report_store)
        return captured

    def _restore(self) -> None:
        for name in ("articles", "revisions", "idempotency", "ids"):
            target = self._dependencies[name]
            target.__dict__.clear()
            target.__dict__.update(self._state_from_snapshot(self._snapshot[name]))
        self._report_store.__dict__.clear()
        self._report_store.__dict__.update(
            self._state_from_snapshot(self._snapshot["report_store"])
        )

    @staticmethod
    def _state_from_snapshot(snapshot: object) -> dict[str, object]:
        return {
            key: dict(value) if isinstance(value, dict)
            else list(value) if isinstance(value, list)
            else value
            for key, value in snapshot.items()
        }

    def commit(self) -> CommitResult:
        if self._finished:
            raise RuntimeError("fixture UnitOfWork is already finished")
        result = self._delegate.commit()
        self._finished = True
        return result

    def rollback(self) -> None:
        if self._finished:
            return
        try:
            self._delegate.rollback()
        finally:
            self._restore()
            self._finished = True


class FixtureArticleToReportOrchestrator:
    """Coordinates all fixture writes under one caller-owned UnitOfWork."""

    def __init__(
        self,
        *,
        article_revisions: ArticleRevisionService,
        dependencies: dict[str, object],
        report_store: FixtureReportStore,
    ) -> None:
        self._article_revisions = article_revisions
        self._dependencies = dependencies
        self._report_store = report_store

    def execute(
        self,
        command: PersistArticleRevisionCommand,
        *,
        evidence: tuple[EvidenceFixture, ...],
        analyses: tuple[AnalysisFixture, ...],
        report_request_factory: Callable[[str], ReportRequest],
        fail_after: str | None = None,
    ) -> FixtureOrchestrationResult:
        # Fail closed before opening a transaction; repeat checks inside the UoW below.
        self._article_revisions.preflight(command)
        factory = self._dependencies["uow_factory"]
        raw_uow = factory.begin()
        uow = FixtureAtomicUnitOfWork(raw_uow, self._dependencies, self._report_store)
        try:
            persisted, replayed = self._article_revisions.execute_in_uow(
                command, uow, preflight=False
            )
            if replayed:
                replay_request = report_request_factory(persisted.revision_id)
                if replay_request.article_revision_ids != (persisted.revision_id,):
                    raise ValueError("report must reference the exact persisted ArticleRevision")
                if replay_request.evidence != evidence or replay_request.analyses != analyses:
                    raise ValueError("report inputs must equal the child fixture writes")
                existing = self._report_store.reports.get(replay_request.report_id)
                if existing is None:
                    raise RuntimeError(
                        "idempotent ArticleRevision replay has no matching fixture report"
                    )
                replay_candidate = build_fixture_report(replay_request)
                if replay_candidate != existing:
                    raise ValueError(
                        "idempotency replay conflicts with the existing fixture report payload"
                    )
                uow.rollback()
                return FixtureOrchestrationResult(
                    persisted.article_id, persisted.revision_id, existing
                )

            if fail_after == "article":
                raise RuntimeError("injected failure after ArticleRevision writes")

            for item in evidence:
                self._report_store.append_evidence(EvidenceAppendDTO(item), uow=uow)
            if fail_after == "evidence":
                raise RuntimeError("injected failure after evidence writes")

            for item in analyses:
                self._report_store.append_analysis(AnalysisAppendDTO(item), uow=uow)
            if fail_after == "analysis":
                raise RuntimeError("injected failure after analysis writes")

            request = report_request_factory(persisted.revision_id)
            if request.article_revision_ids != (persisted.revision_id,):
                raise ValueError("report must reference the exact persisted ArticleRevision")
            if request.evidence != evidence or request.analyses != analyses:
                raise ValueError("report inputs must equal the child fixture writes")
            report = build_fixture_report(request)
            self._report_store.append_report(ReportAppendDTO(report), uow=uow)
            if fail_after == "report":
                raise RuntimeError("injected failure after report write")

            uow.commit()
            return FixtureOrchestrationResult(persisted.article_id, persisted.revision_id, report)
        except BaseException:
            uow.rollback()
            raise
