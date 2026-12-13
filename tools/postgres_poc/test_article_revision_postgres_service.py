from __future__ import annotations

import hashlib
import json
import os
import sys
import unittest
import uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from threading import Event, Lock
from time import monotonic, sleep
from typing import Any

import psycopg
from article_revision_postgres_adapters import (
    PostgreSQLArticleRepository,
    PostgreSQLArticleRevisionRepository,
    PostgreSQLAuthorizationVerifier,
    PostgreSQLIdempotencyRepository,
    UUIDArticleIdGenerator,
)
from content_rights_postgres_adapter import PostgreSQLContentRightsVerifier
from event_match_duplicate_postgres_adapters import (
    PostgreSQLDuplicateRepository,
    PostgreSQLEventMatchRepository,
)
from evidence_analysis_report_postgres_adapters import (
    EvidenceAppendFixture,
    PostgreSQLAnalysisRepository,
    PostgreSQLEvidenceRepository,
    PostgreSQLReportRepository,
)
from operation_idempotency_postgres_adapter import PostgreSQLOperationIdempotencyRepository
from postgres_poc_uow import PostgreSQLUnitOfWorkFactory
from psycopg import sql

# Reuse the synthetic report composer only inside this isolated PoC test process.
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tests" / "unit"))
from fixture_report_slice import (  # noqa: E402
    AnalysisFixture,
    AssessmentType,
    EvidenceFixture,
    EvidenceUsage,
    EvidenceUse,
    ReportRequest,
    build_fixture_report,
)
from retained_content_lifecycle_postgres_adapter import (
    PostgreSQLRetainedContentLifecycleRepository,
)

from global_economic_news_intelligence.application.article_revision_commands import (
    PersistArticleRevisionCommand,
    PersistArticleRevisionResult,
)
from global_economic_news_intelligence.application.article_revision_service import (
    ArticleRevisionService,
)
from global_economic_news_intelligence.application.decision_services import (
    DuplicateDecisionService,
    EventMatchDecisionService,
)
from global_economic_news_intelligence.domain.article_revision_contracts import (
    ContentAvailability,
    PersistArticleRevision,
    SourceArticleIdentity,
)
from global_economic_news_intelligence.domain.contracts import (
    CommandMetadata,
    PageRequest,
    UnitOfWork,
)
from global_economic_news_intelligence.domain.duplicate_contracts import (
    AppendDuplicateCandidate,
    AppendDuplicateDecision,
    DuplicateDecisionOutcome,
)
from global_economic_news_intelligence.domain.event_match_contracts import (
    ActivateArticleEventLink,
    AppendEventMatchDecision,
    CreateEventMatchCase,
    DeactivateArticleEventLink,
    EvaluateEventMatchCandidate,
)
from global_economic_news_intelligence.domain.workflows.lifecycle import EventMatchOutcome
from global_economic_news_intelligence.exceptions import ErrorCode, GeniError

DATABASE_URL = os.environ.get("GENI_POC_DATABASE_URL", "")
POSTGRES_CONTAINER_ID = os.environ.get("GENI_POC_POSTGRES_CONTAINER_ID", "")
MIGRATIONS = Path(__file__).parent / "migrations"
MIGRATION_NAMES = tuple(
    f"{number:03d}_{name}.sql"
    for number, name in (
        (1, "initial"),
        (2, "article_last_seen"),
        (3, "backup_payload"),
        (4, "domain_integrity"),
        (5, "deferred_article_revision_owner_fk"),
        (6, "atomic_idempotency_claims"),
        (7, "external_outcome_reconciliation"),
        (8, "automatic_external_outcome_transitions"),
        (9, "transaction_bound_authorization_and_rights"),
        (10, "article_revision_service_payload"),
        (11, "idempotency_result_payload"),
        (12, "source_rights_profiles"),
        (13, "immutable_rights_policy_transitions"),
        (14, "retained_content_deletion_lifecycle"),
        (15, "shared_content_object_deletion"),
        (16, "evidence_analysis_report_aggregates"),
        (17, "append_only_intelligence_aggregates"),
        (18, "event_match_and_duplicate_decisions"),
    )
)

NOW = datetime(2026, 11, 27, 12, 0, tzinfo=UTC)


class FixedClock:
    def now(self) -> datetime:
        return NOW


class AllowAuthorization:
    def __init__(self) -> None:
        self.calls: list[UnitOfWork | None] = []

    def is_authorized(
        self,
        metadata: CommandMetadata,
        *,
        action: str,
        resource_reference: str,
        uow: UnitOfWork | None = None,
    ) -> bool:
        self.calls.append(uow)
        return True


class AllowContentRights:
    def __init__(self) -> None:
        self.metadata_calls: list[UnitOfWork | None] = []
        self.storage_calls: list[UnitOfWork | None] = []

    def permits_metadata_retention(
        self,
        revision: PersistArticleRevision,
        *,
        at: datetime,
        uow: UnitOfWork | None = None,
    ) -> bool:
        self.metadata_calls.append(uow)
        return True

    def permits_persistent_storage(
        self,
        revision: PersistArticleRevision,
        *,
        at: datetime,
        uow: UnitOfWork | None = None,
    ) -> bool:
        self.storage_calls.append(uow)
        return True


def make_revision(title: str = "Central bank holds rates") -> PersistArticleRevision:
    return PersistArticleRevision(
        source_id="source-test",
        source_article_identity=SourceArticleIdentity(
            "publisher:article-123",
            "identity-v1",
            "https://example.test/articles/123",
        ),
        original_url="https://example.test/articles/123",
        external_id="article-123",
        normalized_title=title,
        content_availability=ContentAvailability.METADATA_ONLY,
        content_reference=None,
        content_hash=None,
        content_normalization_version=None,
        summary="Synthetic policy summary",
        author="Test Author",
        language="en",
        published_at=None,
        observed_at=NOW,
        change_reason="INITIAL_COLLECTION",
        rights_assessment_references=("metadata-rights-1",),
        metadata={"publisher": "Example Test", "tags": ["policy", "rates"]},
    )


def make_metadata(
    *,
    key: str = "request-1",
    expected_version: str | None = None,
    actor_reference: str = "service:test-collector",
    authorization_reference: str = "test-grant",
) -> CommandMetadata:
    return CommandMetadata(
        command_id=f"command-{key}",
        schema_version="1",
        actor_reference=actor_reference,
        authorization_reference=authorization_reference,
        correlation_id=f"correlation-{key}",
        idempotency_scope="article.revision.persist",
        idempotency_key=key,
        expected_aggregate_version=expected_version,
    )


@unittest.skipUnless(
    DATABASE_URL and POSTGRES_CONTAINER_ID,
    "PostgreSQL PoC database/container environment is not configured",
)
class ArticleRevisionPostgreSQLServiceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.schema = f"article_revision_{uuid.uuid4().hex}"
        self.admin: psycopg.Connection[Any] | None = psycopg.connect(DATABASE_URL)
        migration_connection: psycopg.Connection[Any] | None = None
        try:
            self.admin.execute(
                sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(self.schema))
            )
            self.admin.commit()
            migration_connection = psycopg.connect(DATABASE_URL)
            migration_connection.execute(
                sql.SQL("SET search_path TO {}").format(sql.Identifier(self.schema))
            )
            migration_connection.commit()
            for migration_name in MIGRATION_NAMES:
                migration_sql = (MIGRATIONS / migration_name).read_text(
                    encoding="utf-8"
                )
                with migration_connection.transaction():
                    migration_connection.execute(migration_sql, prepare=False)
            migration_connection.execute(
                "INSERT INTO sources (source_id) VALUES ('source-test')"
            )
            migration_connection.commit()
            self.factory = PostgreSQLUnitOfWorkFactory(
                database_url=DATABASE_URL,
                schema=self.schema,
            )
            self.articles = PostgreSQLArticleRepository()
            self.revisions = PostgreSQLArticleRevisionRepository(self.factory)
            self.idempotency = PostgreSQLIdempotencyRepository()
            self.authorization = AllowAuthorization()
            self.rights = AllowContentRights()
            self.service = ArticleRevisionService(
                articles=self.articles,
                revisions=self.revisions,
                idempotency=self.idempotency,
                unit_of_work_factory=self.factory,
                authorization=self.authorization,
                content_rights=self.rights,
                article_ids=UUIDArticleIdGenerator(),
                clock=FixedClock(),
            )
        except BaseException:
            if migration_connection is not None:
                migration_connection.close()
            if self.admin is not None:
                self.admin.execute(
                    sql.SQL("DROP SCHEMA IF EXISTS {} CASCADE").format(
                        sql.Identifier(self.schema)
                    )
                )
                self.admin.commit()
                self.admin.close()
                self.admin = None
            raise
        finally:
            if migration_connection is not None and not migration_connection.closed:
                migration_connection.close()

    def tearDown(self) -> None:
        if self.admin is None:
            return
        self.admin.execute(
            sql.SQL("DROP SCHEMA IF EXISTS {} CASCADE").format(
                sql.Identifier(self.schema)
            )
        )
        self.admin.commit()
        self.admin.close()

    def _counts(self) -> tuple[int, int, int]:
        row = self.admin.execute(
            sql.SQL(
                """
                SELECT
                    (SELECT count(*) FROM {}.articles),
                    (SELECT count(*) FROM {}.article_revisions),
                    (SELECT count(*) FROM {}.idempotency_records)
                """
            ).format(
                sql.Identifier(self.schema),
                sql.Identifier(self.schema),
                sql.Identifier(self.schema),
            )
        ).fetchone()
        return row

    def test_new_article_revision_and_idempotent_replay_use_postgres(self) -> None:
        command = PersistArticleRevisionCommand(make_metadata(), make_revision())

        first = self.service.execute(command)
        replay = self.service.execute(command)

        self.assertIsInstance(first, PersistArticleRevisionResult)
        self.assertTrue(first.created)
        self.assertEqual(replay, first)
        self.assertEqual(self._counts(), (1, 1, 1))
        self.assertEqual(first.article_version, "article-version-1")
        self.assertEqual(len(self.authorization.calls), 4)
        self.assertTrue(all(item is None for item in self.authorization.calls[::2]))
        self.assertTrue(all(item is not None for item in self.authorization.calls[1::2]))
        self.assertEqual(len(self.rights.metadata_calls), 4)
        self.assertEqual(self.rights.metadata_calls[0], None)
        self.assertIsNotNone(self.rights.metadata_calls[1])
        self.assertEqual(self.rights.metadata_calls[2], None)
        self.assertIsNotNone(self.rights.metadata_calls[3])

        revision = self.revisions.get_by_id(first.revision_id)
        self.assertIsNotNone(revision)
        self.assertEqual(revision.payload, make_revision())

    def test_postgres_article_revision_composes_and_persists_synthetic_report(self) -> None:
        persisted = self.service.execute(
            PersistArticleRevisionCommand(
                make_metadata(key="postgres-report-slice"),
                make_revision("Synthetic central-bank policy announcement"),
            )
        )
        event_id = str(uuid.uuid4())
        event_uow = self.factory.begin()
        try:
            event_uow.connection.execute(
                "INSERT INTO events (event_id) VALUES (%s)",
                (uuid.UUID(event_id),),
            )
            event_uow.commit()
        except BaseException:
            event_uow.rollback()
            raise

        evidence_input = EvidenceAppendFixture(
            evidence_id="fixture-evidence-postgres-1",
            origin_type="SYNTHETIC_FIXTURE",
            source_reference="synthetic://fixture/postgres-report-slice",
            evidence_text="Synthetic evidence fixture; no real source content.",
            rights_assessment_references=("fixture-rights:allow-test-only",),
            observed_at=NOW,
            location_uri="synthetic://fixture/postgres-report-slice/location-1",
        )
        evidence_fixture = EvidenceFixture(
            evidence_id=evidence_input.evidence_id,
            source_reference=evidence_input.source_reference,
            origin=evidence_input.origin_type,
            rights_assessment_reference=evidence_input.rights_assessment_references[0],
        )
        evidence_repository = PostgreSQLEvidenceRepository(self.factory)
        analysis_repository = PostgreSQLAnalysisRepository(self.factory)
        report_repository = PostgreSQLReportRepository(self.factory)

        evidence_uow = self.factory.begin()
        try:
            stored_evidence = evidence_repository.append_evidence(evidence_input, evidence_uow)
            evidence_uow.commit()
        except BaseException:
            evidence_uow.rollback()
            raise

        analyses = tuple(
            AnalysisFixture(
                analysis_id=str(uuid.uuid4()),
                event_id=event_id,
                analysis_type=kind,
                version="fixture-analysis-version-1",
                content=(
                    f"Supplied synthetic assessment for {kind.value}; "
                    "no real-world conclusion is asserted."
                ),
                structured_output_json=json.dumps(
                    {
                        "fixture_only": True,
                        "uncertainty": "not_established",
                        "assessment_type": kind.value,
                    },
                    sort_keys=True,
                ),
                schema_version="fixture-analysis-schema-v1",
                methodology_version="fixture-methodology-v1",
                confidence=None,
                evidence_uses=(
                    EvidenceUse(
                        evidence_input.evidence_id,
                        EvidenceUsage.CONTEXT,
                    ),
                ),
                article_revision_ids=(persisted.revision_id,),
            )
            for kind in AssessmentType
        )
        analysis_uow = self.factory.begin()
        try:
            stored_analyses = tuple(
                analysis_repository.append_analysis(item, analysis_uow)
                for item in analyses
            )
            analysis_uow.commit()
        except BaseException:
            analysis_uow.rollback()
            raise

        report = build_fixture_report(
            ReportRequest(
                report_id=str(uuid.uuid4()),
                version="fixture-report-version-1",
                report_type="SYNTHETIC_EVENT_REPORT",
                report_scope=f"event:{event_id}",
                title="Synthetic PostgreSQL-backed event report",
                language="en",
                template_version="fixture-report-template-v1",
                generated_at=NOW,
                event_ids=(event_id,),
                article_revision_ids=(persisted.revision_id,),
                analyses=analyses,
                evidence=(evidence_fixture,),
            )
        )
        manifest = json.loads(report.content_manifest_json)
        report_uow = self.factory.begin()
        try:
            stored_report = report_repository.append_report_version(report, report_uow)
            report_uow.commit()
        except BaseException:
            report_uow.rollback()
            raise

        self.assertTrue(persisted.created)
        self.assertEqual(self._counts(), (1, 1, 1))
        self.assertEqual(stored_evidence.evidence_id, evidence_input.evidence_id)
        self.assertEqual(len(stored_evidence.locations), 1)
        self.assertEqual(
            evidence_repository.get_by_id(evidence_input.evidence_id),
            stored_evidence,
        )
        self.assertEqual(len(stored_analyses), len(AssessmentType))
        for stored in stored_analyses:
            reloaded = analysis_repository.get_by_id(stored.analysis_id)
            self.assertEqual(reloaded, stored)
            self.assertEqual(stored.article_revision_ids, (persisted.revision_id,))
            self.assertEqual(stored.evidence_ids, (evidence_input.evidence_id,))
        self.assertEqual(
            analysis_repository.list_for_event(
                event_id,
                analyses[0].analysis_type,
                PageRequest(limit=10),
            ).items,
            (stored_analyses[0],),
        )
        self.assertEqual(
            evidence_repository.list_for_subject(
                evidence_input.evidence_id,
                PageRequest(limit=10),
            ).items,
            (stored_evidence,),
        )

        reloaded_report = report_repository.get_by_id(report.report_id)
        latest_report = report_repository.get_latest_for_subject(report.report_scope)
        self.assertEqual(reloaded_report, stored_report)
        self.assertEqual(latest_report, stored_report)
        self.assertEqual(stored_report.article_revision_ids, (persisted.revision_id,))
        self.assertEqual(stored_report.event_ids, (event_id,))
        self.assertEqual(
            set(stored_report.analysis_ids),
            {item.analysis_id for item in analyses},
        )
        self.assertEqual(stored_report.evidence_ids, (evidence_input.evidence_id,))
        self.assertEqual(
            manifest["report_article_links"],
            [
                {
                    "article_revision_id": persisted.revision_id,
                    "reference_type": "INPUT",
                }
            ],
        )
        self.assertEqual(len(manifest["report_analysis_links"]), len(AssessmentType))
        self.assertEqual(len(manifest["report_evidence_links"]), len(AssessmentType))
        self.assertTrue(
            all(
                persisted.revision_id in block["article_revision_references"]
                for section in manifest["sections"]
                for block in section["blocks"]
            )
        )
        self.assertTrue(manifest["publication_boundary"].startswith("Fixture report only;"))

        immutable_mutations = (
            (
                "UPDATE evidence_records SET evidence_text = %s WHERE evidence_id = %s",
                ("tampered fixture evidence", evidence_input.evidence_id),
            ),
            (
                "UPDATE analyses SET content = %s WHERE analysis_id = %s",
                ("tampered fixture analysis", stored_analyses[0].analysis_id),
            ),
            (
                "UPDATE reports SET title = %s WHERE report_id = %s",
                ("tampered fixture report", report.report_id),
            ),
            (
                "DELETE FROM reports WHERE report_id = %s",
                (report.report_id,),
            ),
        )
        for statement, parameters in immutable_mutations:
            immutable_uow = self.factory.begin()
            try:
                with self.assertRaises(psycopg.errors.ObjectNotInPrerequisiteState):
                    immutable_uow.connection.execute(statement, parameters)
            finally:
                immutable_uow.rollback()
        self.assertEqual(evidence_repository.get_by_id(evidence_input.evidence_id), stored_evidence)
        self.assertEqual(analysis_repository.get_by_id(stored_analyses[0].analysis_id), stored_analyses[0])
        self.assertEqual(report_repository.get_by_id(report.report_id), stored_report)

        bad_analysis = replace(
            analyses[0],
            analysis_id=str(uuid.uuid4()),
            evidence_uses=(EvidenceUse("fixture-evidence-missing", EvidenceUsage.CONTEXT),),
        )
        bad_analysis_uow = self.factory.begin()
        try:
            with self.assertRaises(ValueError):
                analysis_repository.append_analysis(bad_analysis, bad_analysis_uow)
        finally:
            bad_analysis_uow.rollback()
        self.assertIsNone(analysis_repository.get_by_id(bad_analysis.analysis_id))

        bad_manifest = json.loads(report.content_manifest_json)
        bad_manifest["report_analysis_links"][0]["analysis_id"] = str(uuid.uuid4())
        bad_report = replace(
            report,
            report_id=str(uuid.uuid4()),
            content_manifest_json=json.dumps(bad_manifest, sort_keys=True),
        )
        bad_report_uow = self.factory.begin()
        try:
            with self.assertRaises(psycopg.errors.ForeignKeyViolation):
                report_repository.append_report_version(bad_report, bad_report_uow)
        finally:
            bad_report_uow.rollback()
        self.assertIsNone(report_repository.get_by_id(bad_report.report_id))

        counts_uow = self.factory.begin()
        try:
            counts = counts_uow.connection.execute(
                """
                SELECT
                    (SELECT count(*) FROM evidence_records),
                    (SELECT count(*) FROM evidence_locations),
                    (SELECT count(*) FROM analyses),
                    (SELECT count(*) FROM analysis_inputs),
                    (SELECT count(*) FROM analysis_evidence_links),
                    (SELECT count(*) FROM reports),
                    (SELECT count(*) FROM report_event_links),
                    (SELECT count(*) FROM report_article_links),
                    (SELECT count(*) FROM report_analysis_links),
                    (SELECT count(*) FROM report_evidence_links),
                    (SELECT count(*) FROM report_provenance_links)
                """
            ).fetchone()
            counts_uow.rollback()
        except BaseException:
            counts_uow.rollback()
            raise
        self.assertEqual(counts, (1, 1, 3, 6, 3, 1, 1, 1, 3, 3, 1))

    def test_event_match_and_duplicate_writes_rollback_on_constraint_failure(self) -> None:
        article_a = self.service.execute(
            PersistArticleRevisionCommand(
                make_metadata(key="atomic-decision-article-a"),
                make_revision("Synthetic article A for decision rollback"),
            )
        )
        article_b = self.service.execute(
            PersistArticleRevisionCommand(
                make_metadata(key="atomic-decision-article-b"),
                replace(
                    make_revision("Synthetic article B for decision rollback"),
                    source_article_identity=SourceArticleIdentity(
                        "publisher:article-124",
                        "identity-v1",
                        "https://example.test/articles/124",
                    ),
                    original_url="https://example.test/articles/124",
                    external_id="article-124",
                ),
            )
        )
        event_id = str(uuid.uuid4())
        event_uow = self.factory.begin()
        try:
            event_uow.connection.execute(
                "INSERT INTO events (event_id) VALUES (%s)",
                (uuid.UUID(event_id),),
            )
            event_uow.commit()
        except BaseException:
            event_uow.rollback()
            raise

        event_repository = PostgreSQLEventMatchRepository()
        match_uow = self.factory.begin()
        try:
            case_id = event_repository.create_case(
                CreateEventMatchCase(
                    article_revision_id=article_a.revision_id,
                    development_key="synthetic-atomic-decision-case",
                    scope_description="Synthetic decision rollback fixture",
                    metadata={"fixture_only": True},
                ),
                match_uow,
            )
            event_repository.evaluate_candidate(
                EvaluateEventMatchCandidate(
                    case_id=case_id,
                    candidate_event_id=event_id,
                    matching_method="fixture-policy",
                    matching_policy_version="fixture-match-v1",
                    candidate_input_fingerprint="d" * 64,
                    lexical_similarity=Decimal("0.80"),
                    semantic_similarity=Decimal("0.75"),
                    entity_overlap_score=Decimal("0.70"),
                    temporal_compatibility_score=Decimal("0.90"),
                    geographic_compatibility_score=None,
                    overall_score=Decimal("0.79"),
                    evaluation_reason="Synthetic candidate evaluation.",
                ),
                match_uow,
            )
            with self.assertRaises(psycopg.errors.ForeignKeyViolation):
                event_repository.append_decision(
                    AppendEventMatchDecision(
                        case_id=case_id,
                        outcome=EventMatchOutcome.MATCH,
                        selected_candidate_id=str(uuid.uuid4()),
                        proposed_event_reference=None,
                        decision_method="fixture-review",
                        decision_confidence=Decimal("0.80"),
                        decision_rationale="Synthetic invalid selected-candidate reference.",
                        matching_policy_version="fixture-match-v1",
                    ),
                    match_uow,
                )
        finally:
            match_uow.rollback()

        verification_uow = self.factory.begin()
        try:
            counts = verification_uow.connection.execute(
                """
                SELECT
                    (SELECT count(*) FROM decision_cases),
                    (SELECT count(*) FROM event_match_candidate_evaluations),
                    (SELECT count(*) FROM decision_records),
                    (SELECT count(*) FROM event_match_decisions)
                """
            ).fetchone()
            self.assertEqual(counts, (0, 0, 0, 0))
        finally:
            verification_uow.rollback()

        duplicate_repository = PostgreSQLDuplicateRepository()
        duplicate_uow = self.factory.begin()
        try:
            duplicate_candidate_id = duplicate_repository.append_candidate(
                AppendDuplicateCandidate(
                    article_id_a=article_a.article_id,
                    article_revision_id_a=article_a.revision_id,
                    article_id_b=article_b.article_id,
                    article_revision_id_b=article_b.revision_id,
                    similarity_score=Decimal("0.82"),
                    matching_method="fixture-pairwise",
                    matching_policy_version="fixture-duplicate-v1",
                    input_fingerprint="e" * 64,
                    evaluated_at=NOW,
                    actor_reference="fixture:reviewer",
                    authorization_reference="fixture:authorization",
                    metadata={"fixture_only": True},
                ),
                duplicate_uow,
            )
            duplicate_repository.append_decision(
                AppendDuplicateDecision(
                    duplicate_candidate_id=duplicate_candidate_id,
                    outcome=DuplicateDecisionOutcome.REVIEW_REQUIRED,
                    decision_reason="Synthetic pair requires review.",
                    decision_method="fixture-review",
                    decision_policy_version="fixture-duplicate-v1",
                    decision_confidence=None,
                    actor_reference="fixture:reviewer",
                    authorization_reference="fixture:authorization",
                    decided_at=NOW,
                ),
                duplicate_uow,
            )
            with self.assertRaises(psycopg.errors.ForeignKeyViolation):
                duplicate_uow.connection.execute(
                    "INSERT INTO duplicate_candidate_states (candidate_id) VALUES (%s)",
                    (uuid.uuid4(),),
                )
        finally:
            duplicate_uow.rollback()

        verification_uow = self.factory.begin()
        try:
            counts = verification_uow.connection.execute(
                """
                SELECT
                    (SELECT count(*) FROM duplicate_candidates),
                    (SELECT count(*) FROM duplicate_candidate_states),
                    (SELECT count(*) FROM duplicate_decisions)
                """
            ).fetchone()
            self.assertEqual(counts, (0, 0, 0))
        finally:
            verification_uow.rollback()

    def test_event_match_and_duplicate_decisions_preserve_linear_history(self) -> None:
        article_a = self.service.execute(
            PersistArticleRevisionCommand(
                make_metadata(key="event-match-article-a"),
                make_revision("Synthetic article A"),
            )
        )
        article_b = self.service.execute(
            PersistArticleRevisionCommand(
                make_metadata(key="event-match-article-b"),
                replace(
                    make_revision("Synthetic article B"),
                    source_article_identity=SourceArticleIdentity(
                        "publisher:article-124",
                        "identity-v1",
                        "https://example.test/articles/124",
                    ),
                    original_url="https://example.test/articles/124",
                    external_id="article-124",
                ),
            )
        )
        event_a = str(uuid.uuid4())
        event_b = str(uuid.uuid4())
        event_uow = self.factory.begin()
        try:
            event_uow.connection.execute(
                "INSERT INTO events (event_id) VALUES (%s), (%s)",
                (uuid.UUID(event_a), uuid.UUID(event_b)),
            )
            event_uow.commit()
        except BaseException:
            event_uow.rollback()
            raise

        event_repository = PostgreSQLEventMatchRepository()
        operation_idempotency = PostgreSQLOperationIdempotencyRepository()

        class FixtureAuthorizationVerifier:
            def is_authorized(self, metadata, *, action, resource_reference, uow):
                return metadata.authorization_reference != "fixture:deny"

        event_decision_service = EventMatchDecisionService(
            repository=event_repository,
            idempotency=operation_idempotency,
            unit_of_work_factory=self.factory,
            authorization=FixtureAuthorizationVerifier(),
        )
        duplicate_repository = PostgreSQLDuplicateRepository()
        duplicate_decision_service = DuplicateDecisionService(
            repository=duplicate_repository,
            idempotency=operation_idempotency,
            unit_of_work_factory=self.factory,
            authorization=FixtureAuthorizationVerifier(),
        )
        case_uow = self.factory.begin()
        try:
            case_id = event_repository.create_case(
                CreateEventMatchCase(
                    article_revision_id=article_a.revision_id,
                    development_key="synthetic-development-case-a",
                    scope_description="Synthetic event matching only",
                    metadata={"fixture_only": True, "source": "synthetic"},
                ),
                case_uow,
            )
            candidate_a = event_repository.evaluate_candidate(
                EvaluateEventMatchCandidate(
                    case_id=case_id,
                    candidate_event_id=event_a,
                    matching_method="fixture-policy",
                    matching_policy_version="fixture-match-v1",
                    candidate_input_fingerprint="a" * 64,
                    lexical_similarity=Decimal("0.90"),
                    semantic_similarity=Decimal("0.80"),
                    entity_overlap_score=Decimal("0.75"),
                    temporal_compatibility_score=Decimal("0.95"),
                    geographic_compatibility_score=None,
                    overall_score=Decimal("0.85"),
                    evaluation_reason="Synthetic candidate A evaluation.",
                ),
                case_uow,
            )
            event_repository.evaluate_candidate(
                EvaluateEventMatchCandidate(
                    case_id=case_id,
                    candidate_event_id=event_b,
                    matching_method="fixture-policy",
                    matching_policy_version="fixture-match-v1",
                    candidate_input_fingerprint="b" * 64,
                    lexical_similarity=Decimal("0.30"),
                    semantic_similarity=Decimal("0.25"),
                    entity_overlap_score=Decimal("0.20"),
                    temporal_compatibility_score=Decimal("0.50"),
                    geographic_compatibility_score=None,
                    overall_score=Decimal("0.31"),
                    evaluation_reason="Synthetic candidate B evaluation.",
                ),
                case_uow,
            )
            case_uow.commit()
        except BaseException:
            case_uow.rollback()
            raise

        match_command = AppendEventMatchDecision(
            case_id=case_id,
            outcome=EventMatchOutcome.MATCH,
            selected_candidate_id=candidate_a,
            proposed_event_reference=None,
            decision_method="fixture-review",
            decision_confidence=Decimal("0.90"),
            decision_rationale="Synthetic reviewer selected candidate A.",
            matching_policy_version="fixture-match-v1",
        )
        class RevokingAuthorizationVerifier:
            def __init__(self) -> None:
                self.calls = 0

            def is_authorized(self, metadata, *, action, resource_reference, uow):
                self.calls += 1
                return self.calls == 1

        revoking_authorization = RevokingAuthorizationVerifier()
        revoking_service = EventMatchDecisionService(
            repository=event_repository,
            idempotency=operation_idempotency,
            unit_of_work_factory=self.factory,
            authorization=revoking_authorization,
        )
        with self.assertRaises(GeniError) as revoked:
            revoking_service.append_decision(
                make_metadata(key="event-match-authorization-revoked"),
                match_command,
            )
        self.assertEqual(revoked.exception.code, ErrorCode.AUTHORIZATION_DENIED)
        self.assertEqual(revoking_authorization.calls, 2)

        match_metadata = make_metadata(key="event-match-decision-match")
        match_decision_id = event_decision_service.append_decision(match_metadata, match_command)
        self.assertEqual(
            event_decision_service.append_decision(match_metadata, match_command),
            match_decision_id,
        )
        with self.assertRaises(GeniError) as idempotency_conflict:
            event_decision_service.append_decision(
                match_metadata,
                replace(match_command, decision_rationale="Changed request under same key."),
            )
        self.assertEqual(
            idempotency_conflict.exception.code,
            ErrorCode.IDEMPOTENCY_KEY_REUSE_CONFLICT,
        )

        link_id = event_decision_service.activate_link(
            make_metadata(key="event-match-link-activate"),
            ActivateArticleEventLink(
                case_id=case_id,
                event_match_decision_id=match_decision_id,
                expected_case_version="2",
                relationship_type="SAME_EVENT",
                association_confidence=Decimal("0.90"),
            ),
        )

        successor_decision_id = event_decision_service.append_decision(
            make_metadata(key="event-match-decision-review"),
            AppendEventMatchDecision(
                case_id=case_id,
                outcome=EventMatchOutcome.REVIEW_REQUIRED,
                selected_candidate_id=None,
                proposed_event_reference=None,
                decision_method="fixture-reassessment",
                decision_confidence=None,
                decision_rationale="Synthetic reassessment requires review.",
                matching_policy_version="fixture-match-v1",
                supersedes_decision_id=match_decision_id,
            ),
        )

        event_decision_service.deactivate_link(
            make_metadata(key="event-match-link-deactivate"),
            DeactivateArticleEventLink(
                case_id=case_id,
                link_id=link_id,
                successor_decision_id=successor_decision_id,
                expected_case_version="4",
            ),
        )

        with self.assertRaises(ValueError):
            event_decision_service.activate_link(
                make_metadata(key="event-match-stale-activation"),
                ActivateArticleEventLink(
                    case_id=case_id,
                    event_match_decision_id=match_decision_id,
                    expected_case_version="4",
                    relationship_type="SAME_EVENT",
                    association_confidence=Decimal("0.90"),
                ),
            )

        candidate_uow = self.factory.begin()
        try:
            duplicate_candidate_id = duplicate_repository.append_candidate(
                AppendDuplicateCandidate(
                    article_id_a=article_a.article_id,
                    article_revision_id_a=article_a.revision_id,
                    article_id_b=article_b.article_id,
                    article_revision_id_b=article_b.revision_id,
                    similarity_score=Decimal("0.82"),
                    matching_method="fixture-pairwise",
                    matching_policy_version="fixture-duplicate-v1",
                    input_fingerprint="c" * 64,
                    evaluated_at=NOW,
                    actor_reference="fixture:reviewer",
                    authorization_reference="fixture:authorization",
                    metadata={"fixture_only": True},
                ),
                candidate_uow,
            )
            candidate_uow.commit()
        except BaseException:
            candidate_uow.rollback()
            raise

        first_duplicate_command = AppendDuplicateDecision(
            duplicate_candidate_id=duplicate_candidate_id,
            outcome=DuplicateDecisionOutcome.REVIEW_REQUIRED,
            decision_reason="Synthetic pair requires review.",
            decision_method="fixture-review",
            decision_policy_version="fixture-duplicate-v1",
            decision_confidence=None,
            actor_reference="fixture:reviewer",
            authorization_reference="fixture:authorization",
            decided_at=NOW,
        )
        first_duplicate_metadata = make_metadata(
            key="duplicate-decision-first",
            actor_reference="fixture:reviewer",
            authorization_reference="fixture:authorization",
        )
        first_duplicate_decision = duplicate_decision_service.append_decision(
            first_duplicate_metadata,
            first_duplicate_command,
        )
        self.assertEqual(
            duplicate_decision_service.append_decision(
                first_duplicate_metadata,
                first_duplicate_command,
            ),
            first_duplicate_decision,
        )

        final_duplicate_decision = duplicate_decision_service.append_decision(
            make_metadata(
                key="duplicate-decision-successor",
                actor_reference="fixture:reviewer",
                authorization_reference="fixture:authorization",
            ),
            AppendDuplicateDecision(
                duplicate_candidate_id=duplicate_candidate_id,
                outcome=DuplicateDecisionOutcome.NOT_DUPLICATE,
                decision_reason="Synthetic review found no duplicate.",
                decision_method="fixture-review",
                decision_policy_version="fixture-duplicate-v1",
                decision_confidence=Decimal("0.99"),
                actor_reference="fixture:reviewer",
                authorization_reference="fixture:authorization",
                decided_at=NOW + timedelta(seconds=1),
                supersedes_decision_id=first_duplicate_decision,
            ),
        )

        with self.assertRaises(ValueError):
            duplicate_decision_service.append_decision(
                make_metadata(
                    key="duplicate-decision-stale",
                    actor_reference="fixture:reviewer",
                    authorization_reference="fixture:authorization",
                ),
                AppendDuplicateDecision(
                    duplicate_candidate_id=duplicate_candidate_id,
                    outcome=DuplicateDecisionOutcome.CONFIRMED_DUPLICATE,
                    decision_reason="Stale synthetic decision.",
                    decision_method="fixture-review",
                    decision_policy_version="fixture-duplicate-v1",
                    decision_confidence=Decimal("0.50"),
                    actor_reference="fixture:reviewer",
                    authorization_reference="fixture:authorization",
                    decided_at=NOW + timedelta(seconds=2),
                ),
            )

        verification_uow = self.factory.begin()
        try:
            case_state = verification_uow.connection.execute(
                """
                SELECT current_version, effective_decision_id
                FROM decision_cases WHERE case_id = %s
                """,
                (uuid.UUID(case_id),),
            ).fetchone()
            self.assertEqual(case_state, (5, uuid.UUID(successor_decision_id)))
            self.assertEqual(
                verification_uow.connection.execute(
                    "SELECT count(*) FROM article_event_links WHERE case_id = %s",
                    (uuid.UUID(case_id),),
                ).fetchone()[0],
                1,
            )
            self.assertEqual(
                verification_uow.connection.execute(
                    "SELECT count(*) FROM article_event_link_deactivations WHERE link_id = %s",
                    (uuid.UUID(link_id),),
                ).fetchone()[0],
                1,
            )
            duplicate_state = verification_uow.connection.execute(
                """
                SELECT decision_version, current_decision_id
                FROM duplicate_candidate_states WHERE candidate_id = %s
                """,
                (uuid.UUID(duplicate_candidate_id),),
            ).fetchone()
            self.assertEqual(
                duplicate_state,
                (2, uuid.UUID(final_duplicate_decision)),
            )
            self.assertEqual(
                verification_uow.connection.execute(
                    "SELECT count(*) FROM duplicate_decisions WHERE candidate_id = %s",
                    (uuid.UUID(duplicate_candidate_id),),
                ).fetchone()[0],
                2,
            )
            verification_uow.rollback()
        except BaseException:
            verification_uow.rollback()
            raise

        immutable_uow = self.factory.begin()
        try:
            with self.assertRaises(psycopg.errors.ObjectNotInPrerequisiteState):
                immutable_uow.connection.execute(
                    "UPDATE event_match_decisions SET decision_rationale = 'tampered' WHERE decision_id = %s",
                    (uuid.UUID(match_decision_id),),
                )
        finally:
            immutable_uow.rollback()
        immutable_uow = self.factory.begin()
        try:
            with self.assertRaises(psycopg.errors.ObjectNotInPrerequisiteState):
                immutable_uow.connection.execute(
                    "UPDATE duplicate_candidates SET similarity_score = 0 WHERE candidate_id = %s",
                    (uuid.UUID(duplicate_candidate_id),),
                )
        finally:
            immutable_uow.rollback()

        immutable_statements = (
            (
                "UPDATE event_match_candidate_evaluations SET overall_score = 0 WHERE candidate_evaluation_id = %s",
                (uuid.UUID(candidate_a),),
            ),
            (
                "DELETE FROM article_event_links WHERE link_id = %s",
                (uuid.UUID(link_id),),
            ),
            (
                "UPDATE duplicate_decisions SET decision_reason = 'tampered' WHERE decision_id = %s",
                (uuid.UUID(final_duplicate_decision),),
            ),
            (
                "DELETE FROM article_event_link_deactivations WHERE link_id = %s",
                (uuid.UUID(link_id),),
            ),
        )
        for statement, parameters in immutable_statements:
            immutable_uow = self.factory.begin()
            try:
                with self.assertRaises(psycopg.errors.ObjectNotInPrerequisiteState):
                    immutable_uow.connection.execute(statement, parameters)
            finally:
                immutable_uow.rollback()

    def test_existing_article_append_advances_aggregate_and_revision_numbers(self) -> None:
        first = self.service.execute(
            PersistArticleRevisionCommand(make_metadata(), make_revision())
        )
        changed = make_revision("Central bank cuts rates")
        second = self.service.execute(
            PersistArticleRevisionCommand(
                make_metadata(key="request-2", expected_version=first.article_version),
                changed,
                article_id=first.article_id,
            )
        )

        self.assertTrue(second.created)
        self.assertEqual(second.article_id, first.article_id)
        self.assertEqual(second.article_version, "article-version-2")
        self.assertEqual(self._counts(), (1, 2, 2))
        uow = self.factory.begin()
        try:
            current = self.revisions.get_current_for_article(first.article_id, uow)
        finally:
            uow.rollback()
        self.assertIsNotNone(current)
        self.assertEqual(current.revision_number, 2)

    def test_stale_article_version_is_rejected_without_partial_writes(self) -> None:
        first = self.service.execute(
            PersistArticleRevisionCommand(make_metadata(), make_revision())
        )
        command = PersistArticleRevisionCommand(
            make_metadata(key="stale-request", expected_version="article-version-9"),
            make_revision("A different headline"),
            article_id=first.article_id,
        )

        with self.assertRaises(GeniError) as exc:
            self.service.execute(command)

        self.assertIs(exc.exception.code, ErrorCode.STALE_VERSION)
        self.assertEqual(self._counts(), (1, 1, 1))

    def test_same_idempotency_key_with_changed_request_is_rejected(self) -> None:
        first = PersistArticleRevisionCommand(make_metadata(), make_revision())
        self.service.execute(first)
        changed = PersistArticleRevisionCommand(
            make_metadata(),
            make_revision("Changed title"),
        )

        with self.assertRaises(GeniError) as exc:
            self.service.execute(changed)

        self.assertIs(exc.exception.code, ErrorCode.IDEMPOTENCY_KEY_REUSE_CONFLICT)
        self.assertEqual(self._counts(), (1, 1, 1))

    def test_failure_after_idempotency_completion_rolls_back_entire_write_set(self) -> None:
        class FailingCompletionRepository(PostgreSQLIdempotencyRepository):
            def complete(self, **kwargs: Any) -> None:
                super().complete(**kwargs)
                raise RuntimeError("injected failure after completion")

        self.service._idempotency = FailingCompletionRepository()
        command = PersistArticleRevisionCommand(make_metadata(), make_revision())

        with self.assertRaisesRegex(RuntimeError, "injected failure"):
            self.service.execute(command)

        self.assertEqual(self._counts(), (0, 0, 0))

    def test_available_content_is_persisted_only_after_both_rights_checks(self) -> None:
        body = b"Synthetic full text for the PostgreSQL PoC."
        revision = replace(
            make_revision(),
            content_availability=ContentAvailability.AVAILABLE,
            content_reference="content://synthetic/article-123",
            content_hash=hashlib.sha256(body).hexdigest(),
            content_normalization_version="content-normalization-v1",
            rights_assessment_references=(
                "metadata-rights-1",
                "persistent-storage-rights-1",
            ),
        )
        self._insert_rights_profile(retention_mode="LICENSED_PERSISTENT_STORAGE")
        self._insert_rights_assessment(
            reference="metadata-rights-1",
            fingerprint=revision.metadata_scope_fingerprint,
            operation="METADATA_ACCESS",
        )
        self._insert_rights_assessment(
            reference="persistent-storage-rights-1",
            fingerprint=revision.retained_content_scope_fingerprint,
            operation="PERSISTENT_STORAGE",
        )

        result = self.service.execute(
            PersistArticleRevisionCommand(make_metadata(), revision)
        )

        self.assertTrue(result.created)
        self.assertEqual(len(self.rights.metadata_calls), 2)
        self.assertEqual(len(self.rights.storage_calls), 2)
        self.assertEqual(self._counts(), (1, 1, 1))
        restored = self.revisions.get_by_id(result.revision_id)
        self.assertEqual(restored.payload.content_hash, revision.content_hash)
        self.assertEqual(
            restored.payload.content_reference,
            revision.content_reference,
        )

    def test_concurrent_same_key_requests_create_one_service_effect(self) -> None:
        command = PersistArticleRevisionCommand(make_metadata(), make_revision())

        with ThreadPoolExecutor(max_workers=2) as executor:
            futures = [
                executor.submit(self.service.execute, command)
                for _ in range(2)
            ]
            results = [future.result(timeout=15) for future in futures]

        self.assertEqual(results[0], results[1])
        self.assertTrue(results[0].created)
        self.assertEqual(self._counts(), (1, 1, 1))

    def test_canonical_url_collision_does_not_merge_distinct_source_identities(self) -> None:
        first = PersistArticleRevisionCommand(make_metadata(), make_revision())
        self.service.execute(first)
        other_identity = SourceArticleIdentity(
            "publisher:another-article",
            "identity-v1",
            "https://example.test/articles/123",
        )
        conflicting_revision = replace(
            make_revision("A different article"),
            source_article_identity=other_identity,
            original_url="https://example.test/articles/another",
            external_id="another-article",
        )

        with self.assertRaises(GeniError) as exc:
            self.service.execute(
                PersistArticleRevisionCommand(
                    make_metadata(key="request-2"),
                    conflicting_revision,
                )
            )

        self.assertIs(exc.exception.code, ErrorCode.CONFLICT)
        self.assertEqual(self._counts(), (1, 1, 1))

    def test_concurrent_same_source_identity_is_serialized_and_reused(self) -> None:
        commands = [
            PersistArticleRevisionCommand(
                make_metadata(key=f"race-{index}"),
                make_revision(),
            )
            for index in range(2)
        ]

        with ThreadPoolExecutor(max_workers=2) as executor:
            futures = [
                executor.submit(self.service.execute, command)
                for command in commands
            ]
            results = [future.result(timeout=20) for future in futures]

        self.assertEqual(results[0].article_id, results[1].article_id)
        self.assertEqual(sum(result.created for result in results), 1)
        self.assertEqual(self._counts(), (1, 1, 2))

    def test_concurrent_distinct_identities_cannot_claim_same_canonical_url(self) -> None:
        first_command = PersistArticleRevisionCommand(
            make_metadata(key="canonical-first"),
            make_revision(),
        )
        second_revision = replace(
            make_revision("A distinct source article"),
            source_article_identity=SourceArticleIdentity(
                "publisher:distinct-article",
                "identity-v1",
                "https://example.test/articles/123",
            ),
            original_url="https://example.test/articles/distinct",
            external_id="distinct-article",
        )
        second_command = PersistArticleRevisionCommand(
            make_metadata(key="canonical-second"),
            second_revision,
        )
        first_returned = Event()
        release_first = Event()
        second_returned = Event()
        second_started = Event()
        call_lock = Lock()
        call_count = 0

        class PausingArticleRepository(PostgreSQLArticleRepository):
            def find_by_source_identity(
                self,
                source_id: str,
                external_identity: SourceArticleIdentity,
                uow: UnitOfWork,
            ):
                nonlocal call_count
                result = super().find_by_source_identity(
                    source_id,
                    external_identity,
                    uow,
                )
                with call_lock:
                    call_count += 1
                    current_call = call_count
                if current_call == 1:
                    first_returned.set()
                    if not release_first.wait(timeout=10):
                        raise TimeoutError("Test did not release the first Article transaction.")
                else:
                    second_returned.set()
                return result

        self.service._articles = PausingArticleRepository()

        def run_second() -> PersistArticleRevisionResult:
            second_started.set()
            return self.service.execute(second_command)

        with ThreadPoolExecutor(max_workers=2) as executor:
            first_future = executor.submit(self.service.execute, first_command)
            self.assertTrue(first_returned.wait(timeout=10))
            second_future = executor.submit(run_second)
            try:
                self.assertTrue(second_started.wait(timeout=5))
                deadline = monotonic() + 5
                blocked_by_advisory_lock = False
                while monotonic() < deadline:
                    wait_state = self.admin.execute(
                        """
                        SELECT locktype, mode, granted
                        FROM pg_locks
                        WHERE locktype = 'advisory'
                          AND granted = false
                          AND pid <> pg_backend_pid()
                        LIMIT 1
                        """
                    ).fetchone()
                    if wait_state is not None and wait_state[0] == "advisory" and not wait_state[2]:
                        blocked_by_advisory_lock = True
                        break
                    if second_returned.is_set():
                        break
                    sleep(0.01)
                self.assertTrue(blocked_by_advisory_lock)
            finally:
                release_first.set()
            first_result = first_future.result(timeout=15)
            with self.assertRaises(GeniError) as exc:
                second_future.result(timeout=15)

        self.assertTrue(first_result.created)
        self.assertIs(exc.exception.code, ErrorCode.CONFLICT)
        self.assertFalse(second_returned.is_set())
        self.assertEqual(self._counts(), (1, 1, 1))

    def _insert_authorization_grant(
        self,
        command: PersistArticleRevisionCommand,
        *,
        status: str = "ACTIVE",
    ) -> None:
        resource_reference = ArticleRevisionService._resource_reference(command)
        self.admin.execute(
            sql.SQL(
                """
                INSERT INTO {}.poc_authorization_grants (
                    grant_reference, actor_reference, action, resource_reference,
                    status, effective_from, expires_at
                )
                VALUES (%s, %s, %s, %s, %s, %s, NULL)
                """
            ).format(sql.Identifier(self.schema)),
            (
                command.metadata.authorization_reference,
                command.metadata.actor_reference,
                ArticleRevisionService.ACTION,
                resource_reference,
                status,
                NOW - timedelta(minutes=1),
            ),
        )
        self.admin.commit()

    def test_postgres_authorization_verifier_fails_closed_without_exact_grant(self) -> None:
        self.service._authorization = PostgreSQLAuthorizationVerifier(
            self.factory,
            FixedClock(),
        )
        command = PersistArticleRevisionCommand(make_metadata(), make_revision())

        with self.assertRaises(GeniError) as exc:
            self.service.execute(command)

        self.assertIs(exc.exception.code, ErrorCode.AUTHORIZATION_DENIED)
        self.assertEqual(self._counts(), (0, 0, 0))

    def test_postgres_authorization_grant_lock_serializes_revocation_after_commit(self) -> None:
        command = PersistArticleRevisionCommand(make_metadata(), make_revision())
        self._insert_authorization_grant(command)
        self.service._authorization = PostgreSQLAuthorizationVerifier(
            self.factory,
            FixedClock(),
        )
        append_entered = Event()
        allow_commit = Event()
        revocation_started = Event()
        revocation_completed = Event()
        application_name = f"geni-poc-revocation-{uuid.uuid4().hex}"

        class BlockingRevisionRepository(PostgreSQLArticleRevisionRepository):
            def append_revision(
                self,
                article_id: str,
                revision: PersistArticleRevision,
                expected_article_version: str | None,
                uow: UnitOfWork,
            ):
                record = super().append_revision(
                    article_id,
                    revision,
                    expected_article_version,
                    uow,
                )
                append_entered.set()
                if not allow_commit.wait(timeout=10):
                    raise TimeoutError("Test did not release the ArticleRevision transaction.")
                return record

        def revoke_grant() -> None:
            connection = psycopg.connect(DATABASE_URL)
            try:
                connection.execute(
                    sql.SQL("SET search_path TO {}").format(
                        sql.Identifier(self.schema)
                    )
                )
                connection.execute(
                    "SELECT set_config('application_name', %s, false)",
                    (application_name,),
                )
                revocation_started.set()
                connection.execute(
                    """
                    UPDATE poc_authorization_grants
                    SET status = 'REVOKED', version = version + 1
                    WHERE grant_reference = 'test-grant'
                    """
                )
                connection.commit()
            finally:
                connection.close()
                revocation_completed.set()

        self.service._revisions = BlockingRevisionRepository(self.factory)
        with ThreadPoolExecutor(max_workers=2) as executor:
            service_future = executor.submit(self.service.execute, command)
            self.assertTrue(append_entered.wait(timeout=10))
            revocation_future = executor.submit(revoke_grant)
            try:
                self.assertTrue(revocation_started.wait(timeout=5))
                deadline = monotonic() + 5
                blocked_by_grant_lock = False
                while monotonic() < deadline:
                    wait_state = self.admin.execute(
                        """
                        SELECT wait_event_type
                        FROM pg_stat_activity
                        WHERE application_name = %s
                        """,
                        (application_name,),
                    ).fetchone()
                    if wait_state is not None and wait_state[0] == "Lock":
                        blocked_by_grant_lock = True
                        break
                    if revocation_completed.is_set():
                        break
                    sleep(0.01)
                self.assertTrue(blocked_by_grant_lock)
            finally:
                allow_commit.set()
            result = service_future.result(timeout=15)
            revocation_future.result(timeout=15)

        self.assertTrue(result.created)
        self.assertTrue(revocation_completed.is_set())
        row = self.admin.execute(
            sql.SQL(
                "SELECT status FROM {}.poc_authorization_grants WHERE grant_reference = %s"
            ).format(sql.Identifier(self.schema)),
            ("test-grant",),
        ).fetchone()
        self.assertEqual(row[0], "REVOKED")
        self.assertEqual(self._counts(), (1, 1, 1))

    def test_duplicate_revision_fingerprint_reuses_existing_revision(self) -> None:
        first = self.service.execute(
            PersistArticleRevisionCommand(make_metadata(), make_revision())
        )
        replayed_revision = self.service.execute(
            PersistArticleRevisionCommand(
                make_metadata(key="same-content-new-command"),
                make_revision(),
            )
        )

        self.assertFalse(replayed_revision.created)
        self.assertEqual(replayed_revision.revision_id, first.revision_id)
        self.assertEqual(replayed_revision.article_version, first.article_version)
        self.assertEqual(self._counts(), (1, 1, 2))

    def test_nonsemantic_url_changes_refresh_projection_without_new_revision(self) -> None:
        first = self.service.execute(
            PersistArticleRevisionCommand(make_metadata(), make_revision())
        )
        changed = replace(
            make_revision(),
            source_article_identity=SourceArticleIdentity(
                "publisher:article-123",
                "identity-v1",
                "https://example.test/articles/123/canonical",
            ),
            original_url="https://example.test/articles/123/new-path",
            external_id="publisher-article-123-v2",
        )
        second = self.service.execute(
            PersistArticleRevisionCommand(
                make_metadata(
                    key="routing-refresh",
                    expected_version=first.article_version,
                ),
                changed,
                article_id=first.article_id,
            )
        )

        self.assertFalse(second.created)
        self.assertEqual(second.revision_id, first.revision_id)
        self.assertEqual(second.article_version, "article-version-2")
        self.assertEqual(self._counts(), (1, 1, 2))
        uow = self.factory.begin()
        try:
            projection = self.articles.get_by_id(first.article_id, uow)
        finally:
            uow.rollback()
        self.assertEqual(projection.url, changed.original_url)
        self.assertEqual(projection.external_id, changed.external_id)
        self.assertEqual(projection.canonical_url, changed.source_article_identity.canonical_url)
        self.assertEqual(projection.current_revision_id, first.revision_id)


    def _insert_rights_profile(
        self,
        *,
        profile_reference: str = "profile-test",
        retention_mode: str = "NO_PERSISTENT_CONTENT",
        metadata_preservation_allowed: bool = True,
        status: str = "ACTIVE",
        maximum_retention_seconds: int | None = None,
        expires_at: datetime | None = None,
    ) -> None:
        self.admin.execute(
            sql.SQL(
                """
                INSERT INTO {}.poc_source_rights_profiles (
                    rights_profile_reference, source_id, policy_version, status,
                    metadata_preservation_allowed, retention_mode,
                    maximum_retention_seconds, effective_from, expires_at
                )
                VALUES (%s, 'source-test', 'policy-v1', %s, %s, %s, %s, %s, %s)
                """
            ).format(sql.Identifier(self.schema)),
            (
                profile_reference,
                status,
                metadata_preservation_allowed,
                retention_mode,
                maximum_retention_seconds,
                NOW - timedelta(minutes=5),
                expires_at,
            ),
        )
        self.admin.commit()

    def _insert_rights_assessment(
        self,
        *,
        reference: str,
        fingerprint: str,
        operation: str,
        profile_reference: str = "profile-test",
        status: str = "ALLOWED",
        policy_version: str = "policy-v1",
        expires_at: datetime | None = None,
        assessed_at: datetime | None = None,
    ) -> None:
        self.admin.execute(
            sql.SQL(
                """
                INSERT INTO {}.poc_content_rights_assessments (
                    assessment_reference, source_id, content_scope_fingerprint,
                    operation, policy_version, rights_profile_reference, status,
                    assessed_at, effective_from, expires_at
                )
                VALUES (%s, 'source-test', %s, %s, %s, %s, %s, %s, %s, %s)
                """
            ).format(sql.Identifier(self.schema)),
            (
                reference,
                fingerprint,
                operation,
                policy_version,
                profile_reference,
                status,
                assessed_at if assessed_at is not None else NOW - timedelta(minutes=5),
                NOW - timedelta(minutes=5),
                expires_at,
            ),
        )
        self.admin.commit()

    def test_postgres_content_rights_verifier_allows_exact_metadata_scope(self) -> None:
        revision = make_revision()
        self._insert_rights_profile()
        self._insert_rights_assessment(
            reference="metadata-rights-1",
            fingerprint=revision.metadata_scope_fingerprint,
            operation="METADATA_ACCESS",
        )
        self.service._content_rights = PostgreSQLContentRightsVerifier(self.factory)

        result = self.service.execute(
            PersistArticleRevisionCommand(make_metadata(), revision)
        )

        self.assertTrue(result.created)
        self.assertEqual(self._counts(), (1, 1, 1))

    def test_postgres_content_rights_verifier_fails_closed_for_wrong_scope(self) -> None:
        revision = make_revision()
        self._insert_rights_profile()
        self._insert_rights_assessment(
            reference="metadata-rights-1",
            fingerprint="0" * 64,
            operation="METADATA_ACCESS",
        )
        self.service._content_rights = PostgreSQLContentRightsVerifier(self.factory)

        with self.assertRaises(GeniError) as exc:
            self.service.execute(
                PersistArticleRevisionCommand(make_metadata(), revision)
            )

        self.assertIs(exc.exception.code, ErrorCode.RIGHTS_NOT_ALLOWED)
        self.assertEqual(self._counts(), (0, 0, 0))

    def test_postgres_content_rights_verifier_requires_metadata_preservation_profile(self) -> None:
        revision = make_revision()
        self._insert_rights_profile(metadata_preservation_allowed=False)
        self._insert_rights_assessment(
            reference="metadata-rights-1",
            fingerprint=revision.metadata_scope_fingerprint,
            operation="METADATA_ACCESS",
        )
        self.service._content_rights = PostgreSQLContentRightsVerifier(self.factory)

        with self.assertRaises(GeniError) as exc:
            self.service.execute(
                PersistArticleRevisionCommand(make_metadata(), revision)
            )

        self.assertIs(exc.exception.code, ErrorCode.RIGHTS_NOT_ALLOWED)
        self.assertEqual(self._counts(), (0, 0, 0))

    def test_postgres_content_rights_verifier_requires_both_scopes_for_retained_content(self) -> None:
        body = b"Synthetic full text for the PostgreSQL rights PoC."
        revision = replace(
            make_revision(),
            content_availability=ContentAvailability.AVAILABLE,
            content_reference="content://synthetic/article-123",
            content_hash=hashlib.sha256(body).hexdigest(),
            content_normalization_version="content-normalization-v1",
            rights_assessment_references=(
                "metadata-rights-1",
                "persistent-storage-rights-1",
            ),
        )
        self._insert_rights_profile(
            retention_mode="LICENSED_PERSISTENT_STORAGE",
        )
        self._insert_rights_assessment(
            reference="metadata-rights-1",
            fingerprint=revision.metadata_scope_fingerprint,
            operation="METADATA_ACCESS",
        )
        self._insert_rights_assessment(
            reference="persistent-storage-rights-1",
            fingerprint=revision.retained_content_scope_fingerprint,
            operation="PERSISTENT_STORAGE",
        )
        self.service._content_rights = PostgreSQLContentRightsVerifier(self.factory)

        result = self.service.execute(
            PersistArticleRevisionCommand(make_metadata(), revision)
        )

        self.assertTrue(result.created)
        restored = self.revisions.get_by_id(result.revision_id)
        self.assertEqual(restored.payload.content_hash, revision.content_hash)
        self.assertEqual(self._counts(), (1, 1, 1))

    def test_postgres_content_rights_verifier_denies_persistent_storage_without_storage_assessment(self) -> None:
        body = b"Synthetic full text without a storage grant."
        revision = replace(
            make_revision(),
            content_availability=ContentAvailability.AVAILABLE,
            content_reference="content://synthetic/article-123",
            content_hash=hashlib.sha256(body).hexdigest(),
            content_normalization_version="content-normalization-v1",
            rights_assessment_references=("metadata-rights-1",),
        )
        self._insert_rights_profile(
            retention_mode="LICENSED_PERSISTENT_STORAGE",
        )
        self._insert_rights_assessment(
            reference="metadata-rights-1",
            fingerprint=revision.metadata_scope_fingerprint,
            operation="METADATA_ACCESS",
        )
        self.service._content_rights = PostgreSQLContentRightsVerifier(self.factory)

        with self.assertRaises(GeniError) as exc:
            self.service.execute(
                PersistArticleRevisionCommand(make_metadata(), revision)
            )

        self.assertIs(exc.exception.code, ErrorCode.RIGHTS_NOT_ALLOWED)
        self.assertEqual(self._counts(), (0, 0, 0))

    def test_rights_profile_policy_change_requires_new_policy_version(self) -> None:
        self._insert_rights_profile()

        with self.assertRaises(psycopg.Error):
            self.admin.execute(
                sql.SQL(
                    """
                    UPDATE {}.poc_source_rights_profiles
                    SET metadata_preservation_allowed = FALSE, version = version + 1
                    WHERE rights_profile_reference = 'profile-test'
                    """
                ).format(sql.Identifier(self.schema))
            )
        self.admin.rollback()

        self.admin.execute(
            sql.SQL(
                """
                UPDATE {}.poc_source_rights_profiles
                SET policy_version = 'policy-v2',
                    metadata_preservation_allowed = FALSE,
                    version = version + 1
                WHERE rights_profile_reference = 'profile-test'
                """
            ).format(sql.Identifier(self.schema))
        )
        self.admin.commit()
        row = self.admin.execute(
            sql.SQL(
                "SELECT policy_version, metadata_preservation_allowed, version "
                "FROM {}.poc_source_rights_profiles WHERE rights_profile_reference = %s"
            ).format(sql.Identifier(self.schema)),
            ("profile-test",),
        ).fetchone()
        self.assertEqual(row, ("policy-v2", False, 2))

    def test_revoked_rights_profile_is_terminal(self) -> None:
        self._insert_rights_profile()
        self.admin.execute(
            sql.SQL(
                """
                UPDATE {}.poc_source_rights_profiles
                SET status = 'REVOKED', version = version + 1
                WHERE rights_profile_reference = 'profile-test'
                """
            ).format(sql.Identifier(self.schema))
        )
        self.admin.commit()

        with self.assertRaises(psycopg.Error):
            self.admin.execute(
                sql.SQL(
                    """
                    UPDATE {}.poc_source_rights_profiles
                    SET status = 'ACTIVE', version = version + 1
                    WHERE rights_profile_reference = 'profile-test'
                    """
                ).format(sql.Identifier(self.schema))
            )
        self.admin.rollback()

    def test_rights_assessment_scope_is_immutable_and_revocation_is_versioned(self) -> None:
        revision = make_revision()
        self._insert_rights_profile()
        self._insert_rights_assessment(
            reference="metadata-rights-1",
            fingerprint=revision.metadata_scope_fingerprint,
            operation="METADATA_ACCESS",
        )

        with self.assertRaises(psycopg.Error):
            self.admin.execute(
                sql.SQL(
                    """
                    UPDATE {}.poc_content_rights_assessments
                    SET content_scope_fingerprint = %s, version = version + 1
                    WHERE assessment_reference = 'metadata-rights-1'
                    """
                ).format(sql.Identifier(self.schema)),
                ("0" * 64,),
            )
        self.admin.rollback()

        self.admin.execute(
            sql.SQL(
                """
                UPDATE {}.poc_content_rights_assessments
                SET status = 'REVOKED', version = version + 1
                WHERE assessment_reference = 'metadata-rights-1'
                """
            ).format(sql.Identifier(self.schema))
        )
        self.admin.commit()
        row = self.admin.execute(
            sql.SQL(
                "SELECT status, version FROM {}.poc_content_rights_assessments "
                "WHERE assessment_reference = %s"
            ).format(sql.Identifier(self.schema)),
            ("metadata-rights-1",),
        ).fetchone()
        self.assertEqual(row, ("REVOKED", 2))

    def test_assessment_revocation_requires_exact_version_increment(self) -> None:
        revision = make_revision()
        self._insert_rights_profile()
        self._insert_rights_assessment(
            reference="metadata-rights-1",
            fingerprint=revision.metadata_scope_fingerprint,
            operation="METADATA_ACCESS",
        )

        with self.assertRaises(psycopg.Error):
            self.admin.execute(
                sql.SQL(
                    """
                    UPDATE {}.poc_content_rights_assessments
                    SET status = 'REVOKED'
                    WHERE assessment_reference = 'metadata-rights-1'
                    """
                ).format(sql.Identifier(self.schema))
            )
        self.admin.rollback()

    def _persist_retained_content_for_lifecycle(
        self,
        *,
        retention_mode: str = "LICENSED_PERSISTENT_STORAGE",
        maximum_retention_seconds: int | None = None,
    ) -> PersistArticleRevisionResult:
        body = b"Synthetic retained content for deletion lifecycle PoC."
        revision = replace(
            make_revision(),
            content_availability=ContentAvailability.AVAILABLE,
            content_reference="content://synthetic/article-123",
            content_hash=hashlib.sha256(body).hexdigest(),
            content_normalization_version="content-normalization-v1",
            rights_assessment_references=(
                "metadata-rights-1",
                "persistent-storage-rights-1",
            ),
        )
        self._insert_rights_profile(
            retention_mode=retention_mode,
            maximum_retention_seconds=maximum_retention_seconds,
        )
        self._insert_rights_assessment(
            reference="metadata-rights-1",
            fingerprint=revision.metadata_scope_fingerprint,
            operation="METADATA_ACCESS",
        )
        self._insert_rights_assessment(
            reference="persistent-storage-rights-1",
            fingerprint=revision.retained_content_scope_fingerprint,
            operation="PERSISTENT_STORAGE",
        )
        self.service._content_rights = PostgreSQLContentRightsVerifier(self.factory)
        return self.service.execute(
            PersistArticleRevisionCommand(make_metadata(), revision)
        )

    def test_retained_content_registration_fails_closed_without_storage_assessment(self) -> None:
        body = b"Missing persistent-storage assessment."
        revision = replace(
            make_revision(),
            content_availability=ContentAvailability.AVAILABLE,
            content_reference="content://synthetic/missing-rights",
            content_hash=hashlib.sha256(body).hexdigest(),
            content_normalization_version="content-normalization-v1",
            rights_assessment_references=("metadata-rights-1",),
        )
        self._insert_rights_profile(retention_mode="LICENSED_PERSISTENT_STORAGE")
        self._insert_rights_assessment(
            reference="metadata-rights-1",
            fingerprint=revision.metadata_scope_fingerprint,
            operation="METADATA_ACCESS",
        )
        self.service._content_rights = AllowContentRights()

        with self.assertRaises(psycopg.Error):
            self.service.execute(
                PersistArticleRevisionCommand(make_metadata(), revision)
            )

        self.assertEqual(self._counts(), (0, 0, 0))

    def test_retained_content_registration_rejects_expired_storage_assessment(self) -> None:
        body = b"Expired persistent-storage assessment."
        revision = replace(
            make_revision(),
            content_availability=ContentAvailability.AVAILABLE,
            content_reference="content://synthetic/expired-rights",
            content_hash=hashlib.sha256(body).hexdigest(),
            content_normalization_version="content-normalization-v1",
            rights_assessment_references=(
                "metadata-rights-1",
                "persistent-storage-rights-1",
            ),
        )
        self._insert_rights_profile(retention_mode="LICENSED_PERSISTENT_STORAGE")
        self._insert_rights_assessment(
            reference="metadata-rights-1",
            fingerprint=revision.metadata_scope_fingerprint,
            operation="METADATA_ACCESS",
        )
        self._insert_rights_assessment(
            reference="persistent-storage-rights-1",
            fingerprint=revision.retained_content_scope_fingerprint,
            operation="PERSISTENT_STORAGE",
            expires_at=NOW - timedelta(seconds=1),
        )
        self.service._content_rights = AllowContentRights()

        with self.assertRaises(psycopg.Error):
            self.service.execute(
                PersistArticleRevisionCommand(make_metadata(), revision)
            )

        self.assertEqual(self._counts(), (0, 0, 0))

    def test_retained_content_registration_rejects_expired_rights_profile(self) -> None:
        body = b"Expired source-rights profile."
        revision = replace(
            make_revision(),
            content_availability=ContentAvailability.AVAILABLE,
            content_reference="content://synthetic/expired-profile",
            content_hash=hashlib.sha256(body).hexdigest(),
            content_normalization_version="content-normalization-v1",
            rights_assessment_references=(
                "metadata-rights-1",
                "persistent-storage-rights-1",
            ),
        )
        self._insert_rights_profile(
            retention_mode="LICENSED_PERSISTENT_STORAGE",
            expires_at=NOW - timedelta(seconds=1),
        )
        self._insert_rights_assessment(
            reference="metadata-rights-1",
            fingerprint=revision.metadata_scope_fingerprint,
            operation="METADATA_ACCESS",
        )
        self._insert_rights_assessment(
            reference="persistent-storage-rights-1",
            fingerprint=revision.retained_content_scope_fingerprint,
            operation="PERSISTENT_STORAGE",
        )
        self.service._content_rights = AllowContentRights()

        with self.assertRaises(psycopg.Error):
            self.service.execute(
                PersistArticleRevisionCommand(make_metadata(), revision)
            )

        self.assertEqual(self._counts(), (0, 0, 0))

    def test_retained_content_registration_rejects_future_assessment_time(self) -> None:
        body = b"Future persistent-storage assessment."
        revision = replace(
            make_revision(),
            content_availability=ContentAvailability.AVAILABLE,
            content_reference="content://synthetic/future-assessment",
            content_hash=hashlib.sha256(body).hexdigest(),
            content_normalization_version="content-normalization-v1",
            rights_assessment_references=(
                "metadata-rights-1",
                "persistent-storage-rights-1",
            ),
        )
        self._insert_rights_profile(retention_mode="LICENSED_PERSISTENT_STORAGE")
        self._insert_rights_assessment(
            reference="metadata-rights-1",
            fingerprint=revision.metadata_scope_fingerprint,
            operation="METADATA_ACCESS",
        )
        self._insert_rights_assessment(
            reference="persistent-storage-rights-1",
            fingerprint=revision.retained_content_scope_fingerprint,
            operation="PERSISTENT_STORAGE",
            assessed_at=datetime.now(UTC) + timedelta(days=1),
        )
        self.service._content_rights = AllowContentRights()

        with self.assertRaises(psycopg.Error):
            self.service.execute(
                PersistArticleRevisionCommand(make_metadata(), revision)
            )

        self.assertEqual(self._counts(), (0, 0, 0))

    def test_retained_content_deadline_is_registered_and_expiry_is_scheduled(self) -> None:
        result = self._persist_retained_content_for_lifecycle(
            retention_mode="LIMITED_RETENTION",
            maximum_retention_seconds=3600,
        )
        lifecycle = self.admin.execute(
            sql.SQL(
                """
                SELECT lifecycle_id, delete_after, state, version
                FROM {}.poc_retained_content_lifecycle
                WHERE revision_id = %s
                """
            ).format(sql.Identifier(self.schema)),
            (uuid.UUID(result.revision_id),),
        ).fetchone()
        self.assertIsNotNone(lifecycle)
        self.assertIsNotNone(lifecycle[1])
        self.assertEqual((lifecycle[2], lifecycle[3]), ("RETAINED", 1))

        uow = self.factory.begin()
        try:
            self.admin.execute(
                sql.SQL(
                    "UPDATE {}.poc_retained_content_lifecycle "
                    "SET delete_after = clock_timestamp() - interval '1 second' "
                    "WHERE lifecycle_id = %s"
                ).format(sql.Identifier(self.schema)),
                (lifecycle[0],),
            )
            self.admin.commit()
            changed = PostgreSQLRetainedContentLifecycleRepository.schedule_expired(
                uow=uow,
            )
            uow.commit()
        except BaseException:
            if uow.state == "ACTIVE":
                uow.rollback()
            raise

        self.assertEqual(changed, 1)
        state = self.admin.execute(
            sql.SQL(
                "SELECT state, deletion_reason, version "
                "FROM {}.poc_retained_content_lifecycle WHERE lifecycle_id = %s"
            ).format(sql.Identifier(self.schema)),
            (lifecycle[0],),
        ).fetchone()
        self.assertEqual(state, ("DELETE_PENDING", "RETENTION_DEADLINE", 2))

    def test_assessment_revocation_queues_content_and_claim_can_be_confirmed(self) -> None:
        result = self._persist_retained_content_for_lifecycle()
        self.admin.execute(
            sql.SQL(
                """
                UPDATE {}.poc_content_rights_assessments
                SET status = 'REVOKED', version = version + 1
                WHERE assessment_reference = 'persistent-storage-rights-1'
                """
            ).format(sql.Identifier(self.schema))
        )
        self.admin.commit()

        uow = self.factory.begin()
        try:
            work = PostgreSQLRetainedContentLifecycleRepository.claim_pending_objects(
                worker_id="object-deletion-worker-test",
                lease=timedelta(minutes=2),
                limit=10,
                uow=uow,
            )
            uow.commit()
        except BaseException:
            if uow.state == "ACTIVE":
                uow.rollback()
            raise

        self.assertEqual(len(work), 1)
        self.assertEqual(work[0].content_reference, "content://synthetic/article-123")
        self.assertEqual(work[0].content_hash, hashlib.sha256(
            b"Synthetic retained content for deletion lifecycle PoC."
        ).hexdigest())

        uow = self.factory.begin()
        try:
            confirmed = PostgreSQLRetainedContentLifecycleRepository.confirm_object_deleted(
                work_id=work[0].work_id,
                claim_token=work[0].claim_token,
                uow=uow,
            )
            uow.commit()
        except BaseException:
            if uow.state == "ACTIVE":
                uow.rollback()
            raise
        self.assertTrue(confirmed)

        state = self.admin.execute(
            sql.SQL(
                "SELECT state, confirmed_at, version "
                "FROM {}.poc_retained_content_lifecycle WHERE revision_id = %s"
            ).format(sql.Identifier(self.schema)),
            (uuid.UUID(result.revision_id),),
        ).fetchone()
        self.assertEqual(state[0], "DELETION_CONFIRMED")
        self.assertIsNotNone(state[1])
        self.assertEqual(state[2], 3)

        object_state = self.admin.execute(
            sql.SQL(
                """
                SELECT object.state, object.active_reference_count, work.state
                FROM {}.poc_stored_content_objects AS object
                JOIN {}.poc_content_object_deletion_work AS work
                  ON work.object_id = object.object_id
                WHERE object.source_id = 'source-test'
                  AND object.content_reference = 'content://synthetic/article-123'
                """
            ).format(sql.Identifier(self.schema), sql.Identifier(self.schema))
        ).fetchone()
        self.assertEqual(object_state, ("DELETION_CONFIRMED", 0, "CONFIRMED"))

    def test_legacy_lifecycle_confirmation_cannot_bypass_object_gate(self) -> None:
        self._persist_retained_content_for_lifecycle()
        self.admin.execute(
            sql.SQL(
                """
                UPDATE {}.poc_content_rights_assessments
                SET status='REVOKED', version=version+1
                WHERE assessment_reference='persistent-storage-rights-1'
                """
            ).format(sql.Identifier(self.schema))
        )
        self.admin.commit()

        uow = self.factory.begin()
        try:
            lifecycle_work = PostgreSQLRetainedContentLifecycleRepository.claim_pending(
                worker_id="legacy-path-test",
                lease=timedelta(minutes=2),
                limit=1,
                uow=uow,
            )
            uow.commit()
        except BaseException:
            if uow.state == "ACTIVE":
                uow.rollback()
            raise
        self.assertEqual(len(lifecycle_work), 1)

        uow = self.factory.begin()
        try:
            with self.assertRaises(psycopg.Error):
                PostgreSQLRetainedContentLifecycleRepository.confirm_deleted(
                    lifecycle_id=lifecycle_work[0].lifecycle_id,
                    claim_token=lifecycle_work[0].claim_token,
                    uow=uow,
                )
        finally:
            if uow.state == "ACTIVE":
                uow.rollback()

        state = self.admin.execute(
            sql.SQL(
                "SELECT state FROM {}.poc_retained_content_lifecycle WHERE lifecycle_id=%s"
            ).format(sql.Identifier(self.schema)),
            (uuid.UUID(lifecycle_work[0].lifecycle_id),),
        ).fetchone()
        self.assertEqual(state[0], "DELETE_PENDING")

    def test_shared_object_waits_for_last_retained_reference_before_queueing(self) -> None:
        first = self._persist_retained_content_for_lifecycle()
        body_hash = hashlib.sha256(
            b"Synthetic retained content for deletion lifecycle PoC."
        ).hexdigest()
        second_revision = replace(
            make_revision("A second article sharing the same stored object"),
            source_article_identity=SourceArticleIdentity(
                "publisher:article-456",
                "identity-v1",
                "https://example.test/articles/456",
            ),
            original_url="https://example.test/articles/456",
            external_id="article-456",
            content_availability=ContentAvailability.AVAILABLE,
            content_reference="content://synthetic/article-123",
            content_hash=body_hash,
            content_normalization_version="content-normalization-v1",
            rights_assessment_references=(
                "metadata-rights-2",
                "persistent-storage-rights-2",
            ),
        )
        self._insert_rights_assessment(
            reference="metadata-rights-2",
            fingerprint=second_revision.metadata_scope_fingerprint,
            operation="METADATA_ACCESS",
        )
        self._insert_rights_assessment(
            reference="persistent-storage-rights-2",
            fingerprint=second_revision.retained_content_scope_fingerprint,
            operation="PERSISTENT_STORAGE",
        )
        self.service._content_rights = PostgreSQLContentRightsVerifier(self.factory)
        second = self.service.execute(
            PersistArticleRevisionCommand(make_metadata(key="request-2"), second_revision)
        )
        self.assertNotEqual(first.revision_id, second.revision_id)

        shared = self.admin.execute(
            sql.SQL(
                """
                SELECT active_reference_count, state
                FROM {}.poc_stored_content_objects
                WHERE source_id='source-test'
                  AND content_reference='content://synthetic/article-123'
                """
            ).format(sql.Identifier(self.schema))
        ).fetchone()
        self.assertEqual(shared, (2, "ACTIVE"))

        self.admin.execute(
            sql.SQL(
                """
                UPDATE {}.poc_content_rights_assessments
                SET status='REVOKED', version=version+1
                WHERE assessment_reference='persistent-storage-rights-1'
                """
            ).format(sql.Identifier(self.schema))
        )
        self.admin.commit()

        shared = self.admin.execute(
            sql.SQL(
                """
                SELECT active_reference_count, state
                FROM {}.poc_stored_content_objects
                WHERE source_id='source-test'
                  AND content_reference='content://synthetic/article-123'
                """
            ).format(sql.Identifier(self.schema))
        ).fetchone()
        self.assertEqual(shared, (1, "ACTIVE"))

        uow = self.factory.begin()
        try:
            premature = PostgreSQLRetainedContentLifecycleRepository.claim_pending_objects(
                worker_id="shared-object-worker",
                lease=timedelta(minutes=2),
                limit=10,
                uow=uow,
            )
            uow.commit()
        except BaseException:
            if uow.state == "ACTIVE":
                uow.rollback()
            raise
        self.assertEqual(premature, ())

        self.admin.execute(
            sql.SQL(
                """
                UPDATE {}.poc_content_rights_assessments
                SET status='REVOKED', version=version+1
                WHERE assessment_reference='persistent-storage-rights-2'
                """
            ).format(sql.Identifier(self.schema))
        )
        self.admin.commit()

        shared = self.admin.execute(
            sql.SQL(
                """
                SELECT active_reference_count, state
                FROM {}.poc_stored_content_objects
                WHERE source_id='source-test'
                  AND content_reference='content://synthetic/article-123'
                """
            ).format(sql.Identifier(self.schema))
        ).fetchone()
        self.assertEqual(shared, (0, "DELETE_PENDING"))

        uow = self.factory.begin()
        try:
            eligible = PostgreSQLRetainedContentLifecycleRepository.claim_pending_objects(
                worker_id="shared-object-worker",
                lease=timedelta(minutes=2),
                limit=10,
                uow=uow,
            )
            uow.commit()
        except BaseException:
            if uow.state == "ACTIVE":
                uow.rollback()
            raise
        self.assertEqual(len(eligible), 1)

    def test_profile_revocation_queues_all_retained_content(self) -> None:
        result = self._persist_retained_content_for_lifecycle()
        self.admin.execute(
            sql.SQL(
                """
                UPDATE {}.poc_source_rights_profiles
                SET status = 'REVOKED', version = version + 1
                WHERE rights_profile_reference = 'profile-test'
                """
            ).format(sql.Identifier(self.schema))
        )
        self.admin.commit()

        state = self.admin.execute(
            sql.SQL(
                "SELECT state, deletion_reason FROM {}.poc_retained_content_lifecycle "
                "WHERE revision_id = %s"
            ).format(sql.Identifier(self.schema)),
            (uuid.UUID(result.revision_id),),
        ).fetchone()
        self.assertEqual(state, ("DELETE_PENDING", "RIGHTS_PROFILE_REVOKED"))

    def test_rights_profile_policy_change_queues_retained_content(self) -> None:
        result = self._persist_retained_content_for_lifecycle()
        self.admin.execute(
            sql.SQL(
                """
                UPDATE {}.poc_source_rights_profiles
                SET policy_version = 'policy-v2',
                    metadata_preservation_allowed = FALSE,
                    version = version + 1
                WHERE rights_profile_reference = 'profile-test'
                """
            ).format(sql.Identifier(self.schema))
        )
        self.admin.commit()

        state = self.admin.execute(
            sql.SQL(
                "SELECT state, deletion_reason FROM {}.poc_retained_content_lifecycle "
                "WHERE revision_id = %s"
            ).format(sql.Identifier(self.schema)),
            (uuid.UUID(result.revision_id),),
        ).fetchone()
        self.assertEqual(state, ("DELETE_PENDING", "RIGHTS_POLICY_CHANGED"))

    def test_expired_deletion_lease_can_be_reclaimed_but_stale_token_cannot_confirm(self) -> None:
        self._persist_retained_content_for_lifecycle()
        self.admin.execute(
            sql.SQL(
                """
                UPDATE {}.poc_content_rights_assessments
                SET status = 'REVOKED', version = version + 1
                WHERE assessment_reference = 'persistent-storage-rights-1'
                """
            ).format(sql.Identifier(self.schema))
        )
        self.admin.commit()

        def claim():
            uow = self.factory.begin()
            try:
                items = PostgreSQLRetainedContentLifecycleRepository.claim_pending(
                    worker_id="lease-worker",
                    lease=timedelta(minutes=2),
                    limit=1,
                    uow=uow,
                )
                uow.commit()
                return items
            except BaseException:
                if uow.state == "ACTIVE":
                    uow.rollback()
                raise

        first = claim()
        self.admin.execute(
            sql.SQL(
                "UPDATE {}.poc_retained_content_lifecycle "
                "SET claim_expires_at = clock_timestamp() - interval '1 second' "
                "WHERE lifecycle_id = %s"
            ).format(sql.Identifier(self.schema)),
            (uuid.UUID(first[0].lifecycle_id),),
        )
        self.admin.commit()
        second = claim()
        self.assertEqual(len(first), 1)
        self.assertEqual(len(second), 1)
        self.assertNotEqual(first[0].claim_token, second[0].claim_token)

        uow = self.factory.begin()
        try:
            stale_confirmed = PostgreSQLRetainedContentLifecycleRepository.confirm_deleted(
                lifecycle_id=first[0].lifecycle_id,
                claim_token=first[0].claim_token,
                uow=uow,
            )
            uow.commit()
        except BaseException:
            if uow.state == "ACTIVE":
                uow.rollback()
            raise
        self.assertFalse(stale_confirmed)

        self.admin.execute(
            sql.SQL(
                "UPDATE {}.poc_retained_content_lifecycle "
                "SET claim_expires_at = clock_timestamp() - interval '1 second' "
                "WHERE lifecycle_id = %s"
            ).format(sql.Identifier(self.schema)),
            (uuid.UUID(second[0].lifecycle_id),),
        )
        self.admin.commit()

        uow = self.factory.begin()
        try:
            expired_confirmed = PostgreSQLRetainedContentLifecycleRepository.confirm_deleted(
                lifecycle_id=second[0].lifecycle_id,
                claim_token=second[0].claim_token,
                uow=uow,
            )
            uow.commit()
        except BaseException:
            if uow.state == "ACTIVE":
                uow.rollback()
            raise
        self.assertFalse(expired_confirmed)

        object_work_uow = self.factory.begin()
        try:
            object_work = PostgreSQLRetainedContentLifecycleRepository.claim_pending_objects(
                worker_id="object-lease-worker",
                lease=timedelta(minutes=2),
                limit=1,
                uow=object_work_uow,
            )
            object_work_uow.commit()
        except BaseException:
            if object_work_uow.state == "ACTIVE":
                object_work_uow.rollback()
            raise
        self.assertEqual(len(object_work), 1)

        uow = self.factory.begin()
        try:
            current_confirmed = PostgreSQLRetainedContentLifecycleRepository.confirm_object_deleted(
                work_id=object_work[0].work_id,
                claim_token=object_work[0].claim_token,
                uow=uow,
            )
            uow.commit()
        except BaseException:
            if uow.state == "ACTIVE":
                uow.rollback()
            raise
        self.assertTrue(current_confirmed)

    def test_content_rights_assessment_and_profile_revocation_wait_for_protected_commit(self) -> None:
        command = PersistArticleRevisionCommand(make_metadata(), make_revision())
        revision = command.revision
        self._insert_rights_profile()
        self._insert_rights_assessment(
            reference="metadata-rights-1",
            fingerprint=revision.metadata_scope_fingerprint,
            operation="METADATA_ACCESS",
        )
        self.service._content_rights = PostgreSQLContentRightsVerifier(self.factory)
        append_entered = Event()
        allow_commit = Event()
        revocation_started = {"assessment": Event(), "profile": Event()}
        revocation_completed = {"assessment": Event(), "profile": Event()}
        app_names = {
            key: f"geni-poc-rights-{key}-{uuid.uuid4().hex}"
            for key in ("assessment", "profile")
        }

        class BlockingRevisionRepository(PostgreSQLArticleRevisionRepository):
            def append_revision(
                self,
                article_id: str,
                revision: PersistArticleRevision,
                expected_article_version: str | None,
                uow: UnitOfWork,
            ):
                record = super().append_revision(
                    article_id,
                    revision,
                    expected_article_version,
                    uow,
                )
                append_entered.set()
                if not allow_commit.wait(timeout=10):
                    raise TimeoutError("Test did not release the rights-protected transaction.")
                return record

        def revoke(kind: str) -> None:
            connection = psycopg.connect(DATABASE_URL)
            try:
                connection.execute(
                    sql.SQL("SET search_path TO {}").format(
                        sql.Identifier(self.schema)
                    )
                )
                connection.execute(
                    "SELECT set_config('application_name', %s, false)",
                    (app_names[kind],),
                )
                revocation_started[kind].set()
                if kind == "assessment":
                    connection.execute(
                        """
                        UPDATE poc_content_rights_assessments
                        SET status = 'REVOKED', version = version + 1
                        WHERE assessment_reference = 'metadata-rights-1'
                        """
                    )
                else:
                    connection.execute(
                        """
                        UPDATE poc_source_rights_profiles
                        SET status = 'REVOKED', version = version + 1
                        WHERE rights_profile_reference = 'profile-test'
                        """
                    )
                connection.commit()
            finally:
                connection.close()
                revocation_completed[kind].set()

        self.service._revisions = BlockingRevisionRepository(self.factory)
        with ThreadPoolExecutor(max_workers=3) as executor:
            service_future = executor.submit(self.service.execute, command)
            self.assertTrue(append_entered.wait(timeout=10))
            revocation_futures = {
                kind: executor.submit(revoke, kind)
                for kind in ("assessment", "profile")
            }
            try:
                for kind in ("assessment", "profile"):
                    self.assertTrue(revocation_started[kind].wait(timeout=5))
                deadline = monotonic() + 5
                blocked = {"assessment": False, "profile": False}
                while monotonic() < deadline and not all(blocked.values()):
                    rows = self.admin.execute(
                        """
                        SELECT application_name, wait_event_type
                        FROM pg_stat_activity
                        WHERE application_name = ANY(%s)
                        """,
                        (list(app_names.values()),),
                    ).fetchall()
                    for app_name, wait_type in rows:
                        for kind in app_names:
                            if app_name == app_names[kind] and wait_type == "Lock":
                                blocked[kind] = True
                    if any(revocation_completed[kind].is_set() for kind in blocked if not blocked[kind]):
                        break
                    sleep(0.01)
                self.assertEqual(blocked, {"assessment": True, "profile": True})
            finally:
                allow_commit.set()
            result = service_future.result(timeout=15)
            for future in revocation_futures.values():
                future.result(timeout=15)

        self.assertTrue(result.created)
        self.assertTrue(all(event.is_set() for event in revocation_completed.values()))
        statuses = self.admin.execute(
            sql.SQL(
                """
                SELECT
                    (SELECT status FROM {}.poc_content_rights_assessments
                     WHERE assessment_reference = 'metadata-rights-1'),
                    (SELECT status FROM {}.poc_source_rights_profiles
                     WHERE rights_profile_reference = 'profile-test')
                """
            ).format(sql.Identifier(self.schema), sql.Identifier(self.schema))
        ).fetchone()
        self.assertEqual(statuses, ("REVOKED", "REVOKED"))
        self.assertEqual(self._counts(), (1, 1, 1))


    def test_fixture_aggregate_writes_rollback_as_one_unit(self) -> None:
        """Evidence, Analysis, and Report writes share one caller-owned PoC UoW."""
        persisted = self.service.execute(
            PersistArticleRevisionCommand(
                make_metadata(key="atomic-fixture-aggregate-slice"),
                make_revision("Synthetic policy event for aggregate atomicity"),
            )
        )
        event_id = str(uuid.uuid4())
        event_uow = self.factory.begin()
        try:
            event_uow.connection.execute(
                "INSERT INTO events (event_id) VALUES (%s)",
                (uuid.UUID(event_id),),
            )
            event_uow.commit()
        except BaseException:
            event_uow.rollback()
            raise

        evidence_input = EvidenceAppendFixture(
            evidence_id="fixture-evidence-atomicity",
            origin_type="SYNTHETIC_FIXTURE",
            source_reference="synthetic://fixture/aggregate-atomicity",
            evidence_text="Synthetic evidence only; no external source content.",
            rights_assessment_references=("fixture-rights:atomicity-test-only",),
            observed_at=NOW,
            location_uri="synthetic://fixture/aggregate-atomicity/location-1",
        )
        evidence_fixture = EvidenceFixture(
            evidence_id=evidence_input.evidence_id,
            source_reference=evidence_input.source_reference,
            origin=evidence_input.origin_type,
            rights_assessment_reference=evidence_input.rights_assessment_references[0],
        )
        analyses = tuple(
            AnalysisFixture(
                analysis_id=str(uuid.uuid4()),
                event_id=event_id,
                analysis_type=kind,
                version="fixture-analysis-version-1",
                content=f"Synthetic supplied assessment for {kind.value}; no conclusion asserted.",
                structured_output_json=json.dumps(
                    {"fixture_only": True, "uncertainty": "not_established"},
                    sort_keys=True,
                ),
                schema_version="fixture-analysis-schema-v1",
                methodology_version="fixture-methodology-v1",
                confidence=None,
                evidence_uses=(
                    EvidenceUse(evidence_input.evidence_id, EvidenceUsage.CONTEXT),
                ),
                article_revision_ids=(persisted.revision_id,),
            )
            for kind in AssessmentType
        )
        report = build_fixture_report(
            ReportRequest(
                report_id=str(uuid.uuid4()),
                version="fixture-report-version-atomic",
                report_type="SYNTHETIC_EVENT_REPORT",
                report_scope=f"event:{event_id}",
                title="Synthetic aggregate atomicity test",
                language="en",
                template_version="fixture-report-template-v1",
                generated_at=NOW,
                event_ids=(event_id,),
                article_revision_ids=(persisted.revision_id,),
                analyses=analyses,
                evidence=(evidence_fixture,),
            )
        )

        evidence_repository = PostgreSQLEvidenceRepository(self.factory)
        analysis_repository = PostgreSQLAnalysisRepository(self.factory)
        report_repository = PostgreSQLReportRepository(self.factory)
        bad_manifest = json.loads(report.content_manifest_json)
        bad_manifest["report_analysis_links"][0]["analysis_id"] = str(uuid.uuid4())
        invalid_report = replace(
            report,
            report_id=str(uuid.uuid4()),
            content_manifest_json=json.dumps(bad_manifest, sort_keys=True),
        )

        aggregate_uow = self.factory.begin()
        try:
            evidence_repository.append_evidence(evidence_input, aggregate_uow)
            for analysis in analyses:
                analysis_repository.append_analysis(analysis, aggregate_uow)
            with self.assertRaises(psycopg.errors.ForeignKeyViolation):
                report_repository.append_report_version(invalid_report, aggregate_uow)
        finally:
            aggregate_uow.rollback()

        self.assertIsNone(evidence_repository.get_by_id(evidence_input.evidence_id))
        for analysis in analyses:
            self.assertIsNone(analysis_repository.get_by_id(analysis.analysis_id))
        self.assertIsNone(report_repository.get_by_id(invalid_report.report_id))
