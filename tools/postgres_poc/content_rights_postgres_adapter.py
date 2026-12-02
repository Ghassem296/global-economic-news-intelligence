"""PoC-only PostgreSQL content-rights verifier.

The adapter resolves exact immutable assessment references and locks both the
assessment and its authoritative source-rights profile through the caller's
UnitOfWork. It is isolated from the production package and grants no legal
permission by itself.
"""

from __future__ import annotations

from contextlib import suppress
from datetime import datetime
from typing import Any

from postgres_poc_uow import PostgreSQLUnitOfWork, PostgreSQLUnitOfWorkFactory

from global_economic_news_intelligence.domain.article_revision_contracts import (
    ContentAvailability,
    PersistArticleRevision,
)
from global_economic_news_intelligence.domain.content_rights_contracts import (
    ContentPersistenceOutcome,
    ContentRetentionMode,
    ContentRetentionPolicy,
    RightsAssessment,
    RightsAssessmentStatus,
    RightsOperation,
    decide_content_persistence,
    is_rights_assessment_effective,
)
from global_economic_news_intelligence.domain.contracts import UnitOfWork


def _require_uow(uow: UnitOfWork) -> PostgreSQLUnitOfWork:
    if not isinstance(uow, PostgreSQLUnitOfWork):
        raise TypeError("PoC PostgreSQL content-rights verifier requires PostgreSQLUnitOfWork.")
    return uow


class PostgreSQLContentRightsVerifier:
    """Fail-closed rights verifier with transaction-bound row-version stability."""

    def __init__(self, uow_factory: PostgreSQLUnitOfWorkFactory) -> None:
        self._uow_factory = uow_factory

    @staticmethod
    def _assessment(
        revision: PersistArticleRevision,
        *,
        operation: RightsOperation,
        fingerprint: str,
        uow: PostgreSQLUnitOfWork,
    ) -> RightsAssessment | None:
        rows = uow.connection.execute(
            """
            SELECT assessment_reference, source_id, content_scope_fingerprint,
                   operation, status, policy_version, rights_profile_reference,
                   assessed_at, effective_from, expires_at
            FROM poc_content_rights_assessments
            WHERE assessment_reference = ANY(%s)
              AND source_id = %s
              AND content_scope_fingerprint = %s
              AND operation = %s
            ORDER BY assessment_reference
            FOR SHARE
            """,
            (
                list(revision.rights_assessment_references),
                revision.source_id,
                fingerprint,
                operation.value,
            ),
        ).fetchall()
        # Multiple competing assessments for the same exact scope are ambiguous;
        # do not silently select whichever happens to sort first.
        if len(rows) != 1:
            return None
        row = rows[0]
        try:
            return RightsAssessment(
                assessment_reference=row[0],
                source_id=row[1],
                content_scope_fingerprint=row[2],
                operation=RightsOperation(row[3]),
                status=RightsAssessmentStatus(row[4]),
                policy_version=row[5],
                rights_profile_reference=row[6],
                assessed_at=row[7],
                effective_from=row[8],
                expires_at=row[9],
            )
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _profile(
        *,
        source_id: str,
        profile_reference: str,
        uow: PostgreSQLUnitOfWork,
    ) -> dict[str, Any] | None:
        row = uow.connection.execute(
            """
            SELECT policy_version, status, version, metadata_preservation_allowed,
                   retention_mode, maximum_retention_seconds, effective_from, expires_at
            FROM poc_source_rights_profiles
            WHERE source_id = %s AND rights_profile_reference = %s
            FOR SHARE
            """,
            (source_id, profile_reference),
        ).fetchone()
        if row is None:
            return None
        return {
            "policy_version": row[0],
            "status": row[1],
            "version": row[2],
            "metadata_preservation_allowed": row[3],
            "retention_mode": row[4],
            "maximum_retention_seconds": row[5],
            "effective_from": row[6],
            "expires_at": row[7],
        }

    @staticmethod
    def _profile_is_effective(profile: dict[str, Any], at: datetime) -> bool:
        expires_at = profile["expires_at"]
        return (
            profile["status"] == "ACTIVE"
            and profile["effective_from"] <= at
            and (expires_at is None or at < expires_at)
        )

    def _permits(
        self,
        revision: PersistArticleRevision,
        *,
        operation: RightsOperation,
        fingerprint: str,
        at: datetime,
        uow: PostgreSQLUnitOfWork,
    ) -> tuple[RightsAssessment, dict[str, Any]] | None:
        if not isinstance(at, datetime) or at.utcoffset() is None:
            raise ValueError("Content-rights evaluation time must be timezone-aware.")
        assessment = self._assessment(
            revision,
            operation=operation,
            fingerprint=fingerprint,
            uow=uow,
        )
        if assessment is None:
            return None
        profile = self._profile(
            source_id=revision.source_id,
            profile_reference=assessment.rights_profile_reference,
            uow=uow,
        )
        if profile is None or not self._profile_is_effective(profile, at):
            return None
        if profile["policy_version"] != assessment.policy_version:
            return None
        if not is_rights_assessment_effective(
            assessment,
            source_id=revision.source_id,
            content_scope_fingerprint=fingerprint,
            operation=operation,
            at=at,
        ):
            return None
        return assessment, profile

    def permits_metadata_retention(
        self,
        revision: PersistArticleRevision,
        *,
        at: datetime,
        uow: UnitOfWork | None,
    ) -> bool:
        return self._evaluate(
            revision,
            operation=RightsOperation.METADATA_ACCESS,
            fingerprint=revision.metadata_scope_fingerprint,
            at=at,
            uow=uow,
            require_metadata_preservation=True,
        )

    def permits_persistent_storage(
        self,
        revision: PersistArticleRevision,
        *,
        at: datetime,
        uow: UnitOfWork | None,
    ) -> bool:
        fingerprint = revision.retained_content_scope_fingerprint
        if fingerprint is None:
            return False
        return self._evaluate(
            revision,
            operation=RightsOperation.PERSISTENT_STORAGE,
            fingerprint=fingerprint,
            at=at,
            uow=uow,
            require_metadata_preservation=False,
        )

    def _evaluate(
        self,
        revision: PersistArticleRevision,
        *,
        operation: RightsOperation,
        fingerprint: str,
        at: datetime,
        uow: UnitOfWork | None,
        require_metadata_preservation: bool,
    ) -> bool:
        if uow is not None:
            return self._check(
                revision,
                operation=operation,
                fingerprint=fingerprint,
                at=at,
                uow=_require_uow(uow),
                require_metadata_preservation=require_metadata_preservation,
            )

        preflight_uow = self._uow_factory.begin()
        try:
            result = self._check(
                revision,
                operation=operation,
                fingerprint=fingerprint,
                at=at,
                uow=preflight_uow,
                require_metadata_preservation=require_metadata_preservation,
            )
        except BaseException:
            with suppress(BaseException):
                preflight_uow.rollback()
            raise
        preflight_uow.rollback()
        return result

    def _check(
        self,
        revision: PersistArticleRevision,
        *,
        operation: RightsOperation,
        fingerprint: str,
        at: datetime,
        uow: PostgreSQLUnitOfWork,
        require_metadata_preservation: bool,
    ) -> bool:
        resolved = self._permits(
            revision,
            operation=operation,
            fingerprint=fingerprint,
            at=at,
            uow=uow,
        )
        if resolved is None:
            return False
        assessment, profile = resolved
        if require_metadata_preservation:
            return bool(profile["metadata_preservation_allowed"])

        try:
            policy = ContentRetentionPolicy(
                mode=ContentRetentionMode(profile["retention_mode"]),
                policy_version=profile["policy_version"],
                rights_profile_reference=assessment.rights_profile_reference,
                maximum_retention_seconds=profile["maximum_retention_seconds"],
            )
        except (TypeError, ValueError):
            return False
        return (
            decide_content_persistence(
                policy=policy,
                assessment=assessment,
                source_id=revision.source_id,
                content_scope_fingerprint=fingerprint,
                at=at,
            )
            is ContentPersistenceOutcome.PERSIST_CONTENT
        )
