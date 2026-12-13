"""Application persistence ports for the GENI first-slice use cases.

These are technology-neutral Protocols. They define transaction participation
without selecting a database, ORM, driver, or migration system.
"""

from __future__ import annotations

from typing import Protocol, TypeVar, runtime_checkable

from global_economic_news_intelligence.domain.article_revision_contracts import (
    ArticleRevisionRecord,
    PersistArticleRevision,
    SourceArticleIdentity,
)
from global_economic_news_intelligence.domain.contracts import Page, UnitOfWork
from global_economic_news_intelligence.domain.duplicate_contracts import (
    AppendDuplicateCandidate,
    AppendDuplicateDecision,
)
from global_economic_news_intelligence.domain.event_match_contracts import (
    ActivateArticleEventLink,
    AppendEventMatchDecision,
    CreateEventMatchCase,
    DeactivateArticleEventLink,
    EvaluateEventMatchCandidate,
)
from global_economic_news_intelligence.domain.source_contracts import SourceRecord

ArticleT = TypeVar("ArticleT")


@runtime_checkable
class SourceRepository(Protocol):
    """Read-only Source configuration port for authorized registry queries.

    Collection eligibility is configuration state, not content-access rights.
    Mutation and collection-query DTOs remain gated until their field-level
    contracts and authorization/SSRF policies are approved.
    """

    def get_by_id(self, source_id: str) -> SourceRecord | None:
        """Return one configured Source snapshot without exposing secrets."""
        ...



@runtime_checkable
class ArticleRepository(Protocol[ArticleT]):
    """Current Article projection port used by ArticleRevisionService.

    The Article domain record remains defined by the approved domain model;
    this generic port does not invent its fields or a concrete persistence type.
    """

    def get_by_id(self, article_id: str, uow: UnitOfWork) -> ArticleT | None:
        """Read the current projection using the caller's active transaction."""
        ...

    def find_by_source_identity(
        self,
        source_id: str,
        external_identity: SourceArticleIdentity,
        uow: UnitOfWork,
    ) -> ArticleT | None:
        """Resolve the stable source identity tuple, never the mutable canonical URL.

        Implementations key on source_id, canonical_source_identifier, and
        normalization_version. canonical_url is a mutable secondary routing hint,
        not part of identity equality; collisions must return CONFLICT, never merge.
        """
        ...

    def save_projection(
        self,
        article: ArticleT,
        expected_version: str | None,
        uow: UnitOfWork,
    ) -> ArticleT:
        """Save the projection in the caller's revision transaction; never commit."""
        ...


class ArticleRevisionRepository(Protocol):
    """Append-only ArticleRevision persistence port."""

    def get_by_id(self, revision_id: str) -> ArticleRevisionRecord | None:
        """Return one immutable revision by its server-owned ID."""
        ...

    def get_current_for_article(
        self, article_id: str, uow: UnitOfWork
    ) -> ArticleRevisionRecord | None:
        """Read the current revision through the caller's active transaction."""
        ...

    def find_current_by_revision_fingerprint(
        self,
        article_id: str,
        revision_fingerprint: str,
        schema_version: str,
        uow: UnitOfWork,
    ) -> ArticleRevisionRecord | None:
        """Return the current revision only when its fingerprint/version match."""
        ...

    def append_revision(
        self,
        article_id: str,
        revision: PersistArticleRevision,
        expected_article_version: str | None,
        uow: UnitOfWork,
    ) -> ArticleRevisionRecord:
        """Append a new immutable revision inside the caller's UnitOfWork.

        The ArticleRevisionService coordinates this write with the Article
        projection update through ArticleRepository in the same UnitOfWork.
        Implementations must not commit the supplied UnitOfWork themselves.
        """
        ...


EvidenceT = TypeVar("EvidenceT")
AppendEvidenceT = TypeVar("AppendEvidenceT", contravariant=True)
EvidenceSubjectT = TypeVar("EvidenceSubjectT", contravariant=True)
EvidenceListQueryT = TypeVar("EvidenceListQueryT", contravariant=True)
AnalysisT = TypeVar("AnalysisT")
AppendAnalysisT = TypeVar("AppendAnalysisT", contravariant=True)
AnalysisTypeT = TypeVar("AnalysisTypeT", contravariant=True)
AnalysisListQueryT = TypeVar("AnalysisListQueryT", contravariant=True)
ReportT = TypeVar("ReportT", covariant=True)
ReportSubjectT = TypeVar("ReportSubjectT", contravariant=True)
AppendReportVersionT = TypeVar("AppendReportVersionT", contravariant=True)


@runtime_checkable
class EvidenceRepository(
    Protocol[EvidenceT, AppendEvidenceT, EvidenceSubjectT, EvidenceListQueryT]
):
    """Evidence aggregate port; child EvidenceLocation writes share the UnitOfWork.

    The generic parameters deliberately keep the still-open Evidence, subject,
    and query DTO schemas opaque. Implementations must not infer origin or
    evidence-type vocabularies from this persistence boundary.
    """

    def get_by_id(self, evidence_id: str) -> EvidenceT | None:
        """Return permitted evidence metadata and provenance references."""
        ...

    def append_evidence(
        self, evidence: AppendEvidenceT, uow: UnitOfWork
    ) -> EvidenceT:
        """Append evidence and its locations atomically; never commit the UoW."""
        ...

    def list_for_subject(
        self, subject: EvidenceSubjectT, query: EvidenceListQueryT
    ) -> Page[EvidenceT]:
        """Return a bounded, stable, access-controlled page for one subject."""
        ...


@runtime_checkable
class AnalysisRepository(
    Protocol[AnalysisT, AppendAnalysisT, AnalysisTypeT, AnalysisListQueryT]
):
    """Append-only Analysis aggregate port.

    AnalysisInput and AnalysisEvidenceLink persistence belongs to this
    aggregate boundary and the caller's UnitOfWork. Analysis methodology and
    per-type structured-output schemas remain separate policy contracts.
    """

    def get_by_id(self, analysis_id: str) -> AnalysisT | None:
        """Return one immutable analysis and its version metadata."""
        ...

    def append_analysis(
        self, command: AppendAnalysisT, uow: UnitOfWork
    ) -> AnalysisT:
        """Append the analysis and exact input/evidence links atomically."""
        ...

    def list_for_event(
        self,
        event_id: str,
        analysis_type: AnalysisTypeT,
        query: AnalysisListQueryT,
    ) -> Page[AnalysisT]:
        """Return a bounded page for exactly one event and analysis type."""
        ...


@runtime_checkable
class ReportRepository(Protocol[ReportT, ReportSubjectT, AppendReportVersionT]):
    """Immutable Report-version aggregate port.

    The content manifest and all event/article/analysis/evidence links are
    persisted atomically by this aggregate in the supplied UnitOfWork.
    This port does not authorize publication or delivery.
    """

    def get_by_id(self, report_id: str) -> ReportT | None:
        """Return the exact immutable report version."""
        ...

    def get_latest_for_subject(self, subject: ReportSubjectT) -> ReportT | None:
        """Return the latest version for a subject without mutating history."""
        ...

    def append_report_version(
        self, command: AppendReportVersionT, uow: UnitOfWork
    ) -> ReportT:
        """Append one report version and its complete provenance links atomically."""
        ...




@runtime_checkable
class EventMatchRepository(Protocol):
    """Transaction-bound EventMatch case, evaluation, decision, and link port."""

    def create_case(self, command: CreateEventMatchCase, uow: UnitOfWork) -> str:
        """Create a case scoped to one exact ArticleRevision."""
        ...

    def evaluate_candidate(
        self, command: EvaluateEventMatchCandidate, uow: UnitOfWork
    ) -> str:
        """Append one immutable candidate evaluation; never decide a match."""
        ...

    def append_decision(
        self, command: AppendEventMatchDecision, uow: UnitOfWork
    ) -> str:
        """Append a linear decision and update the effective case pointer atomically."""
        ...

    def activate_link(self, command: ActivateArticleEventLink, uow: UnitOfWork) -> str:
        """Activate only from the effective MATCH decision and expected case version."""
        ...

    def deactivate_link(self, command: DeactivateArticleEventLink, uow: UnitOfWork) -> None:
        """Append a deactivation from the effective successor decision."""
        ...


@runtime_checkable
class DuplicateRepository(Protocol):
    """Pairwise duplicate candidate and immutable decision-history port."""

    def append_candidate(self, command: AppendDuplicateCandidate, uow: UnitOfWork) -> str:
        """Append an immutable pairwise candidate evaluation; do not cluster or merge."""
        ...

    def append_decision(self, command: AppendDuplicateDecision, uow: UnitOfWork) -> str:
        """Append a linear decision successor for exactly one candidate."""
        ...


@runtime_checkable
class OperationIdempotencyRepository(Protocol):
    """Generic atomic idempotency port for non-ArticleRevision application commands."""

    def claim(
        self,
        *,
        scope: str,
        key: str,
        request_fingerprint: str,
        uow: UnitOfWork,
    ) -> str | None:
        """Claim a key or return the resource ID from an identical completed retry."""
        ...

    def complete(
        self,
        *,
        scope: str,
        key: str,
        request_fingerprint: str,
        resource_id: str,
        uow: UnitOfWork,
    ) -> None:
        """Persist the resource ID in the same UnitOfWork as the operation."""
        ...
