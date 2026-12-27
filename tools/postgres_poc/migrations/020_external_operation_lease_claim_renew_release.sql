-- Provide atomic lease claim, renewal, and release primitives for external operations.
-- Database-clock expiry and monotonically increasing fencing tokens prevent stale workers
-- from mutating the operation after a lease takeover. This remains PoC-only.
CREATE FUNCTION claim_external_operation_lease(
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

CREATE FUNCTION renew_external_operation_lease(
    requested_operation_id UUID,
    requested_owner_id TEXT,
    requested_fencing_token BIGINT,
    requested_lease_seconds INTEGER
)
RETURNS BOOLEAN
LANGUAGE plpgsql
AS $$
DECLARE
    renewed_count INTEGER;
BEGIN
    IF requested_lease_seconds IS NULL OR requested_lease_seconds < 1
       OR requested_lease_seconds > 3600 THEN
        RAISE EXCEPTION 'Lease duration must be between 1 and 3600 seconds'
            USING ERRCODE = '22023';
    END IF;

    UPDATE external_operation_leases AS lease
    SET expires_at = clock_timestamp() + make_interval(secs => requested_lease_seconds)
    WHERE lease.operation_id = requested_operation_id
      AND lease.owner_id = requested_owner_id
      AND lease.fencing_token = requested_fencing_token
      AND lease.expires_at > clock_timestamp()
      AND EXISTS (
          SELECT 1
          FROM external_operations AS operation
          WHERE operation.operation_id = lease.operation_id
            AND operation.status IN ('IN_PROGRESS', 'RECONCILIATION_REQUIRED')
      );
    GET DIAGNOSTICS renewed_count = ROW_COUNT;
    RETURN renewed_count = 1;
END;
$$;

CREATE FUNCTION release_external_operation_lease(
    requested_operation_id UUID,
    requested_owner_id TEXT,
    requested_fencing_token BIGINT
)
RETURNS BOOLEAN
LANGUAGE plpgsql
AS $$
DECLARE
    released_count INTEGER;
BEGIN
    -- Keep the row and token: deleting it would reset fencing on the next claim.
    UPDATE external_operation_leases
    SET expires_at = clock_timestamp()
    WHERE operation_id = requested_operation_id
      AND owner_id = requested_owner_id
      AND fencing_token = requested_fencing_token;
    GET DIAGNOSTICS released_count = ROW_COUNT;
    RETURN released_count = 1;
END;
$$;
