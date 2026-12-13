"""Generic operation idempotency adapter for the isolated PostgreSQL PoC."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any
from uuid import UUID

from postgres_poc_uow import PostgreSQLUnitOfWork
from psycopg.types.json import Jsonb

from global_economic_news_intelligence.domain.contracts import UnitOfWork
from global_economic_news_intelligence.exceptions import ErrorCode, GeniError


def _connection(uow: UnitOfWork) -> Any:
    if not isinstance(uow, PostgreSQLUnitOfWork):
        raise TypeError("PoC idempotency requires PostgreSQLUnitOfWork.")
    return uow.connection


class PostgreSQLOperationIdempotencyRepository:
    """Store/replay one resource ID for an authorized, transaction-bound operation."""

    def claim(
        self,
        *,
        scope: str,
        key: str,
        request_fingerprint: str,
        uow: UnitOfWork,
    ) -> str | None:
        connection = _connection(uow)
        inserted = connection.execute(
            """
            INSERT INTO idempotency_records
                (operation_scope, idempotency_key, request_fingerprint,
                 state, result_id, completed_at)
            VALUES (%s, %s, %s, 'CLAIMED', NULL, NULL)
            ON CONFLICT (operation_scope, idempotency_key) DO NOTHING
            RETURNING operation_scope
            """,
            (scope, key, request_fingerprint),
        ).fetchone()
        if inserted is not None:
            return None
        existing = connection.execute(
            """
            SELECT request_fingerprint, state, result_payload
            FROM idempotency_records
            WHERE operation_scope = %s AND idempotency_key = %s
            FOR UPDATE
            """,
            (scope, key),
        ).fetchone()
        if existing is None:
            raise GeniError(
                ErrorCode.INVARIANT_VIOLATION,
                "Idempotency claim disappeared during lookup.",
                correlation_id="postgres-poc",
            )
        previous_fingerprint, state, payload = existing
        if previous_fingerprint != request_fingerprint:
            raise GeniError(
                ErrorCode.IDEMPOTENCY_KEY_REUSE_CONFLICT,
                "Idempotency key was reused with a different request.",
                correlation_id="postgres-poc",
            )
        if state != "COMPLETED" or not isinstance(payload, Mapping):
            raise GeniError(
                ErrorCode.INVARIANT_VIOLATION,
                "A persisted operation claim has no completed resource result.",
                correlation_id="postgres-poc",
            )
        resource_id = payload.get("resource_id")
        if not isinstance(resource_id, str) or not resource_id:
            raise GeniError(
                ErrorCode.INVARIANT_VIOLATION,
                "A persisted operation result has no resource identifier.",
                correlation_id="postgres-poc",
            )
        return resource_id

    def complete(
        self,
        *,
        scope: str,
        key: str,
        request_fingerprint: str,
        resource_id: str,
        uow: UnitOfWork,
    ) -> None:
        connection = _connection(uow)
        updated = connection.execute(
            """
            UPDATE idempotency_records
            SET result_id = %s,
                result_payload = %s,
                state = 'COMPLETED',
                completed_at = clock_timestamp()
            WHERE operation_scope = %s
              AND idempotency_key = %s
              AND request_fingerprint = %s
              AND state = 'CLAIMED'
            RETURNING operation_scope
            """,
            (
                UUID(resource_id),
                Jsonb({"resource_id": resource_id}),
                scope,
                key,
                request_fingerprint,
            ),
        ).fetchone()
        if updated is None:
            raise GeniError(
                ErrorCode.INVARIANT_VIOLATION,
                "Operation idempotency completion did not match an active claim.",
                correlation_id="postgres-poc",
            )
