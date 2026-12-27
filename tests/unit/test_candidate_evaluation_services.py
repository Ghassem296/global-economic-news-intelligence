from __future__ import annotations

from datetime import UTC, datetime

import pytest
from test_article_revision_service import (
    FakeAuthorization,
    FakeUnitOfWorkFactory,
    make_metadata,
)

from global_economic_news_intelligence.application.decision_services import (
    DuplicateCandidateEvaluationService,
    DuplicateDecisionService,
    EventMatchEvaluationService,
)
from global_economic_news_intelligence.domain.duplicate_contracts import (
    AppendDuplicateCandidate,
    AppendDuplicateDecision,
    DuplicateDecisionOutcome,
)
from global_economic_news_intelligence.domain.event_match_contracts import (
    CreateEventMatchCase,
    EvaluateEventMatchCandidate,
)
from global_economic_news_intelligence.exceptions import ErrorCode, GeniError


class FakeOperationIdempotency:
    def __init__(self) -> None:
        self.entries: dict[tuple[str, str], tuple[str, str | None]] = {}

    def claim(self, *, scope: str, key: str, request_fingerprint: str, uow: object) -> str | None:
        identity = (scope, key)
        previous = self.entries.get(identity)
        if previous is None:
            self.entries[identity] = (request_fingerprint, None)
            return None
        if previous[0] != request_fingerprint:
            raise GeniError(
                ErrorCode.IDEMPOTENCY_KEY_REUSE_CONFLICT,
                "Idempotency key was reused.",
                correlation_id="correlation-1",
            )
        return previous[1]

    def complete(
        self,
        *,
        scope: str,
        key: str,
        request_fingerprint: str,
        resource_id: str,
        uow: object,
    ) -> None:
        self.entries[(scope, key)] = (request_fingerprint, resource_id)


class FakeEventMatchRepository:
    def __init__(self) -> None:
        self.calls: list[tuple[str, object, object]] = []

    def create_case(self, command: CreateEventMatchCase, uow: object) -> str:
        self.calls.append(("create_case", command, uow))
        return "case-1"

    def evaluate_candidate(self, command: EvaluateEventMatchCandidate, uow: object) -> str:
        self.calls.append(("evaluate_candidate", command, uow))
        return "evaluation-1"


class FakeDuplicateRepository:
    def __init__(self) -> None:
        self.calls: list[tuple[AppendDuplicateCandidate, object]] = []
        self.decision_calls: list[tuple[AppendDuplicateDecision, object]] = []

    def append_candidate(self, command: AppendDuplicateCandidate, uow: object) -> str:
        self.calls.append((command, uow))
        return "duplicate-candidate-1"

    def append_decision(self, command: AppendDuplicateDecision, uow: object) -> str:
        self.decision_calls.append((command, uow))
        return "duplicate-decision-1"


def test_event_match_case_creation_is_authorized_transactional_and_idempotent() -> None:
    authorization = FakeAuthorization()
    uow_factory = FakeUnitOfWorkFactory()
    repository = FakeEventMatchRepository()
    service = EventMatchEvaluationService(
        repository=repository,  # type: ignore[arg-type]
        idempotency=FakeOperationIdempotency(),  # type: ignore[arg-type]
        unit_of_work_factory=uow_factory,
        authorization=authorization,
    )
    metadata = make_metadata()
    command = CreateEventMatchCase("revision-1", "dev-key-1", "Synthetic scope")

    assert service.create_case(metadata, command) == "case-1"
    assert service.create_case(metadata, command) == "case-1"
    assert len(repository.calls) == 1
    assert len(authorization.calls) == 4
    assert authorization.calls[0][1:] == (
        "event.match.case.create",
        "article-revision:revision-1",
        None,
    )
    assert authorization.calls[1][3] is uow_factory.items[0]
    assert uow_factory.items[0].committed
    assert uow_factory.items[1].rolled_back


def test_event_match_candidate_evaluation_is_not_a_decision() -> None:
    repository = FakeEventMatchRepository()
    service = EventMatchEvaluationService(
        repository=repository,  # type: ignore[arg-type]
        idempotency=FakeOperationIdempotency(),  # type: ignore[arg-type]
        unit_of_work_factory=FakeUnitOfWorkFactory(),
        authorization=FakeAuthorization(),
    )
    command = EvaluateEventMatchCandidate(
        case_id="case-1",
        candidate_event_id="event-1",
        matching_method="fixture-only",
        matching_policy_version="fixture-v1",
        candidate_input_fingerprint="fingerprint-1",
        lexical_similarity=None,
        semantic_similarity=None,
        entity_overlap_score=None,
        temporal_compatibility_score=None,
        geographic_compatibility_score=None,
        overall_score=None,
        evaluation_reason="Synthetic candidate; no scoring performed.",
    )

    assert service.evaluate_candidate(make_metadata(), command) == "evaluation-1"
    assert repository.calls[0][0] == "evaluate_candidate"


def test_duplicate_candidate_requires_metadata_actor_and_authorization_parity() -> None:
    repository = FakeDuplicateRepository()
    service = DuplicateCandidateEvaluationService(
        repository=repository,  # type: ignore[arg-type]
        idempotency=FakeOperationIdempotency(),  # type: ignore[arg-type]
        unit_of_work_factory=FakeUnitOfWorkFactory(),
        authorization=FakeAuthorization(),
    )
    command = AppendDuplicateCandidate(
        article_id_a="article-a",
        article_revision_id_a="revision-a",
        article_id_b="article-b",
        article_revision_id_b="revision-b",
        similarity_score=None,
        matching_method="fixture-only",
        matching_policy_version="fixture-v1",
        input_fingerprint="fingerprint-1",
        evaluated_at=datetime(2026, 12, 13, 12, 0, tzinfo=UTC),
        actor_reference="different-actor",
        authorization_reference="authorization-1",
    )

    with pytest.raises(GeniError) as exc:
        service.append_candidate(make_metadata(), command)

    assert exc.value.code is ErrorCode.AUTHORIZATION_DENIED
    assert repository.calls == []



@pytest.mark.parametrize(
    ("actor_reference", "authorization_reference"),
    [
        ("different-actor", "authorization-1"),
        ("service:collector", "different-authorization"),
    ],
)
def test_duplicate_decision_requires_metadata_actor_and_authorization_parity(
    actor_reference: str,
    authorization_reference: str,
) -> None:
    repository = FakeDuplicateRepository()
    service = DuplicateDecisionService(
        repository=repository,  # type: ignore[arg-type]
        idempotency=FakeOperationIdempotency(),  # type: ignore[arg-type]
        unit_of_work_factory=FakeUnitOfWorkFactory(),
        authorization=FakeAuthorization(),
    )
    command = AppendDuplicateDecision(
        duplicate_candidate_id="duplicate-candidate-1",
        outcome=DuplicateDecisionOutcome.CONFIRMED_DUPLICATE,
        decision_reason="Synthetic test decision.",
        decision_method="fixture-only",
        decision_policy_version="fixture-v1",
        decision_confidence=None,
        actor_reference=actor_reference,
        authorization_reference=authorization_reference,
        decided_at=datetime(2026, 12, 13, 12, 0, tzinfo=UTC),
    )

    with pytest.raises(GeniError) as exc:
        service.append_decision(make_metadata(), command)

    assert exc.value.code is ErrorCode.AUTHORIZATION_DENIED
    assert repository.decision_calls == []


def test_duplicate_decision_is_authorized_and_appended_with_matching_provenance() -> None:
    authorization = FakeAuthorization()
    uow_factory = FakeUnitOfWorkFactory()
    repository = FakeDuplicateRepository()
    service = DuplicateDecisionService(
        repository=repository,  # type: ignore[arg-type]
        idempotency=FakeOperationIdempotency(),  # type: ignore[arg-type]
        unit_of_work_factory=uow_factory,
        authorization=authorization,
    )
    command = AppendDuplicateDecision(
        duplicate_candidate_id="duplicate-candidate-1",
        outcome=DuplicateDecisionOutcome.CONFIRMED_DUPLICATE,
        decision_reason="Synthetic test decision.",
        decision_method="fixture-only",
        decision_policy_version="fixture-v1",
        decision_confidence=None,
        actor_reference="service:collector",
        authorization_reference="authorization-1",
        decided_at=datetime(2026, 12, 13, 12, 0, tzinfo=UTC),
    )

    assert service.append_decision(make_metadata(), command) == "duplicate-decision-1"
    assert len(repository.decision_calls) == 1
    assert authorization.calls[0][1:] == (
        "article.duplicate.decide",
        "duplicate-candidate:duplicate-candidate-1",
        None,
    )
    assert repository.decision_calls[0][1] is uow_factory.items[0]
    assert uow_factory.items[0].committed

def test_duplicate_candidate_is_authorized_and_appended_under_pair_scope() -> None:
    authorization = FakeAuthorization()
    uow_factory = FakeUnitOfWorkFactory()
    repository = FakeDuplicateRepository()
    service = DuplicateCandidateEvaluationService(
        repository=repository,  # type: ignore[arg-type]
        idempotency=FakeOperationIdempotency(),  # type: ignore[arg-type]
        unit_of_work_factory=uow_factory,
        authorization=authorization,
    )
    command = AppendDuplicateCandidate(
        article_id_a="article-a",
        article_revision_id_a="revision-a",
        article_id_b="article-b",
        article_revision_id_b="revision-b",
        similarity_score=None,
        matching_method="fixture-only",
        matching_policy_version="fixture-v1",
        input_fingerprint="fingerprint-1",
        evaluated_at=datetime(2026, 12, 13, 12, 0, tzinfo=UTC),
        actor_reference="service:collector",
        authorization_reference="authorization-1",
    )

    assert service.append_candidate(make_metadata(), command) == "duplicate-candidate-1"
    assert len(repository.calls) == 1
    assert authorization.calls[0][2] == (
        'article-pair:v1:["article-a","revision-a","article-b","revision-b"]'
    )
    assert uow_factory.items[0].committed


def test_decision_runner_rolls_back_when_commit_fails() -> None:
    class FailingCommitUnitOfWork:
        def __init__(self) -> None:
            self.rolled_back = False

        def commit(self):
            raise RuntimeError("commit failed")

        def rollback(self) -> None:
            self.rolled_back = True

    class FailingCommitFactory:
        def __init__(self) -> None:
            self.items: list[FailingCommitUnitOfWork] = []

        def begin(self) -> FailingCommitUnitOfWork:
            item = FailingCommitUnitOfWork()
            self.items.append(item)
            return item

    factory = FailingCommitFactory()
    repository = FakeDuplicateRepository()
    service = DuplicateDecisionService(
        repository=repository,  # type: ignore[arg-type]
        idempotency=FakeOperationIdempotency(),  # type: ignore[arg-type]
        unit_of_work_factory=factory,  # type: ignore[arg-type]
        authorization=FakeAuthorization(),
    )
    command = AppendDuplicateDecision(
        duplicate_candidate_id="duplicate-candidate-1",
        outcome=DuplicateDecisionOutcome.CONFIRMED_DUPLICATE,
        decision_reason="Synthetic test decision.",
        decision_method="fixture-only",
        decision_policy_version="fixture-v1",
        decision_confidence=None,
        actor_reference="service:collector",
        authorization_reference="authorization-1",
        decided_at=datetime(2026, 12, 13, 12, 0, tzinfo=UTC),
    )

    with pytest.raises(RuntimeError, match="commit failed"):
        service.append_decision(make_metadata(), command)

    assert len(repository.decision_calls) == 1
    assert factory.items[0].rolled_back


def test_decision_runner_rolls_back_when_idempotency_completion_fails() -> None:
    class FailingCompletionIdempotency(FakeOperationIdempotency):
        def complete(
            self,
            *,
            scope: str,
            key: str,
            request_fingerprint: str,
            resource_id: str,
            uow: object,
        ) -> None:
            raise RuntimeError("idempotency completion failed")

    factory = FakeUnitOfWorkFactory()
    repository = FakeDuplicateRepository()
    service = DuplicateDecisionService(
        repository=repository,  # type: ignore[arg-type]
        idempotency=FailingCompletionIdempotency(),  # type: ignore[arg-type]
        unit_of_work_factory=factory,
        authorization=FakeAuthorization(),
    )
    command = AppendDuplicateDecision(
        duplicate_candidate_id="duplicate-candidate-1",
        outcome=DuplicateDecisionOutcome.CONFIRMED_DUPLICATE,
        decision_reason="Synthetic test decision.",
        decision_method="fixture-only",
        decision_policy_version="fixture-v1",
        decision_confidence=None,
        actor_reference="service:collector",
        authorization_reference="authorization-1",
        decided_at=datetime(2026, 12, 13, 12, 0, tzinfo=UTC),
    )

    with pytest.raises(RuntimeError, match="idempotency completion failed"):
        service.append_decision(make_metadata(), command)

    assert len(repository.decision_calls) == 1
    assert factory.items[0].rolled_back
    assert not factory.items[0].committed
