-- An expired IN_PROGRESS lease has an ambiguous external outcome.
-- Force reconciliation before any subsequent side-effecting execution.
CREATE OR REPLACE FUNCTION claim_external_operation_lease(
    requested_operation_id UUID,
    requested_owner_id TEXT,
    requested_lease_seconds INTEGER
)
RETURNS TABLE (owner_id TEXT, fencing_token BIGINT, expires_at TIMESTAMPTZ)
LANGUAGE plpgsql
AS $$
DECLARE
    operation_status TEXT;
    lease_owner TEXT;
    lease_token BIGINT;
    lease_expiry TIMESTAMPTZ;
    lease_exists BOOLEAN;
BEGIN
    IF requested_owner_id IS NULL OR btrim(requested_owner_id) = '' THEN
        RAISE EXCEPTION 'Lease owner must be non-empty'
            USING ERRCODE = '22023';
    END IF;
    IF requested_lease_seconds IS NULL OR requested_lease_seconds < 1
       OR requested_lease_seconds > 3600 THEN
        RAISE EXCEPTION 'Lease duration must be between 1 and 3600 seconds'
            USING ERRCODE = '22023';
    END IF;

    SELECT status
    INTO operation_status
    FROM external_operations
    WHERE operation_id = requested_operation_id
    FOR UPDATE;

    IF operation_status IS NULL
       OR operation_status NOT IN ('PENDING', 'IN_PROGRESS', 'RECONCILIATION_REQUIRED') THEN
        RETURN;
    END IF;

    SELECT lease.owner_id, lease.fencing_token, lease.expires_at
    INTO lease_owner, lease_token, lease_expiry
    FROM external_operation_leases AS lease
    WHERE lease.operation_id = requested_operation_id
    FOR UPDATE;
    lease_exists := FOUND;

    IF lease_exists AND lease_expiry > clock_timestamp() THEN
        RETURN;
    END IF;

    IF operation_status = 'PENDING' THEN
        UPDATE external_operations
        SET status = 'IN_PROGRESS', version = version + 1
        WHERE operation_id = requested_operation_id AND status = 'PENDING';
    ELSIF operation_status = 'IN_PROGRESS' THEN
        -- A worker may have completed the external effect before crashing.
        -- Never let a lease takeover turn this ambiguous state into a new EXECUTE.
        UPDATE external_operations
        SET status = 'RECONCILIATION_REQUIRED', version = version + 1
        WHERE operation_id = requested_operation_id AND status = 'IN_PROGRESS';
    END IF;

    IF lease_exists THEN
        RETURN QUERY
        UPDATE external_operation_leases AS lease
        SET owner_id = requested_owner_id,
            fencing_token = lease.fencing_token + 1,
            expires_at = clock_timestamp() + make_interval(secs => requested_lease_seconds)
        WHERE lease.operation_id = requested_operation_id
        RETURNING lease.owner_id, lease.fencing_token, lease.expires_at;
    ELSE
        RETURN QUERY
        INSERT INTO external_operation_leases
            (operation_id, owner_id, fencing_token, expires_at)
        VALUES (
            requested_operation_id,
            requested_owner_id,
            1,
            clock_timestamp() + make_interval(secs => requested_lease_seconds)
        )
        RETURNING external_operation_leases.owner_id,
                  external_operation_leases.fencing_token,
                  external_operation_leases.expires_at;
    END IF;
END;
$$;
