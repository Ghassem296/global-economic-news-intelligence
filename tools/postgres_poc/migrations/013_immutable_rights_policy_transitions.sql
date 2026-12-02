-- Isolated qualification PoC only. Enforce append-like rights policy transitions.
-- Policy edits require a new policy_version and exactly one row-version increment.
-- Revocation is terminal; assessment identity/scope is immutable after insertion.

CREATE OR REPLACE FUNCTION poc_guard_source_rights_profile_update()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    policy_changed BOOLEAN;
BEGIN
    IF NEW.rights_profile_reference IS DISTINCT FROM OLD.rights_profile_reference
       OR NEW.source_id IS DISTINCT FROM OLD.source_id THEN
        RAISE EXCEPTION 'source-rights profile identity is immutable';
    END IF;

    IF OLD.status = 'REVOKED' THEN
        RAISE EXCEPTION 'revoked source-rights profiles are terminal';
    END IF;

    policy_changed :=
        ROW(
            NEW.policy_version,
            NEW.metadata_preservation_allowed,
            NEW.retention_mode,
            NEW.maximum_retention_seconds,
            NEW.effective_from,
            NEW.expires_at
        ) IS DISTINCT FROM ROW(
            OLD.policy_version,
            OLD.metadata_preservation_allowed,
            OLD.retention_mode,
            OLD.maximum_retention_seconds,
            OLD.effective_from,
            OLD.expires_at
        );

    IF NEW.version <> OLD.version + 1 THEN
        RAISE EXCEPTION 'source-rights profile updates must increment version exactly once';
    END IF;

    IF NEW.status = 'REVOKED' THEN
        IF policy_changed THEN
            RAISE EXCEPTION 'revocation cannot also modify source-rights policy';
        END IF;
        RETURN NEW;
    END IF;

    IF NEW.status <> 'ACTIVE' THEN
        RAISE EXCEPTION 'unsupported source-rights profile status transition';
    END IF;

    IF NOT policy_changed OR NEW.policy_version = OLD.policy_version THEN
        RAISE EXCEPTION 'source-rights policy changes require a new policy_version';
    END IF;

    RETURN NEW;
END;
$$;

CREATE TRIGGER poc_source_rights_profile_update_guard
BEFORE UPDATE ON poc_source_rights_profiles
FOR EACH ROW
EXECUTE FUNCTION poc_guard_source_rights_profile_update();


CREATE OR REPLACE FUNCTION poc_guard_content_rights_assessment_update()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    IF ROW(
        NEW.assessment_reference,
        NEW.source_id,
        NEW.content_scope_fingerprint,
        NEW.operation,
        NEW.policy_version,
        NEW.rights_profile_reference,
        NEW.assessed_at,
        NEW.effective_from,
        NEW.expires_at
    ) IS DISTINCT FROM ROW(
        OLD.assessment_reference,
        OLD.source_id,
        OLD.content_scope_fingerprint,
        OLD.operation,
        OLD.policy_version,
        OLD.rights_profile_reference,
        OLD.assessed_at,
        OLD.effective_from,
        OLD.expires_at
    ) THEN
        RAISE EXCEPTION 'content-rights assessment identity and scope are immutable';
    END IF;

    IF OLD.status <> 'ALLOWED' OR NEW.status <> 'REVOKED' THEN
        RAISE EXCEPTION 'content-rights assessments only permit ALLOWED to REVOKED';
    END IF;

    IF NEW.version <> OLD.version + 1 THEN
        RAISE EXCEPTION 'content-rights assessment revocation must increment version exactly once';
    END IF;

    RETURN NEW;
END;
$$;

CREATE TRIGGER poc_content_rights_assessment_update_guard
BEFORE UPDATE ON poc_content_rights_assessments
FOR EACH ROW
EXECUTE FUNCTION poc_guard_content_rights_assessment_update();
