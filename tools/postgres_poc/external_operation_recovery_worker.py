"""Lease-fenced reconciliation worker primitives for the PostgreSQL PoC.

Provider-specific reconciliation is injected and must be read-only. Provider
errors leave the operation in its safe state; the lease expires for retry.
"""
from __future__ import annotations

import asyncio
from contextlib import suppress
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
    LEASE_LOST = "LEASE_LOST"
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

        # Keep the lease alive during provider I/O. Renewal is deliberately
        # performed in short independent transactions; no DB lock is held while
        # the provider lookup runs. A failed renewal fences this worker off.
        lease_lost = asyncio.Event()
        stop_heartbeat = asyncio.Event()

        async def heartbeat() -> None:
            interval = max(0.1, self._lease_seconds / 3)
            while not stop_heartbeat.is_set():
                try:
                    await asyncio.wait_for(stop_heartbeat.wait(), timeout=interval)
                    return
                except TimeoutError:
                    pass
                try:
                    async with self._connection.transaction():
                        cursor = await self._connection.execute(
                            "SELECT renew_external_operation_lease(%s, %s, %s, %s)",
                            (operation_id, owner_id, fencing_token, self._lease_seconds),
                        )
                        renewed = (await cursor.fetchone())[0]
                except Exception:
                    lease_lost.set()
                    return
                if not renewed:
                    lease_lost.set()
                    return

        heartbeat_task = asyncio.create_task(heartbeat())
        try:
            # Provider errors leave RECONCILIATION_REQUIRED and the lease
            # renewed only until the last successful heartbeat; a later worker
            # can retry the read-only lookup after expiry.
            outcome = await self._reconciler.reconcile(operation_id)
        finally:
            stop_heartbeat.set()
            heartbeat_task.cancel()
            with suppress(asyncio.CancelledError):
                await heartbeat_task

        if lease_lost.is_set():
            return RecoveryResult.LEASE_LOST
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
