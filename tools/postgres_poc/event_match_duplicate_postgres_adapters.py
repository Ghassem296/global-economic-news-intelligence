"""PoC-only repositories for event-match and pairwise duplicate decisions."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any
from uuid import UUID, uuid4

from psycopg.types.json import Jsonb

from global_economic_news_intelligence.domain.contracts import UnitOfWork
from global_economic_news_intelligence.domain.duplicate_contracts import (
    AppendDuplicateCandidate,
    AppendDuplicateDecision,
    DuplicateDecisionOutcome,
)
from global_economic_news_intelligence.domain.event_match_contracts import (
    ActivateArticleEventLink,
    AppendEventMatchDecision,
    CreateEventMatchCase,
    DeactivateArticleEventLink,
    EvaluateEventMatchCandidate,
)
from global_economic_news_intelligence.domain.workflows.lifecycle import EventMatchOutcome

from postgres_poc_uow import PostgreSQLUnitOfWork


def _connection(uow: UnitOfWork) -> Any:
    if not isinstance(uow, PostgreSQLUnitOfWork):
        raise TypeError("PoC decision repositories require PostgreSQLUnitOfWork.")
    return uow.connection


def _json_value(value: object) -> object:
    if isinstance(value, Mapping):
        return {key: _json_value(item) for key, item in value.items()}
    if isinstance(value, (tuple, list)):
        return [_json_value(item) for item in value]
    return value


class PostgreSQLEventMatchRepository:
    """Persist opaque evaluations and linear decisions; never performs matching."""

    def create_case(self, command: CreateEventMatchCase, uow: UnitOfWork) -> str:
        connection = _connection(uow)
        case_id = uuid4()
        connection.execute(
            """
            INSERT INTO decision_cases
                (case_id, case_kind, article_revision_id, development_key,
                 scope_description, metadata, current_version)
            VALUES (%s, 'EVENT_MATCH', %s, %s, %s, %s, 1)
            """,
            (
                case_id,
                UUID(command.article_revision_id),
                command.development_key,
                command.scope_description,
                Jsonb(_json_value(command.metadata or {})),
            ),
        )
        return str(case_id)

    def evaluate_candidate(
        self, command: EvaluateEventMatchCandidate, uow: UnitOfWork
    ) -> str:
        connection = _connection(uow)
        candidate_id = uuid4()
        connection.execute(
            """
            INSERT INTO event_match_candidate_evaluations
                (candidate_evaluation_id, case_id, candidate_event_id,
                 matching_method, matching_policy_version, candidate_input_fingerprint,
                 lexical_similarity, semantic_similarity, entity_overlap_score,
                 temporal_compatibility_score, geographic_compatibility_score,
                 overall_score, evaluation_reason)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                candidate_id,
                UUID(command.case_id),
                UUID(command.candidate_event_id),
                command.matching_method,
                command.matching_policy_version,
                command.candidate_input_fingerprint,
                command.lexical_similarity,
                command.semantic_similarity,
                command.entity_overlap_score,
                command.temporal_compatibility_score,
                command.geographic_compatibility_score,
                command.overall_score,
                command.evaluation_reason,
            ),
        )
        return str(candidate_id)

    def append_decision(
        self, command: AppendEventMatchDecision, uow: UnitOfWork
    ) -> str:
        connection = _connection(uow)
        case = connection.execute(
            """
            SELECT case_kind, current_version, effective_decision_id
            FROM decision_cases WHERE case_id = %s FOR UPDATE
            """,
            (UUID(command.case_id),),
        ).fetchone()
        if case is None or case[0] != "EVENT_MATCH":
            raise ValueError("Event-match case does not exist.")
        current_decision_id = str(case[2]) if case[2] is not None else None
        if command.supersedes_decision_id != current_decision_id:
            raise ValueError("Event-match decision supersedes a stale predecessor.")
        version_row = connection.execute(
            """
            SELECT COALESCE(MAX(decision_version), 0) + 1
            FROM event_match_decisions WHERE case_id = %s
            """,
            (UUID(command.case_id),),
        ).fetchone()
        decision_version = int(version_row[0])
        decision_id = uuid4()
        record_outcome = (
            "MATCH"
            if command.outcome is EventMatchOutcome.MATCH
            else "NO_MATCH"
            if command.outcome is EventMatchOutcome.NO_MATCH
            else "OPEN"
        )
        connection.execute(
            """
            INSERT INTO decision_records
                (decision_id, case_id, predecessor_decision_id, outcome)
            VALUES (%s, %s, %s, %s)
            """,
            (
                decision_id,
                UUID(command.case_id),
                UUID(current_decision_id) if current_decision_id is not None else None,
                record_outcome,
            ),
        )
        connection.execute(
            """
            INSERT INTO event_match_decisions
                (decision_id, case_id, decision_version, outcome,
                 selected_candidate_id, proposed_event_reference, decision_method,
                 decision_confidence, decision_rationale, matching_policy_version,
                 supersedes_decision_id)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                decision_id,
                UUID(command.case_id),
                decision_version,
                command.outcome.value,
                UUID(command.selected_candidate_id)
                if command.selected_candidate_id is not None
                else None,
                command.proposed_event_reference,
                command.decision_method,
                command.decision_confidence,
                command.decision_rationale,
                command.matching_policy_version,
                UUID(current_decision_id) if current_decision_id is not None else None,
            ),
        )
        connection.execute(
            """
            UPDATE decision_cases
            SET current_version = current_version + 1, effective_decision_id = %s
            WHERE case_id = %s
            """,
            (decision_id, UUID(command.case_id)),
        )
        return str(decision_id)

    def activate_link(self, command: ActivateArticleEventLink, uow: UnitOfWork) -> str:
        connection = _connection(uow)
        case = connection.execute(
            """
            SELECT article_revision_id, current_version, effective_decision_id
            FROM decision_cases
            WHERE case_id = %s AND case_kind = 'EVENT_MATCH'
            FOR UPDATE
            """,
            (UUID(command.case_id),),
        ).fetchone()
        if case is None:
            raise ValueError("Event-match case does not exist.")
        article_revision_id, current_version, effective_decision_id = case
        if str(current_version) != command.expected_case_version:
            raise ValueError("Event-match case version is stale.")
        if effective_decision_id is None or str(effective_decision_id) != command.event_match_decision_id:
            raise ValueError("Only the effective event-match decision can activate a link.")
        decision = connection.execute(
            """
            SELECT outcome, selected_candidate_id
            FROM event_match_decisions WHERE decision_id = %s AND case_id = %s
            """,
            (UUID(command.event_match_decision_id), UUID(command.case_id)),
        ).fetchone()
        if decision is None or decision[0] != EventMatchOutcome.MATCH.value:
            raise ValueError("Article/Event link activation requires an effective MATCH decision.")
        candidate = connection.execute(
            """
            SELECT candidate_event_id FROM event_match_candidate_evaluations
            WHERE candidate_evaluation_id = %s AND case_id = %s
            """,
            (decision[1], UUID(command.case_id)),
        ).fetchone()
        if candidate is None:
            raise ValueError("Selected event-match candidate does not exist.")
        article = connection.execute(
            """
            SELECT article_id FROM article_revisions WHERE revision_id = %s
            """,
            (article_revision_id,),
        ).fetchone()
        if article is None:
            raise ValueError("Event-match case ArticleRevision does not exist.")
        link_id = uuid4()
        next_version = current_version + 1
        connection.execute(
            """
            INSERT INTO article_event_links
                (link_id, decision_id, article_id, event_id, case_id,
                 article_revision_id, relationship_type, association_confidence,
                 case_version)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                link_id,
                UUID(command.event_match_decision_id),
                article[0],
                candidate[0],
                UUID(command.case_id),
                article_revision_id,
                command.relationship_type,
                command.association_confidence,
                next_version,
            ),
        )
        connection.execute(
            "UPDATE decision_cases SET current_version = %s WHERE case_id = %s",
            (next_version, UUID(command.case_id)),
        )
        return str(link_id)

    def deactivate_link(self, command: DeactivateArticleEventLink, uow: UnitOfWork) -> None:
        connection = _connection(uow)
        case = connection.execute(
            """
            SELECT current_version, effective_decision_id
            FROM decision_cases
            WHERE case_id = %s AND case_kind = 'EVENT_MATCH'
            FOR UPDATE
            """,
            (UUID(command.case_id),),
        ).fetchone()
        if case is None:
            raise ValueError("Event-match case does not exist.")
        current_version, effective_decision_id = case
        if str(current_version) != command.expected_case_version:
            raise ValueError("Event-match case version is stale.")
        if effective_decision_id is None or str(effective_decision_id) != command.successor_decision_id:
            raise ValueError("Link deactivation requires the effective successor decision.")
        successor = connection.execute(
            "SELECT outcome FROM event_match_decisions WHERE decision_id = %s AND case_id = %s",
            (UUID(command.successor_decision_id), UUID(command.case_id)),
        ).fetchone()
        if successor is None or successor[0] == EventMatchOutcome.MATCH.value:
            raise ValueError("A successor non-MATCH decision is required to deactivate the link.")
        link = connection.execute(
            """
            SELECT 1 FROM article_event_links
            WHERE link_id = %s AND case_id = %s
            """,
            (UUID(command.link_id), UUID(command.case_id)),
        ).fetchone()
        if link is None:
            raise ValueError("Article/Event link does not belong to this case.")
        next_version = current_version + 1
        connection.execute(
            """
            INSERT INTO article_event_link_deactivations
                (link_id, case_id, successor_decision_id, case_version)
            VALUES (%s, %s, %s, %s)
            """,
            (
                UUID(command.link_id),
                UUID(command.case_id),
                UUID(command.successor_decision_id),
                next_version,
            ),
        )
        connection.execute(
            "UPDATE decision_cases SET current_version = %s WHERE case_id = %s",
            (next_version, UUID(command.case_id)),
        )


class PostgreSQLDuplicateRepository:
    """Persist pairwise candidate and linear decision history; no clustering."""

    def append_candidate(self, command: AppendDuplicateCandidate, uow: UnitOfWork) -> str:
        connection = _connection(uow)
        candidate_id = uuid4()
        connection.execute(
            """
            INSERT INTO duplicate_candidates
                (candidate_id, article_id_a, article_revision_id_a,
                 article_id_b, article_revision_id_b, similarity_score,
                 matching_method, matching_policy_version, input_fingerprint,
                 evaluated_at, actor_reference, authorization_reference, metadata)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                candidate_id,
                UUID(command.article_id_a),
                UUID(command.article_revision_id_a),
                UUID(command.article_id_b),
                UUID(command.article_revision_id_b),
                command.similarity_score,
                command.matching_method,
                command.matching_policy_version,
                command.input_fingerprint,
                command.evaluated_at,
                command.actor_reference,
                command.authorization_reference,
                Jsonb(_json_value(command.metadata or {})),
            ),
        )
        connection.execute(
            "INSERT INTO duplicate_candidate_states (candidate_id) VALUES (%s)",
            (candidate_id,),
        )
        return str(candidate_id)

    def append_decision(self, command: AppendDuplicateDecision, uow: UnitOfWork) -> str:
        connection = _connection(uow)
        state = connection.execute(
            """
            SELECT decision_version, current_decision_id
            FROM duplicate_candidate_states
            WHERE candidate_id = %s FOR UPDATE
            """,
            (UUID(command.duplicate_candidate_id),),
        ).fetchone()
        if state is None:
            raise ValueError("Duplicate candidate does not exist.")
        decision_version, current_decision_id = state
        current = str(current_decision_id) if current_decision_id is not None else None
        if command.supersedes_decision_id != current:
            raise ValueError("Duplicate decision supersedes a stale predecessor.")
        decision_id = uuid4()
        next_version = decision_version + 1
        connection.execute(
            """
            INSERT INTO duplicate_decisions
                (decision_id, candidate_id, decision_version, outcome,
                 decision_reason, decision_method, decision_policy_version,
                 decision_confidence, actor_reference, authorization_reference,
                 decided_at, supersedes_decision_id, metadata)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                decision_id,
                UUID(command.duplicate_candidate_id),
                next_version,
                command.outcome.value,
                command.decision_reason,
                command.decision_method,
                command.decision_policy_version,
                command.decision_confidence,
                command.actor_reference,
                command.authorization_reference,
                command.decided_at,
                UUID(current) if current is not None else None,
                Jsonb(_json_value(command.metadata or {})),
            ),
        )
        connection.execute(
            """
            UPDATE duplicate_candidate_states
            SET decision_version = %s, current_decision_id = %s
            WHERE candidate_id = %s
            """,
            (next_version, decision_id, UUID(command.duplicate_candidate_id)),
        )
        return str(decision_id)
