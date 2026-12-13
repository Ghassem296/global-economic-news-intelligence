# GENI-FOUNDATION-017 — Executable Foundation and Domain Lifecycle Contracts

**Project:** Global Economic News Intelligence  
**Document ID:** GENI-FOUNDATION-017  
**Version:** 3.10  
**Status:** Proposed — Executable baseline; architecture approval remains governed by ADRs  
**Owner:** Project Owner  
**Last Updated:** 2026-12-13

---

## 1. Purpose

This document records the first executable repository baseline and the normative lifecycle behavior implemented by the pure domain policy module. It closes selected ambiguities in Document 15 for implementation and test purposes. It does not accept any Proposed ADR, authorize external processing, or grant source-content rights.

The code is the executable expression of the lifecycle rules below. A change to a rule must update this document, the implementation, and its tests in the same change.

## 2. Runtime and package baseline

The initial development foundation uses:

- Python 3.15 only, enforced by `pyproject.toml` (`requires-python = ">=3.15,<3.16"`), `.python-version`, and the Application CI matrix.
- A setuptools-based pyproject package with the build backend pinned to `setuptools==84.2.1`.
- uv 0.13.9 as the pinned project package manager, with the complete Python 3.15 dependency resolution committed in `uv.lock`.
- No runtime third-party dependencies in the domain foundation.
- Validated environment/log-level configuration, safe machine-classifiable errors, and allowlisted structured JSON logging. Non-finite numeric metadata is omitted and JSON serialization rejects NaN/infinity values.
- pytest, Ruff, and mypy as development tools.
- GitHub Actions for application CI.

The Python 3.15-only runtime range, uv 0.13.9 package manager, and setuptools 84.2.1 build backend are implementation baseline choices for this foundation. The committed lockfile is checked and installed in Application CI using locked mode; the main-branch workflow also runs Ruff, mypy, and pytest. Python 3.12 and 3.13 are not supported project runtimes. These choices do not settle database, LLM provider, source acquisition, or deployment architecture. The runtime baseline should be revisited when security support windows or dependency requirements change.

## 3. Dependency boundaries

The initial package root is src/global_economic_news_intelligence.

- domain contains pure invariants and policies; it must not import infrastructure, transport, provider SDKs, or configuration.
- application will orchestrate domain policies and enforce authorization.
- infrastructure will implement persistence and external adapters behind contracts.
- tests/unit verifies pure behavior without external services.
- Integration and end-to-end tests must use controlled fixtures and must not access production sources by default.

The initial code creates the package, CLI, validated configuration, safe error primitives, scalar-allowlisted structured logging, pure workflow lifecycle policies, and an automated test that prevents infrastructure/provider dependencies from entering the domain layer. Directories for future capabilities are created when an implemented use case requires them.

Payload contracts share dependency-free field validators (`require_text`, `require_aware_instant`, `require_optional_finite_decimal`) from `domain/validation.py`, so identical invalid fields report identical errors. Contract-specific checks (for example the Unicode and JCS-safe-integer rules of the ArticleRevision payload) remain local to their contract.

### 3.1 ArticleRevision payload contract

The pure domain package now includes `domain/article_revision_contracts.py` and its unit tests. The contract defines the revision-level `ContentAvailability` vocabulary (`available`, `partial`, `metadata-only`, `unavailable`), requires at least one immutable rights-assessment reference for every revision because metadata access/preservation must be authorized even when full text is absent, enforces that metadata-only/unavailable revisions persist no content reference/hash/content-normalization version, validates SHA-256 content hashes for retained full/partial content, and computes three separate fingerprints: semantic `revision_fingerprint`, `metadata_scope_fingerprint`, and `retained_content_scope_fingerprint`. The semantic fingerprint v1 remains the current-revision change detector. The metadata rights scope uses `article-metadata-rights-scope-v1` and covers source identity plus normalized title, summary, author, language, publication timestamp and the complete immutable permission-filtered metadata mapping; routing hints, storage references, content bytes and runtime/audit fields are excluded. The retained-content rights scope uses `article-retained-content-rights-scope-v1` and binds source identity, available/partial state, exact retained-content SHA-256 and normalization version; it is `None` for metadata-only/unavailable revisions and excludes the storage locator. Both rights manifests use the restricted deterministic JCS serializer and lowercase SHA-256 output, with schema-version changes required for field-set changes. The contract also snapshots the source-reported author and includes it in the semantic fingerprint, validates source identity shape/version and credential-free absolute HTTP(S) URLs (rejecting embedded userinfo, credential-like query keys, fragments, invalid ports, Unicode whitespace, control/format characters and backslashes), millisecond-precision timezone-aware timestamps, unique immutable rights-assessment references, and deeply immutable JCS-safe metadata.

This is a payload/fingerprint contract only. It does not choose or execute production source-identity canonicalization, decide whether a rights assessment allows an operation, manage retention expiry/deletion or rights revocation, or persist an Article/ArticleRevision aggregate. The source adapter must provide the versioned source identity and only permission-filtered semantic metadata; the application/repository layer must compare the computed fingerprint with the current revision under optimistic concurrency. A null content hash is expected for metadata-only/unavailable revisions and is never used as an idempotency key.

### 3.2 ArticleRevision application command envelope

The application package now includes `application/article_revision_commands.py` and its unit tests. `PersistArticleRevisionCommand` composes the common `CommandMetadata` envelope with the typed `PersistArticleRevision` payload and an optional target Article ID. The expected aggregate version is carried only by `CommandMetadata`, never duplicated on the command. Create requests have no target Article ID or expected version; updates require both. The envelope keeps application authorization separate from source-content rights-assessment references.

The command is consumed by the executable `application/article_revision_service.py` orchestration. The service performs command authorization, fail-closed metadata/content-rights checks through injected verifiers, command-fingerprint idempotency coordination, current-revision comparison, append-only revision creation, and Article projection refresh/update within one caller-owned UnitOfWork. It deliberately depends on application ports rather than a database or provider SDK. For an explicit Article update, the service compares the caller's expected aggregate version with the loaded Article version before current-revision reuse or projection refresh; stale commands fail with `STALE_VERSION`, including semantic no-op retries that use a new idempotency key. New Article projection `created_at` values come from the trusted application Clock; source `observed_at` remains provenance only. The service also rejects a current-revision record whose `article_id` differs from the addressed Article and preserves the deeply immutable metadata mapping when building the Article projection. Durable idempotency storage, concrete authorization and rights-assessment adapters, repository/UnitOfWork implementations, and transaction/concurrency qualification remain unimplemented and gated.

### 3.3 ArticleRevision persistence record and repository port

The domain package now includes the immutable `ArticleRevisionRecord`, which binds server-owned revision identity/number/timestamp to the immutable payload and verifies that the persisted fingerprint and schema version match the recomputed payload fingerprint. The application package includes technology-neutral `ArticleRepository` and `ArticleRevisionRepository` Protocols. They resolve Articles by ID/source identity, read the current revision, compare only the current fingerprint, and append/update through a caller-owned UnitOfWork; repositories must not commit that UnitOfWork.

These Protocols are application ports, not PostgreSQL adapters. Reads of the Article projection and its current ArticleRevision now require the active UnitOfWork explicitly, so the service's identity/current-pointer resolution cannot be implemented as an unbound repository read. `ArticleRevisionService` is implemented as deterministic orchestration over these ports and injected authorization, rights, idempotency, ID-generation, clock, and UnitOfWork dependencies. The service has unit tests for authorization denial, metadata versus full-text rights checks, current-revision reuse, projection refresh, idempotency behavior, and transaction outcomes. It does not provide durable storage, a concrete rights/authorization decision engine, a PostgreSQL adapter, or proof of database-level race handling; those remain unimplemented and gated.

### 3.4 Content-rights assessment and persistence gate

The pure domain package now includes `domain/content_rights_contracts.py` and unit tests. It defines the operation vocabulary and assessment states from GENI-ADR-013, immutable source/content-scope-specific RightsAssessment records, versioned retention-mode contracts, and a fail-closed persistence decision. Persistent content is eligible only when an ALLOWED assessment matches the exact source, retained_content_scope_fingerprint, PERSISTENT_STORAGE operation, effective time window, retention-policy version, and exact rights_profile_reference. ContentRetentionPolicy therefore requires both a non-empty policy_version and rights_profile_reference; matching a policy version without matching the profile is insufficient. Metadata preservation is a separate METADATA_ACCESS assessment bound to metadata_scope_fingerprint; it is not authorized by a persistent-content decision. Missing, mismatched, future, expired, denied, revoked, unknown, or review-required assessments result in metadata-only handling. NO_PERSISTENT_CONTENT and TEMPORARY_PROCESSING_ONLY never authorize persistent storage. The pure fingerprints define deterministic request scopes only; the concrete verifier must resolve authoritative assessment references and bind policy/profile versions and revocation state inside the caller's UnitOfWork.

This is a bounded pure policy gate, not a legal determination or a complete rights-management subsystem. It does not verify license evidence, establish that an assessment is legally sufficient or freshly reviewed, calculate limited-retention deadlines, implement temporary buffers, persist assessments, evaluate other processing operations, propagate revocation, delete content, or authorize external LLM/provider egress. Those capabilities remain disabled and gated by the applicable ADRs and integration tests. The code must not be interpreted as production authorization.

### 3.5 Source registry record and read-only repository port

The domain package now includes `domain/source_contracts.py` with an immutable `SourceRecord`. It captures stable source identity, display name, adapter type as an open string, validated absolute HTTP(S) base URL, opaque configuration version, activation state, optional language/country/ownership/syndication context, non-secret collection configuration, and server-owned creation/update timestamps. Collection configuration is deeply frozen and restricted to JSON-compatible values; obvious credential-like property names and credential-bearing URL forms are rejected. Unknown contextual values remain null rather than being inferred.

The application package exposes a read-only `SourceRepository.get_by_id` Protocol returning a `SourceRecord`. This is a retrieval port only. It does not enable source discovery, collection, configuration mutation, health monitoring, reliability scoring, or source-relationship decisions. The source adapter remains responsible for its exact configuration schema. URL validation here is structural only: DNS resolution, redirect revalidation, private/reserved-address blocking, egress policy, and operation-specific authorization must be enforced at the network-use boundary under Document 08 and the applicable ADRs. Credential-like key-name checks are defense in depth, not a general secret detector.

The following remain intentionally unimplemented: `SourceCollectionQuery` filter/cursor semantics, `UpdateSourceConfiguration` patch serialization and change-set DTO, concrete SourceRepository persistence, SourceHealthRecord and SourceRelationship contracts, reliability-profile assessment/versioning, source-adapter schemas, and all source acquisition. In particular, `is_active` is an eligibility/configuration flag and never grants access, storage, processing, or distribution rights.
 
## 4. ProcessingRun lifecycle

### 4.1 States

PENDING, RUNNING, PARTIALLY_COMPLETED, COMPLETED, FAILED, CANCELLED.

### 4.2 Allowed transitions

| From | To | Guard |
|---|---|---|
| PENDING | RUNNING | Server starts the run after validating its definition and authorization. |
| PENDING | CANCELLED | Authorized cancellation before execution starts. |
| RUNNING | PARTIALLY_COMPLETED | All currently attempted steps are terminal; at least one required step succeeded/skipped and at least one required step failed/blocked/cancelled. |
| RUNNING | COMPLETED | Every required step is SUCCEEDED or explicitly policy-approved SKIPPED. |
| RUNNING | FAILED | Run cannot progress and no required step succeeded; failure is classified and recorded. |
| RUNNING | CANCELLED | Cancellation is acknowledged and no external outcome remains unknown. |
| PARTIALLY_COMPLETED | RUNNING | Explicit recovery resumes the same run, reuses verified completed outputs, and creates a new attempt for retryable failed/blocked steps. |
| PARTIALLY_COMPLETED | CANCELLED | Authorized cancellation; unknown external outcomes must first be reconciled. |

COMPLETED, FAILED, and CANCELLED are terminal. Retrying a terminal run creates a successor run with a new run ID and a parent_run_id; it does not reopen or rewrite the prior run.

An expired lease alone never changes run state and never proves the prior worker stopped. Recovery requires fencing-token validation and idempotency checks.

### 4.3 Run status aggregation

The run projection is derived from the complete required step set:

1. If any step is PENDING, READY, or RUNNING, the run is RUNNING.
2. If every step is SUCCEEDED or policy-approved SKIPPED, the run is COMPLETED.
3. If all steps are terminal and at least one failed/blocked with at least one succeeded/skipped, the run is PARTIALLY_COMPLETED.
4. If all steps are terminal and at least one failed/blocked with no succeeded/skipped, the run is FAILED.
5. If all steps are CANCELLED, the run is CANCELLED.
6. If terminal outcomes mix cancellation and success/skip without failure, the run is PARTIALLY_COMPLETED.
7. An empty step set remains PENDING; an empty workflow must not be reported as completed.

The application must persist the step set version used to calculate the projection. A changing workflow definition cannot silently change the aggregation of an existing run.

## 5. ProcessingStep lifecycle

### 5.1 States

PENDING, READY, RUNNING, SUCCEEDED, FAILED, BLOCKED, SKIPPED, CANCELLED.

### 5.2 Allowed transitions

| From | To | Guard |
|---|---|---|
| PENDING | READY | All dependencies are satisfied and the step is eligible. |
| PENDING | BLOCKED | A required dependency or policy precondition prevents execution. |
| PENDING | SKIPPED | Explicit workflow policy marks an optional step unnecessary. |
| PENDING | CANCELLED | Run cancellation is accepted before step execution. |
| READY | RUNNING | Worker owns the current lease/fencing token and revalidates authorization. |
| READY | BLOCKED | A dependency or policy precondition became invalid before execution. |
| READY | SKIPPED | Explicit policy permits skip before execution. |
| READY | CANCELLED | Run cancellation is accepted before execution. |
| RUNNING | SUCCEEDED | Output is validated and committed with the successful attempt record. |
| RUNNING | FAILED | Attempt failed; classification and attempt evidence are persisted. |
| RUNNING | CANCELLED | Cancellation is confirmed safe; external unknown outcomes prohibit this transition. |
| FAILED | READY | Explicit retry policy authorizes a new attempt; prior attempt remains immutable. |
| BLOCKED | READY | Blocking dependencies/preconditions are now satisfied and revalidated. |

SUCCEEDED, SKIPPED, and CANCELLED are terminal for a logical step. A retry creates a new immutable ProcessingStepAttempt under the same logical step only when the operation is idempotent; otherwise create a successor logical step/run. FAILED is not automatically retryable.

A blocked step is not a failed attempt. Lease state is separate from step state.

## 6. EventMatchCase lifecycle

### 6.1 States and initial state

States: OPEN, PENDING_REVIEW, RESOLVED, CLOSED, CANCELLED. A newly created case starts in OPEN.

### 6.2 Decision-to-case projection

| Effective decision outcome | Case status | Association effect |
|---|---|---|
| MATCH | RESOLVED | Activate exactly one ArticleEventLink for the selected eligible candidate. |
| NO_MATCH | RESOLVED | No active link. |
| NEW_EVENT_CANDIDATE | OPEN | No event or link is created; authorized event creation and a successor MATCH decision are required. |
| AMBIGUOUS | OPEN | No active link; further evidence/evaluation may be added. |
| REVIEW_REQUIRED | PENDING_REVIEW | No active link; create/retain a scoped review task if review is authorized. |

A material review outcome is not itself a matching decision. The authorized workflow appends a successor EventMatchDecision; the case projection is then derived from that decision.

### 6.3 Case transitions

| From | To | Guard |
|---|---|---|
| OPEN | PENDING_REVIEW | Effective decision is REVIEW_REQUIRED or policy explicitly requires review. |
| OPEN | RESOLVED | Effective decision is MATCH or NO_MATCH. |
| OPEN | CLOSED | Authorized administrative closure; no pending external effect or active review. |
| OPEN | CANCELLED | Authorized cancellation before material resolution. |
| PENDING_REVIEW | OPEN | Review is cancelled/withdrawn without a material decision; review history is retained. |
| PENDING_REVIEW | RESOLVED | Authorized successor decision is MATCH or NO_MATCH. |
| PENDING_REVIEW | CANCELLED | Authorized cancellation; review task is also terminalized atomically. |
| RESOLVED | OPEN | Authorized successor decision supersedes the effective decision with NEW_EVENT_CANDIDATE or AMBIGUOUS. |
| RESOLVED | PENDING_REVIEW | Authorized successor decision is REVIEW_REQUIRED. |
| RESOLVED | CLOSED | Authorized administrative closure. |

CLOSED and CANCELLED are terminal. Reopening a closed/cancelled case requires a new case with explicit lineage; it never mutates the terminal case. Case status, effective decision pointer, decision supersession, and ArticleEventLink activation/deactivation commit in one transaction.

## 7. EventMatchCandidate lifecycle

States: GENERATED, EVALUATED, INELIGIBLE.

- Candidate creation persists the exact case, candidate Event version, policy version, and deterministic input fingerprint as GENERATED.
- Evaluation transitions GENERATED to exactly one of EVALUATED or INELIGIBLE.
- EVALUATED and INELIGIBLE are immutable terminal evaluation records.
- A changed input, candidate Event version, or policy creates a new candidate record with a supersedes_candidate_id referencing the prior evaluation for the same case and Event.
- Repeated identical input fingerprint converges to the same logical candidate record.
- Interrupted generation before candidate persistence creates no candidate; interrupted evaluation leaves GENERATED and can be resumed idempotently.
- Candidate status never expresses case-level acceptance, rejection, or supersession.

## 8. PublicationDecision and effective successor

PublicationDecision is immutable and scoped to one exact immutable Report version.

- The first decision has supersedes_decision_id = null.
- A successor must identify the current effective decision as its predecessor.
- Only one direct successor may reference a given predecessor for the same report version.
- The append operation locks/compares the report-version decision aggregate, validates the expected version and predecessor, appends the decision, and advances the effective pointer in one transaction.
- A stale or concurrent successor receives CONFLICT; it must reload the effective decision and obtain a new authorized decision rather than branch history.
- PUBLISH and PUBLISH_WITH_CAVEATS make the exact report version eligible for a separate publication operation; neither performs publication.
- PUBLISH_WITH_CAVEATS requires a non-empty, typed, validated caveat set that is rendered into the exact publication representation.
- HOLD_FOR_REVIEW blocks publication and requires an authorized review workflow.
- REJECT blocks publication. A later override requires a new authorized successor decision and explicit rationale.

## 9. PublicationRecord and PublicationAttempt

PublicationRecord and DeliveryRecord use the common external-operation lifecycle: PENDING, IN_PROGRESS, SUCCEEDED (publication), DELIVERED (delivery), FAILED, CANCELLED, RECONCILIATION_REQUIRED.

| Current operation state | Attempt | Immutable attempt outcome | Next operation state |
|---|---|---|---|
| IN_PROGRESS | EXECUTE | CONFIRMED_SUCCESS | SUCCEEDED for publication; DELIVERED for delivery |
| IN_PROGRESS | EXECUTE | CONFIRMED_FAILURE | FAILED |
| IN_PROGRESS | EXECUTE | OUTCOME_UNKNOWN | RECONCILIATION_REQUIRED |
| RECONCILIATION_REQUIRED | RECONCILE | RECONCILED_SUCCESS | SUCCEEDED for publication; DELIVERED for delivery |
| RECONCILIATION_REQUIRED | RECONCILE | RECONCILED_NOT_APPLIED | PENDING only if the exact same operation remains authorized and retry policy permits; otherwise FAILED |
| RECONCILIATION_REQUIRED | RECONCILE | RECONCILED_NOT_APPLIED + explicit cancellation authorization | CANCELLED; persist the reconciliation evidence and cancellation projection atomically |

Rules:

- An EXECUTE attempt is valid only for IN_PROGRESS.
- A RECONCILE attempt is valid only for RECONCILIATION_REQUIRED.
- No new side-effecting attempt is allowed while outcome is unknown.
- A confirmed failure is terminal for that operation; a new attempt requires an explicitly authorized successor operation or a provider contract that proves safe same-operation retry.
- Reconciled-not-applied is not automatically retryable; authorization and retry policy are rechecked.
- A late attempt result is retained as immutable evidence and may update the projection only if its attempt/operation version is still current; contradictory late results trigger reconciliation/incident handling, never overwrite a confirmed result.
- Cancellation before execution requires explicit authorization and transitions PENDING to CANCELLED. An IN_PROGRESS operation cannot transition directly to CANCELLED: it must first enter RECONCILIATION_REQUIRED. Cancellation from RECONCILIATION_REQUIRED requires explicit authorization plus durable reconciliation evidence that no external effect occurred; otherwise it remains blocked. The cancellation evidence and projection update must commit atomically. Terminal operations cannot be cancelled.

Delivery uses the same transition policy but remains a separate aggregate. The pure policy function accepts an explicit success_status: SUCCEEDED for publication and DELIVERED for delivery. A delivery must revalidate recipient/destination authorization immediately before dispatch. A delivery failure never reverses confirmed publication.

## 10. ReviewRecord and ReviewAction

Review states: PENDING, IN_PROGRESS, COMPLETED, CANCELLED.

- Creation appends CREATED and establishes PENDING atomically.
- STARTED transitions PENDING to IN_PROGRESS.
- COMPLETED transitions IN_PROGRESS to COMPLETED and requires an authorized reviewer outcome payload.
- CANCELLED transitions PENDING or IN_PROGRESS to CANCELLED with actor, authority and reason.
- ASSIGNED, REASSIGNED, PRIORITY_CHANGED, NOTE_ADDED, and ESCALATED append immutable actions without changing status; they require an active review and the corresponding permission.
- REOPENED is permitted only after COMPLETED or CANCELLED and creates a new ReviewRecord lifecycle segment with a new ID, predecessor_review_id, and a new CREATED action. It does not mutate the old record.
- Action sequence allocation, action append, projection update, and idempotency record commit atomically under expected-version concurrency control.
- Review completion never directly mutates EventMatchDecision or PublicationDecision. A separate authorized domain command appends the successor decision.

## 11. DTO and concurrency invariants added to executable baseline

The Python domain package implements pure transition/projection rules and typed payload contracts for duplicate evaluation/decisions, event matching, ProcessingRun commands, and ArticleRevision persistence input. The application package also contains the ArticleRevision command, repository ports, and orchestration service; none of these provides durable persistence. Concrete repository/UnitOfWork adapters and database constraints must additionally enforce:

- Enum values serialize by their exact uppercase symbolic values.
- State-changing commands carry schema version, actor/service identity, authorization reference, correlation ID, idempotency key, and expected aggregate version where updating an existing aggregate.
- Server owns initial states, timestamps, IDs, aggregate versions, and effective pointers.
- Client/model-supplied status fields are rejected on create/update commands; transitions use dedicated domain commands.
- No command may set an arbitrary target state without passing the corresponding policy guard.
- All state transitions append an immutable history/attempt record in the same transaction as the current-state projection.
- Unknown external outcome blocks retry until reconciliation.
- A decision history is linear per aggregate; optimistic concurrency and a uniqueness constraint prevent multiple direct successors.
- Domain policy code must not import database, ORM, HTTP, provider SDK, or LLM libraries.

## 12. Implementation boundary

The first executable baseline includes the Python package, validated configuration, safe error primitives, allowlisted structured logging, pure lifecycle policies and typed payload contracts, the ArticleRevision command/service and technology-neutral repository ports, CLI, unit tests (including domain dependency-boundary enforcement), Ruff, mypy, and application CI. It deliberately does not include a durable production persistence adapter/UnitOfWork, external source fetcher, LLM adapter, publication client, or delivery adapter. These remain gated by their corresponding ADRs and evidence in Document 16.


### 12.1 Descriptive economic observation metrics

The pure domain module `economic_metrics.py` provides arithmetic-only calculations over explicitly supplied, sourced economic observations:

- Absolute period change (current minus previous).
- Percentage period change using the explicit previous-value denominator; a zero baseline returns `NOT_CALCULABLE` with `ZERO_BASELINE`, never an invented numeric value.
- Actual-versus-consensus surprise (actual minus consensus) for the same series and period.
- Explicit observation states (`UNAVAILABLE`, `CONFLICTING`, `NOT_ESTABLISHED`, `NOT_APPLICABLE`) that cannot carry a numeric value and are never coerced to zero.
- Finite Decimal arithmetic, timezone-aware observation timestamps, same-series/unit/period compatibility checks, and exact evidence-reference lineage on every derived metric.

These calculations describe supplied values only. They do not infer event importance, economic relevance, economic impact, causality, forecasts, confidence, or publication eligibility. No numeric scale, weight, impact threshold, or assessment methodology is selected; GENI-ADR-019 remains Proposed. The module has no network, source-acquisition, persistence, market-data, or provider dependency.

---

**Revision Note (v1.3):** Aligns the executable foundation's runtime statement with the current Python 3.15-only policy enforced by package metadata, `.python-version`, and Application CI. No other architecture or capability approval is implied.

**Revision Note (v1.4):** Adds the selected, pinned uv package manager, committed dependency lockfile, and exact setuptools build-backend version to the executable foundation baseline. No database, LLM, acquisition, publication, or deployment decision is implied.

**Revision Note (v1.5):** Aligns external-operation cancellation with the documented safe-cancellation rule: pending operations may be cancelled with authorization; in-flight operations must first be reconciled; only a proven no-effect outcome permits cancellation from reconciliation. The lifecycle implementation and tests enforce the same rule.

**Revision Note (v1.6):** Adds the source-aware ArticleRevision payload contract and its executable validation tests. The contract enforces revision-level content-availability/reference consistency while leaving source canonicalization, rights adjudication, metadata-only idempotency and persistence explicitly gated.

**Revision Note (v1.7):** Clarifies that the executable domain baseline includes typed payload contracts as well as pure lifecycle policies; it does not imply repository implementations, application authorization services, or persistence adapters.

**Revision Note (v1.8):** Adds the deterministic ArticleRevision fingerprint v1 contract and makes persisted content hashes unavailable to metadata-only/unavailable revisions. The contract remains a pure domain component and does not implement source rights enforcement, retention deletion, repositories, or PostgreSQL persistence.

**Revision Note (v1.9):** Adds the source-reported author as an immutable revision snapshot and a semantic fingerprint input. Source-specific metadata allowlists and rights decisions remain application-boundary responsibilities.

**Revision Note (v2.0):** Adds the typed application command envelope for ArticleRevision persistence and documents its separation from the common CommandMetadata and rights-assessment references. No service or persistence adapter is implied.

**Revision Note (v2.1):** Adds the immutable ArticleRevisionRecord and the technology-neutral ArticleRevisionRepository Protocol. The port does not select or implement a database adapter and must participate in the caller's UnitOfWork.

**Revision Note (v2.2):** Adds immutable, operation- and content-scope-specific RightsAssessment contracts and a fail-closed persistent-content eligibility gate aligned to GENI-ADR-013 Alternative C. This pure policy does not verify legal sufficiency, implement retention expiry/deletion, persist assessments, propagate revocation, or authorize external provider processing.

**Revision Note (v2.3):** Tightens the LIMITED_RETENTION contract to require an explicit positive maximum duration. Expiry scheduling, deadline calculation, and deletion execution remain outside this pure domain policy.

**End of Document**

**Revision Note (v2.4):** Documents the shared domain field-validation module introduced when the duplicated private helpers of the processing, duplicate and event-match payload contracts were consolidated. Lifecycle transition rules are unchanged; run-status aggregation and terminal-run retry (a successor run) remain as specified in §4.


**Revision Note (v2.5):** Records the ArticleRevisionService hardening: rights evaluation uses one validated trusted application Clock instant rather than source-supplied observation time, and source URL/canonical URL/external ID changes refresh the Article projection without creating a new semantic revision. This application behavior remains implemented against ports; concrete production adapters and integration/concurrency qualification are not implied.


**Revision Note (v2.6):** Corrects the implementation inventory to reflect the executable ArticleRevisionService, ArticleRepository and ArticleRevisionRepository ports, and their unit tests. The service coordinates authorization, source/content-rights checks, idempotency, immutable revision append/reuse, and Article projection writes through injected ports and one UnitOfWork. Durable adapters, database-level concurrency/recovery qualification, source acquisition, provider egress, and production rights authorization remain unimplemented and gated.


**Revision Note (v2.7):** Records two ArticleRevisionService correctness fixes: explicit Article updates now enforce the caller's expected aggregate version even when the incoming revision matches the current fingerprint, and new Article projection creation timestamps now use the trusted application Clock rather than source-supplied observation time. Synthetic unit tests cover both cases. Durable adapters and database-level concurrency/recovery qualification remain open.


**Revision Note (v2.8):** Adds current-revision ownership verification and preserves immutable metadata when creating the Article projection. The service now rejects a repository result whose current ArticleRevision belongs to a different Article, and an empty metadata mapping remains immutable rather than being replaced by a mutable dictionary. Synthetic unit tests cover both invariants.


**Revision Note (v2.9):** Adds the immutable SourceRecord domain contract and a read-only SourceRepository port. The record preserves unknown context, freezes non-secret JSON configuration, validates basic URL structure and trusted timestamps, and does not authorize collection or content use. Source collection queries, configuration mutation, adapter schemas, health/reliability/relationship contracts, persistence, SSRF/egress enforcement, and source acquisition remain gated.


**Revision Note (v3.0):** Aligns ArticleRevision `original_url` and `canonical_url` validation with the shared Source URL hygiene policy. Credential-bearing URLs, sensitive query parameters, fragments, invalid ports, whitespace, control characters and backslashes are rejected consistently. This is structural validation only; DNS/redirect/SSRF and egress controls remain mandatory at network use time.

**Revision Note (v3.1):** Extends the shared URL hygiene rule to reject Unicode whitespace and Unicode control/format characters, closing invisible-character variants of the same ambiguous-input risk. Network-time DNS, redirect, SSRF and egress controls remain separate.

**Revision Note (v3.2):** Hardens structured logging against non-finite numeric metadata: NaN and positive/negative infinity are omitted from allowlisted fields, and JSON serialization runs with non-standard numeric values disabled. Regression tests cover all three values. No new logging fields or production capability is enabled.


**Revision Note (v3.3):** Aligns the ArticleRepository and ArticleRevisionRepository read ports with ArticleRevisionService's transaction boundary by requiring the active UnitOfWork for Article identity/current-projection reads and current-revision resolution. This closes an adapter ambiguity; no concrete persistence adapter or production capability is implied.


**Revision Note (v3.4):** Clarifies that every ArticleRevision lookup used to resolve or compare the current revision, including fingerprint-based current-revision lookup, must participate in the caller's active UnitOfWork. The repository-port correction does not qualify persistence adapters or production concurrency behavior.


**Revision Note (v3.5):** Aligns the executable ArticleRevision payload invariant with Document 15's mandatory metadata-rights check: every revision state, including metadata-only and unavailable, must carry at least one immutable rights-assessment reference. This validates provenance presence only; the concrete rights verifier and exact metadata-scope binding remain gated.


**Revision Note (v3.6):** Records the executable metadata_scope_fingerprint and retained_content_scope_fingerprint properties and their distinct schema versions/field sets. Updates the rights-policy description to bind metadata preservation to METADATA_ACCESS and retained bytes to PERSISTENT_STORAGE. No concrete verifier, rights repository, or production authorization is implied.


**Revision Note (v3.7):** Requires ContentRetentionPolicy to identify the exact rights-profile reference as well as the policy version, and makes persistent-content eligibility fail closed when the assessment profile differs. This tightens policy-to-assessment binding; no authoritative profile repository or production verifier is implied.


**Revision Note (v3.8):** Adds provenance-preserving descriptive economic observation calculations for absolute change, percentage change, and actual-versus-consensus surprise. Missing/conflicting inputs remain explicitly non-calculable, zero baselines do not produce percentage values, and all results preserve exact evidence references. This is arithmetic infrastructure only; GENI-ADR-019 remains Proposed and no impact-assessment methodology, source acquisition, or production analysis workflow is approved.


**Revision Note (v3.9):** Expands economic-metrics CLI regression coverage across every non-observed observation status, proving that unavailable/conflicting/not-established/not-applicable observations carry null values and remain non-calculable, while observed observations reject null values. This is a validation/test hardening only; no schema vocabulary, assessment methodology, source acquisition, persistence adapter, or production capability is added.


**Revision Note (v3.10):** Hardens `DuplicateDecisionService` so any actor and authorization references repeated in the immutable decision payload must exactly match the authenticated `CommandMetadata` before authorization evaluation, idempotency claim, or repository write. Adds mismatch-denial and matching-provenance service tests and aligns the PostgreSQL decision fixture with its authorized command context. Application CI passes 395 tests; the PostgreSQL disposable PoC passes 88 tests. This is provenance-integrity hardening only; no matching policy, ADR approval, production authorization system, or production capability is implied.
