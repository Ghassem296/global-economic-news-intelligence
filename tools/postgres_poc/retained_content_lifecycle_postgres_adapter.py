"""PoC-only durable retained-content expiry and deletion-outbox repository.

This records deletion work and requires a worker to confirm only after external
object-store deletion succeeds. It does not itself delete external content.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from uuid import UUID

from postgres_poc_uow import PostgreSQLUnitOfWork

from global_economic_news_intelligence.domain.contracts import UnitOfWork


def _require_uow(uow: UnitOfWork) -> PostgreSQLUnitOfWork:
    if not isinstance(uow, PostgreSQLUnitOfWork):
        raise TypeError("PoC retained-content lifecycle requires PostgreSQLUnitOfWork.")
    return uow


def _require_aware(value: datetime, field: str) -> None:
    if not isinstance(value, datetime) or value.utcoffset() is None:
        raise ValueError(f"{field} must be timezone-aware.")


@dataclass(frozen=True, slots=True)
class DeletionWorkItem:
    lifecycle_id: str
    revision_id: str
    content_reference: str
    content_hash: str
    deletion_reason: str
    claim_token: str
    claim_expires_at: datetime


class PostgreSQLRetainedContentLifecycleRepository:
    """Schedule due deletions and lease pending external deletion work."""

    @staticmethod
    def schedule_expired(
        *,
        at: datetime,
        uow: UnitOfWork,
    ) -> int:
        _require_aware(at, "at")
        connection = _require_uow(uow).connection
        rows = connection.execute(
            """
            UPDATE poc_retained_content_lifecycle
            SET state = 'DELETE_PENDING',
                deletion_reason = 'RETENTION_DEADLINE',
                requested_at = %s,
                version = version + 1
            WHERE state = 'RETAINED'
              AND delete_after IS NOT NULL
              AND delete_after <= %s
            RETURNING lifecycle_id
            """,
            (at, at),
        ).fetchall()
        return len(rows)

    @staticmethod
    def claim_pending(
        *,
        worker_id: str,
        at: datetime,
        lease: timedelta,
        limit: int,
        uow: UnitOfWork,
    ) -> tuple[DeletionWorkItem, ...]:
        _require_aware(at, "at")
        if not isinstance(worker_id, str) or not worker_id.strip():
            raise ValueError("worker_id must be a non-empty string.")
        if not isinstance(lease, timedelta) or lease.total_seconds() <= 0:
            raise ValueError("lease must be a positive timedelta.")
        if isinstance(limit, bool) or not isinstance(limit, int) or limit < 1:
            raise ValueError("limit must be a positive integer.")

        connection = _require_uow(uow).connection
        rows = connection.execute(
            """
            WITH candidates AS (
                SELECT lifecycle_id
                FROM poc_retained_content_lifecycle
                WHERE state = 'DELETE_PENDING'
                  AND (claim_expires_at IS NULL OR claim_expires_at <= %s)
                ORDER BY requested_at, retained_at, lifecycle_id
                FOR UPDATE SKIP LOCKED
                LIMIT %s
            )
            UPDATE poc_retained_content_lifecycle AS lifecycle
            SET claim_owner = %s,
                claim_token = gen_random_uuid(),
                claim_expires_at = %s + %s,
                version = version + 1
            FROM candidates
            WHERE lifecycle.lifecycle_id = candidates.lifecycle_id
            RETURNING lifecycle.lifecycle_id, lifecycle.revision_id,
                      lifecycle.content_reference, lifecycle.content_hash,
                      lifecycle.deletion_reason, lifecycle.claim_token,
                      lifecycle.claim_expires_at
            """,
            (at, limit, worker_id, at, lease),
        ).fetchall()
        return tuple(
            DeletionWorkItem(
                lifecycle_id=str(row[0]),
                revision_id=str(row[1]),
                content_reference=row[2],
                content_hash=row[3],
                deletion_reason=row[4],
                claim_token=str(row[5]),
                claim_expires_at=row[6],
            )
            for row in rows
        )

    @staticmethod
    def confirm_deleted(
        *,
        lifecycle_id: str,
        claim_token: str,
        at: datetime,
        uow: UnitOfWork,
    ) -> bool:
        _require_aware(at, "at")
        connection = _require_uow(uow).connection
        row = connection.execute(
            """
            UPDATE poc_retained_content_lifecycle
            SET state = 'DELETION_CONFIRMED',
                confirmed_at = %s,
                claim_owner = NULL,
                claim_token = NULL,
                claim_expires_at = NULL,
                version = version + 1
            WHERE lifecycle_id = %s
              AND state = 'DELETE_PENDING'
              AND claim_token = %s
              AND claim_expires_at > %s
            RETURNING lifecycle_id
            """,
            (at, UUID(lifecycle_id), UUID(claim_token), at),
        ).fetchone()
        return row is not None
