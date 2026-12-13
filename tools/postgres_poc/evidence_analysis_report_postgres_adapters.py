"""PoC-only PostgreSQL aggregate adapters for synthetic Evidence/Analysis/Report data.

These adapters are isolated under tools/postgres_poc. They do not select a
production schema, close the production DTO catalogue, or authorize source
content retention, analysis, publication, or delivery.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Protocol
from uuid import UUID, uuid4

from psycopg.types.json import Jsonb

from global_economic_news_intelligence.domain.contracts import (
    Page,
    PageRequest,
    UnitOfWork,
)

from postgres_poc_uow import PostgreSQLUnitOfWork, PostgreSQLUnitOfWorkFactory


def _connection(uow: UnitOfWork) -> Any:
    if not isinstance(uow, PostgreSQLUnitOfWork):
        raise TypeError("PoC aggregate repositories require PostgreSQLUnitOfWork.")
    return uow.connection


def _read[T](
    factory: PostgreSQLUnitOfWorkFactory,
    action: Callable[[UnitOfWork], T],
) -> T:
    uow = factory.begin()
    try:
        result = action(uow)
    except BaseException:
        uow.rollback()
        raise
    uow.rollback()
    return result


def _limit(query: PageRequest) -> int:
    if query.cursor is not None:
        raise ValueError("Cursor paging is not implemented by this fixture-only PoC.")
    return min(query.limit, 100)


@dataclass(frozen=True, slots=True)
class EvidenceAppendFixture:
    evidence_id: str
    origin_type: str
    source_reference: str
    evidence_text: str
    rights_assessment_references: tuple[str, ...]
    observed_at: datetime
    location_uri: str


@dataclass(frozen=True, slots=True)
class EvidenceLocationFixture:
    location_id: str
    uri: str


@dataclass(frozen=True, slots=True)
class EvidenceRecordFixture:
    evidence_id: str
    origin_type: str
    source_reference: str
    evidence_text: str
    rights_assessment_references: tuple[str, ...]
    observed_at: datetime
    locations: tuple[EvidenceLocationFixture, ...]


@dataclass(frozen=True, slots=True)
class AnalysisRecordFixture:
    analysis_id: str
    event_id: str
    analysis_type: str
    version: str
    content: str
    structured_output: dict[str, object]
    schema_version: str
    methodology_version: str
    confidence: float | None
    input_fingerprint: str
    article_revision_ids: tuple[str, ...]
    evidence_ids: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class ReportRecordFixture:
    report_id: str
    version: str
    report_type: str
    report_scope: str
    title: str
    content: str
    content_format: str
    language: str
    template_version: str
    input_fingerprint: str
    generation_status: str
    generated_at: datetime
    event_ids: tuple[str, ...]
    article_revision_ids: tuple[str, ...]
    analysis_ids: tuple[str, ...]
    evidence_ids: tuple[str, ...]


class AnalysisPayload(Protocol):
    analysis_id: str
    event_id: str
    analysis_type: Any
    version: str
    content: str
    structured_output_json: str
    schema_version: str
    methodology_version: str
    confidence: float | None
    evidence_uses: tuple[Any, ...]
    article_revision_ids: tuple[str, ...]


class ReportPayload(Protocol):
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


class PostgreSQLEvidenceRepository:
    """Fixture-only Evidence aggregate adapter; locations share the parent UoW."""

    def __init__(self, factory: PostgreSQLUnitOfWorkFactory) -> None:
        self._factory = factory

    def append_evidence(
        self,
        evidence: EvidenceAppendFixture,
        uow: UnitOfWork,
    ) -> EvidenceRecordFixture:
        connection = _connection(uow)
        if not evidence.rights_assessment_references:
            raise ValueError("Synthetic Evidence requires explicit fixture rights provenance.")
        connection.execute(
            """
            INSERT INTO evidence_records
                (evidence_id, origin_type, source_reference, evidence_text,
                 rights_assessment_references, observed_at)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (
                evidence.evidence_id,
                evidence.origin_type,
                evidence.source_reference,
                evidence.evidence_text,
                Jsonb(list(evidence.rights_assessment_references)),
                evidence.observed_at,
            ),
        )
        location_id = uuid4()
        connection.execute(
            """
            INSERT INTO evidence_locations (location_id, evidence_id, uri)
            VALUES (%s, %s, %s)
            """,
            (location_id, evidence.evidence_id, evidence.location_uri),
        )
        return EvidenceRecordFixture(
            evidence_id=evidence.evidence_id,
            origin_type=evidence.origin_type,
            source_reference=evidence.source_reference,
            evidence_text=evidence.evidence_text,
            rights_assessment_references=evidence.rights_assessment_references,
            observed_at=evidence.observed_at,
            locations=(EvidenceLocationFixture(str(location_id), evidence.location_uri),),
        )

    def get_by_id(self, evidence_id: str) -> EvidenceRecordFixture | None:
        return _read(self._factory, lambda uow: self.get_by_id_in_uow(evidence_id, uow))

    def get_by_id_in_uow(
        self,
        evidence_id: str,
        uow: UnitOfWork,
    ) -> EvidenceRecordFixture | None:
        connection = _connection(uow)
        row = connection.execute(
            """
            SELECT evidence_id, origin_type, source_reference, evidence_text,
                   rights_assessment_references, observed_at
            FROM evidence_records WHERE evidence_id = %s
            """,
            (evidence_id,),
        ).fetchone()
        if row is None:
            return None
        locations = connection.execute(
            """
            SELECT location_id, uri FROM evidence_locations
            WHERE evidence_id = %s ORDER BY location_id
            """,
            (evidence_id,),
        ).fetchall()
        return EvidenceRecordFixture(
            evidence_id=row[0],
            origin_type=row[1],
            source_reference=row[2],
            evidence_text=row[3],
            rights_assessment_references=tuple(row[4]),
            observed_at=row[5],
            locations=tuple(
                EvidenceLocationFixture(str(item[0]), item[1]) for item in locations
            ),
        )

    def list_for_subject(
        self,
        subject: str,
        query: PageRequest,
    ) -> Page[EvidenceRecordFixture]:
        def read(uow: UnitOfWork) -> Page[EvidenceRecordFixture]:
            connection = _connection(uow)
            rows = connection.execute(
                """
                SELECT evidence_id FROM evidence_records
                WHERE evidence_id = %s
                ORDER BY evidence_id LIMIT %s
                """,
                (subject, _limit(query)),
            ).fetchall()
            items = tuple(
                item
                for row in rows
                if (item := self.get_by_id_in_uow(row[0], uow)) is not None
            )
            return Page(items=items)

        return _read(self._factory, read)


class PostgreSQLAnalysisRepository:
    """Fixture-only Analysis aggregate adapter with exact Article/Evidence inputs."""

    def __init__(self, factory: PostgreSQLUnitOfWorkFactory) -> None:
        self._factory = factory

    @staticmethod
    def _fingerprint(command: AnalysisPayload) -> str:
        manifest = {
            "analysis_id": command.analysis_id,
            "event_id": command.event_id,
            "analysis_type": command.analysis_type.value,
            "version": command.version,
            "content": command.content,
            "structured_output": json.loads(command.structured_output_json),
            "schema_version": command.schema_version,
            "methodology_version": command.methodology_version,
            "article_revision_ids": command.article_revision_ids,
            "evidence_uses": [
                (item.evidence_id, item.usage_type.value) for item in command.evidence_uses
            ],
        }
        encoded = json.dumps(
            manifest,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        ).encode("utf-8")
        return hashlib.sha256(encoded).hexdigest()

    def append_analysis(
        self,
        command: AnalysisPayload,
        uow: UnitOfWork,
    ) -> AnalysisRecordFixture:
        connection = _connection(uow)
        structured = json.loads(command.structured_output_json)
        if not isinstance(structured, dict):
            raise ValueError("Synthetic Analysis structured output must be a JSON object.")
        fingerprint = self._fingerprint(command)
        connection.execute(
            """
            INSERT INTO analyses
                (analysis_id, event_id, analysis_type, version, content,
                 structured_output, schema_version, methodology_version,
                 confidence, input_fingerprint)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                UUID(command.analysis_id),
                UUID(command.event_id),
                command.analysis_type.value,
                command.version,
                command.content,
                Jsonb(structured),
                command.schema_version,
                command.methodology_version,
                command.confidence,
                fingerprint,
            ),
        )
        evidence_ids: set[str] = set()
        for revision_id in command.article_revision_ids:
            connection.execute(
                """
                INSERT INTO analysis_inputs
                    (analysis_id, input_id, input_type, input_reference, input_version)
                VALUES (%s, %s, 'ARTICLE_REVISION', %s, NULL)
                """,
                (UUID(command.analysis_id), uuid4(), revision_id),
            )
        for use in command.evidence_uses:
            locations = connection.execute(
                """
                SELECT location_id FROM evidence_locations
                WHERE evidence_id = %s ORDER BY location_id
                """,
                (use.evidence_id,),
            ).fetchall()
            if not locations:
                raise ValueError(f"Analysis references missing Evidence {use.evidence_id}.")
            evidence_ids.add(use.evidence_id)
            input_id = uuid4()
            connection.execute(
                """
                INSERT INTO analysis_inputs
                    (analysis_id, input_id, input_type, input_reference, input_version)
                VALUES (%s, %s, 'EVIDENCE', %s, NULL)
                """,
                (UUID(command.analysis_id), input_id, use.evidence_id),
            )
            for (location_id,) in locations:
                connection.execute(
                    """
                    INSERT INTO analysis_evidence_links
                        (analysis_id, input_id, evidence_location_id, usage_type)
                    VALUES (%s, %s, %s, %s)
                    """,
                    (
                        UUID(command.analysis_id),
                        input_id,
                        location_id,
                        use.usage_type.value,
                    ),
                )
        return AnalysisRecordFixture(
            analysis_id=command.analysis_id,
            event_id=command.event_id,
            analysis_type=command.analysis_type.value,
            version=command.version,
            content=command.content,
            structured_output=structured,
            schema_version=command.schema_version,
            methodology_version=command.methodology_version,
            confidence=command.confidence,
            input_fingerprint=fingerprint,
            article_revision_ids=command.article_revision_ids,
            evidence_ids=tuple(sorted(evidence_ids)),
        )

    def get_by_id(self, analysis_id: str) -> AnalysisRecordFixture | None:
        return _read(self._factory, lambda uow: self.get_by_id_in_uow(analysis_id, uow))

    def get_by_id_in_uow(
        self,
        analysis_id: str,
        uow: UnitOfWork,
    ) -> AnalysisRecordFixture | None:
        connection = _connection(uow)
        row = connection.execute(
            """
            SELECT analysis_id, event_id, analysis_type, version, content,
                   structured_output, schema_version, methodology_version,
                   confidence, input_fingerprint
            FROM analyses WHERE analysis_id = %s
            """,
            (UUID(analysis_id),),
        ).fetchone()
        if row is None:
            return None
        inputs = connection.execute(
            """
            SELECT input_type, input_reference FROM analysis_inputs
            WHERE analysis_id = %s ORDER BY input_type, input_reference
            """,
            (UUID(analysis_id),),
        ).fetchall()
        article_revisions = tuple(
            item[1] for item in inputs if item[0] == "ARTICLE_REVISION"
        )
        evidence_ids = tuple(
            sorted({item[1] for item in inputs if item[0] == "EVIDENCE"})
        )
        return AnalysisRecordFixture(
            analysis_id=str(row[0]),
            event_id=str(row[1]),
            analysis_type=row[2],
            version=row[3],
            content=row[4],
            structured_output=row[5],
            schema_version=row[6],
            methodology_version=row[7],
            confidence=float(row[8]) if row[8] is not None else None,
            input_fingerprint=row[9],
            article_revision_ids=article_revisions,
            evidence_ids=evidence_ids,
        )

    def list_for_event(
        self,
        event_id: str,
        analysis_type: Any,
        query: PageRequest,
    ) -> Page[AnalysisRecordFixture]:
        type_value = analysis_type.value if hasattr(analysis_type, "value") else str(analysis_type)

        def read(uow: UnitOfWork) -> Page[AnalysisRecordFixture]:
            connection = _connection(uow)
            rows = connection.execute(
                """
                SELECT analysis_id FROM analyses
                WHERE event_id = %s AND analysis_type = %s
                ORDER BY created_at, analysis_id LIMIT %s
                """,
                (UUID(event_id), type_value, _limit(query)),
            ).fetchall()
            items = tuple(
                item
                for row in rows
                if (item := self.get_by_id_in_uow(str(row[0]), uow)) is not None
            )
            return Page(items=items)

        return _read(self._factory, read)


class PostgreSQLReportRepository:
    """Fixture-only immutable Report-version adapter with provenance child rows."""

    def __init__(self, factory: PostgreSQLUnitOfWorkFactory) -> None:
        self._factory = factory

    def append_report_version(
        self,
        command: ReportPayload,
        uow: UnitOfWork,
    ) -> ReportRecordFixture:
        connection = _connection(uow)
        manifest = json.loads(command.content_manifest_json)
        if not isinstance(manifest, dict):
            raise ValueError("Synthetic Report manifest must be a JSON object.")
        connection.execute(
            """
            INSERT INTO reports
                (report_id, version, report_type, report_scope, title, content,
                 content_format, language, template_version, input_fingerprint,
                 content_manifest, generation_status, generated_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                UUID(command.report_id),
                command.version,
                command.report_type,
                command.report_scope,
                command.title,
                command.content,
                command.content_format,
                command.language,
                command.template_version,
                command.input_fingerprint,
                Jsonb(manifest),
                command.generation_status,
                command.generated_at,
            ),
        )
        for event_id in command.event_ids:
            connection.execute(
                """
                INSERT INTO report_event_links (report_id, event_id, relationship_type)
                VALUES (%s, %s, 'SUBJECT')
                """,
                (UUID(command.report_id), UUID(event_id)),
            )
        for revision_id in command.article_revision_ids:
            connection.execute(
                """
                INSERT INTO report_article_links
                    (report_id, article_revision_id, reference_type)
                VALUES (%s, %s, 'INPUT')
                """,
                (UUID(command.report_id), UUID(revision_id)),
            )
        for item in manifest["report_analysis_links"]:
            connection.execute(
                """
                INSERT INTO report_analysis_links
                    (report_id, analysis_id, section_reference)
                VALUES (%s, %s, %s)
                """,
                (
                    UUID(command.report_id),
                    UUID(item["analysis_id"]),
                    item["section_reference"],
                ),
            )
        for item in manifest["report_evidence_links"]:
            connection.execute(
                """
                INSERT INTO report_evidence_links
                    (report_id, evidence_id, section_reference, usage_type)
                VALUES (%s, %s, %s, %s)
                """,
                (
                    UUID(command.report_id),
                    item["evidence_id"],
                    item["section_reference"],
                    item["usage_type"],
                ),
            )
        location_rows = connection.execute(
            """
            SELECT DISTINCT location_id FROM evidence_locations
            WHERE evidence_id = ANY(%s)
            ORDER BY location_id
            """,
            (list(command.evidence_ids),),
        ).fetchall()
        for (location_id,) in location_rows:
            connection.execute(
                """
                INSERT INTO report_provenance_links (report_id, evidence_location_id)
                VALUES (%s, %s)
                """,
                (UUID(command.report_id), location_id),
            )
        return ReportRecordFixture(
            report_id=command.report_id,
            version=command.version,
            report_type=command.report_type,
            report_scope=command.report_scope,
            title=command.title,
            content=command.content,
            content_format=command.content_format,
            language=command.language,
            template_version=command.template_version,
            input_fingerprint=command.input_fingerprint,
            generation_status=command.generation_status,
            generated_at=command.generated_at,
            event_ids=command.event_ids,
            article_revision_ids=command.article_revision_ids,
            analysis_ids=command.analysis_ids,
            evidence_ids=command.evidence_ids,
        )

    def get_by_id(self, report_id: str) -> ReportRecordFixture | None:
        return _read(self._factory, lambda uow: self.get_by_id_in_uow(report_id, uow))

    def get_by_id_in_uow(
        self,
        report_id: str,
        uow: UnitOfWork,
    ) -> ReportRecordFixture | None:
        connection = _connection(uow)
        row = connection.execute(
            """
            SELECT report_id, version, report_type, report_scope, title, content,
                   content_format, language, template_version, input_fingerprint,
                   generation_status, generated_at
            FROM reports WHERE report_id = %s
            """,
            (UUID(report_id),),
        ).fetchone()
        if row is None:
            return None

        def values(table: str, column: str) -> tuple[str, ...]:
            rows = connection.execute(
                f"SELECT {column} FROM {table} WHERE report_id = %s ORDER BY {column}",
                (UUID(report_id),),
            ).fetchall()
            return tuple(str(item[0]) for item in rows)

        return ReportRecordFixture(
            report_id=str(row[0]),
            version=row[1],
            report_type=row[2],
            report_scope=row[3],
            title=row[4],
            content=row[5],
            content_format=row[6],
            language=row[7],
            template_version=row[8],
            input_fingerprint=row[9],
            generation_status=row[10],
            generated_at=row[11],
            event_ids=values("report_event_links", "event_id"),
            article_revision_ids=values("report_article_links", "article_revision_id"),
            analysis_ids=values("report_analysis_links", "analysis_id"),
            evidence_ids=tuple(
                sorted(set(values("report_evidence_links", "evidence_id")))
            ),
        )

    def get_latest_for_subject(self, subject: str) -> ReportRecordFixture | None:
        def read(uow: UnitOfWork) -> ReportRecordFixture | None:
            connection = _connection(uow)
            row = connection.execute(
                """
                SELECT report_id FROM reports
                WHERE report_scope = %s
                ORDER BY generated_at DESC, report_id DESC LIMIT 1
                """,
                (subject,),
            ).fetchone()
            return self.get_by_id_in_uow(str(row[0]), uow) if row is not None else None

        return _read(self._factory, read)
