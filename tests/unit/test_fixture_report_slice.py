"""Tests for the isolated synthetic report-composition proof of concept."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime

import pytest

from tools.fixture_report_slice import (
    AnalysisFixture,
    AssessmentType,
    EvidenceFixture,
    EvidenceUsage,
    EvidenceUse,
    ReportRequest,
    build_fixture_report,
)


def _request() -> ReportRequest:
    evidence = (
        EvidenceFixture(
            evidence_id="evidence-1",
            source_reference="synthetic://fixture/source-1",
            origin="SYNTHETIC_FIXTURE",
            rights_assessment_reference="fixture-rights:allow-test-only",
        ),
    )
    analyses = tuple(
        AnalysisFixture(
            analysis_id=f"analysis-{kind.value.lower()}",
            event_id="event-1",
            analysis_type=kind,
            version="1",
            content=f"Supplied fixture assessment for {kind.value}.",
            structured_output_json='{"uncertainty":"explicitly_not_established"}',
            schema_version="fixture-schema-1",
            methodology_version="fixture-method-1",
            confidence=None,
            evidence_uses=(
                EvidenceUse("evidence-1", EvidenceUsage.PRIMARY_SUPPORT),
            ),
        )
        for kind in AssessmentType
    )
    return ReportRequest(
        report_id="report-1",
        version="1",
        report_type="INITIAL_EVENT_REPORT",
        report_scope="event:event-1",
        title="Synthetic economic event report",
        language="en",
        template_version="fixture-template-1",
        generated_at=datetime(2026, 12, 11, 12, 0, tzinfo=UTC),
        event_ids=("event-1",),
        article_revision_ids=("article-revision-1",),
        analyses=analyses,
        evidence=evidence,
    )


def test_builds_report_with_separate_assessments_and_provenance() -> None:
    report = build_fixture_report(_request())

    assert report.generation_status == "GENERATED"
    assert report.content_format == "text/markdown"
    assert len(report.input_fingerprint) == 64
    assert "IMPORTANCE_ASSESSMENT" in report.content
    assert "ECONOMIC_RELEVANCE_ASSESSMENT" in report.content
    assert "ECONOMIC_IMPACT_ASSESSMENT" in report.content
    assert "synthetic://fixture/source-1" in report.content
    assert "fixture-rights:allow-test-only" in report.content
    assert "article-revision-1" in report.content
    assert "not a publication decision" in report.content


def test_rejects_missing_assessment_dimension() -> None:
    request = _request()
    incomplete = replace(request, analyses=request.analyses[:-1])

    with pytest.raises(ValueError, match="missing required assessment"):
        build_fixture_report(incomplete)


def test_rejects_unresolved_evidence_reference() -> None:
    request = _request()
    first = request.analyses[0]
    broken = replace(
        first,
        evidence_uses=(EvidenceUse("missing-evidence", EvidenceUsage.CONTEXT),),
    )
    updated = (broken, *request.analyses[1:])

    with pytest.raises(ValueError, match="missing evidence"):
        build_fixture_report(replace(request, analyses=updated))


def test_fingerprint_is_stable_and_tracks_template_version() -> None:
    request = _request()
    first = build_fixture_report(request)
    repeated = build_fixture_report(request)
    changed_template = build_fixture_report(
        replace(request, template_version="fixture-template-2")
    )

    assert first.input_fingerprint == repeated.input_fingerprint
    assert first.input_fingerprint != changed_template.input_fingerprint


def test_rejects_naive_generation_timestamp() -> None:
    with pytest.raises(ValueError, match="timezone-aware"):
        replace(_request(), generated_at=datetime(2026, 12, 11, 12, 0))
