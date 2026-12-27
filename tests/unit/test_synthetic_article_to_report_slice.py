"""Synthetic end-to-end proof from ArticleRevision persistence to report composition.

The test deliberately uses in-memory adapters and explicitly synthetic fixture
identifiers. It performs no network access, source collection, provider egress,
database persistence, publication, or delivery.
"""

from __future__ import annotations

import json
from dataclasses import replace
from datetime import UTC, datetime

import pytest
from fixture_article_to_report_orchestration import (
    FixtureArticleToReportOrchestrator,
    FixtureAuthorizationAdapter,
    FixtureAuthorizationDecision,
    FixtureReportStore,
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
from test_article_revision_service import (
    FakeArticleRepository,
    FakeArticleRevisionRepository,
    FakeContentRights,
    FakeIdempotency,
    FakeUnitOfWork,
    FakeUnitOfWorkFactory,
    build_service,
    make_metadata,
    make_revision,
)

from global_economic_news_intelligence.application.article_revision_commands import (
    PersistArticleRevisionCommand,
)
from global_economic_news_intelligence.domain.article_revision_contracts import (
    SourceArticleIdentity,
)
from global_economic_news_intelligence.exceptions import ErrorCode, GeniError


def test_synthetic_article_revision_flows_into_evidence_analysis_and_report() -> None:
    service, dependencies = build_service()
    revision = replace(
        make_revision("Synthetic central-bank policy announcement"),
        source_id="fixture-source-1",
        source_article_identity=SourceArticleIdentity(
            "fixture:article:central-bank-001",
            "fixture-source-identity-v1",
        ),
        original_url="https://fixture.invalid/articles/central-bank-001",
        rights_assessment_references=("fixture-rights:metadata-only-allow",),
    )
    command = PersistArticleRevisionCommand(
        metadata=make_metadata(),
        revision=revision,
    )

    persisted = service.execute(command)

    assert persisted.created is True
    assert persisted.article_id == "article-1"
    assert persisted.revision_id == "revision-1"

    evidence = (
        EvidenceFixture(
            evidence_id="fixture-evidence-1",
            source_reference="synthetic://fixture/central-bank-001",
            origin="SYNTHETIC_FIXTURE",
            rights_assessment_reference="fixture-rights:evidence-test-only",
        ),
    )
    analyses = tuple(
        AnalysisFixture(
            analysis_id=f"fixture-analysis-{kind.value.lower()}",
            event_id="fixture-event-1",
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
                EvidenceUse("fixture-evidence-1", EvidenceUsage.CONTEXT),
            ),
            article_revision_ids=(persisted.revision_id,),
        )
        for kind in AssessmentType
    )
    report_request = ReportRequest(
        report_id="fixture-report-1",
        version="fixture-report-version-1",
        report_type="SYNTHETIC_EVENT_REPORT",
        report_scope="event:fixture-event-1",
        title="Synthetic central-bank event report",
        language="en",
        template_version="fixture-report-template-v1",
        generated_at=datetime(2026, 12, 13, 9, 0, tzinfo=UTC),
        event_ids=("fixture-event-1",),
        article_revision_ids=(persisted.revision_id,),
        analyses=analyses,
        evidence=evidence,
    )

    report = build_fixture_report(report_request)
    manifest = json.loads(report.content_manifest_json)

    assert report.generation_status == "GENERATED"
    assert report.article_revision_ids == (persisted.revision_id,)
    assert report.analysis_ids == tuple(sorted(item.analysis_id for item in analyses))
    assert report.evidence_ids == ("fixture-evidence-1",)
    assert manifest["report_article_links"] == [
        {
            "article_revision_id": persisted.revision_id,
            "reference_type": "INPUT",
        }
    ]
    assert len(manifest["report_analysis_links"]) == len(AssessmentType)
    assert len(manifest["report_evidence_links"]) == len(AssessmentType)
    assert all(
        persisted.revision_id in block["article_revision_references"]
        for section in manifest["sections"]
        for block in section["blocks"]
    )
    assert manifest["publication_boundary"].startswith("Fixture report only;")
    assert "fixture.invalid" not in report.content

    # A same-command replay is idempotent and produces the same report fingerprint.
    replayed = service.execute(command)
    replayed_report = build_fixture_report(report_request)

    assert replayed == persisted
    assert replayed_report.input_fingerprint == report.input_fingerprint
    rights = dependencies["rights"]
    assert isinstance(rights, FakeContentRights)
    assert len(rights.metadata_calls) == 4
    assert rights.metadata_calls[0][2] is None
    assert rights.metadata_calls[1][2] is not None
    assert rights.metadata_calls[2][2] is None
    assert rights.metadata_calls[3][2] is not None
    unit_of_work_factory = dependencies["uow_factory"]
    assert isinstance(unit_of_work_factory, FakeUnitOfWorkFactory)
    assert len(unit_of_work_factory.items) == 2
    assert rights.metadata_calls[1][2] is unit_of_work_factory.items[0]
    assert rights.metadata_calls[3][2] is unit_of_work_factory.items[1]
    assert unit_of_work_factory.items[0].committed
    assert not unit_of_work_factory.items[0].rolled_back
    # A verified replay performs the transaction-bound rights check but opens no writes.
    assert not unit_of_work_factory.items[1].committed
    assert unit_of_work_factory.items[1].rolled_back


def _atomic_fixture_inputs(revision_id: str):
    evidence = (
        EvidenceFixture(
            evidence_id="fixture-evidence-atomic",
            source_reference="synthetic://fixture/atomic",
            origin="SYNTHETIC_FIXTURE",
            rights_assessment_reference="fixture-rights:atomic-test-only",
        ),
    )
    analyses = tuple(
        AnalysisFixture(
            analysis_id=f"fixture-analysis-atomic-{kind.value.lower()}",
            event_id="fixture-event-atomic",
            analysis_type=kind,
            version="fixture-analysis-version-atomic-1",
            content=f"Supplied synthetic assessment for {kind.value}.",
            structured_output_json=json.dumps(
                {"fixture_only": True, "assessment_type": kind.value},
                sort_keys=True,
            ),
            schema_version="fixture-analysis-schema-v1",
            methodology_version="fixture-methodology-v1",
            confidence=None,
            evidence_uses=(EvidenceUse("fixture-evidence-atomic", EvidenceUsage.CONTEXT),),
            article_revision_ids=(revision_id,),
        )
        for kind in AssessmentType
    )

    def request(revision: str) -> ReportRequest:
        return ReportRequest(
            report_id="fixture-report-atomic",
            version="fixture-report-version-1",
            report_type="SYNTHETIC_EVENT_REPORT",
            report_scope="event:fixture-event-atomic",
            title="Synthetic atomic fixture report",
            language="en",
            template_version="fixture-report-template-v1",
            generated_at=datetime(2026, 12, 13, 9, 0, tzinfo=UTC),
            event_ids=("fixture-event-atomic",),
            article_revision_ids=(revision,),
            analyses=analyses,
            evidence=evidence,
        )
    return evidence, analyses, request


def test_synthetic_article_to_report_commits_all_fixture_writes_in_one_uow() -> None:
    service, dependencies = build_service()
    store = FixtureReportStore()
    orchestrator = FixtureArticleToReportOrchestrator(
        article_revisions=service, dependencies=dependencies, report_store=store
    )
    evidence, analyses, request = _atomic_fixture_inputs("revision-1")

    result = orchestrator.execute(
        PersistArticleRevisionCommand(
            metadata=make_metadata(),
            revision=replace(
                make_revision("Synthetic atomic orchestration input"),
                source_id="fixture-source-atomic",
                source_article_identity=SourceArticleIdentity(
                    "fixture:atomic:article-1", "fixture-source-identity-v1"
                ),
                original_url="https://fixture.invalid/atomic/1",
                rights_assessment_references=("fixture-rights:metadata-only-allow",),
            ),
        ),
        evidence=evidence,
        analyses=analyses,
        report_request_factory=request,
    )

    factory = dependencies["uow_factory"]
    assert isinstance(factory, FakeUnitOfWorkFactory)
    assert len(factory.items) == 1
    assert factory.items[0].committed
    assert not factory.items[0].rolled_back
    assert result.revision_id == "revision-1"
    assert result.report.generation_status == "GENERATED"
    assert set(store.evidence) == {item.evidence_id for item in evidence}
    assert set(store.analyses) == {item.analysis_id for item in analyses}
    assert set(store.reports) == {"fixture-report-atomic"}


@pytest.mark.parametrize("stage", ["article", "evidence", "analysis", "report"])
def test_synthetic_article_to_report_rolls_back_every_write_on_child_failure(stage: str) -> None:
    service, dependencies = build_service()
    store = FixtureReportStore()
    orchestrator = FixtureArticleToReportOrchestrator(
        article_revisions=service, dependencies=dependencies, report_store=store
    )
    evidence, analyses, request = _atomic_fixture_inputs("revision-1")
    command = PersistArticleRevisionCommand(
        metadata=make_metadata(),
        revision=replace(
            make_revision("Synthetic rollback orchestration input"),
            source_id="fixture-source-rollback",
            source_article_identity=SourceArticleIdentity(
                "fixture:rollback:article-1", "fixture-source-identity-v1"
            ),
            original_url="https://fixture.invalid/rollback/1",
            rights_assessment_references=("fixture-rights:metadata-only-allow",),
        ),
    )

    with pytest.raises(RuntimeError, match="injected failure"):
        orchestrator.execute(
            command,
            evidence=evidence,
            analyses=analyses,
            report_request_factory=request,
            fail_after=stage,
        )

    factory = dependencies["uow_factory"]
    assert isinstance(factory, FakeUnitOfWorkFactory)
    assert len(factory.items) == 1
    assert not factory.items[0].committed
    assert factory.items[0].rolled_back
    articles = dependencies["articles"]
    revisions = dependencies["revisions"]
    idempotency = dependencies["idempotency"]
    assert isinstance(articles, FakeArticleRepository)
    assert isinstance(revisions, FakeArticleRevisionRepository)
    assert isinstance(idempotency, FakeIdempotency)
    assert articles.items == {}
    assert revisions.current == {}
    assert idempotency.entries == {}
    assert store.evidence == {}
    assert store.analyses == {}
    assert store.reports == {}


@pytest.mark.parametrize(
    "decision",
    [FixtureAuthorizationDecision.DENY, FixtureAuthorizationDecision.REQUIRES_REVIEW],
)
def test_synthetic_authorization_denial_and_review_required_fail_closed(decision) -> None:
    authorization = FixtureAuthorizationAdapter(decision)
    service, dependencies = build_service(authorization=authorization)
    store = FixtureReportStore()
    orchestrator = FixtureArticleToReportOrchestrator(
        article_revisions=service, dependencies=dependencies, report_store=store
    )
    evidence, analyses, request = _atomic_fixture_inputs("revision-1")
    command = PersistArticleRevisionCommand(
        metadata=make_metadata(),
        revision=replace(
            make_revision("Synthetic authorization gate"),
            source_id="fixture-source-auth",
            source_article_identity=SourceArticleIdentity(
                "fixture:auth:article-1", "fixture-source-identity-v1"
            ),
            original_url="https://fixture.invalid/auth/1",
            rights_assessment_references=("fixture-rights:metadata-only-allow",),
        ),
    )

    with pytest.raises(GeniError) as exc:
        orchestrator.execute(
            command,
            evidence=evidence,
            analyses=analyses,
            report_request_factory=request,
        )

    assert exc.value.code is ErrorCode.AUTHORIZATION_DENIED
    factory = dependencies["uow_factory"]
    assert isinstance(factory, FakeUnitOfWorkFactory)
    assert factory.items == []
    assert store.evidence == {}
    assert store.analyses == {}
    assert store.reports == {}


def test_synthetic_orchestration_replay_returns_existing_report_without_duplicates() -> None:
    service, dependencies = build_service()
    store = FixtureReportStore()
    orchestrator = FixtureArticleToReportOrchestrator(
        article_revisions=service, dependencies=dependencies, report_store=store
    )
    evidence, analyses, request = _atomic_fixture_inputs("revision-1")
    command = PersistArticleRevisionCommand(
        metadata=make_metadata(),
        revision=replace(
            make_revision("Synthetic idempotent orchestration input"),
            source_id="fixture-source-replay",
            source_article_identity=SourceArticleIdentity(
                "fixture:replay:article-1", "fixture-source-identity-v1"
            ),
            original_url="https://fixture.invalid/replay/1",
            rights_assessment_references=("fixture-rights:metadata-only-allow",),
        ),
    )

    first = orchestrator.execute(
        command,
        evidence=evidence,
        analyses=analyses,
        report_request_factory=request,
    )
    replay = orchestrator.execute(
        command,
        evidence=evidence,
        analyses=analyses,
        report_request_factory=request,
    )

    factory = dependencies["uow_factory"]
    assert isinstance(factory, FakeUnitOfWorkFactory)
    assert len(factory.items) == 2
    assert factory.items[0].committed
    assert factory.items[1].rolled_back
    assert not factory.items[1].committed
    assert replay == first
    assert len(store.evidence) == len(evidence)
    assert len(store.analyses) == len(analyses)
    assert len(store.reports) == 1


def test_synthetic_orchestration_replay_rejects_changed_report_payload() -> None:
    service, dependencies = build_service()
    store = FixtureReportStore()
    orchestrator = FixtureArticleToReportOrchestrator(
        article_revisions=service, dependencies=dependencies, report_store=store
    )
    evidence, analyses, request = _atomic_fixture_inputs("revision-1")
    command = PersistArticleRevisionCommand(
        metadata=make_metadata(),
        revision=replace(
            make_revision("Synthetic conflicting replay input"),
            source_id="fixture-source-conflict",
            source_article_identity=SourceArticleIdentity(
                "fixture:conflict:article-1", "fixture-source-identity-v1"
            ),
            original_url="https://fixture.invalid/conflict/1",
            rights_assessment_references=("fixture-rights:metadata-only-allow",),
        ),
    )
    orchestrator.execute(
        command, evidence=evidence, analyses=analyses,
        report_request_factory=request,
    )
    changed_analyses = (
        replace(analyses[0], content="Changed synthetic assessment."),
        *analyses[1:],
    )

    def conflicting_request(revision_id: str) -> ReportRequest:
        original = request(revision_id)
        return replace(original, analyses=changed_analyses)

    with pytest.raises(ValueError, match="idempotency replay conflicts"):
        orchestrator.execute(
            command, evidence=evidence, analyses=changed_analyses,
            report_request_factory=conflicting_request,
        )

    factory = dependencies["uow_factory"]
    assert isinstance(factory, FakeUnitOfWorkFactory)
    assert len(factory.items) == 2
    assert factory.items[0].committed
    assert factory.items[1].rolled_back
    assert len(store.reports) == 1
    assert store.analyses == {item.analysis_id: item for item in analyses}


def test_synthetic_orchestration_rejects_stale_report_version_on_replay() -> None:
    service, dependencies = build_service()
    store = FixtureReportStore()
    orchestrator = FixtureArticleToReportOrchestrator(
        article_revisions=service, dependencies=dependencies, report_store=store
    )
    evidence, analyses, request = _atomic_fixture_inputs("revision-1")
    command = PersistArticleRevisionCommand(
        metadata=make_metadata(),
        revision=replace(
            make_revision("Synthetic stale-version replay input"),
            source_id="fixture-source-stale-version",
            source_article_identity=SourceArticleIdentity(
                "fixture:stale-version:article-1", "fixture-source-identity-v1"
            ),
            original_url="https://fixture.invalid/stale-version/1",
            rights_assessment_references=("fixture-rights:metadata-only-allow",),
        ),
    )
    first = orchestrator.execute(
        command, evidence=evidence, analyses=analyses,
        report_request_factory=request,
    )

    def stale_version_request(revision_id: str) -> ReportRequest:
        return replace(request(revision_id), version="fixture-report-version-0")

    with pytest.raises(ValueError, match="idempotency replay conflicts"):
        orchestrator.execute(
            command, evidence=evidence, analyses=analyses,
            report_request_factory=stale_version_request,
        )

    factory = dependencies["uow_factory"]
    assert isinstance(factory, FakeUnitOfWorkFactory)
    assert len(factory.items) == 2
    assert factory.items[0].committed
    assert factory.items[1].rolled_back
    assert store.reports == {first.report.report_id: first.report}


def test_synthetic_orchestration_rolls_back_unclosed_evidence_provenance() -> None:
    service, dependencies = build_service()
    store = FixtureReportStore()
    orchestrator = FixtureArticleToReportOrchestrator(
        article_revisions=service, dependencies=dependencies, report_store=store
    )
    evidence, analyses, request = _atomic_fixture_inputs("revision-1")
    broken_analysis = replace(
        analyses[0],
        evidence_uses=(EvidenceUse("fixture-evidence-not-appended", EvidenceUsage.CONTEXT),),
    )
    broken_analyses = (broken_analysis, *analyses[1:])
    command = PersistArticleRevisionCommand(
        metadata=make_metadata(),
        revision=replace(
            make_revision("Synthetic provenance-closure rollback input"),
            source_id="fixture-source-provenance-closure",
            source_article_identity=SourceArticleIdentity(
                "fixture:provenance-closure:article-1", "fixture-source-identity-v1"
            ),
            original_url="https://fixture.invalid/provenance-closure/1",
            rights_assessment_references=("fixture-rights:metadata-only-allow",),
        ),
    )

    with pytest.raises(ValueError, match="missing evidence"):
        orchestrator.execute(
            command, evidence=evidence, analyses=broken_analyses,
            report_request_factory=lambda revision_id: replace(
                request(revision_id), analyses=broken_analyses
            ),
        )

    factory = dependencies["uow_factory"]
    assert isinstance(factory, FakeUnitOfWorkFactory)
    assert len(factory.items) == 1
    assert factory.items[0].rolled_back
    assert not factory.items[0].committed
    articles = dependencies["articles"]
    revisions = dependencies["revisions"]
    idempotency = dependencies["idempotency"]
    assert isinstance(articles, FakeArticleRepository)
    assert isinstance(revisions, FakeArticleRevisionRepository)
    assert isinstance(idempotency, FakeIdempotency)
    assert articles.items == {}
    assert revisions.current == {}
    assert idempotency.entries == {}
    assert store.evidence == {}
    assert store.analyses == {}
    assert store.reports == {}


def test_synthetic_article_to_report_rolls_back_all_writes_when_commit_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fail_commit(_self: FakeUnitOfWork):
        raise RuntimeError("injected commit failure")

    monkeypatch.setattr(FakeUnitOfWork, "commit", fail_commit)
    service, dependencies = build_service()
    store = FixtureReportStore()
    orchestrator = FixtureArticleToReportOrchestrator(
        article_revisions=service, dependencies=dependencies, report_store=store
    )
    evidence, analyses, request = _atomic_fixture_inputs("revision-1")
    command = PersistArticleRevisionCommand(
        metadata=make_metadata(),
        revision=replace(
            make_revision("Synthetic commit-failure rollback input"),
            source_id="fixture-source-commit-failure",
            source_article_identity=SourceArticleIdentity(
                "fixture:commit-failure:article-1", "fixture-source-identity-v1"
            ),
            original_url="https://fixture.invalid/commit-failure/1",
            rights_assessment_references=("fixture-rights:metadata-only-allow",),
        ),
    )

    with pytest.raises(RuntimeError, match="injected commit failure"):
        orchestrator.execute(
            command,
            evidence=evidence,
            analyses=analyses,
            report_request_factory=request,
        )

    factory = dependencies["uow_factory"]
    assert isinstance(factory, FakeUnitOfWorkFactory)
    assert len(factory.items) == 1
    assert not factory.items[0].committed
    assert factory.items[0].rolled_back
    articles = dependencies["articles"]
    revisions = dependencies["revisions"]
    idempotency = dependencies["idempotency"]
    assert isinstance(articles, FakeArticleRepository)
    assert isinstance(revisions, FakeArticleRevisionRepository)
    assert isinstance(idempotency, FakeIdempotency)
    assert articles.items == {}
    assert revisions.current == {}
    assert idempotency.entries == {}
    assert store.evidence == {}
    assert store.analyses == {}
    assert store.reports == {}


@pytest.mark.parametrize("changed_input", ["evidence", "analysis"])
def test_synthetic_orchestration_replay_rejects_changed_child_arguments(
    changed_input: str,
) -> None:
    service, dependencies = build_service()
    store = FixtureReportStore()
    orchestrator = FixtureArticleToReportOrchestrator(
        article_revisions=service, dependencies=dependencies, report_store=store
    )
    evidence, analyses, request = _atomic_fixture_inputs("revision-1")
    command = PersistArticleRevisionCommand(
        metadata=make_metadata(),
        revision=replace(
            make_revision("Synthetic changed child replay input"),
            source_id=f"fixture-source-replay-child-{changed_input}",
            source_article_identity=SourceArticleIdentity(
                f"fixture:replay-child:{changed_input}", "fixture-source-identity-v1"
            ),
            original_url=f"https://fixture.invalid/replay-child/{changed_input}",
            rights_assessment_references=("fixture-rights:metadata-only-allow",),
        ),
    )
    first = orchestrator.execute(
        command, evidence=evidence, analyses=analyses,
        report_request_factory=request,
    )

    replay_evidence = evidence
    replay_analyses = analyses
    if changed_input == "evidence":
        replay_evidence = (
            replace(evidence[0], source_reference="synthetic://fixture/changed"),
        )
    else:
        replay_analyses = (
            replace(analyses[0], content="Changed child analysis argument."),
            *analyses[1:],
        )

    # The factory intentionally keeps the original persisted report inputs. The
    # replay arguments must still be bound to that report, not silently ignored.
    with pytest.raises(ValueError, match="report inputs must equal the child fixture writes"):
        orchestrator.execute(
            command, evidence=replay_evidence, analyses=replay_analyses,
            report_request_factory=request,
        )

    factory = dependencies["uow_factory"]
    assert isinstance(factory, FakeUnitOfWorkFactory)
    assert len(factory.items) == 2
    assert factory.items[0].committed
    assert factory.items[1].rolled_back
    assert not factory.items[1].committed
    assert store.reports == {first.report.report_id: first.report}
    assert store.evidence == {item.evidence_id: item for item in evidence}
    assert store.analyses == {item.analysis_id: item for item in analyses}
