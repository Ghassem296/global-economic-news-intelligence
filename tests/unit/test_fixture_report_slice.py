"""Tests for the isolated synthetic report-composition proof of concept."""

from __future__ import annotations

import json
from dataclasses import replace
from datetime import UTC, datetime

import pytest
from fixture_report_slice import (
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
            evidence_uses=(EvidenceUse("evidence-1", EvidenceUsage.PRIMARY_SUPPORT),),
            article_revision_ids=("article-revision-1",),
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


def test_builds_structured_report_with_exact_provenance_links() -> None:
    report = build_fixture_report(_request())
    manifest = json.loads(report.content_manifest_json)

    assert report.generation_status == "GENERATED"
    assert report.content_format == "text/markdown"
    assert len(report.input_fingerprint) == 64
    assert len(manifest["sections"]) == 3
    assert {section["analysis_reference"]["analysis_type"] for section in manifest["sections"]} == {
        "IMPORTANCE_ASSESSMENT",
        "ECONOMIC_RELEVANCE_ASSESSMENT",
        "ECONOMIC_IMPACT_ASSESSMENT",
    }
    assert all(
        block["block_type"] == "ANALYTICAL_INTERPRETATION"
        for section in manifest["sections"]
        for block in section["blocks"]
    )
    assert len(manifest["report_analysis_links"]) == 3
    assert len(manifest["report_evidence_links"]) == 3
    assert manifest["report_article_links"] == [
        {"article_revision_id": "article-revision-1", "reference_type": "INPUT"}
    ]
    assert "synthetic://fixture/source-1" in report.content
    assert "fixture-rights:allow-test-only" in report.content
    assert "not a publication decision" in report.content


def test_does_not_require_all_assessment_types_or_merge_them() -> None:
    request = _request()
    only_impact = tuple(
        item for item in request.analyses if item.analysis_type is AssessmentType.ECONOMIC_IMPACT
    )
    report = build_fixture_report(replace(request, analyses=only_impact))
    manifest = json.loads(report.content_manifest_json)

    assert len(manifest["sections"]) == 1
    assert manifest["sections"][0]["analysis_reference"]["analysis_type"] == (
        "ECONOMIC_IMPACT_ASSESSMENT"
    )


def test_rejects_unresolved_evidence_reference() -> None:
    request = _request()
    broken = replace(
        request.analyses[0],
        evidence_uses=(EvidenceUse("missing-evidence", EvidenceUsage.CONTEXT),),
    )

    with pytest.raises(ValueError, match="missing evidence"):
        build_fixture_report(replace(request, analyses=(broken, *request.analyses[1:])))


def test_rejects_article_revision_outside_report_provenance_manifest() -> None:
    request = _request()
    broken = replace(
        request.analyses[0],
        article_revision_ids=("unlisted-revision",),
    )

    with pytest.raises(ValueError, match="outside the report manifest"):
        build_fixture_report(replace(request, analyses=(broken, *request.analyses[1:])))


def test_rejects_analysis_outside_report_event_scope() -> None:
    request = _request()
    broken = replace(request.analyses[0], event_id="event-outside-scope")

    with pytest.raises(ValueError, match="out-of-scope event"):
        build_fixture_report(replace(request, analyses=(broken, *request.analyses[1:])))


def test_rejects_duplicate_analysis_and_evidence_ids() -> None:
    request = _request()
    duplicated = replace(request, analyses=(request.analyses[0], request.analyses[0]))

    with pytest.raises(ValueError, match="analysis IDs must be unique"):
        build_fixture_report(duplicated)

    duplicate_evidence = replace(request, evidence=(request.evidence[0], request.evidence[0]))
    with pytest.raises(ValueError, match="evidence IDs must be unique"):
        build_fixture_report(duplicate_evidence)


def test_fingerprint_is_stable_and_tracks_template_and_lineage() -> None:
    request = _request()
    first = build_fixture_report(request)
    repeated = build_fixture_report(request)
    changed_template = build_fixture_report(
        replace(request, template_version="fixture-template-2")
    )
    changed_analyses = tuple(
        replace(item, article_revision_ids=("article-revision-2",))
        for item in request.analyses
    )
    changed_revision = build_fixture_report(
        replace(
            request,
            article_revision_ids=("article-revision-2",),
            analyses=changed_analyses,
        )
    )

    assert first.input_fingerprint == repeated.input_fingerprint
    assert first.input_fingerprint != changed_template.input_fingerprint
    assert first.input_fingerprint != changed_revision.input_fingerprint


def test_rejects_naive_generation_timestamp_and_empty_analyses() -> None:
    with pytest.raises(ValueError, match="timezone-aware"):
        replace(_request(), generated_at=datetime(2026, 12, 11, 12, 0))
    with pytest.raises(ValueError, match="at least one completed analysis"):
        replace(_request(), analyses=())


def test_rejects_unlinked_evidence_and_duplicate_evidence_usage() -> None:
    request = _request()
    unlinked = EvidenceFixture(
        evidence_id="evidence-unused",
        source_reference="synthetic://fixture/unused",
        origin="SYNTHETIC_FIXTURE",
        rights_assessment_reference="fixture-rights:allow-test-only",
    )
    with pytest.raises(ValueError, match="must be linked to an analysis section"):
        build_fixture_report(replace(request, evidence=(*request.evidence, unlinked)))

    first = request.analyses[0]
    with pytest.raises(ValueError, match="duplicate evidence/usage pairs"):
        replace(
            first,
            evidence_uses=(
                EvidenceUse("evidence-1", EvidenceUsage.PRIMARY_SUPPORT),
                EvidenceUse("evidence-1", EvidenceUsage.PRIMARY_SUPPORT),
            ),
        )


def test_confidence_accepts_finite_numeric_values_without_calibration_assumptions() -> None:
    request = _request()
    updated = replace(request.analyses[0], confidence=0.73)
    assert updated.confidence == 0.73

    with pytest.raises(ValueError, match="finite number or None"):
        replace(request.analyses[0], confidence=float("nan"))
    with pytest.raises(ValueError, match="finite number or None"):
        replace(request.analyses[0], confidence=True)



@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("source_reference", "https://publisher.example/article", "synthetic://fixture/"),
        ("origin", "PUBLISHER_WEB", "SYNTHETIC_FIXTURE"),
        ("rights_assessment_reference", "rights-assessment:real", "fixture-rights:"),
    ],
)
def test_evidence_fixture_rejects_non_synthetic_provenance(
    field: str, value: str, message: str
) -> None:
    evidence = _request().evidence[0]
    with pytest.raises(ValueError, match=message):
        replace(evidence, **{field: value})



def test_report_preserves_zero_confidence_distinct_from_missing() -> None:
    request = _request()
    analysis = replace(request.analyses[0], confidence=0.0)
    report = build_fixture_report(replace(request, analyses=(analysis,)))
    missing_report = build_fixture_report(
        replace(request, analyses=(replace(analysis, confidence=None),))
    )

    assert "Confidence: 0.0" in report.content
    assert "Confidence: NOT_PROVIDED" in missing_report.content
    assert report.input_fingerprint != missing_report.input_fingerprint
