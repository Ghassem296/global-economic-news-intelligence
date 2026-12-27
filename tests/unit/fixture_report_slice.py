"""Synthetic-fixture-only deterministic report composition proof of concept.

No network, LLM, persistence, publication, or delivery integration is provided.
The composer uses supplied completed assessments; it does not infer conclusions.
"""
from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum


class AssessmentType(StrEnum):
    IMPORTANCE = "IMPORTANCE_ASSESSMENT"
    ECONOMIC_RELEVANCE = "ECONOMIC_RELEVANCE_ASSESSMENT"
    ECONOMIC_IMPACT = "ECONOMIC_IMPACT_ASSESSMENT"


class EvidenceUsage(StrEnum):
    PRIMARY_SUPPORT = "PRIMARY_SUPPORT"
    CONTRADICTING_EVIDENCE = "CONTRADICTING_EVIDENCE"
    CONTEXT = "CONTEXT"
    BACKGROUND = "BACKGROUND"


def _text(value: str, field: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string.")


def _unique(values: tuple[str, ...], field: str) -> None:
    if not isinstance(values, tuple):
        raise TypeError(f"{field} must be a tuple.")
    for value in values:
        _text(value, field)
    if len(values) != len(set(values)):
        raise ValueError(f"{field} must not contain duplicates.")


def _canonical_json(value: object) -> str:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    )


@dataclass(frozen=True, slots=True)
class EvidenceFixture:
    evidence_id: str
    source_reference: str
    origin: str
    rights_assessment_reference: str

    def __post_init__(self) -> None:
        for name in ("evidence_id", "source_reference", "origin", "rights_assessment_reference"):
            _text(getattr(self, name), name)
        if not self.source_reference.startswith("synthetic://fixture/"):
            raise ValueError(
                "source_reference must use the synthetic://fixture/ namespace."
            )
        if self.origin != "SYNTHETIC_FIXTURE":
            raise ValueError("origin must be SYNTHETIC_FIXTURE.")
        if not self.rights_assessment_reference.startswith("fixture-rights:"):
            raise ValueError(
                "rights_assessment_reference must use the fixture-rights: namespace."
            )


@dataclass(frozen=True, slots=True)
class EvidenceUse:
    evidence_id: str
    usage_type: EvidenceUsage

    def __post_init__(self) -> None:
        _text(self.evidence_id, "evidence_id")
        if not isinstance(self.usage_type, EvidenceUsage):
            raise TypeError("usage_type must be an EvidenceUsage value.")


@dataclass(frozen=True, slots=True)
class AnalysisFixture:
    analysis_id: str
    event_id: str
    analysis_type: AssessmentType
    version: str
    content: str
    structured_output_json: str
    schema_version: str
    methodology_version: str
    confidence: float | None
    evidence_uses: tuple[EvidenceUse, ...]
    article_revision_ids: tuple[str, ...]

    def __post_init__(self) -> None:
        for name in (
            "analysis_id", "event_id", "version", "content", "structured_output_json",
            "schema_version", "methodology_version",
        ):
            _text(getattr(self, name), name)
        if not isinstance(self.analysis_type, AssessmentType):
            raise TypeError("analysis_type must be an AssessmentType value.")
        if self.confidence is not None and (
            isinstance(self.confidence, bool)
            or not isinstance(self.confidence, (int, float))
            or not math.isfinite(self.confidence)
        ):
            raise ValueError("confidence must be a finite number or None.")
        if not isinstance(self.evidence_uses, tuple) or not all(
            isinstance(item, EvidenceUse) for item in self.evidence_uses
        ):
            raise TypeError("evidence_uses must be a tuple of EvidenceUse values.")
        _unique(self.article_revision_ids, "analysis article_revision_ids")
        evidence_keys = tuple(
            (item.evidence_id, item.usage_type) for item in self.evidence_uses
        )
        if len(evidence_keys) != len(set(evidence_keys)):
            raise ValueError("evidence_uses must not contain duplicate evidence/usage pairs.")
        parsed = json.loads(self.structured_output_json)
        if not isinstance(parsed, dict):
            raise ValueError("structured_output_json must encode a JSON object.")
        object.__setattr__(self, "structured_output_json", _canonical_json(parsed))


@dataclass(frozen=True, slots=True)
class ReportRequest:
    report_id: str
    version: str
    report_type: str
    report_scope: str
    title: str
    language: str
    template_version: str
    generated_at: datetime
    event_ids: tuple[str, ...]
    article_revision_ids: tuple[str, ...]
    analyses: tuple[AnalysisFixture, ...]
    evidence: tuple[EvidenceFixture, ...]

    def __post_init__(self) -> None:
        for name in (
            "report_id", "version", "report_type", "report_scope", "title", "language",
            "template_version",
        ):
            _text(getattr(self, name), name)
        if not isinstance(self.generated_at, datetime) or self.generated_at.utcoffset() is None:
            raise ValueError("generated_at must be timezone-aware.")
        _unique(self.event_ids, "event_ids")
        _unique(self.article_revision_ids, "article_revision_ids")
        if not self.event_ids:
            raise ValueError("at least one event_id is required.")
        if not isinstance(self.analyses, tuple) or not all(
            isinstance(item, AnalysisFixture) for item in self.analyses
        ):
            raise TypeError("analyses must be a tuple of AnalysisFixture values.")
        if not self.analyses:
            raise ValueError("at least one completed analysis is required.")
        if not isinstance(self.evidence, tuple) or not all(
            isinstance(item, EvidenceFixture) for item in self.evidence
        ):
            raise TypeError("evidence must be a tuple of EvidenceFixture values.")


@dataclass(frozen=True, slots=True)
class ReportVersionFixture:
    report_id: str
    version: str
    report_type: str
    report_scope: str
    title: str
    content: str
    content_format: str
    content_manifest_json: str
    language: str
    generation_status: str
    generated_at: datetime
    input_fingerprint: str
    template_version: str
    event_ids: tuple[str, ...]
    article_revision_ids: tuple[str, ...]
    analysis_ids: tuple[str, ...]
    evidence_ids: tuple[str, ...]


def _section_reference(analysis_id: str) -> str:
    digest = hashlib.sha256(analysis_id.encode("utf-8")).hexdigest()[:20]
    return f"analysis-{digest}"


def _fingerprint(request: ReportRequest) -> str:
    payload = {
        "report_type": request.report_type,
        "report_scope": request.report_scope,
        "title": request.title,
        "language": request.language,
        "template_version": request.template_version,
        "event_ids": request.event_ids,
        "article_revision_ids": request.article_revision_ids,
        "analyses": [
            {
                "id": item.analysis_id,
                "event": item.event_id,
                "type": item.analysis_type.value,
                "version": item.version,
                "content": item.content,
                "structured": item.structured_output_json,
                "schema": item.schema_version,
                "methodology": item.methodology_version,
                "confidence": item.confidence,
                "article_revisions": item.article_revision_ids,
                "evidence": [
                    (use.evidence_id, use.usage_type.value) for use in item.evidence_uses
                ],
            }
            for item in sorted(request.analyses, key=lambda value: value.analysis_id)
        ],
        "evidence": [
            (item.evidence_id, item.source_reference, item.origin, item.rights_assessment_reference)
            for item in sorted(request.evidence, key=lambda value: value.evidence_id)
        ],
    }
    encoded = _canonical_json(payload).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def build_fixture_report(request: ReportRequest) -> ReportVersionFixture:
    """Compose supplied assessments with exact, section-level provenance links.

    Assessment types are not collapsed or artificially required in fixed combinations.
    Every section references one exact supplied Analysis version. This is a fixture
    composer, not a policy engine, production report generator, or publication workflow.
    """
    evidence = {item.evidence_id: item for item in request.evidence}
    if len(evidence) != len(request.evidence):
        raise ValueError("evidence IDs must be unique.")
    analysis_ids = [item.analysis_id for item in request.analyses]
    if len(analysis_ids) != len(set(analysis_ids)):
        raise ValueError("analysis IDs must be unique within the report input.")

    sections: list[dict[str, object]] = []
    evidence_links: list[dict[str, str]] = []
    used_evidence_ids: set[str] = set()
    analysis_links: list[dict[str, str]] = []
    for analysis in sorted(request.analyses, key=lambda value: value.analysis_id):
        if analysis.event_id not in request.event_ids:
            raise ValueError(f"analysis {analysis.analysis_id} references an out-of-scope event.")
        missing_revisions = set(analysis.article_revision_ids) - set(request.article_revision_ids)
        if missing_revisions:
            raise ValueError(
                f"analysis {analysis.analysis_id} references article revisions outside "
                f"the report manifest: {', '.join(sorted(missing_revisions))}."
            )
        section_ref = _section_reference(analysis.analysis_id)
        section_evidence: list[str] = []
        for use in sorted(
            analysis.evidence_uses,
            key=lambda value: (value.evidence_id, value.usage_type.value),
        ):
            if use.evidence_id not in evidence:
                raise ValueError(
                    f"analysis {analysis.analysis_id} references missing evidence "
                    f"{use.evidence_id}."
                )
            section_evidence.append(use.evidence_id)
            used_evidence_ids.add(use.evidence_id)
            evidence_links.append(
                {
                    "evidence_id": use.evidence_id,
                    "section_reference": section_ref,
                    "usage_type": use.usage_type.value,
                }
            )
        sections.append(
            {
                "section_reference": section_ref,
                "heading": f"{analysis.analysis_type.value} — {analysis.event_id}",
                "event_id": analysis.event_id,
                "blocks": [
                    {
                        "block_type": "ANALYTICAL_INTERPRETATION",
                        "content": analysis.content,
                        "article_revision_references": list(analysis.article_revision_ids),
                        "evidence_references": section_evidence,
                        "analysis_references": [analysis.analysis_id],
                    }
                ],
                "analysis_reference": {
                    "analysis_id": analysis.analysis_id,
                    "version": analysis.version,
                    "analysis_type": analysis.analysis_type.value,
                    "schema_version": analysis.schema_version,
                    "methodology_version": analysis.methodology_version,
                    "confidence": analysis.confidence,
                    "structured_output": json.loads(analysis.structured_output_json),
                },
            }
        )
        analysis_links.append(
            {"analysis_id": analysis.analysis_id, "section_reference": section_ref}
        )

    unlinked_evidence = set(evidence) - used_evidence_ids
    if unlinked_evidence:
        raise ValueError(
            "report evidence must be linked to an analysis section: "
            + ", ".join(sorted(unlinked_evidence))
        )

    manifest = {
        "schema_version": "fixture-report-content-v2",
        "report": {
            "report_id": request.report_id,
            "version": request.version,
            "report_type": request.report_type,
            "report_scope": request.report_scope,
            "title": request.title,
            "language": request.language,
            "template_version": request.template_version,
            "generated_at": request.generated_at.isoformat(),
        },
        "sections": sections,
        "report_event_links": [
            {"event_id": event_id, "relationship_type": "SUBJECT"}
            for event_id in request.event_ids
        ],
        "report_article_links": [
            {"article_revision_id": revision_id, "reference_type": "INPUT"}
            for revision_id in request.article_revision_ids
        ],
        "report_analysis_links": analysis_links,
        "report_evidence_links": sorted(
            evidence_links,
            key=lambda item: (
                item["evidence_id"], item["section_reference"], item["usage_type"]
            ),
        ),
        "evidence_provenance": [
            {
                "evidence_id": item.evidence_id,
                "source_reference": item.source_reference,
                "origin": item.origin,
                "rights_assessment_reference": item.rights_assessment_reference,
            }
            for item in sorted(evidence.values(), key=lambda value: value.evidence_id)
        ],
        "publication_boundary": (
            "Fixture report only; not a publication decision, publication record, "
            "delivery request, or authorization to distribute."
        ),
    }
    manifest_json = json.dumps(
        manifest, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False
    )
    lines = [
        f"# {request.title}", "",
        f"- Report ID: {request.report_id}",
        f"- Version: {request.version}",
        f"- Type: {request.report_type}",
        f"- Scope: {request.report_scope}",
        f"- Language: {request.language}",
        f"- Template version: {request.template_version}",
        f"- Generated at: {request.generated_at.isoformat()}",
        "", "## Event assessments",
    ]
    for section in sections:
        analysis_ref = section["analysis_reference"]
        assert isinstance(analysis_ref, dict)
        block = section["blocks"][0]
        assert isinstance(block, dict)
        lines.extend([
            "", f"### {section['heading']}",
            f"Analysis: {analysis_ref['analysis_id']} (version {analysis_ref['version']})",
            f"Schema: {analysis_ref['schema_version']}; "
            f"methodology: {analysis_ref['methodology_version']}",
            f"Confidence: {(
                'NOT_PROVIDED'
                if analysis_ref['confidence'] is None
                else analysis_ref['confidence']
            )}",
            "", str(block["content"]), "", "Evidence links:",
        ])
        if block["evidence_references"]:
            for evidence_id in block["evidence_references"]:
                item = evidence[evidence_id]
                usage = next(
                    link["usage_type"]
                    for link in evidence_links
                    if link["evidence_id"] == evidence_id
                    and link["section_reference"] == section["section_reference"]
                )
                lines.append(
                    f"- {item.evidence_id} ({usage}); source reference: "
                    f"{item.source_reference}; origin: {item.origin}; "
                    f"rights assessment: {item.rights_assessment_reference}"
                )
        else:
            lines.append("- No evidence links supplied.")
        lines.extend(["", "Structured output:", chr(96) * 3 + "json"])
        lines.append(json.dumps(analysis_ref["structured_output"], ensure_ascii=False, indent=2))
        lines.append(chr(96) * 3)
    lines.extend(["", "## Exact article revision inputs"])
    lines.extend(f"- {item}" for item in request.article_revision_ids)
    lines.extend(["", "## Publication boundary", manifest["publication_boundary"], ""])

    return ReportVersionFixture(
        report_id=request.report_id,
        version=request.version,
        report_type=request.report_type,
        report_scope=request.report_scope,
        title=request.title,
        content="\n".join(lines),
        content_format="text/markdown",
        content_manifest_json=manifest_json,
        language=request.language,
        generation_status="GENERATED",
        generated_at=request.generated_at,
        input_fingerprint=_fingerprint(request),
        template_version=request.template_version,
        event_ids=request.event_ids,
        article_revision_ids=request.article_revision_ids,
        analysis_ids=tuple(sorted(analysis_ids)),
        evidence_ids=tuple(sorted(evidence)),
    )
