-- Isolated qualification PoC only. Durable deletion work is an outbox;
-- an external object-store worker must delete bytes before acknowledging completion.

CREATE TABLE poc_retained_content_lifecycle (
    lifecycle_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    revision_id UUID NOT NULL REFERENCES article_revisions(revision_id),
    article_id UUID NOT NULL REFERENCES articles(article_id) DEFERRABLE INITIALLY DEFERRED,
    source_id TEXT NOT NULL REFERENCES sources(source_id),
    content_reference TEXT NOT NULL,
    content_hash TEXT NOT NULL CHECK (content_hash ~ '^[0-9a-f]{64}$'),
    assessment_reference TEXT NOT NULL
        REFERENCES poc_content_rights_assessments(assessment_reference),
    rights_profile_reference TEXT NOT NULL
        REFERENCES poc_source_rights_profiles(rights_profile_reference),
    policy_version TEXT NOT NULL,
    retained_at TIMESTAMPTZ NOT NULL,
    delete_after TIMESTAMPTZ,
    state TEXT NOT NULL CHECK (
        state IN ('RETAINED', 'DELETE_PENDING', 'DELETION_CONFIRMED')
    ),
    version BIGINT NOT NULL DEFAULT 1 CHECK (version > 0),
    deletion_reason TEXT,
    requested_at TIMESTAMPTZ,
    confirmed_at TIMESTAMPTZ,
    claim_owner TEXT,
    claim_token UUID,
    claim_expires_at TIMESTAMPTZ,
    CHECK (
        (state = 'RETAINED' AND requested_at IS NULL AND confirmed_at IS NULL)
        OR
        (state = 'DELETE_PENDING' AND requested_at IS NOT NULL AND confirmed_at IS NULL)
        OR
        (state = 'DELETION_CONFIRMED' AND requested_at IS NOT NULL AND confirmed_at IS NOT NULL)
    ),
    CHECK (
        (claim_owner IS NULL AND claim_token IS NULL AND claim_expires_at IS NULL)
        OR
        (claim_owner IS NOT NULL AND claim_token IS NOT NULL AND claim_expires_at IS NOT NULL)
    ),
    UNIQUE (revision_id, content_reference)
);

CREATE INDEX poc_retained_content_due_idx
    ON poc_retained_content_lifecycle (delete_after, retained_at)
    WHERE state = 'RETAINED';

CREATE INDEX poc_retained_content_pending_idx
    ON poc_retained_content_lifecycle (claim_expires_at, retained_at)
    WHERE state = 'DELETE_PENDING';


CREATE OR REPLACE FUNCTION poc_register_retained_content_revision()
RETURNS trigger
LANGUAGE plpgsql
SET search_path FROM CURRENT
AS $$
DECLARE
    assessment_count INTEGER;
    rights_row RECORD;
    retained_time TIMESTAMPTZ;
    deadline TIMESTAMPTZ;
BEGIN
    IF NEW.revision_payload IS NULL
       OR NEW.revision_payload->>'content_reference' IS NULL THEN
        RETURN NEW;
    END IF;

    SELECT count(*)
    INTO assessment_count
    FROM poc_content_rights_assessments AS assessment
    WHERE assessment.assessment_reference IN (
        SELECT jsonb_array_elements_text(
            NEW.revision_payload->'rights_assessment_references'
        )
    )
      AND assessment.source_id = NEW.revision_payload->>'source_id'
      AND assessment.content_scope_fingerprint =
          NEW.revision_payload->>'retained_content_scope_fingerprint'
      AND assessment.operation = 'PERSISTENT_STORAGE'
      AND assessment.status = 'ALLOWED';

    IF assessment_count = 0 THEN
        RAISE EXCEPTION 'retained content requires one exact persistent-storage assessment';
    END IF;
    IF assessment_count <> 1 THEN
        RAISE EXCEPTION 'retained content requires one exact persistent-storage assessment';
    END IF;

    SELECT
        assessment.assessment_reference,
        assessment.source_id,
        assessment.policy_version,
        assessment.rights_profile_reference,
        assessment.assessed_at,
        assessment.effective_from AS assessment_effective_from,
        assessment.expires_at AS assessment_expires_at,
        profile.status AS profile_status,
        profile.effective_from AS profile_effective_from,
        profile.policy_version AS profile_policy_version,
        profile.retention_mode,
        profile.maximum_retention_seconds,
        profile.expires_at AS profile_expires_at
    INTO rights_row
    FROM poc_content_rights_assessments AS assessment
    JOIN poc_source_rights_profiles AS profile
      ON profile.source_id = assessment.source_id
     AND profile.rights_profile_reference = assessment.rights_profile_reference
    WHERE assessment.assessment_reference IN (
        SELECT jsonb_array_elements_text(
            NEW.revision_payload->'rights_assessment_references'
        )
    )
      AND assessment.source_id = NEW.revision_payload->>'source_id'
      AND assessment.content_scope_fingerprint =
          NEW.revision_payload->>'retained_content_scope_fingerprint'
      AND assessment.operation = 'PERSISTENT_STORAGE'
      AND assessment.status = 'ALLOWED'
    FOR SHARE OF assessment, profile;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'persistent-storage assessment or rights profile changed during retention registration';
    END IF;

    retained_time := NEW.created_at;

    IF rights_row.profile_status <> 'ACTIVE'
       OR rights_row.policy_version <> rights_row.profile_policy_version
       OR rights_row.retention_mode NOT IN (
           'LIMITED_RETENTION',
           'LICENSED_PERSISTENT_STORAGE',
           'UNRESTRICTED_BY_DOCUMENTED_POLICY'
       )
       OR rights_row.assessed_at > retained_time
       OR rights_row.assessment_effective_from > retained_time
       OR (
           rights_row.assessment_expires_at IS NOT NULL
           AND retained_time >= rights_row.assessment_expires_at
       )
       OR rights_row.profile_effective_from > retained_time
       OR (
           rights_row.profile_expires_at IS NOT NULL
           AND retained_time >= rights_row.profile_expires_at
       ) THEN
        RAISE EXCEPTION 'retained content has no effective persistent-retention authorization';
    END IF;

    deadline := LEAST(
        rights_row.assessment_expires_at,
        rights_row.profile_expires_at,
        CASE
            WHEN rights_row.retention_mode = 'LIMITED_RETENTION'
            THEN retained_time + make_interval(secs => rights_row.maximum_retention_seconds)
            ELSE NULL
        END
    );

    INSERT INTO poc_retained_content_lifecycle (
        revision_id, article_id, source_id, content_reference, content_hash,
        assessment_reference, rights_profile_reference, policy_version,
        retained_at, delete_after, state
    )
    VALUES (
        NEW.revision_id,
        NEW.article_id,
        rights_row.source_id,
        NEW.revision_payload->>'content_reference',
        NEW.revision_payload->>'content_hash',
        rights_row.assessment_reference,
        rights_row.rights_profile_reference,
        rights_row.policy_version,
        retained_time,
        deadline,
        'RETAINED'
    );

    RETURN NEW;
END;
$$;

CREATE TRIGGER poc_article_revision_retention_register
AFTER INSERT ON article_revisions
FOR EACH ROW
EXECUTE FUNCTION poc_register_retained_content_revision();


CREATE OR REPLACE FUNCTION poc_queue_content_on_assessment_revocation()
RETURNS trigger
LANGUAGE plpgsql
SET search_path FROM CURRENT
AS $$
BEGIN
    IF OLD.status = 'ALLOWED' AND NEW.status = 'REVOKED' THEN
        UPDATE poc_retained_content_lifecycle
        SET state = 'DELETE_PENDING',
            deletion_reason = 'RIGHTS_ASSESSMENT_REVOKED',
            requested_at = clock_timestamp(),
            claim_owner = NULL,
            claim_token = NULL,
            claim_expires_at = NULL,
            version = version + 1
        WHERE assessment_reference = NEW.assessment_reference
          AND state = 'RETAINED';
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER poc_content_rights_assessment_revocation_queue
AFTER UPDATE ON poc_content_rights_assessments
FOR EACH ROW
EXECUTE FUNCTION poc_queue_content_on_assessment_revocation();


CREATE OR REPLACE FUNCTION poc_queue_content_on_profile_change()
RETURNS trigger
LANGUAGE plpgsql
SET search_path FROM CURRENT
AS $$
DECLARE
    reason TEXT;
BEGIN
    IF NEW.status = 'REVOKED' THEN
        reason := 'RIGHTS_PROFILE_REVOKED';
    ELSIF NEW.policy_version IS DISTINCT FROM OLD.policy_version THEN
        reason := 'RIGHTS_POLICY_CHANGED';
    ELSE
        RETURN NEW;
    END IF;

    UPDATE poc_retained_content_lifecycle
    SET state = 'DELETE_PENDING',
        deletion_reason = reason,
        requested_at = clock_timestamp(),
        claim_owner = NULL,
        claim_token = NULL,
        claim_expires_at = NULL,
        version = version + 1
    WHERE rights_profile_reference = NEW.rights_profile_reference
      AND state = 'RETAINED';

    RETURN NEW;
END;
$$;

CREATE TRIGGER poc_source_rights_profile_change_queue
AFTER UPDATE ON poc_source_rights_profiles
FOR EACH ROW
EXECUTE FUNCTION poc_queue_content_on_profile_change();
