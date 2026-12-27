"""Lease-fenced reconciliation worker primitives for the PostgreSQL PoC.

Provider-specific reconciliation is injected and must be read-only. Provider
errors leave the operation in its safe state; the lease expires for retry.
"""
from __future__ import annotations

from enum import StrEnum
from typing import Protocol
from uuid import UUID, uuid4

from psycopg import AsyncConnection


class ReconciliationOutcome(StrEnum):
    CONFIRMED_APPLIED = "RECONCILED_SUCCESS"
    CONFIRMED_NOT_APPLIED = "RECONCILED_NOT_APPLIED"
    INDETERMINATE = "OUTCOME_UNKNOWN"


class ExternalOperationReconciler(Protocol):
    """Provider-specific lookup; implementations must not repeat the side effect."""

    async def reconcile(self, operation_id: UUID) -> ReconciliationOutcome: ...


class RecoveryResult(StrEnum):
    NO_CANDIDATE = "NO_CANDIDATE"
    LEASE_UNAVAILABLE = "LEASE_UNAVAILABLE"
    RECONCILED_APPLIED = "RECONCILED_APPLIED"
    RECONCILED_NOT_APPLIED = "RECONCILED_NOT_APPLIED"
    INDETERMINATE = "INDETERMINATE"


class ExternalOperationRecoveryWorker:
    """Claim and reconcile one eligible operation without re-executing it."""

    def __init__(
        self,
        connection: AsyncConnection,
        reconciler: ExternalOperationReconciler,
        *,
        owner_id: str,
        lease_seconds: int = 60,
    ) -> None:
        if not owner_id.strip():
            raise ValueError("owner_id must be non-empty")
        if not 1 <= lease_seconds <= 3600:
            raise ValueError("lease_seconds must be between 1 and 3600")
        self._connection = connection
        self._reconciler = reconciler
        self._owner_id = owner_id
        self._lease_seconds = lease_seconds

    async def run_once(self) -> RecoveryResult:
        """Reconcile at most one expired/unleased candidate.

        Provider I/O runs outside database locks. Durable outcome writes are
        checked by the database against the current owner and fencing token.
        """
        async with self._connection.transaction():
            candidate = await self._connection.execute(
                """
                SELECT operation.operation_id
                FROM external_operations AS operation
                LEFT JOIN external_operation_leases AS lease
                  ON lease.operation_id = operation.operation_id
                WHERE operation.status = 'RECONCILIATION_REQUIRED'
                  AND (lease.operation_id IS NULL OR lease.expires_at <= clock_timestamp())
                ORDER BY operation.created_at, operation.operation_id
                FOR UPDATE OF operation SKIP LOCKED
                LIMIT 1
                """
            )
            row = await candidate.fetchone()
            if row is None:
                return RecoveryResult.NO_CANDIDATE
            operation_id = row[0]
            claim = await self._connection.execute(
                "SELECT * FROM claim_external_operation_lease(%s, %s, %s)",
                (operation_id, self._owner_id, self._lease_seconds),
            )
            lease = await claim.fetchone()
            if lease is None:
                return RecoveryResult.LEASE_UNAVAILABLE
            owner_id, fencing_token, _expires_at = lease

        # An exception here intentionally leaves RECONCILIATION_REQUIRED and
        # the lease intact. After expiry another reconciler can claim a newer
        # fencing token and safely retry the read-only provider lookup.
        outcome = await self._reconciler.reconcile(operation_id)
        if not isinstance(outcome, ReconciliationOutcome):
            raise TypeError("reconciler returned an unsupported outcome")

        async with self._connection.transaction():
            next_attempt = await self._connection.execute(
                """
                SELECT COALESCE(MAX(attempt_number), 0) + 1
                FROM external_attempts WHERE operation_id = %s
                """,
                (operation_id,),
            )
            attempt_number = (await next_attempt.fetchone())[0]
            await self._connection.execute(
                """
                INSERT INTO external_attempts
                    (attempt_id, operation_id, attempt_number, attempt_type,
                     outcome, fencing_token)
                VALUES (%s, %s, %s, 'RECONCILE', %s, %s)
                """,
                (uuid4(), operation_id, attempt_number, outcome.value, fencing_token),
            )

            if outcome is ReconciliationOutcome.CONFIRMED_NOT_APPLIED:
                released = await self._connection.execute(
                    "SELECT release_external_operation_lease(%s, %s, %s)",
                    (operation_id, owner_id, fencing_token),
                )
                if not (await released.fetchone())[0]:
                    raise RuntimeError("Recovery lease was superseded before release")
                return RecoveryResult.RECONCILED_NOT_APPLIED
            if outcome is ReconciliationOutcome.CONFIRMED_APPLIED:
                return RecoveryResult.RECONCILED_APPLIED
            return RecoveryResult.INDETERMINATE
