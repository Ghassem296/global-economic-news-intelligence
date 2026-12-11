"""Synthetic-fixture-only deterministic report composition proof of concept.

No network, LLM, persistence, publication, or delivery integration is provided.
The composer uses supplied completed assessments; it does not infer conclusions.
"""
from __future__ import annotations

import hashlib
import json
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


@dataclass(frozen=True, slots=True)
class EvidenceFixture:
    evidence_id: str
    source_reference: str
    origin: str
    rights_assessment_reference: str

    def __post_init__(self) -> None:
        for name in ("evidence_id", "source_reference", "origin", "rights_assessment_reference"):
            _text(getattr(self, name), name)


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
    confidence: str | None
    evidence_uses: tuple[EvidenceUse, ...]

    def __post_init__(self) -> None:
        for name in (
            "analysis_id", "event_id", "version", "content", "structured_output_json",
            "schema_version", "methodology_version",
        ):
            _text(getattr(self, name), name)
        if not isinstance(self.analysis_type, AssessmentType):
            raise TypeError("analysis_type must be an AssessmentType value.")
        if self.confidence is not None:
            _text(self.confidence, "confidence")
        if not isinstance(self.evidence_uses, tuple) or not all(
            isinstance(item, EvidenceUse) for item in self.evidence_uses
        ):
            raise TypeError("evidence_uses must be a tuple of EvidenceUse values.")
        parsed = json.loads(self.structured_output_json)
        if not isinstance(parsed, dict):
            raise ValueError("structured_output_json must encode a JSON object.")
        object.__setattr__(
            self,
            "structured_output_json",
            json.dumps(
                parsed,
                ensure_ascii=False,
                sort_keys=True,
                separators=(",", ":"),
                allow_nan=False,
            ),
        )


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
    language: str
    generation_status: str
    generated_at: datetime
    input_fingerprint: str
    template_version: str
    event_ids: tuple[str, ...]
    article_revision_ids: tuple[str, ...]
    analysis_ids: tuple[str, ...]
    evidence_ids: tuple[str, ...]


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
                "id": a.analysis_id,
                "event": a.event_id,
                "type": a.analysis_type.value,
                "version": a.version,
                "content": a.content,
                "structured": a.structured_output_json,
                "schema": a.schema_version,
                "methodology": a.methodology_version,
                "confidence": a.confidence,
                "evidence": [(u.evidence_id, u.usage_type.value) for u in a.evidence_uses],
            }
            for a in sorted(request.analyses, key=lambda item: item.analysis_id)
        ],
        "evidence": [
            (e.evidence_id, e.source_reference, e.origin, e.rights_assessment_reference)
            for e in sorted(request.evidence, key=lambda item: item.evidence_id)
        ],
    }
    encoded = json.dumps(
        payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def build_fixture_report(request: ReportRequest) -> ReportVersionFixture:
    """Compose supplied assessments without adding inference or publication behavior."""
    evidence = {item.evidence_id: item for item in request.evidence}
    if len(evidence) != len(request.evidence):
        raise ValueError("evidence IDs must be unique.")

    by_event_type: dict[tuple[str, AssessmentType], AnalysisFixture] = {}
    for analysis in request.analyses:
        if analysis.event_id not in request.event_ids:
            raise ValueError(f"analysis {analysis.analysis_id} references an out-of-scope event.")
        key = (analysis.event_id, analysis.analysis_type)
        if key in by_event_type:
            raise ValueError(f"multiple assessments supplied for {key!r}.")
        by_event_type[key] = analysis
        for use in analysis.evidence_uses:
            if use.evidence_id not in evidence:
                raise ValueError(f"analysis {analysis.analysis_id} references missing evidence.")

    missing = [
        f"{event}:{kind.value}"
        for event in request.event_ids
        for kind in AssessmentType
        if (event, kind) not in by_event_type
    ]
    if missing:
        raise ValueError("missing required assessment versions: " + ", ".join(missing))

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
    for event_id in request.event_ids:
        lines.extend(["", f"### Event {event_id}"])
        for kind in AssessmentType:
            analysis = by_event_type[(event_id, kind)]
            lines.extend([
                "", f"#### {kind.value}",
                f"Analysis: {analysis.analysis_id} (version {analysis.version})",
                f"Schema: {analysis.schema_version}; methodology: {analysis.methodology_version}",
                f"Confidence: {analysis.confidence or 'NOT_PROVIDED'}",
                "", analysis.content, "", "Structured output:",
                chr(96) * 3 + "json",
                json.dumps(json.loads(analysis.structured_output_json), ensure_ascii=False,
                           sort_keys=True, indent=2, allow_nan=False),
                chr(96) * 3, "", "Evidence links:",
            ])
            if analysis.evidence_uses:
                for use in sorted(analysis.evidence_uses,
                                  key=lambda item: (item.evidence_id, item.usage_type.value)):
                    item = evidence[use.evidence_id]
                    lines.append(
                        f"- {item.evidence_id} ({use.usage_type.value}); source reference: "
                        f"{item.source_reference}; origin: {item.origin}; rights assessment: "
                        f"{item.rights_assessment_reference}"
                    )
            else:
                lines.append("- No evidence links supplied.")

    lines.extend(["", "## Exact article revision inputs"])
    lines.extend(f"- {item}" for item in request.article_revision_ids)
    lines.extend([
        "", "## Publication boundary",
        "Fixture report only; not a publication decision, publication record, delivery request, "
        "or authorization to distribute.", "",
    ])
    return ReportVersionFixture(
        report_id=request.report_id,
        version=request.version,
        report_type=request.report_type,
        report_scope=request.report_scope,
        title=request.title,
        content="\n".join(lines),
        content_format="text/markdown",
        language=request.language,
        generation_status="GENERATED",
        generated_at=request.generated_at,
        input_fingerprint=_fingerprint(request),
        template_version=request.template_version,
        event_ids=request.event_ids,
        article_revision_ids=request.article_revision_ids,
        analysis_ids=tuple(sorted(a.analysis_id for a in request.analyses)),
        evidence_ids=tuple(sorted(evidence)),
    )
