"""Tests for immutable, versioned synthetic append contracts."""
from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime

import pytest
from fixture_report_ports import (
    AnalysisAppendDTO,
    EvidenceAppendDTO,
    ReportAppendDTO,
)
from fixture_report_slice import (
    AnalysisFixture,
    AssessmentType,
    EvidenceFixture,
    EvidenceUsage,
    EvidenceUse,
    ReportRequest,
    build_fixture_report,
)


def _fixtures():
    evidence = EvidenceFixture(
        evidence_id="fixture-evidence-contract",
        source_reference="synthetic://fixture/contracts",
        origin="SYNTHETIC_FIXTURE",
        rights_assessment_reference="fixture-rights:test-only",
    )
    analysis = AnalysisFixture(
        analysis_id="fixture-analysis-contract",
        event_id="fixture-event-contract",
        analysis_type=AssessmentType.IMPORTANCE,
        version="fixture-analysis-v1",
        content="Synthetic supplied assessment.",
        structured_output_json='{"fixture_only":true}',
        schema_version="fixture-analysis-schema-v1",
        methodology_version="fixture-methodology-v1",
        confidence=None,
        evidence_uses=(EvidenceUse(evidence.evidence_id, EvidenceUsage.CONTEXT),),
        article_revision_ids=("fixture-revision-contract",),
    )
    request = ReportRequest(
        report_id="fixture-report-contract",
        version="fixture-report-v1",
        report_type="SYNTHETIC_EVENT_REPORT",
        report_scope="event:fixture-event-contract",
        title="Synthetic contract report",
        language="en",
        template_version="fixture-template-v1",
        generated_at=datetime(2026, 12, 13, tzinfo=UTC),
        event_ids=("fixture-event-contract",),
        article_revision_ids=("fixture-revision-contract",),
        analyses=(analysis,),
        evidence=(evidence,),
    )
    return evidence, analysis, build_fixture_report(request)


def test_append_dto_fingerprints_are_stable_and_payload_sensitive() -> None:
    evidence, analysis, report = _fixtures()
    first = EvidenceAppendDTO(evidence)
    assert first.fingerprint == EvidenceAppendDTO(evidence).fingerprint
    assert first.fingerprint != EvidenceAppendDTO(
        replace(evidence, source_reference="synthetic://fixture/contracts-variant")
    ).fingerprint

    analysis_dto = AnalysisAppendDTO(analysis)
    assert analysis_dto.fingerprint == AnalysisAppendDTO(analysis).fingerprint
    assert analysis_dto.fingerprint != AnalysisAppendDTO(
        replace(analysis, content="Changed synthetic content.")
    ).fingerprint

    report_dto = ReportAppendDTO(report)
    assert report_dto.fingerprint == ReportAppendDTO(report).fingerprint
    assert len(report_dto.fingerprint) == 64


@pytest.mark.parametrize(
    ("dto_type", "value", "schema"),
    [
        (EvidenceAppendDTO, _fixtures()[0], "fixture-evidence-append-v0"),
        (AnalysisAppendDTO, _fixtures()[1], "fixture-analysis-append-v0"),
        (ReportAppendDTO, _fixtures()[2], "fixture-report-append-v0"),
    ],
)
def test_append_dto_rejects_unknown_schema_versions(dto_type, value, schema) -> None:
    with pytest.raises(ValueError, match="unsupported"):
        dto_type(value, schema_version=schema)
