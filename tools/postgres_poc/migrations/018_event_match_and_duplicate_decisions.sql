-- Isolated event-match and pairwise duplicate decision persistence for synthetic PoC data.
-- This does not implement a matching algorithm, clustering, production policy, or authorization.

ALTER TABLE decision_cases
    ADD COLUMN case_kind TEXT NOT NULL DEFAULT 'GENERIC',
    ADD COLUMN article_revision_id UUID REFERENCES article_revisions(revision_id),
    ADD COLUMN development_key TEXT,
    ADD COLUMN scope_description TEXT,
    ADD COLUMN metadata JSONB,
    ADD COLUMN current_version INTEGER NOT NULL DEFAULT 1 CHECK (current_version > 0),
    ADD COLUMN effective_decision_id UUID;

CREATE TABLE event_match_candidate_evaluations (
    candidate_evaluation_id UUID PRIMARY KEY,
    case_id UUID NOT NULL REFERENCES decision_cases(case_id),
    candidate_event_id UUID NOT NULL REFERENCES events(event_id),
    matching_method TEXT NOT NULL,
    matching_policy_version TEXT NOT NULL,
    candidate_input_fingerprint TEXT NOT NULL,
    lexical_similarity NUMERIC,
    semantic_similarity NUMERIC,
    entity_overlap_score NUMERIC,
    temporal_compatibility_score NUMERIC,
    geographic_compatibility_score NUMERIC,
    overall_score NUMERIC,
    evaluation_reason TEXT NOT NULL,
    evaluated_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    UNIQUE (candidate_evaluation_id, case_id)
);

CREATE TABLE event_match_decisions (
    decision_id UUID PRIMARY KEY REFERENCES decision_records(decision_id),
    case_id UUID NOT NULL REFERENCES decision_cases(case_id),
    decision_version INTEGER NOT NULL CHECK (decision_version > 0),
    outcome TEXT NOT NULL CHECK (
        outcome IN ('MATCH', 'NEW_EVENT_CANDIDATE', 'NO_MATCH', 'AMBIGUOUS', 'REVIEW_REQUIRED')
    ),
    selected_candidate_id UUID,
    proposed_event_reference TEXT,
    decision_method TEXT NOT NULL,
    decision_confidence NUMERIC,
    decision_rationale TEXT NOT NULL,
    matching_policy_version TEXT NOT NULL,
    supersedes_decision_id UUID REFERENCES event_match_decisions(decision_id),
    created_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    UNIQUE (case_id, decision_version),
    UNIQUE (decision_id, case_id),
    FOREIGN KEY (selected_candidate_id, case_id)
        REFERENCES event_match_candidate_evaluations(candidate_evaluation_id, case_id),
    CHECK (
        (outcome = 'MATCH' AND selected_candidate_id IS NOT NULL
            AND proposed_event_reference IS NULL)
        OR (outcome = 'NEW_EVENT_CANDIDATE' AND selected_candidate_id IS NULL
            AND proposed_event_reference IS NOT NULL)
        OR (outcome IN ('NO_MATCH', 'AMBIGUOUS', 'REVIEW_REQUIRED')
            AND selected_candidate_id IS NULL AND proposed_event_reference IS NULL)
    )
);

ALTER TABLE decision_cases
    ADD CONSTRAINT decision_cases_effective_event_match_decision_fk
    FOREIGN KEY (effective_decision_id, case_id)
    REFERENCES event_match_decisions(decision_id, case_id)
    DEFERRABLE INITIALLY DEFERRED;

ALTER TABLE article_event_links
    ADD COLUMN case_id UUID REFERENCES decision_cases(case_id),
    ADD COLUMN article_revision_id UUID REFERENCES article_revisions(revision_id),
    ADD COLUMN relationship_type TEXT,
    ADD COLUMN association_confidence NUMERIC,
    ADD COLUMN case_version INTEGER;

CREATE TABLE article_event_link_deactivations (
    link_id UUID PRIMARY KEY REFERENCES article_event_links(link_id),
    case_id UUID NOT NULL REFERENCES decision_cases(case_id),
    successor_decision_id UUID NOT NULL REFERENCES event_match_decisions(decision_id),
    case_version INTEGER NOT NULL CHECK (case_version > 0),
    deactivated_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp()
);

CREATE TABLE duplicate_candidates (
    candidate_id UUID PRIMARY KEY,
    article_id_a UUID NOT NULL,
    article_revision_id_a UUID NOT NULL,
    article_id_b UUID NOT NULL,
    article_revision_id_b UUID NOT NULL,
    similarity_score NUMERIC,
    matching_method TEXT NOT NULL,
    matching_policy_version TEXT NOT NULL,
    input_fingerprint TEXT NOT NULL,
    evaluated_at TIMESTAMPTZ NOT NULL,
    actor_reference TEXT NOT NULL,
    authorization_reference TEXT NOT NULL,
    metadata JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    FOREIGN KEY (article_id_a, article_revision_id_a)
        REFERENCES article_revisions(article_id, revision_id),
    FOREIGN KEY (article_id_b, article_revision_id_b)
        REFERENCES article_revisions(article_id, revision_id),
    CHECK (article_revision_id_a <> article_revision_id_b)
);

CREATE TABLE duplicate_candidate_states (
    candidate_id UUID PRIMARY KEY REFERENCES duplicate_candidates(candidate_id),
    decision_version INTEGER NOT NULL DEFAULT 0 CHECK (decision_version >= 0),
    current_decision_id UUID
);

CREATE TABLE duplicate_decisions (
    decision_id UUID PRIMARY KEY,
    candidate_id UUID NOT NULL REFERENCES duplicate_candidates(candidate_id),
    decision_version INTEGER NOT NULL CHECK (decision_version > 0),
    outcome TEXT NOT NULL CHECK (
        outcome IN ('CONFIRMED_DUPLICATE', 'NOT_DUPLICATE', 'REVIEW_REQUIRED')
    ),
    decision_reason TEXT NOT NULL,
    decision_method TEXT NOT NULL,
    decision_policy_version TEXT NOT NULL,
    decision_confidence NUMERIC,
    actor_reference TEXT NOT NULL,
    authorization_reference TEXT NOT NULL,
    decided_at TIMESTAMPTZ NOT NULL,
    supersedes_decision_id UUID REFERENCES duplicate_decisions(decision_id),
    metadata JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    UNIQUE (candidate_id, decision_version),
    UNIQUE (candidate_id, decision_id)
);

ALTER TABLE duplicate_candidate_states
    ADD CONSTRAINT duplicate_candidate_state_current_decision_fk
    FOREIGN KEY (candidate_id, current_decision_id)
    REFERENCES duplicate_decisions(candidate_id, decision_id)
    DEFERRABLE INITIALLY DEFERRED;

CREATE TRIGGER event_match_candidate_evaluations_append_only
    BEFORE UPDATE OR DELETE ON event_match_candidate_evaluations
    FOR EACH ROW EXECUTE FUNCTION reject_immutable_aggregate_mutation();

CREATE TRIGGER event_match_decisions_append_only
    BEFORE UPDATE OR DELETE ON event_match_decisions
    FOR EACH ROW EXECUTE FUNCTION reject_immutable_aggregate_mutation();

CREATE TRIGGER article_event_links_append_only
    BEFORE UPDATE OR DELETE ON article_event_links
    FOR EACH ROW EXECUTE FUNCTION reject_immutable_aggregate_mutation();

CREATE TRIGGER article_event_link_deactivations_append_only
    BEFORE UPDATE OR DELETE ON article_event_link_deactivations
    FOR EACH ROW EXECUTE FUNCTION reject_immutable_aggregate_mutation();

CREATE TRIGGER duplicate_candidates_append_only
    BEFORE UPDATE OR DELETE ON duplicate_candidates
    FOR EACH ROW EXECUTE FUNCTION reject_immutable_aggregate_mutation();

CREATE TRIGGER duplicate_decisions_append_only
    BEFORE UPDATE OR DELETE ON duplicate_decisions
    FOR EACH ROW EXECUTE FUNCTION reject_immutable_aggregate_mutation();
