-- Bind external-operation attempts to a database-clock lease and fencing token.
-- This is PoC schema evolution; it does not implement a production worker.
CREATE TABLE external_operation_leases (
    operation_id UUID PRIMARY KEY REFERENCES external_operations(operation_id),
    owner_id TEXT NOT NULL,
    fencing_token BIGINT NOT NULL CHECK (fencing_token > 0),
    expires_at TIMESTAMPTZ NOT NULL
);

ALTER TABLE external_attempts
    ADD COLUMN fencing_token BIGINT;

CREATE OR REPLACE FUNCTION guard_external_attempt_state()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
DECLARE
    current_status TEXT;
    current_owner TEXT;
    current_token BIGINT;
    current_expiry TIMESTAMPTZ;
BEGIN
    SELECT status
    INTO current_status
    FROM external_operations
    WHERE operation_id = NEW.operation_id
    FOR UPDATE;

    IF current_status IS NULL THEN
        RAISE EXCEPTION 'External operation does not exist'
            USING ERRCODE = '23503';
    END IF;

    IF NEW.attempt_type = 'EXECUTE' AND current_status <> 'IN_PROGRESS' THEN
        RAISE EXCEPTION 'Side-effecting execution is blocked until operation is IN_PROGRESS'
            USING ERRCODE = '23514';
    END IF;

    IF NEW.attempt_type = 'RECONCILE' AND current_status <> 'RECONCILIATION_REQUIRED' THEN
        RAISE EXCEPTION 'Reconciliation is allowed only for unknown outcomes'
            USING ERRCODE = '23514';
    END IF;

    SELECT owner_id, fencing_token, expires_at
    INTO current_owner, current_token, current_expiry
    FROM external_operation_leases
    WHERE operation_id = NEW.operation_id
    FOR UPDATE;

    -- Operations without a lease retain the legacy PoC path. Once a lease
    -- exists, every attempt must present its current, unexpired fencing token.
    IF FOUND AND (
        NEW.fencing_token IS NULL
        OR NEW.fencing_token <> current_token
        OR current_expiry <= clock_timestamp()
    ) THEN
        RAISE EXCEPTION 'External operation lease is expired or fenced'
            USING ERRCODE = '23514';
    END IF;

    RETURN NEW;
END;
$$;
