"""Tests for immutable, versioned synthetic append contracts."""
from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import UTC, datetime

import pytest
from fixture_report_ports import (
    AnalysisAppendDTO,
    EvidenceAppendDTO,
    ReportAppendDTO,
)
from fixture_report_slice import (
    AnalysisFixture,
    AssessmentType,
    EvidenceFixture,
    EvidenceUsage,
    EvidenceUse,
    ReportRequest,
    build_fixture_report,
)

from global_economic_news_intelligence.application.synthetic_report_service import (
    SyntheticReportAppendService,
)
from global_economic_news_intelligence.domain.contracts import (
    CommandMetadata,
    CommitResult,
    UnitOfWork,
)
from global_economic_news_intelligence.exceptions import ErrorCode, GeniError


def _fixtures():
    evidence = EvidenceFixture(
        evidence_id="fixture-evidence-contract",
        source_reference="synthetic://fixture/contracts",
        origin="SYNTHETIC_FIXTURE",
        rights_assessment_reference="fixture-rights:test-only",
    )
    analysis = AnalysisFixture(
        analysis_id="fixture-analysis-contract",
        event_id="fixture-event-contract",
        analysis_type=AssessmentType.IMPORTANCE,
        version="fixture-analysis-v1",
        content="Synthetic supplied assessment.",
        structured_output_json='{"fixture_only":true}',
        schema_version="fixture-analysis-schema-v1",
        methodology_version="fixture-methodology-v1",
        confidence=None,
        evidence_uses=(EvidenceUse(evidence.evidence_id, EvidenceUsage.CONTEXT),),
        article_revision_ids=("fixture-revision-contract",),
    )
    request = ReportRequest(
        report_id="fixture-report-contract",
        version="fixture-report-v1",
        report_type="SYNTHETIC_EVENT_REPORT",
        report_scope="event:fixture-event-contract",
        title="Synthetic contract report",
        language="en",
        template_version="fixture-template-v1",
        generated_at=datetime(2026, 12, 13, tzinfo=UTC),
        event_ids=("fixture-event-contract",),
        article_revision_ids=("fixture-revision-contract",),
        analyses=(analysis,),
        evidence=(evidence,),
    )
    return evidence, analysis, build_fixture_report(request)


def test_append_dto_fingerprints_are_stable_and_payload_sensitive() -> None:
    evidence, analysis, report = _fixtures()
    first = EvidenceAppendDTO(evidence)
    assert first.fingerprint == EvidenceAppendDTO(evidence).fingerprint
    assert first.fingerprint != EvidenceAppendDTO(
        replace(evidence, source_reference="synthetic://fixture/contracts-variant")
    ).fingerprint

    analysis_dto = AnalysisAppendDTO(analysis)
    assert analysis_dto.fingerprint == AnalysisAppendDTO(analysis).fingerprint
    assert analysis_dto.fingerprint != AnalysisAppendDTO(
        replace(analysis, content="Changed synthetic content.")
    ).fingerprint

    report_dto = ReportAppendDTO(report)
    assert report_dto.fingerprint == ReportAppendDTO(report).fingerprint
    assert len(report_dto.fingerprint) == 64


@pytest.mark.parametrize(
    ("dto_type", "value", "schema"),
    [
        (EvidenceAppendDTO, _fixtures()[0], "fixture-evidence-append-v0"),
        (AnalysisAppendDTO, _fixtures()[1], "fixture-analysis-append-v0"),
        (ReportAppendDTO, _fixtures()[2], "fixture-report-append-v0"),
    ],
)
def test_append_dto_rejects_unknown_schema_versions(dto_type, value, schema) -> None:
    with pytest.raises(ValueError, match="unsupported"):
        dto_type(value, schema_version=schema)


@dataclass(frozen=True)
class _ExternalEvidence:
    evidence_id: str = "evidence-from-publisher"
    source_reference: str = "https://publisher.example/article"
    origin: str = "PUBLISHER_WEB"
    rights_assessment_reference: str = "rights-assessment:unapproved"


def test_application_evidence_append_rejects_non_fixture_provenance() -> None:
    with pytest.raises(ValueError, match="synthetic://fixture/"):
        EvidenceAppendDTO(_ExternalEvidence())


def test_append_dtos_are_application_contracts_not_test_definitions() -> None:
    assert EvidenceAppendDTO.__module__ == (
        "global_economic_news_intelligence.application.synthetic_report_ports"
    )
    assert AnalysisAppendDTO.__module__ == EvidenceAppendDTO.__module__
    assert ReportAppendDTO.__module__ == EvidenceAppendDTO.__module__



class _AtomicUow:
    def __init__(self) -> None:
        self.committed = False
        self.rolled_back = False
        self._undo = []

    def add_undo(self, callback) -> None:
        self._undo.append(callback)

    def commit(self) -> CommitResult:
        self.committed = True
        self._undo.clear()
        return CommitResult()

    def rollback(self) -> None:
        if not self.rolled_back and not self.committed:
            for callback in reversed(self._undo):
                callback()
            self._undo.clear()
        self.rolled_back = True


class _AtomicUowFactory:
    def __init__(self) -> None:
        self.items = []

    def begin(self) -> _AtomicUow:
        item = _AtomicUow()
        self.items.append(item)
        return item


class _TransactionalStore:
    def __init__(self, fail_on: str | None = None) -> None:
        self.evidence = {}
        self.analyses = {}
        self.reports = {}
        self.fail_on = fail_on
        self.calls = []

    @staticmethod
    def _append(target, key, value, uow: _AtomicUow) -> None:
        if key in target:
            raise ValueError(f"duplicate fixture record: {key}")
        target[key] = value
        uow.add_undo(lambda: target.pop(key, None))

    def append_evidence(self, command, *, uow: UnitOfWork):
        assert isinstance(uow, _AtomicUow)
        self.calls.append(("evidence", uow))
        self._append(self.evidence, command.evidence.evidence_id, command.evidence, uow)
        return command.evidence

    def append_analysis(self, command, *, uow: UnitOfWork):
        assert isinstance(uow, _AtomicUow)
        self.calls.append(("analysis", uow))
        if self.fail_on == "analysis":
            raise RuntimeError("injected analysis append failure")
        self._append(self.analyses, command.analysis.analysis_id, command.analysis, uow)
        return command.analysis

    def append_report(self, command, *, uow: UnitOfWork):
        assert isinstance(uow, _AtomicUow)
        self.calls.append(("report", uow))
        if self.fail_on == "report":
            raise RuntimeError("injected report append failure")
        self._append(self.reports, command.report.report_id, command.report, uow)
        return command.report


class _Authorization:
    def __init__(self, allowed: bool = True) -> None:
        self.allowed = allowed
        self.calls = []

    def is_authorized(self, metadata, *, action, resource_reference, uow):
        self.calls.append((action, resource_reference, uow))
        return self.allowed


class _Idempotency:
    def __init__(self) -> None:
        self.entries = {}

    def claim(self, *, scope, key, request_fingerprint, uow: _AtomicUow):
        identity = (scope, key)
        previous = self.entries.get(identity)
        if previous is None:
            self.entries[identity] = (request_fingerprint, None)
            uow.add_undo(lambda: self.entries.pop(identity, None))
            return None
        if previous[0] != request_fingerprint:
            raise ValueError("idempotency key payload conflict")
        return previous[1]

    def complete(self, *, scope, key, request_fingerprint, resource_id, uow):
        identity = (scope, key)
        previous = self.entries[identity]
        self.entries[identity] = (request_fingerprint, resource_id)
        uow.add_undo(lambda: self.entries.__setitem__(identity, previous))


def _append_service(*, fail_on=None, allowed=True):
    evidence, analysis, report = _fixtures()
    store = _TransactionalStore(fail_on=fail_on)
    authorization = _Authorization(allowed=allowed)
    idempotency = _Idempotency()
    factory = _AtomicUowFactory()
    service = SyntheticReportAppendService(
        evidence=store,
        analyses=store,
        reports=store,
        authorization=authorization,
        idempotency=idempotency,
        unit_of_work_factory=factory,
    )
    metadata = CommandMetadata(
        command_id="fixture-batch-1",
        schema_version="fixture-command-v1",
        actor_reference="fixture-actor",
        authorization_reference="fixture-authz",
        correlation_id="fixture-correlation",
        idempotency_scope="synthetic-report-fixture",
        idempotency_key="fixture-key-1",
    )
    return service, store, authorization, idempotency, factory, metadata, (
        EvidenceAppendDTO(evidence),
    ), (AnalysisAppendDTO(analysis),), ReportAppendDTO(report)


def test_synthetic_append_service_commits_all_aggregates_in_one_transaction() -> None:
    (
        service, store, authorization, idempotency, factory,
        metadata, evidence, analyses, report,
    ) = _append_service()
    result = service.execute(
        metadata=metadata, evidence=evidence, analyses=analyses, report=report
    )

    assert result.batch_id == metadata.command_id
    assert result.evidence_ids == (evidence[0].evidence.evidence_id,)
    assert result.analysis_ids == (analyses[0].analysis.analysis_id,)
    assert result.report_id == report.report.report_id
    assert factory.items[0].committed
    assert not factory.items[0].rolled_back
    assert len({id(uow) for _, uow in store.calls}) == 1
    assert len(authorization.calls) == 2
    assert authorization.calls[0][2] is None
    assert authorization.calls[1][2] is factory.items[0]
    assert (
        idempotency.entries[(f"{service.ACTION}:synthetic-report-fixture", "fixture-key-1")][1]
        == metadata.command_id
    )


def test_synthetic_append_service_rolls_back_every_child_on_report_failure() -> None:
    (
        service, store, _, idempotency, factory,
        metadata, evidence, analyses, report,
    ) = _append_service(fail_on="report")

    with pytest.raises(RuntimeError, match="injected report append failure"):
        service.execute(
            metadata=metadata, evidence=evidence, analyses=analyses, report=report
        )

    assert factory.items[0].rolled_back
    assert not factory.items[0].committed
    assert store.evidence == {}
    assert store.analyses == {}
    assert store.reports == {}
    assert idempotency.entries == {}


def test_synthetic_append_service_denies_before_opening_transaction() -> None:
    (
        service, store, _, _, factory,
        metadata, evidence, analyses, report,
    ) = _append_service(allowed=False)

    with pytest.raises(GeniError) as exc:
        service.execute(
            metadata=metadata, evidence=evidence, analyses=analyses, report=report
        )

    assert exc.value.code is ErrorCode.AUTHORIZATION_DENIED
    assert factory.items == []
    assert store.evidence == store.analyses == store.reports == {}


def test_synthetic_append_service_replay_does_not_duplicate_child_records() -> None:
    service, store, _, _, factory, metadata, evidence, analyses, report = _append_service()
    first = service.execute(
        metadata=metadata, evidence=evidence, analyses=analyses, report=report
    )
    replay = service.execute(
        metadata=metadata, evidence=evidence, analyses=analyses, report=report
    )

    assert replay == first
    assert len(factory.items) == 2
    assert factory.items[0].committed
    assert factory.items[1].rolled_back
    assert len(store.evidence) == len(store.analyses) == len(store.reports) == 1


def test_synthetic_append_service_replay_returns_original_batch_identifier() -> None:
    service, store, _, _, factory, metadata, evidence, analyses, report = _append_service()
    first = service.execute(
        metadata=metadata, evidence=evidence, analyses=analyses, report=report
    )
    retry_metadata = replace(metadata, command_id="fixture-batch-retry")
    replay = service.execute(
        metadata=retry_metadata, evidence=evidence, analyses=analyses, report=report
    )

    assert replay == first
    assert replay.batch_id == "fixture-batch-1"
    assert len(factory.items) == 2
    assert len(store.evidence) == len(store.analyses) == len(store.reports) == 1



def test_synthetic_append_replay_is_bound_to_original_authorization_context() -> None:
    service, _, authorization, idempotency, factory, metadata, evidence, analyses, report = (
        _append_service()
    )
    service.execute(
        metadata=metadata, evidence=evidence, analyses=analyses, report=report
    )
    retry_metadata = replace(metadata, command_id="fixture-batch-retry")
    service.execute(
        metadata=retry_metadata, evidence=evidence, analyses=analyses, report=report
    )

    assert authorization.calls[0][1] == authorization.calls[1][1]
    entry_key = (
        f"{service.ACTION}:{metadata.idempotency_scope}",
        metadata.idempotency_key,
    )
    assert idempotency.entries[entry_key][0] == service._fingerprint(
        metadata, evidence, analyses, report
    )

    different_actor = replace(retry_metadata, actor_reference="fixture-other-actor")
    with pytest.raises(ValueError, match="idempotency key payload conflict"):
        service.execute(
            metadata=different_actor,
            evidence=evidence,
            analyses=analyses,
            report=report,
        )
    assert factory.items[-1].rolled_back


def test_synthetic_append_fingerprint_uses_unambiguous_metadata_encoding() -> None:
    service, _, _, _, _, metadata, evidence, analyses, report = _append_service()
    left = replace(
        metadata, actor_reference="actor|segment", authorization_reference="grant"
    )
    right = replace(
        metadata, actor_reference="actor", authorization_reference="segment|grant"
    )

    assert service._fingerprint(left, evidence, analyses, report) != (
        service._fingerprint(right, evidence, analyses, report)
    )
