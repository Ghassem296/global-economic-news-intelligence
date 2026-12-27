"""Failure-path tests for the bounded synthetic report orchestration service."""

from __future__ import annotations

from dataclasses import dataclass

import pytest

from global_economic_news_intelligence.application.synthetic_report_ports import (
    AnalysisAppendDTO,
    EvidenceAppendDTO,
    ReportAppendDTO,
)
from global_economic_news_intelligence.application.synthetic_report_service import (
    SyntheticReportAppendService,
)
from global_economic_news_intelligence.domain.contracts import CommandMetadata
from global_economic_news_intelligence.exceptions import GeniError


@dataclass(frozen=True, slots=True)
class EvidenceFixture:
    evidence_id: str = "evidence-1"
    source_reference: str = "synthetic://fixture/source-1"
    origin: str = "SYNTHETIC_FIXTURE"
    rights_assessment_reference: str = "fixture-rights:assessment-1"


@dataclass(frozen=True, slots=True)
class AnalysisFixture:
    analysis_id: str = "analysis-1"


@dataclass(frozen=True, slots=True)
class ReportFixture:
    report_id: str = "report-1"


class RecordingUnitOfWork:
    def __init__(self, *, fail_commit: bool = False) -> None:
        self.fail_commit = fail_commit
        self.commit_calls = 0
        self.rollback_calls = 0

    def commit(self) -> None:
        self.commit_calls += 1
        if self.fail_commit:
            raise RuntimeError("commit failed")

    def rollback(self) -> None:
        self.rollback_calls += 1


class UnitOfWorkFactory:
    def __init__(self, uow: RecordingUnitOfWork) -> None:
        self.uow = uow
        self.begin_calls = 0

    def begin(self) -> RecordingUnitOfWork:
        self.begin_calls += 1
        return self.uow


class Authorization:
    def __init__(self, *, deny_on_call: int | None = None) -> None:
        self.deny_on_call = deny_on_call
        self.calls = 0

    def is_authorized(
        self,
        metadata: CommandMetadata,
        *,
        action: str,
        resource_reference: str,
        uow: object | None,
    ) -> bool:
        self.calls += 1
        return self.calls != self.deny_on_call


class Idempotency:
    def __init__(
        self, *, fail_complete: bool = False, replay_resource: str | None = None
    ) -> None:
        self.fail_complete = fail_complete
        self.replay_resource = replay_resource
        self.claim_calls = 0
        self.complete_calls = 0

    def claim(
        self,
        *,
        scope: str,
        key: str,
        request_fingerprint: str,
        uow: object,
    ) -> None:
        self.claim_calls += 1
        return self.replay_resource

    def complete(
        self,
        *,
        scope: str,
        key: str,
        request_fingerprint: str,
        resource_id: str,
        uow: object,
    ) -> None:
        self.complete_calls += 1
        if self.fail_complete:
            raise RuntimeError("idempotency completion failed")


class RecordingRepository:
    def __init__(self, *, fail_on_call: int | None = None) -> None:
        self.fail_on_call = fail_on_call
        self.calls: list[object] = []

    def _record(self, command: object) -> None:
        self.calls.append(command)
        if len(self.calls) == self.fail_on_call:
            raise RuntimeError(f"append {self.fail_on_call} failed")

    def append_evidence(self, command: EvidenceAppendDTO, *, uow: object) -> object:
        self._record(command)
        return command.evidence

    def append_analysis(self, command: AnalysisAppendDTO, *, uow: object) -> object:
        self._record(command)
        return command.analysis

    def append_report(self, command: ReportAppendDTO, *, uow: object) -> object:
        self._record(command)
        return command.report


def make_service(
    *,
    uow: RecordingUnitOfWork,
    idempotency: Idempotency,
    fail_on_append: int | None = None,
    authorization: Authorization | None = None,
) -> tuple[SyntheticReportAppendService, RecordingRepository]:
    repository = RecordingRepository(fail_on_call=fail_on_append)
    service = SyntheticReportAppendService(
        evidence=repository,  # type: ignore[arg-type]
        analyses=repository,  # type: ignore[arg-type]
        reports=repository,  # type: ignore[arg-type]
        authorization=authorization or Authorization(),
        idempotency=idempotency,
        unit_of_work_factory=UnitOfWorkFactory(uow),  # type: ignore[arg-type]
    )
    return service, repository


def make_metadata() -> CommandMetadata:
    return CommandMetadata(
        command_id="command-1",
        schema_version="1",
        actor_reference="service:synthetic-test",
        authorization_reference="fixture-authorization:1",
        correlation_id="correlation-1",
        idempotency_scope="synthetic-batch",
        idempotency_key="key-1",
    )


def execute(service: SyntheticReportAppendService) -> None:
    service.execute(
        metadata=make_metadata(),
        evidence=(EvidenceAppendDTO(EvidenceFixture()),),
        analyses=(AnalysisAppendDTO(AnalysisFixture()),),
        report=ReportAppendDTO(ReportFixture()),
    )


@pytest.mark.parametrize("failed_append", [1, 2, 3])
def test_synthetic_report_service_rolls_back_when_repository_append_fails(
    failed_append: int,
) -> None:
    uow = RecordingUnitOfWork()
    idempotency = Idempotency()
    service, repository = make_service(
        uow=uow, idempotency=idempotency, fail_on_append=failed_append
    )

    with pytest.raises(RuntimeError, match=f"append {failed_append} failed"):
        execute(service)

    assert len(repository.calls) == failed_append
    assert idempotency.complete_calls == 0
    assert uow.commit_calls == 0
    assert uow.rollback_calls == 1


def test_synthetic_report_service_returns_verified_idempotency_replay_without_appends() -> None:
    uow = RecordingUnitOfWork()
    idempotency = Idempotency(replay_resource="command-original")
    service, repository = make_service(uow=uow, idempotency=idempotency)

    result = service.execute(
        metadata=make_metadata(),
        evidence=(EvidenceAppendDTO(EvidenceFixture()),),
        analyses=(AnalysisAppendDTO(AnalysisFixture()),),
        report=ReportAppendDTO(ReportFixture()),
    )

    assert result.batch_id == "command-original"
    assert result.evidence_ids == ("evidence-1",)
    assert result.analysis_ids == ("analysis-1",)
    assert result.report_id == "report-1"
    assert repository.calls == []
    assert idempotency.claim_calls == 1
    assert idempotency.complete_calls == 0
    assert uow.commit_calls == 0
    assert uow.rollback_calls == 1


def test_synthetic_report_service_rolls_back_when_commit_fails() -> None:
    uow = RecordingUnitOfWork(fail_commit=True)
    idempotency = Idempotency()
    service, repository = make_service(uow=uow, idempotency=idempotency)

    with pytest.raises(RuntimeError, match="commit failed"):
        execute(service)

    assert len(repository.calls) == 3
    assert idempotency.complete_calls == 1
    assert uow.commit_calls == 1
    assert uow.rollback_calls == 1


def test_synthetic_report_service_rolls_back_when_idempotency_completion_fails() -> None:
    uow = RecordingUnitOfWork()
    idempotency = Idempotency(fail_complete=True)
    service, repository = make_service(uow=uow, idempotency=idempotency)

    with pytest.raises(RuntimeError, match="idempotency completion failed"):
        execute(service)

    assert len(repository.calls) == 3
    assert idempotency.complete_calls == 1
    assert uow.commit_calls == 0
    assert uow.rollback_calls == 1



def test_synthetic_report_service_rejects_preflight_authorization_before_opening_uow() -> None:
    uow = RecordingUnitOfWork()
    idempotency = Idempotency()
    authorization = Authorization(deny_on_call=1)
    service, repository = make_service(
        uow=uow, idempotency=idempotency, authorization=authorization
    )

    with pytest.raises(GeniError, match="not authorized"):
        execute(service)

    assert authorization.calls == 1
    assert len(repository.calls) == 0
    assert idempotency.claim_calls == 0
    assert idempotency.complete_calls == 0
    assert uow.commit_calls == 0
    assert uow.rollback_calls == 0


def test_synthetic_report_service_rolls_back_when_transactional_authorization_fails() -> None:
    uow = RecordingUnitOfWork()
    idempotency = Idempotency()
    authorization = Authorization(deny_on_call=2)
    service, repository = make_service(
        uow=uow, idempotency=idempotency, authorization=authorization
    )

    from global_economic_news_intelligence.exceptions import GeniError

    with pytest.raises(GeniError, match="not authorized"):
        execute(service)

    assert authorization.calls == 2
    assert len(repository.calls) == 0
    assert idempotency.claim_calls == 0
    assert idempotency.complete_calls == 0
    assert uow.commit_calls == 0
    assert uow.rollback_calls == 1
