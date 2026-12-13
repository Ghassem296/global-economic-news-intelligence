"""Authorized, idempotent application services for immutable decisions."""

from __future__ import annotations

import hashlib
import json
import math
from collections.abc import Callable, Mapping
from contextlib import suppress
from dataclasses import fields, is_dataclass
from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from uuid import UUID

from global_economic_news_intelligence.application.article_revision_service import (
    AuthorizationVerifier,
)
from global_economic_news_intelligence.application.repositories import (
    DuplicateRepository,
    EventMatchRepository,
    OperationIdempotencyRepository,
)
from global_economic_news_intelligence.domain.contracts import (
    CommandMetadata,
    UnitOfWork,
    UnitOfWorkFactory,
)
from global_economic_news_intelligence.domain.duplicate_contracts import (
    AppendDuplicateCandidate,
    AppendDuplicateDecision,
)
from global_economic_news_intelligence.domain.event_match_contracts import (
    ActivateArticleEventLink,
    AppendEventMatchDecision,
    CreateEventMatchCase,
    DeactivateArticleEventLink,
    EvaluateEventMatchCandidate,
)
from global_economic_news_intelligence.exceptions import ErrorCode, GeniError


def _canonical(value: object) -> object:
    if value is None or isinstance(value, (str, bool, int)):
        return value
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError("Command fingerprints cannot contain non-finite floats.")
        return value
    if isinstance(value, Decimal):
        return format(value, "f")
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, UUID):
        return str(value)
    if isinstance(value, Enum):
        return value.value
    if is_dataclass(value) and not isinstance(value, type):
        return {
            item.name: _canonical(getattr(value, item.name))
            for item in fields(value)
        }
    if isinstance(value, Mapping):
        return {
            str(key): _canonical(item)
            for key, item in sorted(value.items(), key=lambda pair: str(pair[0]))
        }
    if isinstance(value, (tuple, list)):
        return [_canonical(item) for item in value]
    raise TypeError(f"Unsupported idempotency fingerprint value: {type(value).__name__}.")


class _AuthorizedIdempotentRunner:
    """One local write boundary shared by all decision services."""

    def __init__(
        self,
        *,
        idempotency: OperationIdempotencyRepository,
        unit_of_work_factory: UnitOfWorkFactory,
        authorization: AuthorizationVerifier,
    ) -> None:
        self._idempotency = idempotency
        self._uow_factory = unit_of_work_factory
        self._authorization = authorization

    def execute(
        self,
        *,
        metadata: CommandMetadata,
        action: str,
        resource_reference: str,
        payload: object,
        operation: Callable[[UnitOfWork], str],
    ) -> str:
        if not self._authorized(
            metadata,
            action=action,
            resource_reference=resource_reference,
            uow=None,
        ):
            raise self._error(
                ErrorCode.AUTHORIZATION_DENIED,
                "The decision command is not authorized.",
                metadata,
            )
        fingerprint = self._fingerprint(metadata, action, payload)
        uow = self._uow_factory.begin()
        try:
            if not self._authorized(
                metadata,
                action=action,
                resource_reference=resource_reference,
                uow=uow,
            ):
                raise self._error(
                    ErrorCode.AUTHORIZATION_DENIED,
                    "The decision command is not authorized at commit time.",
                    metadata,
                )
            scope = f"{action}:{metadata.idempotency_scope}"
            replay = self._idempotency.claim(
                scope=scope,
                key=metadata.idempotency_key,
                request_fingerprint=fingerprint,
                uow=uow,
            )
            if replay is not None:
                uow.rollback()
                return replay
            resource_id = operation(uow)
            if not isinstance(resource_id, str) or not resource_id.strip():
                raise self._error(
                    ErrorCode.INVARIANT_VIOLATION,
                    "Decision repository returned an invalid resource identifier.",
                    metadata,
                )
            self._idempotency.complete(
                scope=scope,
                key=metadata.idempotency_key,
                request_fingerprint=fingerprint,
                resource_id=resource_id,
                uow=uow,
            )
            uow.commit()
            return resource_id
        except BaseException:
            with suppress(BaseException):
                uow.rollback()
            raise

    def _authorized(
        self,
        metadata: CommandMetadata,
        *,
        action: str,
        resource_reference: str,
        uow: UnitOfWork | None,
    ) -> bool:
        return self._authorization.is_authorized(
            metadata,
            action=action,
            resource_reference=resource_reference,
            uow=uow,
        )

    @staticmethod
    def _fingerprint(
        metadata: CommandMetadata,
        action: str,
        payload: object,
    ) -> str:
        manifest = {
            "action": action,
            "schema_version": metadata.schema_version,
            "actor_reference": metadata.actor_reference,
            "authorization_reference": metadata.authorization_reference,
            "expected_aggregate_version": metadata.expected_aggregate_version,
            "payload": _canonical(payload),
        }
        encoded = json.dumps(
            manifest,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        ).encode("utf-8")
        return hashlib.sha256(encoded).hexdigest()

    @staticmethod
    def _error(
        code: ErrorCode,
        message: str,
        metadata: CommandMetadata,
    ) -> GeniError:
        return GeniError(code, message, correlation_id=metadata.correlation_id)


class EventMatchEvaluationService:
    """Authorize and idempotently create EventMatch cases and candidate evaluations.

    Candidate evaluation is an append-only observation, never a match decision.
    The service deliberately does not implement a scoring or event-creation policy.
    """

    def __init__(
        self,
        *,
        repository: EventMatchRepository,
        idempotency: OperationIdempotencyRepository,
        unit_of_work_factory: UnitOfWorkFactory,
        authorization: AuthorizationVerifier,
    ) -> None:
        self._repository = repository
        self._runner = _AuthorizedIdempotentRunner(
            idempotency=idempotency,
            unit_of_work_factory=unit_of_work_factory,
            authorization=authorization,
        )

    def create_case(
        self,
        metadata: CommandMetadata,
        command: CreateEventMatchCase,
    ) -> str:
        return self._runner.execute(
            metadata=metadata,
            action="event.match.case.create",
            resource_reference=f"article-revision:{command.article_revision_id}",
            payload=command,
            operation=lambda uow: self._repository.create_case(command, uow),
        )

    def evaluate_candidate(
        self,
        metadata: CommandMetadata,
        command: EvaluateEventMatchCandidate,
    ) -> str:
        return self._runner.execute(
            metadata=metadata,
            action="event.match.candidate.evaluate",
            resource_reference=f"event-match-case:{command.case_id}",
            payload=command,
            operation=lambda uow: self._repository.evaluate_candidate(command, uow),
        )


class DuplicateCandidateEvaluationService:
    """Authorize and idempotently append pairwise duplicate evaluations.

    This service does not cluster, merge, or infer duplicate outcomes. A candidate
    is only an immutable comparison record; decisions remain a separate operation.
    """

    def __init__(
        self,
        *,
        repository: DuplicateRepository,
        idempotency: OperationIdempotencyRepository,
        unit_of_work_factory: UnitOfWorkFactory,
        authorization: AuthorizationVerifier,
    ) -> None:
        self._repository = repository
        self._runner = _AuthorizedIdempotentRunner(
            idempotency=idempotency,
            unit_of_work_factory=unit_of_work_factory,
            authorization=authorization,
        )

    def append_candidate(
        self,
        metadata: CommandMetadata,
        command: AppendDuplicateCandidate,
    ) -> str:
        if (
            command.actor_reference != metadata.actor_reference
            or command.authorization_reference != metadata.authorization_reference
        ):
            raise GeniError(
                ErrorCode.AUTHORIZATION_DENIED,
                "Duplicate candidate actor/authorization references must match command metadata.",
                correlation_id=metadata.correlation_id,
            )
        pair_reference = json.dumps(
            [
                command.article_id_a,
                command.article_revision_id_a,
                command.article_id_b,
                command.article_revision_id_b,
            ],
            ensure_ascii=False,
            separators=(",", ":"),
        )
        return self._runner.execute(
            metadata=metadata,
            action="article.duplicate.candidate.evaluate",
            resource_reference=f"article-pair:v1:{pair_reference}",
            payload=command,
            operation=lambda uow: self._repository.append_candidate(command, uow),
        )


class EventMatchDecisionService:
    """Authorize and idempotently persist EventMatch decisions and link lifecycle."""

    def __init__(
        self,
        *,
        repository: EventMatchRepository,
        idempotency: OperationIdempotencyRepository,
        unit_of_work_factory: UnitOfWorkFactory,
        authorization: AuthorizationVerifier,
    ) -> None:
        self._repository = repository
        self._runner = _AuthorizedIdempotentRunner(
            idempotency=idempotency,
            unit_of_work_factory=unit_of_work_factory,
            authorization=authorization,
        )

    def append_decision(
        self,
        metadata: CommandMetadata,
        command: AppendEventMatchDecision,
    ) -> str:
        return self._runner.execute(
            metadata=metadata,
            action="event.match.decide",
            resource_reference=f"event-match-case:{command.case_id}",
            payload=command,
            operation=lambda uow: self._repository.append_decision(command, uow),
        )

    def activate_link(
        self,
        metadata: CommandMetadata,
        command: ActivateArticleEventLink,
    ) -> str:
        return self._runner.execute(
            metadata=metadata,
            action="event.match.link.activate",
            resource_reference=(
                f"event-match-case:{command.case_id}:decision:"
                f"{command.event_match_decision_id}"
            ),
            payload=command,
            operation=lambda uow: self._repository.activate_link(command, uow),
        )

    def deactivate_link(
        self,
        metadata: CommandMetadata,
        command: DeactivateArticleEventLink,
    ) -> str:
        return self._runner.execute(
            metadata=metadata,
            action="event.match.link.deactivate",
            resource_reference=f"event-match-case:{command.case_id}:link:{command.link_id}",
            payload=command,
            operation=lambda uow: self._deactivate(command, uow),
        )

    def _deactivate(self, command: DeactivateArticleEventLink, uow: UnitOfWork) -> str:
        self._repository.deactivate_link(command, uow)
        return command.link_id


class DuplicateDecisionService:
    """Authorize and idempotently append pairwise DuplicateDecision successors."""

    def __init__(
        self,
        *,
        repository: DuplicateRepository,
        idempotency: OperationIdempotencyRepository,
        unit_of_work_factory: UnitOfWorkFactory,
        authorization: AuthorizationVerifier,
    ) -> None:
        self._repository = repository
        self._runner = _AuthorizedIdempotentRunner(
            idempotency=idempotency,
            unit_of_work_factory=unit_of_work_factory,
            authorization=authorization,
        )

    def append_decision(
        self,
        metadata: CommandMetadata,
        command: AppendDuplicateDecision,
    ) -> str:
        if (
            command.actor_reference != metadata.actor_reference
            or command.authorization_reference != metadata.authorization_reference
        ):
            raise GeniError(
                ErrorCode.AUTHORIZATION_DENIED,
                "Duplicate decision actor/authorization references must match command metadata.",
                correlation_id=metadata.correlation_id,
            )
        return self._runner.execute(
            metadata=metadata,
            action="article.duplicate.decide",
            resource_reference=f"duplicate-candidate:{command.duplicate_candidate_id}",
            payload=command,
            operation=lambda uow: self._repository.append_decision(command, uow),
        )
