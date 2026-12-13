-- Isolated PoC schema for fixture-only Evidence, Analysis, and Report aggregates.
-- This migration is not a production schema or production migration selection.

CREATE TABLE evidence_records (
    evidence_id TEXT PRIMARY KEY,
    origin_type TEXT NOT NULL,
    source_reference TEXT NOT NULL,
    evidence_text TEXT NOT NULL,
    rights_assessment_references JSONB NOT NULL,
    observed_at TIMESTAMPTZ NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp()
);

ALTER TABLE evidence_locations
    ADD CONSTRAINT evidence_locations_evidence_fk
    FOREIGN KEY (evidence_id) REFERENCES evidence_records(evidence_id);

ALTER TABLE analyses
    ADD COLUMN event_id UUID REFERENCES events(event_id),
    ADD COLUMN analysis_type TEXT,
    ADD COLUMN version TEXT,
    ADD COLUMN content TEXT,
    ADD COLUMN structured_output JSONB,
    ADD COLUMN schema_version TEXT,
    ADD COLUMN methodology_version TEXT,
    ADD COLUMN confidence NUMERIC,
    ADD COLUMN input_fingerprint TEXT,
    ADD COLUMN created_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp();

ALTER TABLE analysis_inputs
    ADD COLUMN input_type TEXT,
    ADD COLUMN input_reference TEXT,
    ADD COLUMN input_version TEXT;

ALTER TABLE analysis_evidence_links
    ADD COLUMN usage_type TEXT NOT NULL DEFAULT 'CONTEXT';

ALTER TABLE reports
    ADD COLUMN version TEXT,
    ADD COLUMN report_type TEXT,
    ADD COLUMN report_scope TEXT,
    ADD COLUMN title TEXT,
    ADD COLUMN content TEXT,
    ADD COLUMN content_format TEXT,
    ADD COLUMN language TEXT,
    ADD COLUMN template_version TEXT,
    ADD COLUMN input_fingerprint TEXT,
    ADD COLUMN content_manifest JSONB,
    ADD COLUMN generation_status TEXT,
    ADD COLUMN generated_at TIMESTAMPTZ;

CREATE TABLE report_event_links (
    report_id UUID NOT NULL REFERENCES reports(report_id),
    event_id UUID NOT NULL REFERENCES events(event_id),
    relationship_type TEXT NOT NULL,
    PRIMARY KEY (report_id, event_id, relationship_type)
);

CREATE TABLE report_article_links (
    report_id UUID NOT NULL REFERENCES reports(report_id),
    article_revision_id UUID NOT NULL REFERENCES article_revisions(revision_id),
    reference_type TEXT NOT NULL,
    PRIMARY KEY (report_id, article_revision_id, reference_type)
);

CREATE TABLE report_analysis_links (
    report_id UUID NOT NULL REFERENCES reports(report_id),
    analysis_id UUID NOT NULL REFERENCES analyses(analysis_id),
    section_reference TEXT NOT NULL,
    PRIMARY KEY (report_id, analysis_id, section_reference)
);

CREATE TABLE report_evidence_links (
    report_id UUID NOT NULL REFERENCES reports(report_id),
    evidence_id TEXT NOT NULL REFERENCES evidence_records(evidence_id),
    section_reference TEXT NOT NULL,
    usage_type TEXT NOT NULL,
    PRIMARY KEY (report_id, evidence_id, section_reference, usage_type)
);
