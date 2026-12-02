-- Isolated qualification PoC only. Not a production schema.
-- Source-rights profiles are authoritative policy records. Assessment/profile
-- rows are FOR SHARE locked together with the protected ArticleRevision write.

ALTER TABLE poc_content_rights_assessments
    ADD COLUMN assessed_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp();

CREATE TABLE poc_source_rights_profiles (
    rights_profile_reference TEXT PRIMARY KEY,
    source_id TEXT NOT NULL REFERENCES sources(source_id),
    policy_version TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('ACTIVE', 'REVOKED')),
    version BIGINT NOT NULL DEFAULT 1 CHECK (version > 0),
    metadata_preservation_allowed BOOLEAN NOT NULL,
    retention_mode TEXT NOT NULL CHECK (
        retention_mode IN (
            'NO_PERSISTENT_CONTENT',
            'TEMPORARY_PROCESSING_ONLY',
            'LIMITED_RETENTION',
            'LICENSED_PERSISTENT_STORAGE',
            'UNRESTRICTED_BY_DOCUMENTED_POLICY'
        )
    ),
    maximum_retention_seconds BIGINT,
    effective_from TIMESTAMPTZ NOT NULL,
    expires_at TIMESTAMPTZ,
    CHECK (expires_at IS NULL OR expires_at > effective_from),
    CHECK (
        (retention_mode = 'LIMITED_RETENTION'
         AND maximum_retention_seconds IS NOT NULL
         AND maximum_retention_seconds > 0)
        OR
        (retention_mode <> 'LIMITED_RETENTION'
         AND maximum_retention_seconds IS NULL)
    ),
    UNIQUE (source_id, rights_profile_reference)
);

ALTER TABLE poc_content_rights_assessments
    ADD CONSTRAINT poc_content_rights_profile_fk
    FOREIGN KEY (source_id, rights_profile_reference)
    REFERENCES poc_source_rights_profiles (source_id, rights_profile_reference);

CREATE INDEX poc_source_rights_profile_source_idx
    ON poc_source_rights_profiles (source_id, status);
