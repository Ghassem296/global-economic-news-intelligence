-- Isolated PostgreSQL PoC: logical shared-object coordination only.
-- No provider locator, exact-version delete, or object-store operation is implemented.

CREATE TABLE poc_stored_content_objects (
    object_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    source_id TEXT NOT NULL REFERENCES sources(source_id),
    content_reference TEXT NOT NULL,
    content_hash TEXT NOT NULL CHECK (content_hash ~ '^[0-9a-f]{64}$'),
    active_reference_count BIGINT NOT NULL DEFAULT 0 CHECK (active_reference_count >= 0),
    state TEXT NOT NULL DEFAULT 'ACTIVE' CHECK (state IN ('ACTIVE','DELETE_PENDING','DELETION_CONFIRMED')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    deletion_requested_at TIMESTAMPTZ,
    deletion_confirmed_at TIMESTAMPTZ,
    UNIQUE (source_id, content_reference),
    CHECK (
      (state='ACTIVE' AND deletion_requested_at IS NULL AND deletion_confirmed_at IS NULL)
      OR (state='DELETE_PENDING' AND deletion_requested_at IS NOT NULL AND deletion_confirmed_at IS NULL)
      OR (state='DELETION_CONFIRMED' AND deletion_requested_at IS NOT NULL AND deletion_confirmed_at IS NOT NULL)
    )
);

ALTER TABLE poc_retained_content_lifecycle ADD COLUMN object_id UUID;

CREATE TABLE poc_content_object_references (
    lifecycle_id UUID PRIMARY KEY REFERENCES poc_retained_content_lifecycle(lifecycle_id),
    object_id UUID NOT NULL REFERENCES poc_stored_content_objects(object_id),
    state TEXT NOT NULL CHECK (state IN ('RETAINED','DELETE_PENDING','DELETION_CONFIRMED')),
    attached_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp()
);
CREATE INDEX poc_content_object_references_active_idx
    ON poc_content_object_references(object_id) WHERE state='RETAINED';

CREATE TABLE poc_content_object_deletion_work (
    work_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    object_id UUID NOT NULL UNIQUE REFERENCES poc_stored_content_objects(object_id),
    state TEXT NOT NULL DEFAULT 'PENDING' CHECK (state IN ('PENDING','CLAIMED','CONFIRMED')),
    requested_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    claim_owner TEXT, claim_token UUID, claim_expires_at TIMESTAMPTZ, confirmed_at TIMESTAMPTZ,
    CHECK (
      (state='PENDING' AND claim_owner IS NULL AND claim_token IS NULL AND claim_expires_at IS NULL AND confirmed_at IS NULL)
      OR (state='CLAIMED' AND claim_owner IS NOT NULL AND claim_token IS NOT NULL AND claim_expires_at IS NOT NULL AND confirmed_at IS NULL)
      OR (state='CONFIRMED' AND claim_owner IS NULL AND claim_token IS NULL AND claim_expires_at IS NULL AND confirmed_at IS NOT NULL)
    )
);
CREATE INDEX poc_content_object_deletion_claim_idx
    ON poc_content_object_deletion_work(requested_at,work_id) WHERE state IN ('PENDING','CLAIMED');

-- Backfill existing rows and preserve shared-reference cardinality.
INSERT INTO poc_stored_content_objects(source_id,content_reference,content_hash,active_reference_count,state,deletion_requested_at,deletion_confirmed_at)
SELECT source_id,content_reference,content_hash,
       count(*) FILTER (WHERE state='RETAINED'),
       CASE WHEN bool_or(state='RETAINED') THEN 'ACTIVE'
            WHEN bool_or(state='DELETE_PENDING') THEN 'DELETE_PENDING'
            ELSE 'DELETION_CONFIRMED' END,
       CASE WHEN bool_or(state<>'RETAINED') THEN clock_timestamp() END,
       CASE WHEN bool_and(state='DELETION_CONFIRMED') THEN clock_timestamp() END
FROM poc_retained_content_lifecycle
GROUP BY source_id,content_reference,content_hash;

UPDATE poc_retained_content_lifecycle l
SET object_id=o.object_id
FROM poc_stored_content_objects o
WHERE o.source_id=l.source_id AND o.content_reference=l.content_reference
  AND o.content_hash=l.content_hash;

ALTER TABLE poc_retained_content_lifecycle
  ALTER COLUMN object_id SET NOT NULL,
  ADD CONSTRAINT poc_retained_content_object_fk FOREIGN KEY(object_id) REFERENCES poc_stored_content_objects(object_id);

INSERT INTO poc_content_object_references(lifecycle_id,object_id,state)
SELECT lifecycle_id,object_id,state FROM poc_retained_content_lifecycle;

INSERT INTO poc_content_object_deletion_work(object_id)
SELECT object_id FROM poc_stored_content_objects WHERE state='DELETE_PENDING'
ON CONFLICT(object_id) DO NOTHING;

-- Resolve the stable logical identity and lock it before attaching another reference.
CREATE OR REPLACE FUNCTION poc_bind_retained_content_object()
RETURNS trigger LANGUAGE plpgsql SET search_path FROM CURRENT AS $$
DECLARE object_id_value UUID;
BEGIN
  INSERT INTO poc_stored_content_objects(source_id,content_reference,content_hash)
  VALUES(NEW.source_id,NEW.content_reference,NEW.content_hash)
  ON CONFLICT(source_id,content_reference) DO NOTHING;

  SELECT object_id INTO object_id_value
  FROM poc_stored_content_objects
  WHERE source_id=NEW.source_id AND content_reference=NEW.content_reference
    AND content_hash=NEW.content_hash AND state='ACTIVE'
  FOR UPDATE;
  IF object_id_value IS NULL THEN
    RAISE EXCEPTION 'content identity conflicts with existing bytes or deletion intent';
  END IF;
  NEW.object_id := object_id_value;
  RETURN NEW;
END $$;

CREATE TRIGGER poc_retained_content_object_bind
BEFORE INSERT ON poc_retained_content_lifecycle
FOR EACH ROW EXECUTE FUNCTION poc_bind_retained_content_object();

CREATE OR REPLACE FUNCTION poc_register_content_object_reference()
RETURNS trigger LANGUAGE plpgsql SET search_path FROM CURRENT AS $$
BEGIN
  INSERT INTO poc_content_object_references(lifecycle_id,object_id,state)
  VALUES(NEW.lifecycle_id,NEW.object_id,NEW.state);
  IF NEW.state='RETAINED' THEN
    UPDATE poc_stored_content_objects
    SET active_reference_count=active_reference_count+1
    WHERE object_id=NEW.object_id AND state='ACTIVE';
    IF NOT FOUND THEN RAISE EXCEPTION 'object is not attachable'; END IF;
  END IF;
  RETURN NEW;
END $$;

CREATE TRIGGER poc_retained_content_object_reference_register
AFTER INSERT ON poc_retained_content_lifecycle
FOR EACH ROW EXECUTE FUNCTION poc_register_content_object_reference();

-- Atomic decrement on the object row serializes concurrent final-reference releases.
CREATE OR REPLACE FUNCTION poc_release_content_object_reference()
RETURNS trigger LANGUAGE plpgsql SET search_path FROM CURRENT AS $$
DECLARE remaining BIGINT;
BEGIN
  IF OLD.state='RETAINED' AND NEW.state<>'RETAINED' THEN
    UPDATE poc_content_object_references SET state=NEW.state
    WHERE lifecycle_id=NEW.lifecycle_id;

    UPDATE poc_stored_content_objects
    SET active_reference_count=active_reference_count-1,
        state=CASE WHEN active_reference_count=1 THEN 'DELETE_PENDING' ELSE state END,
        deletion_requested_at=CASE WHEN active_reference_count=1 THEN clock_timestamp() ELSE deletion_requested_at END
    WHERE object_id=NEW.object_id AND state='ACTIVE' AND active_reference_count>0
    RETURNING active_reference_count INTO remaining;

    IF NOT FOUND THEN RAISE EXCEPTION 'object reference count invariant violated'; END IF;
    IF remaining=0 THEN
      INSERT INTO poc_content_object_deletion_work(object_id)
      VALUES(NEW.object_id) ON CONFLICT(object_id) DO NOTHING;
    END IF;
  ELSIF NEW.state<>OLD.state THEN
    UPDATE poc_content_object_references SET state=NEW.state
    WHERE lifecycle_id=NEW.lifecycle_id;
  END IF;
  RETURN NEW;
END $$;

CREATE TRIGGER poc_retained_content_object_reference_release
AFTER UPDATE OF state ON poc_retained_content_lifecycle
FOR EACH ROW EXECUTE FUNCTION poc_release_content_object_reference();

-- Call only after an external worker has independently verified exact-object absence.
CREATE OR REPLACE FUNCTION poc_confirm_content_object_deletion(target_work_id UUID,target_claim_token UUID)
RETURNS BOOLEAN LANGUAGE plpgsql SET search_path FROM CURRENT AS $$
DECLARE target_object UUID;
BEGIN
  UPDATE poc_content_object_deletion_work
  SET state='CONFIRMED',confirmed_at=clock_timestamp(),
      claim_owner=NULL,claim_token=NULL,claim_expires_at=NULL
  WHERE work_id=target_work_id AND state='CLAIMED'
    AND claim_token=target_claim_token AND claim_expires_at>clock_timestamp()
  RETURNING object_id INTO target_object;
  IF target_object IS NULL THEN RETURN FALSE; END IF;

  UPDATE poc_stored_content_objects
  SET state='DELETION_CONFIRMED',deletion_confirmed_at=clock_timestamp()
  WHERE object_id=target_object AND state='DELETE_PENDING' AND active_reference_count=0;
  IF NOT FOUND THEN RAISE EXCEPTION 'object is not eligible for deletion confirmation'; END IF;

  UPDATE poc_content_object_references SET state='DELETION_CONFIRMED'
  WHERE object_id=target_object AND state='DELETE_PENDING';
  UPDATE poc_retained_content_lifecycle l
  SET state='DELETION_CONFIRMED',confirmed_at=clock_timestamp(),
      claim_owner=NULL,claim_token=NULL,claim_expires_at=NULL,version=version+1
  FROM poc_content_object_references r
  WHERE r.object_id=target_object AND r.lifecycle_id=l.lifecycle_id
    AND l.state='DELETE_PENDING';
  RETURN TRUE;
END $$;


-- Prevent the legacy per-lifecycle acknowledgement path from bypassing the
-- object-level deletion gate. Only the object-level confirmation function may
-- advance all references after external absence verification.
CREATE OR REPLACE FUNCTION poc_guard_lifecycle_object_confirmation()
RETURNS trigger LANGUAGE plpgsql SET search_path FROM CURRENT AS $$
DECLARE object_state TEXT;
BEGIN
  IF NEW.state IS DISTINCT FROM OLD.state THEN
    IF OLD.state='RETAINED' AND NEW.state='DELETE_PENDING' THEN
      RETURN NEW;
    ELSIF OLD.state='DELETE_PENDING' AND NEW.state='DELETION_CONFIRMED' THEN
      SELECT state INTO object_state
      FROM poc_stored_content_objects
      WHERE object_id=NEW.object_id;
      IF object_state IS DISTINCT FROM 'DELETION_CONFIRMED' THEN
        RAISE EXCEPTION 'lifecycle confirmation requires object-level deletion verification';
      END IF;
      RETURN NEW;
    END IF;
    RAISE EXCEPTION 'retained-content lifecycle state transition is not permitted';
  END IF;
  RETURN NEW;
END $$;

CREATE TRIGGER poc_lifecycle_object_confirmation_guard
BEFORE UPDATE OF state ON poc_retained_content_lifecycle
FOR EACH ROW EXECUTE FUNCTION poc_guard_lifecycle_object_confirmation();
