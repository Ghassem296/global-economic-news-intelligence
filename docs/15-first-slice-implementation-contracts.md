# GENI-IMPL-015 — First-Slice Implementation Contracts

**Project:** Global Economic News Intelligence  
**Document ID:** GENI-IMPL-015  
**Version:** 4.47  
**Status:** Accepted — bounded synthetic first-slice implementation; production gates remain  
**Owner:** Project Owner  
**Last Updated:** 2026-12-27

---

## 1. Purpose

This document converts the first-slice repository inventory in Document 02, Section 6.1, and the contract-readiness requirements in GENI-API-009 into a reviewable, method-level baseline.

This is an approved implementation specification for the bounded synthetic fixture slice, approved by the Project Owner on 2026-12-13. It is not an ADR and does not approve any technology, policy, provider, source license, business rule, production processing, or external capability. Applicable ADR, rights, privacy, security, and release gates remain independently binding. Unresolved DTO/query schemas remain blockers for their respective operations.

The notation is language- and database-neutral. PostgreSQL is the Project Owner-selected target relational engine, but its production qualification and exact implementation configuration remain gated by GENI-ADR-005. Identifiers are opaque domain identifiers; concrete representations (UUID, integer, string, etc.) are selected only after the applicable technology and qualification decisions. This document does not select a driver, ORM/query layer, migration tool, transaction strategy, queue, or public API.

## 2. Scope and explicit exclusions

The following is the repository-contract inventory for the first slice and adjacent gated capabilities; listing a repository here does not enable its capability. The currently scoped deterministic fixture slice uses SourceRepository for fixture reads, ArticleRepository, ArticleRevisionRepository, DuplicateCandidateRepository, DuplicateDecisionRepository, EventRepository for pre-seeded fixtures only, EventMatchCaseRepository, EventMatchCandidateRepository, EventMatchDecisionRepository, ArticleEventLinkRepository, EvidenceRepository, AnalysisRepository, ReportRepository, and ProcessingRunRepository where run tracking is required.

The following contracts are retained for later gated capabilities and are dormant in the first executable slice: PublicationDecisionRepository, ReviewRepository, and ReviewContextLinkRepository. In particular, the first slice does not create or persist an authoritative PublicationDecision, evaluate publication eligibility, create PublicationRecord/PublicationAttempt, or dispatch delivery. Review repositories may be contract-tested, but no material ReviewService action is enabled.

The complete repository-contract inventory is:

- SourceRepository
- ArticleRepository
- ArticleRevisionRepository
- DuplicateCandidateRepository
- DuplicateDecisionRepository
- EventRepository
- EventMatchCaseRepository
- EventMatchCandidateRepository
- EventMatchDecisionRepository
- ArticleEventLinkRepository
- EvidenceRepository
- AnalysisRepository
- ReportRepository
- PublicationDecisionRepository
- ProcessingRunRepository
- ReviewRepository
- ReviewContextLinkRepository

The contracts below define the minimum operations and invariants for those repositories. The first-slice aggregate repositories also own the related link records defined in Documents 02/03: EvidenceRepository owns EvidenceLocation writes; AnalysisRepository owns AnalysisInput and AnalysisEvidenceLink writes; and ReportRepository owns ReportEventLink, ReportEvidenceLink, ReportArticleLink and ReportAnalysisLink writes. These child records must be persisted and queried through the parent aggregate contract and the same UnitOfWork; they are not independent application-level transaction owners. Infrastructure may use private child adapters only when the aggregate repository preserves the atomic boundary. Separate repositories for publication operations/attempts, rights assessments, content access, collection checkpoints, processing steps, idempotency records and execution leases must be specified before their respective capabilities are implemented. Review persistence is included in the target first-slice repository baseline because `REPORT_VERSION` is part of the target review scope; however, inclusion does not enable review execution. ReviewService material actions remain disabled until the review DTO schemas, lifecycle/projection rules, authorization policy, and GENI-ADR-014 approval pass Gate A and the corresponding integration tests pass Gate C.

The first executable fixture slice additionally excludes:
- source collection, source-configuration updates, and collection checkpoints; SourceRepository is read-only against synthetic or otherwise authorized fixtures;
- production SourceArticleIdentity canonicalization; fixture identity is explicitly test-scoped and does not establish a production identity algorithm;
- authoritative PublicationDecision creation and publication-eligibility evaluation until GENI-ADR-004 and dependent contracts are accepted;
- material review actions until GENI-ADR-014 and all review contracts/authorization gates are accepted;
- provider-backed LLM execution and external provider egress until GENI-ADR-006/017/020 and exact rights/privacy gates are accepted;
- production source acquisition or full-text retention until GENI-ADR-013 is accepted and source-specific operation rights are approved;
- external LLM transmission until content-rights and privacy-processing authorization are independently satisfied;
- automatic Event creation until the EventCreationPolicy and authorization owner are approved;
- automatic event matching decisions until GENI-ADR-011 and the matching policy are approved;
- publication execution until publication policy, review authority, rights, and target capabilities are approved;
- semantic retrieval, embeddings, market-data integration, translation, audio, and video unless their respective ADRs and stages are approved.

Fixture-driven contract and integration tests may be developed without representing fixtures as licensed production sources.

## 3. Shared contract conventions

### 3.1 Type and nullability notation

- `ID<T>` is an opaque identifier for entity type `T`.
- `Version` is an opaque, monotonically comparable aggregate version used for optimistic concurrency.
- `Instant` is a timezone-aware timestamp.
- `Fingerprint` is a deterministic digest of the canonical logical inputs and relevant policy/version identifiers.
- `ActorType` is a security-owned actor category; its allowed vocabulary is defined by the approved identity contract and is not selected by this document.
- `ActorReference` is an opaque reference to an authenticated human or service identity resolvable by the security layer.
- `AuthorizationReference` is an immutable opaque reference to the authorization/audit context for a state-changing action, resolvable by the security/audit layer.
- `Optional<T>` means the value may be absent; it is not interchangeable with an unknown, denied, or empty value.
- `Page<T>` contains an ordered item list and an optional continuation cursor.
- `Result<T>` is either a successful value or a typed failure; a failure must never be represented as a successful empty result.

The concrete serialization and identifier encodings remain implementation choices.

### 3.2 Common command metadata

Every state-changing application command is protected by default and carries:
- `command_id`;
- `schema_version`;
- authenticated `actor` or service identity;
- required immutable `authorization_reference` from trusted security/application context;
- `correlation_id` and optional `causation_id`;
- `idempotency_key` with a documented operation scope;
- `expected_aggregate_version` when updating an existing aggregate;
- deadline/cancellation context where execution can outlive the caller.

No state-changing command is exempt merely because it is internal, automated, invoked by an administrator, or initiated by an LLM/tool. The authorization reference binds the exact actor/service, action, resource, scope, applicable policy/version, evaluation time and outcome; it is not a role string or caller assertion. Rights assessments and privacy-processing decisions are separate domain gates and their references must also be carried where applicable; a general execution authorization cannot substitute for them. A repository method receives only the metadata needed for its persistence responsibility. Authorization decisions are made by the application/domain boundary and their immutable references are persisted with the resulting state change; a repository must not infer authorization from caller-supplied role strings.

### 3.3 Common failures

The first-slice repository and domain contracts use the applicable subset of the error vocabulary in GENI-API-009:
`VALIDATION_ERROR`, `AUTHENTICATION_REQUIRED`, `AUTHORIZATION_DENIED`, `NOT_FOUND`, `CONFLICT`, `DEPENDENCY_UNAVAILABLE`, `TIMEOUT_OUTCOME_UNKNOWN`, `RIGHTS_NOT_ALLOWED`, and `INTERNAL_ERROR`.

Provider/transport boundaries may additionally return `RATE_LIMITED` and `BUDGET_EXCEEDED` as defined by GENI-API-009. These are valid boundary-level outcomes, but they are not repository-specific persistence failures and must retain their API-level retry/budget semantics.

Repository-specific failures additionally distinguish:
- `DUPLICATE_IDENTITY`: a uniqueness key already identifies another logical record;
- `STALE_VERSION`: expected aggregate version is no longer current;
- `INVARIANT_VIOLATION`: a proposed write violates a domain invariant;
- `IDEMPOTENCY_KEY_REUSE_CONFLICT`: the same scoped key was supplied with a different request fingerprint.

Only transient infrastructure failures are candidates for bounded retry. Validation, authorization, stale-version, invariant, and fingerprint-conflict failures are not retried unchanged.

### 3.4 Transaction boundary

All methods that mutate one or more related aggregates participate in an application-managed UnitOfWork (or equivalent). The UnitOfWork contract is:

- `begin() -> UnitOfWork`
- `commit() -> CommitResult`
- `rollback() -> void`

A UnitOfWork is single-use. A successful commit makes all participating local writes visible atomically; a failed commit leaves no partial local state. Repositories do not open hidden independent transactions. External side effects never occur inside a database transaction: persist durable intent first, perform the external call, then persist the confirmed or unknown outcome in a new transaction.

This logical contract does not select a transaction library or isolation level. The implementation must prove that its chosen isolation/locking strategy enforces the stated invariants.

## 4. Repository method contracts

The signatures below are logical signatures. Request and result structures named here must be implemented as typed immutable contract objects in the chosen language. The names identify the required contract types, but this baseline does not yet define every field, nullability rule, validation constraint, and serialized representation for every command/query DTO. Those field-level schemas are a remaining Gate A deliverable and must be completed and reviewed before the corresponding method is implemented; do not infer fields from method names.

### 4.1 SourceRepository

| Method | Signature | Contract |
|---|---|---|
| `get_by_id` | `get_by_id(source_id: ID<Source>) -> Optional<Source>` | Returns the configured source identity and configuration. Does not imply that content retrieval, retention, external processing, or distribution is authorized. |
| `list_collection_enabled` | `list_collection_enabled(query: SourceCollectionQuery) -> Page<Source>` | Stable ordering with a deterministic tie-breaker; bounded page size; only sources enabled for collection are returned. No secret values are returned. |
| `save_configuration` | `save_configuration(command: UpdateSourceConfiguration, expected_version: Version, uow: UnitOfWork) -> Source` | Updates source configuration under optimistic concurrency. Source identity remains stable. Configuration changes do not silently rewrite collection history or rights decisions. |

`SourceCollectionQuery` defines optional source-type, language, geographic-scope and status filters, bounded `limit`, and optional cursor. The exact maximum page size is an operational configuration decision, not a value fixed by this document.

### 4.2 ArticleRepository

| Method | Signature | Contract |
|---|---|---|
| `get_by_id` | `get_by_id(article_id: ID<Article>, uow: UnitOfWork) -> Optional<Article>` | Reads the current projection through the caller's active UnitOfWork. |
| `find_by_source_identity` | `find_by_source_identity(source_id: ID<Source>, external_identity: SourceArticleIdentity, uow: UnitOfWork) -> Optional<Article>` | Resolves the source-scoped canonical external identity using the caller's active UnitOfWork. A URL alone is not assumed globally unique. |
| `save_projection` | `save_projection(article: Article, expected_version: Optional<Version>, uow: UnitOfWork) -> Article` | Used only by ArticleRevisionService in the same UnitOfWork as revision creation/reuse. The projection must point to the latest valid persisted revision. |

`SourceArticleIdentity` contains the source-scoped canonical identifier selected by normalization and may include a canonical URL as a secondary lookup signal. Identity normalization rules must be deterministic and versioned; collision handling returns `CONFLICT`, never silent merge.

### 4.3 ArticleRevisionRepository

| Method | Signature | Contract |
|---|---|---|
| `get_by_id` | `get_by_id(revision_id: ID<ArticleRevision>) -> Optional<ArticleRevisionRecord>` | Returns an immutable, fingerprint-verified persistence record. |
| `get_current_for_article` | `get_current_for_article(article_id: ID<Article>, uow: UnitOfWork) -> Optional<ArticleRevisionRecord>` | Resolves the exact revision record referenced by the Article projection through the caller's active UnitOfWork. |
| `find_current_by_revision_fingerprint` | `find_current_by_revision_fingerprint(article_id: ID<Article>, revision_fingerprint: Fingerprint, schema_version: Version, uow: UnitOfWork) -> Optional<ArticleRevisionRecord>` | Matches only the current revision of the same Article. It must not search all historical revisions or impose global uniqueness on fingerprints. |
| `append_revision` | `append_revision(article_id: ID<Article>, revision: PersistArticleRevision, expected_article_version: Optional<Version>, uow: UnitOfWork) -> ArticleRevisionRecord` | Appends one immutable revision inside the caller's UnitOfWork. ArticleRevisionService coordinates the Article projection update through ArticleRepository in that same UnitOfWork. Enforces unique `(article_id, revision_number)`; repeated current fingerprint is reused before append. The repository must not commit the UnitOfWork. |

The persistence result is `ArticleRevisionRecord`, containing the server-owned revision ID, Article ID, positive revision number, immutable `PersistArticleRevision` payload, computed fingerprint and schema version, and server creation timestamp. Construction/read validation requires the stored fingerprint to equal the payload's recomputed fingerprint and rejects unsupported fingerprint schema versions. Rights provenance is represented by the payload's immutable `rights_assessment_references`; there is no single per-revision `rights_status` because permissions are operation- and content-scope-specific.

The write command carries the exact permitted content reference (only for persistently retained content), content hash and content-normalization version (only for `available`/`partial` content), observed time, language, change reason, and applicable immutable rights-assessment reference(s). A content hash is not permission to retain the underlying content. Unknown, expired, revoked, unverifiable, or insufficient rights block the restricted operation.

#### ArticleRevision identity and idempotency contract

Two different digests serve different purposes and must never be conflated:

- `content_hash`: SHA-256 of the exact UTF-8 bytes of the normalized content representation that is persistently retained. It is present only for `available` and `partial` revisions whose persistent-storage permission is current and verified. It is null for `metadata-only` and `unavailable`. The digest is lowercase 64-character hexadecimal; the associated `content_normalization_version` is mandatory and identifies the exact transformation used before hashing.
- `revision_fingerprint`: SHA-256 of a versioned semantic revision manifest. It supports idempotency when content is not retained and is computed for every revision. It is not a content digest, cross-article identifier, permission, or authorization token. Persist both the digest and `revision_fingerprint_schema_version` so the comparison is reproducible.

Fingerprint v1 is SHA-256 over UTF-8 RFC 8785 JSON Canonicalization Scheme (JCS) serialization of an object containing exactly:
1. `schema_version` = `article-revision-fingerprint-v1`;
2. `source_id`;
3. `canonical_source_identifier` and `source_identity_normalization_version`;
4. `normalized_title`, `summary`, `author`, `language`, and `published_at`;
5. `content_availability`;
6. `content_hash` and `content_normalization_version` (both null for metadata-only/unavailable revisions);
7. `metadata`, containing only source/article metadata permitted for retention and normalized by the source adapter.

For this fingerprint schema, `published_at` is UTC RFC 3339 with exactly millisecond precision and a trailing `Z`. Metadata is restricted to valid Unicode strings, booleans, null, safe integers in the IEEE-754 interoperable range, arrays, and objects; floating-point values are rejected. Object keys follow JCS UTF-16 code-unit ordering. Unicode strings are preserved exactly and are not normalized during canonicalization. The source adapter must exclude volatile observation/transport fields from `metadata`; such operational data belongs in collection records, not the semantic revision manifest.

The fingerprint deliberately excludes `content_reference` (storage relocation is not a content change), `original_url` and `external_id` (source-scoped canonical identity is authoritative), `observed_at`, `change_reason`, and rights-assessment references (observation, audit reason, and rights decisions do not change the semantic article revision). The canonical source identity and its normalization version remain included.

Idempotency compares the incoming fingerprint only with the Article's current revision. A match reuses the current revision and creates no new revision. A non-match appends a new revision under the Article's expected version. Do not impose a unique constraint across all historical fingerprints: if an article changes from A to B and later returns to A, the return is a new chronological revision even though its fingerprint equals the earlier A revision. The unique revision constraint remains `(article_id, revision_number)`.

The domain contract implements this deterministic fingerprint for the restricted JCS-safe value set. The application/repository layer must persist and verify the computed value; the storage adapter must not invent a second serialization or hashing scheme. The metadata-only fingerprint contains only permitted metadata; it does not justify retaining otherwise restricted content or derivatives.

### 4.3.1 ArticleRevisionService application orchestration

The application service coordinates the Article and ArticleRevision aggregate writes. It is an application-layer orchestrator, not a repository, database adapter, rights-policy author, or source collector.

The executable application contract is `ArticleRevisionService.execute(PersistArticleRevisionCommand) -> PersistArticleRevisionResult`. Its dependencies are:

- `ArticleRepository[ArticleProjection]` and `ArticleRevisionRepository`;
- `UnitOfWorkFactory`, which creates one fresh transaction for the command;
- `AuthorizationVerifier`, which resolves the immutable authorization reference for the exact `article.revision.persist` action and Article or source-scoped Article identity;
- `ContentRightsVerifier`, which revalidates metadata-access permission for the exact metadata scope and, for available/partial content, persistent-storage permission for the exact retained-content scope at one trusted evaluation instant;
- `IdempotencyRepository`, which claims and completes the command key in the same UnitOfWork;
- `ArticleIdGenerator`, which supplies a server-owned Article ID for a new source identity.

`ArticleProjection` is a typed current-state projection containing the Article ID, source ID and source-scoped identity, original/canonical URL, external ID, current title and permitted summary/author/language/publication metadata, current content-availability/reference/hash/normalization fields, current revision ID, aggregate version, and creation/update timestamps. It does not introduce a second independently editable content history. The immutable ArticleRevision remains authoritative for each historical snapshot. Source identity is the tuple `(source_id, canonical_source_identifier, normalization_version)`; `canonical_url` is a mutable secondary routing hint, not part of identity equality. The authorization resource reference for this tuple must use a versioned, unambiguous structured serialization with fixed field order; delimiter-concatenated identifiers are prohibited because tuple components may contain the delimiter.

#### Authorization and content-rights order

1. Validate the typed command and derive the exact authorization resource: the known Article ID for an update, or the source ID plus canonical source identity and normalization version for create-by-identity.
2. Resolve the trusted authorization reference for action `article.revision.persist`. A missing, invalid, expired, or denied authorization must fail closed before any write transaction begins.
3. For `available` or `partial` content only, re-evaluate the supplied immutable rights-assessment references at one trusted, timezone-aware `Clock.now()` instant captured by the application service. The verifier must establish an effective `PERSISTENT_STORAGE` ALLOW for the exact source and retained-content scope, with the applicable policy version and expiry/revocation checks. Retrieval, temporary processing, or internal-analysis permission is insufficient. A denied or unverifiable check raises `RIGHTS_NOT_ALLOWED` and performs no content persistence. This check is additional to, and never replaces, the metadata-rights check in step 4.
4. Every revision, including `metadata-only` and `unavailable`, must pass a separate metadata-rights check using the exact rights references and metadata scope. This check enforces `METADATA_ACCESS` and the applicable source-specific metadata-preservation rule. `available`/`partial` revisions must additionally pass `PERSISTENT_STORAGE`; absence of full-text permission must never be interpreted as metadata permission, and metadata permission must never authorize full-text retention.

**Versioned ArticleRevision rights-scope fingerprint contract:** The semantic revision fingerprint (article-revision-fingerprint-v1), metadata authorization scope (article-metadata-rights-scope-v1), retained-content authorization scope (article-retained-content-rights-scope-v1), and distribution authorized_content_scope_fingerprint in GENI-ADR-013 §6.15.2 are four distinct values and must never be substituted for one another. The two ArticleRevision rights-scope fingerprints are now executable pure-domain properties on PersistArticleRevision; each hashes a dedicated JCS manifest with its own schema-version discriminator using the same restricted JCS-safe JSON rules as the semantic revision contract.

- **Metadata scope manifest:** includes source_id, canonical_source_identifier, source_identity_normalization_version, normalized_title, summary, author, language, published_at normalized to UTC millisecond precision, and the complete deeply immutable permission-filtered metadata mapping (an absent mapping canonicalizes as an empty object). It excludes original_url, canonical_url, and external_id because they are mutable routing/identity hints rather than retained descriptive metadata; it also excludes content_reference, content bytes/hash/normalization, observed_at, change_reason, rights-assessment references, and server-owned persistence fields. This scope exists for every revision, including metadata-only and unavailable revisions.
- **Retained-content scope manifest:** includes source_id, canonical_source_identifier, source_identity_normalization_version, content_availability (available or partial), content_hash (SHA-256 of the exact retained normalized bytes), and content_normalization_version. It is absent (None) for metadata-only and unavailable revisions. It excludes content_reference because storage relocation does not change the authorized bytes, and excludes all metadata-only/runtime/audit fields.
- **Canonicalization:** both manifests use the fixed field names above, the explicit schema-version value, the existing restricted JCS serializer (UTF-8, deterministic key ordering, no floating-point values, safe integers only), and SHA-256 lowercase hexadecimal output. UTC timestamps use the existing millisecond-precision timestamp representation. Field-set changes require a new schema-version value; a schema version must not be silently reinterpreted.
- **Assessment coverage:** every supplied immutable RightsAssessment reference must be resolved by the authoritative rights repository and checked for exact source_id, expected scope fingerprint, RightsOperation, policy_version, rights_profile_reference, ALLOWED status, effective interval, and non-revoked/current state. Metadata checks use metadata_scope_fingerprint with METADATA_ACCESS; retained-content checks use retained_content_scope_fingerprint with PERSISTENT_STORAGE. A matching digest alone is never permission. Missing, duplicate, mismatched, unverifiable, expired, revoked, or superseded assessments fail closed.

This closes the manifest-definition blocker only. The current ContentRightsVerifier remains a Protocol/test double: authoritative assessment retrieval, source-profile/policy resolution, metadata-preservation rule binding, transaction-bound version locking/revocation serialization, retention enforcement, and PostgreSQL integration remain unimplemented and gated. The pure fingerprint properties do not determine legal sufficiency or authorize source acquisition, storage, external processing, or publication.

5. **Transaction-bound revalidation is mandatory.** After opening the UnitOfWork and before idempotency claim/replay or any business read/write that can lead to persistence, the application service must re-evaluate the exact authorization decision and all applicable metadata/content rights using that same UnitOfWork. The transaction-aware verifier must lock or otherwise serialize the authoritative grant, policy and RightsAssessment versions until the UnitOfWork commits or rolls back; a concurrent revocation, expiry or superseding assessment must either serialize after the write or cause the write to fail closed. A preflight check with `uow=None` is only an early rejection optimization and is never sufficient to authorize commit. The transaction-bound check is also mandatory before returning an idempotent replay. The current ArticleRevisionService now passes its active UnitOfWork to these verifier calls; concrete database adapters must implement and integration-test the locking/serialization guarantee.

**Trusted evaluation time:** The service now requires a `Clock` port and captures one timezone-aware application instant per rights evaluation. That same instant is supplied to metadata-preservation and, when applicable, persistent-storage verification. A naive or invalid clock value fails before transaction startup. `revision.observed_at` remains source-observation provenance and is never used to select the rights-evaluation window. A production Clock adapter and integration tests remain required.

The application service does not decide whether a license is legally sufficient. The concrete verifier must use the authoritative rights-assessment records and the approved rights policy; it must not trust a caller-supplied status or a content hash as permission. An empty rights-assessment reference set is always denied for a persisted revision; the service must fail closed before opening a write transaction. The current rights vocabulary has `METADATA_ACCESS` but no independent `METADATA_RETENTION` operation; the metadata-preservation rule must therefore be resolved by the source-specific rights profile/policy and must not be invented as a new operation identifier.

#### Command idempotency contract

`IdempotencyRepository.claim(scope, key, request_fingerprint, uow)` must atomically reserve the scoped key or return the previously completed result for the same request. A key reused with a different request fingerprint raises `IDEMPOTENCY_KEY_REUSE_CONFLICT`. Concurrent claims must be serialized by a unique constraint/locking strategy. `complete(..., result, uow)` stores the result in the same UnitOfWork as the Article and ArticleRevision writes. The idempotency record and business writes therefore commit or roll back together.

The deterministic request fingerprint binds command schema, actor and authorization references, expected aggregate version, optional Article ID, source-scoped identity (including its optional canonical URL), semantic revision fingerprint, storage reference, observation/change metadata, and rights-assessment references. Authorization and rights are revalidated before an idempotent replay is returned; a prior successful result must not bypass a later revocation or authorization expiry.

#### Append/reuse and concurrency behavior

- For a new source identity, generate the Article ID server-side, append revision 1, and save the initial Article projection in the same UnitOfWork. The repository must enforce source-identity uniqueness.

For the PostgreSQL persistence candidate, the `ArticleRevision` owner foreign key (`article_revisions.article_id -> articles.article_id`) must be `DEFERRABLE INITIALLY DEFERRED` because this service order appends the revision before inserting the initial Article projection. Both writes remain in one UnitOfWork and the constraint is checked at commit, so an orphan revision is still rejected. A different adapter must preserve equivalent atomic create semantics. The PoC-only migration 005 and POC-30 exercise this candidate; they do not approve a production migration or qualify PostgreSQL for production.
- For an explicit Article update, load the Article, verify the exact source identity, and require `CommandMetadata.expected_aggregate_version`. A stale version must fail without partial writes.
- Compare only the current revision fingerprint and schema version. An exact match reuses the current revision. If `original_url`, `canonical_url`, or `external_id` changed while the semantic fingerprint remained equal, the service refreshes the Article projection under optimistic concurrency without appending a new ArticleRevision. If no projection field changed, no projection write occurs. A different fingerprint appends the next immutable revision and advances the current projection.
- A create-by-source-identity request that resolves to an existing Article may be replayed only when its current fingerprint matches. A changed revision must use an explicit Article ID and expected aggregate version; it must not silently update an existing Article.
- Verify that the revision repository returned the requested Article ID and fingerprint, and that the saved Article projection points to that exact revision and has a server-returned aggregate version.
- Whether the Article is addressed by ID or resolved by source identity, the service verifies, in this order, that the Article exists, that its source identity matches, that it carries an aggregate version, and that its current-revision pointer equals the repository's current revision. Any inconsistency raises `INVARIANT_VIOLATION`; the Article is never silently repaired. A create-by-identity request additionally requires the current fingerprint to match (previous bullet).
- Repositories never commit or roll back the supplied UnitOfWork. The application service owns commit on success and rollback on failure, including failure signalled by cancellation or interruption (`BaseException`), so that no transaction is left open. All local writes, including idempotency completion, are atomic.

The current application implementation is covered by unit tests using synthetic in-memory adapters only. It does not supply production authorization, rights, idempotency, ID-generation, or PostgreSQL repository adapters. Those adapters and their integration/recovery tests remain mandatory before production collection or persistent content retention is enabled.

### 4.4 EventRepository

| Method | Signature | Contract |
|---|---|---|
| `get_by_id` | `get_by_id(event_id: ID<Event>) -> Optional<Event>` | Returns the current Event projection and version. |
| `find_candidates` | `find_candidates(query: EventCandidateQuery) -> Page<Event>` | Returns candidate Events only; retrieval is not an identity decision. Filters and ordering must be deterministic and bounded. |
| `append_authorized_event` | `append_authorized_event(command: CreateAuthorizedEvent, uow: UnitOfWork) -> Event` | Available only after the applicable EventCreationPolicy and authorization contracts are approved. Requires stable preassigned Event ID, current effective NEW_EVENT_CANDIDATE decision, policy version, actor/authorization reference, and idempotency identity. Creates Event and initial `EventHistory` atomically. Same logical retry returns the same Event; a conflicting fingerprint fails. |

This repository must not expose an unrestricted create operation to generic workflows. Until the creation gate is approved, the method is unavailable to production application flows.

### 4.5 EventMatchCaseRepository

| Method | Signature | Contract |
|---|---|---|
| `get_by_id` | `get_by_id(case_id: ID<EventMatchCase>) -> Optional<EventMatchCase>` | Returns case state, effective decision pointer and aggregate version. |
| `find_by_development_identity` | `find_by_development_identity(article_revision_id: ID<ArticleRevision>, development_key: Fingerprint) -> Optional<EventMatchCase>` | Enforces reuse for the same immutable revision and deterministic development scope. |
| `append_case` | `append_case(command: CreateEventMatchCase, uow: UnitOfWork) -> EventMatchCase` | Creates a case for one independently identified development in one exact ArticleRevision. Unique by revision and development key. Repeated identical command is idempotent. |
| `set_effective_decision` | `set_effective_decision(case_id: ID<EventMatchCase>, decision_id: ID<EventMatchDecision>, expected_version: Version, uow: UnitOfWork) -> EventMatchCase` | Updates the current pointer only when the decision belongs to this case and is the authorized successor to the prior effective decision. Participates in the same transaction as decision append and association reconciliation. |

### 4.6 EventMatchCandidateRepository

| Method | Signature | Contract |
|---|---|---|
| `get_by_id` | `get_by_id(candidate_id: ID<EventMatchCandidate>) -> Optional<EventMatchCandidate>` | Returns one immutable candidate evaluation. |
| `list_for_case` | `list_for_case(case_id: ID<EventMatchCase>, query: CandidateListQuery) -> Page<EventMatchCandidate>` | Returns only candidates scoped to the case, in stable order. |
| `append_evaluation` | `append_evaluation(candidate: EventMatchCandidate, uow: UnitOfWork) -> EventMatchCandidate` | Appends immutable candidate evidence. Idempotency is scoped by case, candidate Event, policy version and input fingerprint. A candidate evaluation never authorizes an ArticleEventLink. |

Candidate scores are not decision confidence. Semantic similarity may be absent; no missing score is replaced with zero.

### 4.7 EventMatchDecisionRepository

| Method | Signature | Contract |
|---|---|---|
| `get_by_id` | `get_by_id(decision_id: ID<EventMatchDecision>) -> Optional<EventMatchDecision>` | Returns an immutable decision. |
| `get_effective_for_case` | `get_effective_for_case(case_id: ID<EventMatchCase>) -> Optional<EventMatchDecision>` | Resolves the decision referenced by the case's effective pointer. |
| `append_decision` | `append_decision(decision: EventMatchDecision, expected_case_version: Version, uow: UnitOfWork) -> EventMatchDecision` | Appends a decision and preserves supersession history. MATCH must select exactly one eligible candidate from the same case. Non-MATCH outcomes cannot authorize an active association. Decision append, case pointer update and link reconciliation are one atomic local transaction. |

The repository does not calculate match scores or decide outcomes. Those belong to the approved matching policy and Event Resolution Workflow. Policy version, decision actor/method and rationale are mandatory provenance.

**Case-lifecycle contract:** The initial state, decision-to-case projection, allowed transitions, terminal states, and reopen/cancel behavior are defined by Document 17, Section 6 and implemented as pure domain policy with tests. Repository/application implementations must call that policy rather than inventing status mappings or setting arbitrary client-supplied states. The case-status transition, effective-decision pointer update, decision supersession, and ArticleEventLink activation/deactivation must be one UnitOfWork with expected-case-version validation. This executable lifecycle baseline does not accept GENI-ADR-002 or GENI-ADR-011 and does not enable production event matching; those approval, authorization, durable-adapter, and evaluation gates remain in force.

### 4.8 ArticleEventLinkRepository

| Method | Signature | Contract |
|---|---|---|
| `get_active_for_case` | `get_active_for_case(case_id: ID<EventMatchCase>) -> Optional<ArticleEventLink>` | Returns at most one active link for the case. |
| `activate_for_match` | `activate_for_match(command: ActivateArticleEventLink, uow: UnitOfWork) -> ArticleEventLink` | Requires the effective MATCH decision, exact case, exact ArticleRevision and Event selected by that decision. Enforces one active link per case. |
| `deactivate_for_successor` | `deactivate_for_successor(command: DeactivateArticleEventLink, uow: UnitOfWork) -> ArticleEventLink` | Preserves the old link and records the successor decision that authorized deactivation. Must be atomic with effective-decision pointer update. |

No method may create or activate a link from a candidate score, NEW_EVENT_CANDIDATE, NO_MATCH, AMBIGUOUS, or REVIEW_REQUIRED outcome.

### 4.9 EvidenceRepository

| Method | Signature | Contract |
|---|---|---|
| `get_by_id` | `get_by_id(evidence_id: ID<Evidence>) -> Optional<Evidence>` | Returns evidence metadata and permitted provenance/location references. |
| `append_evidence` | `append_evidence(evidence: Evidence, uow: UnitOfWork) -> Evidence` | Persists evidence identity, origin, source attribution, verification state and all permitted EvidenceLocation records atomically in the same UnitOfWork. Evidence does not by itself prove a claim. Source-derived content is subject to operation-specific rights and retention controls. |
| `list_for_subject` | `list_for_subject(subject: EvidenceSubject, query: EvidenceListQuery) -> Page<Evidence>` | Returns bounded, stable, access-controlled evidence references for an ArticleRevision, Event, Claim or Analysis as supported by the model. |

### 4.10 AnalysisRepository

| Method | Signature | Contract |
|---|---|---|
| `get_by_id` | `get_by_id(analysis_id: ID<Analysis>) -> Optional<Analysis>` | Returns immutable analysis output and version metadata. |
| `append_analysis` | `append_analysis(command: AppendAnalysis, uow: UnitOfWork) -> Analysis` | Persists one versioned Analysis together with its exact AnalysisInput and AnalysisEvidenceLink records in the same UnitOfWork, plus result-schema version, methodology version, model/prompt provenance where used, and explicit unknown/uncertainty semantics. |
| `list_for_event` | `list_for_event(event_id: ID<Event>, analysis_type: AnalysisType, query: AnalysisListQuery) -> `Page<Analysis>`` | Returns only the requested analysis type; importance, economic relevance and economic impact remain distinct types. |

The write command must reject missing required provenance and must not collapse unknown, not-established, zero, and false into one value.

### 4.11 ReportRepository

| Method | Signature | Contract |
|---|---|---|
| `get_by_id` | `get_by_id(report_id: ID<Report>) -> Optional<Report>` | Returns the exact immutable report version. |
| `get_latest_for_subject` | `get_latest_for_subject(subject: ReportSubject) -> Optional<Report>` | Returns the latest version for the requested subject without mutating historical versions. |
| `append_report_version` | `append_report_version(command: AppendReportVersion, uow: UnitOfWork) -> Report` | Appends an immutable report version with exact event/article-revision/analysis/evidence provenance. Report content, immutable content manifest, and all ReportEventLink, ReportEvidenceLink, ReportArticleLink and ReportAnalysisLink records commit atomically through ReportRepository. Generation alone does not publish or deliver the report. |

The report command includes a deterministic input fingerprint, template/version, generation provenance, and explicit content representation. Repeating the same logical generation request must not create uncontrolled duplicate versions.

### 4.12 PublicationDecisionRepository

| Method | Signature | Contract |
|---|---|---|
| `get_by_id` | `get_by_id(decision_id: ID<PublicationDecision>) -> Optional<PublicationDecision>` | Returns an immutable eligibility decision. |
| `get_effective_for_report` | `get_effective_for_report(report_id: ID<Report>) -> Optional<PublicationDecision>` | Returns the effective decision for the exact report version, not merely a mutable report family. |
| `append_decision` | `append_decision(command: AppendPublicationDecision, uow: UnitOfWork) -> PublicationDecision` | Persists an immutable decision, policy version, reasons, caveats, actor/provenance and supersession link. A material review outcome must result in a successor decision. This method never calls an external publication target. |

A decision for one report version does not authorize publication of a different version. Publication eligibility and recipient-distribution authorization remain separate.

### 4.13 ProcessingRunRepository

| Method | Signature | Contract |
|---|---|---|
| `get_by_id` | `get_by_id(run_id: ID<ProcessingRun>) -> Optional<ProcessingRun>` | Returns durable run state and version. |
| `create_run` | `create_run(command: CreateProcessingRun, uow: UnitOfWork) -> ProcessingRun` | Creates one logical run using a stable run/idempotency identity and explicit target/run type. Repeated same-fingerprint command returns the same logical run. |
| `transition_run` | `transition_run(command: TransitionProcessingRun, expected_version: Version, uow: UnitOfWork) -> ProcessingRun` | Applies only an allowed transition, with actor, time, reason/error category and optimistic concurrency. Exact allowed states/transitions must be imported from the approved processing state machine; this contract does not invent them. |
| `find_recoverable` | `find_recoverable(query: RecoverableRunQuery) -> Page<ProcessingRun>` | Returns bounded candidates for recovery only. It does not grant worker ownership; lease acquisition and fencing-token validation are separate required controls under GENI-ADR-016. |

A run status timestamp is not proof of lease ownership. No worker may commit a state change without validating its current fencing token when durable leases are enabled.

### 4.14 ReviewRepository

| Method | Signature | Contract |
|---|---|---|
| `get_by_id` | `get_by_id(review_record_id: ID<ReviewRecord>) -> Optional<ReviewRecord>` | Returns the current review-task projection and aggregate version; it does not authorize an action or imply that the lifecycle is implementation-ready. |
| `create_task` | `create_task(command: CreateReviewTask, uow: UnitOfWork) -> ReviewRecord` | Creates one typed review task for an exact supported subject and decision reference. The initial status and required `CREATED` action must be assigned by the approved lifecycle policy; this method is blocked until that policy and DTO schema are approved. |
| `append_action` | `append_action(command: AppendReviewAction, expected_version: Version, uow: UnitOfWork) -> ReviewAction` | Appends one immutable action with atomically allocated per-task sequence and idempotency enforcement. Updating the ReviewRecord projection in the same UnitOfWork is permitted only under the approved action-to-projection mapping; no mapping is inferred here. |
| `list_actions` | `list_actions(review_record_id: ID<ReviewRecord>, query: ReviewActionListQuery) -> Page<ReviewAction>` | Returns immutable actions in sequence order with bounded pagination; it does not reconstruct a projection using unapproved transition rules. |

`ReviewRepository` owns persistence of ReviewRecord and ReviewAction only. ReviewService validates actor authority and the approved lifecycle policy; a review action never directly mutates the authoritative domain decision or performs publication, delivery, rights, or event-identity side effects.

### 4.15 ReviewContextLinkRepository

| Method | Signature | Contract |
|---|---|---|
| `add_context_links` | `add_context_links(review_record_id: ID<ReviewRecord>, links: NonEmptyList<ReviewContextLinkInput>, uow: UnitOfWork) -> List<ReviewContextLink>` | Adds exact typed context references for an existing review task. The application validates reference existence, subject association, reviewer access, and task mutability. All links in the command are persisted atomically. |
| `list_for_review` | `list_for_review(review_record_id: ID<ReviewRecord>) -> List<ReviewContextLink>` | Returns the task's immutable context references in deterministic order. It must not dereference or copy restricted source content. |

Context links are immutable once the review is completed. Corrections require a successor task or an append-only action consistent with the approved review policy. Field-level DTO schemas, ordering, uniqueness, and completion-race behavior remain Gate A decisions.

### 4.16 DuplicateCandidateRepository

| Method | Signature | Contract |
|---|---|---|
| `get_by_id` | `get_by_id(candidate_id: ID<DuplicateCandidate>) -> Optional<DuplicateCandidate>` | Returns one immutable pairwise candidate evaluation and its exact ArticleRevision references. |
| `find_by_identity` | `find_by_identity(article_revision_id_a: ID<ArticleRevision>, article_revision_id_b: ID<ArticleRevision>, matching_method: DuplicateMatchingMethod, matching_policy_version: Version, input_fingerprint: Fingerprint) -> Optional<DuplicateCandidate>` | Resolves the candidate using the approved canonical revision-pair ordering. Reverse-order input must resolve to the same logical pair. |
| `append_candidate` | `append_candidate(command: AppendDuplicateCandidate, uow: UnitOfWork) -> DuplicateCandidate` | Appends immutable candidate evidence with actor and authorization provenance. Enforces distinct revisions, Article/revision ownership, canonical pair ordering and idempotency for the same pair/method/policy/input fingerprint. A changed input or policy creates a new candidate evaluation. |

The repository does not decide whether the pair is duplicate, merge or delete Articles, or create an event association. Similarity scores remain nullable and are not probabilities unless separately calibrated.

### 4.17 DuplicateDecisionRepository

| Method | Signature | Contract |
|---|---|---|
| `get_by_id` | `get_by_id(decision_id: ID<DuplicateDecision>) -> Optional<DuplicateDecision>` | Returns one immutable decision and its supersession reference. |
| `get_effective_for_candidate` | `get_effective_for_candidate(candidate_id: ID<DuplicateCandidate>) -> Optional<DuplicateDecision>` | Resolves the unique terminal decision in the candidate's linear supersession chain. No decision means no effective outcome. |
| `append_decision` | `append_decision(command: AppendDuplicateDecision, expected_effective_decision_id: Optional<ID<DuplicateDecision>>, uow: UnitOfWork) -> DuplicateDecision` | Appends an immutable decision with authorization provenance only when the expected predecessor equals the current effective decision. The first decision requires no predecessor; a successor must reference the current effective decision for the same candidate. Enforces one initial decision and at most one direct successor per decision. Stale or competing writes return CONFLICT. |

The effective decision is the unique terminal node of the immutable supersession chain; it is not a mutable flag on a DuplicateDecision. An optional materialized lookup value is only a rebuildable projection and cannot replace the authoritative chain. A duplicate decision never deletes, merges, or rewrites either Article or ArticleRevision and never creates an ArticleEventLink.

## 5. Cross-repository transaction map

The following local write sets are indivisible. They must be implemented through one UnitOfWork or an equivalent proven consistency mechanism:

| Operation | Atomic local write set |
|---|---|
| Persist a material article revision | ArticleRevision insert + Article current-projection update + associated processing/idempotency state required by the operation |
| Append a duplicate candidate | Immutable DuplicateCandidate insert + scoped idempotency result; no Article or ArticleRevision is merged or deleted |
| Append a duplicate decision | Immutable DuplicateDecision insert + linear supersession constraint/idempotency result; effective outcome resolves from the unique terminal decision in the chain |
| Create an Event | Event insert + initial `EventHistory` + authorized creation/idempotency provenance |
| Record an event-match decision | EventMatchDecision append + EventMatchCase effective pointer + required ArticleEventLink activation/deactivation |
| Persist evidence-backed analysis | Analysis append + exact AnalysisInput and AnalysisEvidenceLink set, all owned by AnalysisRepository and committed atomically |
| Persist report version | Report version + immutable content manifest + all ReportEventLink, ReportArticleLink, ReportAnalysisLink and ReportEvidenceLink rows, committed atomically by ReportRepository |
| Record publication eligibility | PublicationDecision append + supersession/effective-decision projection, if one is used |
| Create review task | ReviewRecord insert + initial `CREATED` ReviewAction + initial projection, once the approved initial-state/action mapping exists |
| Append review action | ReviewAction append + sequence/idempotency claim + ReviewRecord projection update, once the approved action-to-projection mapping exists |
| Attach review context | All ReviewContextLink inserts for one command, after subject/access validation |

The external publication call is explicitly outside the transaction. Its logical PublicationRecord and durable intent must exist before the call; attempt result and reconciliation state are committed afterward. Delivery follows the equivalent durable-intent pattern.

## 6. Required application commands and orchestration boundaries

Repositories are not called directly by transport handlers or LLM-generated tool code. Application workflows own orchestration and authorization.

| Application operation | Required inputs | Required result |
|---|---|---|
| `PersistArticleRevision` | Source ID, source-scoped article identity, normalized revision content/reference, content fingerprint, normalization version, observed time, rights decision references, idempotency metadata | Article ID, exact revision ID, created/reused indicator, resulting Article version |
| `EvaluateArticleDuplicate` | Two exact ArticleRevision IDs and owning Article IDs, approved duplicate method/policy version, exact comparison inputs and fingerprint, similarity signals where available | Immutable DuplicateCandidate ID; candidate evaluation only, never an authoritative duplicate decision |
| `ApplyDuplicateDecision` | DuplicateCandidate ID, one allowed outcome, rationale, decision method/policy version, actor/authorization context, expected effective predecessor and idempotency metadata | Immutable DuplicateDecision ID and effective outcome for that exact pair; no Article merge/deletion and no event decision |
| `ResolveEventDevelopment` | Exact ArticleRevision ID, stable development key, scope description, matching policy version, candidate retrieval/evaluation inputs, execution metadata | EventMatchCase ID, immutable candidate IDs, immutable decision ID or explicit unresolved outcome |
| `ApplyEventMatchDecision` | Case ID, decision ID, expected case version, authorization context where required | Effective decision ID and resulting active-link state |
| `RecordEvidence` | Evidence source/origin, exact subject references, permitted location references, rights provenance, idempotency metadata | Evidence ID and provenance result |
| `PersistAnalysis` | Analysis type, exact inputs/evidence IDs, schema/methodology/prompt/model versions as applicable, result and uncertainty representation | Immutable Analysis ID |
| `CreateReportVersion` | Exact source revisions, event/analysis/evidence references, template version, generation provenance, deterministic fingerprint | Immutable Report version ID and provenance completeness result |
| `DecidePublicationEligibility` | Exact Report version, policy version, evidence/rights/security context, reviewer decision references where applicable | Immutable PublicationDecision ID and permitted next action |
| `CreateReviewTask` | One canonical review family, exact subject and related decision references, reason, priority-policy version, actor/authorization context, idempotency metadata | ReviewRecord ID; execution remains blocked until approved initial-state and DTO contracts exist |
| `AppendReviewAction` | ReviewRecord ID, action type, actor/authorization context, expected version, idempotency metadata, action-specific fields | Immutable ReviewAction ID and resulting projection only under an approved transition contract |
| `AttachReviewContext` | ReviewRecord ID and exact typed context references with reviewer-access context | Immutable ReviewContextLink IDs; no source content is copied |

These command names identify logical boundaries; they do not authorize a workflow whose governing ADR or policy is still Proposed. The application must fail closed when required authorization or policy references are missing, stale, revoked, or out of scope.

## 7. State-transition and concurrency requirements

1. Every mutable aggregate update supplies an expected version or equivalent compare-and-swap condition.
2. Immutable records are appended; corrections create successors and preserve supersession links.
3. A decision pointer is a projection, not the authoritative historical record.
4. EventMatchDecision and ArticleEventLink changes are atomic; only the effective MATCH decision can authorize one active link per case.
5. PublicationDecision is not PublicationRecord; eligibility does not execute an external side effect.
6. A ProcessingRun is not a worker lease. A stale worker must be fenced from committing after lease ownership changes.
7. Unknown external outcomes are not failures and are not blindly retried; reconcile first.
8. A duplicate idempotency key with a different request fingerprint is a conflict.
9. Empty, unknown, denied, not-established and zero values remain semantically distinct.
10. No repository method silently performs a domain decision, calls an LLM, accesses the network, or triggers an external side effect.

## 8. Implementation and approval gates

### Gate A — Contract approval

Before implementation of these contracts:
- Project Owner approval for the bounded synthetic fixture scope is recorded in this document's header; this does not approve any capability-dependent ADR or production operation.
- The relevant ADRs are explicitly accepted or the affected capability is isolated behind a disabled boundary.
- For any ReviewService capability: approve the `CreateReviewTask`, `AppendReviewAction`, and `ReviewActionListQuery` schemas; define the initial ReviewRecord state, complete status transition graph, action-to-projection mapping, terminal/cancellation semantics, reopen-segment identity, concurrency/sequence behavior, and authorization matrix; accept GENI-ADR-014. Until all are complete, ReviewRepository and ReviewContextLinkRepository may be contract-tested as persistence interfaces only, but no material review workflow may be enabled.
- Document 02 ownership and transaction crosswalk remains consistent with these method contracts.
- Document 03 schema constraints can enforce the listed uniqueness and referential invariants.
- Security, content-rights and privacy authorization requirements are mapped to each operation.

### Gate B — Technology proof and implementation selection

Before persistence adapters are selected:
- GENI-ADR-005 is Accepted as the PostgreSQL target decision. Production persistence adapter selection and activation remain blocked until PostgreSQL qualification under GENI-ADR-005-POC-001 has an approved workload profile, predeclared thresholds, all mandatory correctness/failure gates, reproducible raw evidence, and a reviewed qualification recommendation. The protocol itself is not evidence of a passing PoC.
- Exact PostgreSQL version, driver, query/ORM layer, migration tool, async strategy, transaction isolation/locking, connection lifecycle, deployment topology, and backup/restore procedure are recorded in the Accepted ADR and synchronized implementation baseline.
- GENI-ADR-016 is accepted before durable lease, fencing, idempotency and recovery behavior is treated as approved implementation policy.

### Gate C — Executable verification

Before a first-slice milestone is declared complete:
- Every repository contract has schema/type tests and contract tests.
- Atomic write sets have rollback and failure-injection tests.
- Optimistic concurrency has stale-write tests.
- Idempotency has same-fingerprint replay and different-fingerprint conflict tests.
- Event matching has case-scoped candidate/decision/link invariant tests.
- Review lifecycle tests are required only before a later ReviewService capability is enabled; they must cover task creation, exact typed subjects, append-only action ordering, idempotency, projection rebuild, authorization, concurrency, context-link access, and all approved transitions, and must not encode provisional transitions.
- The first slice creates no PublicationDecision and invokes no publication or delivery operation; tests must prove those boundaries remain disabled.
- Rights/privacy denial, unknown, expiry, revocation and scope-mismatch tests fail closed.
- Processing recovery tests prove stale workers cannot commit.
- End-to-end fixture tests preserve exact ArticleRevision, Evidence, Analysis and Report provenance.
- CI results and commit SHA are recorded; documentation alone is not evidence of passing tests.

## 9. Unresolved items intentionally not decided here

**Event identity operation boundary:** Documents 02/03 and GENI-ADR-011 define the logical identity model and workflow invariants. Section 10.17 now adds a provisional application command, aggregate-repository, query, transaction, and recovery contract. It does not approve the policy or activate execution. Remaining blockers are GENI-ADR-011 acceptance; approved operation/cardinality and allocation policies; authoritative authorization and survivor-selection policy; durable ProcessingStep/Attempt/ExecutionLease persistence and typed reconciliation-work correlation; production Event/`EventHistory`/operation/report-impact adapters; and failure-injection, concurrency, replay, and recovery evidence. The workflow must not directly repoint ArticleEventLink records: affected cases are re-resolved through successor EventMatchDecision records. Report versions, ReportEventLinks, publication decisions/records/attempts, and delivery records remain immutable. Any successor report, external replacement/withdrawal, or recipient correction remains a separate authorized workflow.

The following remain open and must not be guessed by implementers:

- Concrete programming-language types, ID encoding and serialization.
- Exact PostgreSQL version, schema details, driver, ORM/query layer and migration tool.
- Transaction isolation level, lock strategy and numeric concurrency targets.
- EventCreationPolicy values, authorization owner and review requirements.
- Event matching thresholds, scoring calibration and policy version semantics.
- Source-specific rights profiles, retention periods and permitted content operations.
- Privacy lawful-basis/jurisdiction rules, provider/region allowlists and transfer decisions.
- Publication quality thresholds, reviewer roles and target-specific replacement/withdrawal capabilities.
- Review priority scale/SLA, task initial-state rule, action-to-status projection, reopened task-segment identity, terminal-state and cancellation rules, and reviewer role/separation-of-duties matrix.
- Numeric retry counts, timeouts, page-size maxima, lease durations and recovery objectives.
- External API or transport framework.

These are explicit dependencies, not missing values to be filled with arbitrary defaults.

## 10. Field-level DTO schema tranche (v1.2)

### 10.1 Authority and schema notation

This section records only fields explicitly supported by Documents 02/03 and the existing method contracts. It is a logical field catalogue, not a wire-format schema. It does not select UUID/string encodings, JSON property names, database columns, enum serialization, maximum lengths, or transport validation rules.

- **Required** means the domain model or operation contract requires the value for the stated operation.
- **Conditional** means required only for the stated outcome/type.
- **Nullable** means the model explicitly permits absence.
- **TBD** means the source documents do not establish a safe field contract; implementation is blocked until resolved.
- Common command metadata in §3.2 applies to state-changing commands. The metadata is not duplicated in each table.
- A repository DTO must not accept client-supplied values for fields that are server-owned projections, such as effective pointers or current statuses.

### 10.2 CreateEventMatchCase

| Field | Type | Requiredness | Validation / invariant | Authority |
|---|---|---|---|---|
| `article_revision_id` | `ID<ArticleRevision>` | Required | Must resolve to the exact immutable revision; case scope cannot drift to another revision. | Document 03 §7.1 |
| `development_key` | `Fingerprint` | Required | Deterministic and stable within the exact ArticleRevision; identifies one development, not a random run. Unique with ArticleRevision. | Document 03 §7.1 |
| `scope_description` | `string` | Required | Describes the independently identified development. Exact length/normalization constraints TBD. | Document 03 §7.1 |
| `metadata` | `JSON/object` | Optional | Must not duplicate authoritative fields or contain secrets/restricted source content by default. Schema TBD. | Document 03 §7.1 |

Server-owned fields: case ID, initial case status, effective-decision pointer, created/closed timestamps, and aggregate version. The canonical initial status is `OPEN`; the decision-to-case projection and allowed state transitions are defined by Document 17, Section 6. Case creation and state changes must use dedicated authorized application commands; callers cannot supply status or effective pointers. The authorization matrix and production command enablement remain subject to the relevant ADR approval and release gates.

### 10.3 EventMatchCandidate evaluation record

| Field | Type | Requiredness | Validation / invariant | Authority |
|---|---|---|---|---|
| `id` | `ID<EventMatchCandidate>` | Required | Stable immutable record identity. | Document 03 §7.2 |
| `case_id` | `ID<EventMatchCase>` | Required | Must resolve to the exact case. | Document 03 §7.2 |
| `candidate_event_id` | `ID<Event>` | Required | Candidate Event must be eligible in this case. | Document 03 §7.2 |
| `lexical_similarity` | `number/null` | Nullable | Null when not evaluated; scale/direction/version semantics must be defined by matching policy. | Document 03 §7.2 |
| `semantic_similarity` | `number/null` | Nullable | Must remain null when semantic retrieval is disabled/not evaluated. | Document 03 §7.2 |
| `entity_overlap_score` | `number/null` | Nullable | Null when not evaluated; no implicit zero. | Document 03 §7.2 |
| `temporal_compatibility_score` | `number/null` | Nullable | Null when not evaluated; no implicit zero. | Document 03 §7.2 |
| `geographic_compatibility_score` | `number/null` | Nullable | Null when not evaluated; no implicit zero. | Document 03 §7.2 |
| `overall_score` | `number/null` | Nullable | Null when not evaluated; not a decision confidence. | Document 03 §7.2 |
| `matching_method` | `string/enum` | Required | Vocabulary and allowed methods require matching-policy approval. | Document 03 §7.2 |
| `matching_policy_version` | `Version` | Required | Must identify the exact policy/configuration used. | Document 03 §7.2 |
| `candidate_input_fingerprint` | `Fingerprint` | Required | Covers revision/development scope, candidate Event version and evaluation inputs/configuration. | Document 03 §7.2 |
| `supersedes_candidate_id` | `Optional<ID<EventMatchCandidate>>` | Nullable | If present, same case and same candidate Event; no cross-case supersession. | Document 03 §7.2 |
| `candidate_status` | `enum` | Required | Candidate-processing status only; never ACCEPTED/REJECTED/SUPERSEDED. | Document 03 §7.2 |
| `evaluation_reason` | `string` | Required | Explains eligibility/ineligibility/evaluation; exact length TBD. | Document 03 §7.2 |
| `evaluated_at` | `Instant` | Required | Timestamp of evaluation. | Document 03 §7.2 |
| `created_at` | `Instant` | Required | Immutable creation timestamp. | Document 03 §7.2 |
| `metadata` | `JSON/object` | Optional | Versioned extension only; schema TBD. | Document 03 §7.2 |

The allowed candidate processing vocabulary is only exemplified as `GENERATED`, `EVALUATED`, and `INELIGIBLE`; the authoritative complete enum and transition rules are not explicitly closed. Do not treat this illustrative list as a final exhaustive enum until approved.

### 10.4 EventMatchDecision

| Field | Type | Requiredness | Validation / invariant | Authority |
|---|---|---|---|---|
| `id` | `ID<EventMatchDecision>` | Required | Immutable decision identity. | Document 03 §7.3 |
| `case_id` | `ID<EventMatchCase>` | Required | Must identify exactly one case. | Document 03 §7.3 |
| `outcome` | `enum` | Required | One of MATCH, NEW_EVENT_CANDIDATE, NO_MATCH, AMBIGUOUS, REVIEW_REQUIRED. | Document 03 §7.3 |
| `selected_candidate_id` | `Optional<ID<EventMatchCandidate>>` | Conditional | Required exactly for MATCH; candidate must be eligible and belong to same case. | Document 03 §7.3 |
| `proposed_event_reference` | `Optional<ID<Event>>` | Conditional | Required for NEW_EVENT_CANDIDATE; stable preassigned identifier; does not itself create Event/link. | Document 03 §7.3 |
| `decision_method` | `string/enum` | Required | Method vocabulary and authorization semantics TBD under matching policy. | Document 03 §7.3 |
| `decision_confidence` | `number/null` | Optional | Distinct from candidate similarity; semantics/calibration must be explicit. | Document 03 §7.3 |
| `decision_rationale` | `string` | Required | Must explain outcome; exact length/format TBD. | Document 03 §7.3 |
| `matching_policy_version` | `Version` | Required | Exact policy version used. | Document 03 §7.3 |
| `decided_by_type` | `string/enum` | Required | Actor category; vocabulary and authorization mapping TBD. | Document 03 §7.3 |
| `decided_by_reference` | `string/reference` | Required | Must resolve to authenticated actor/service identity; representation TBD. | Document 03 §7.3 |
| `authorization_reference` | ``AuthorizationReference`` | Required | Immutable reference from trusted security/application context; must resolve to the exact action, case/resource, actor, scope, policy/version, timestamp, and result. | Documents 03 §7.3, 08 §5 |
| `supersedes_decision_id` | `Optional<ID<EventMatchDecision>>` | Nullable | If present, same case and must be prior effective decision; one direct successor constraint applies. | Document 03 §§7.3–7.4 |
| `created_at` | `Instant` | Required | Immutable decision timestamp. | Document 03 §7.3 |
| `metadata` | `JSON/object` | Optional | Must not override typed authoritative fields. | Document 03 §7.3 |

Outcome-specific constraints:
- MATCH: exactly one selected candidate; proposed_event_reference absent.
- NEW_EVENT_CANDIDATE: proposed_event_reference required; selected_candidate_id absent.
- NO_MATCH, AMBIGUOUS, REVIEW_REQUIRED: neither candidate selection nor event creation authorization is implied.
- A review action is not a decision. A material review outcome creates a successor decision.
- The case effective pointer and all affected ArticleEventLink changes are one atomic write set.

### 10.5 AppendPublicationDecision

| Field | Type | Requiredness | Validation / invariant | Authority |
|---|---|---|---|---|
| `id` | `ID<PublicationDecision>` | Required | Immutable decision identity. | Document 03 §11.6 |
| `report_id` | `ID<Report>` | Required | Exact immutable report version, never a report family/current alias. | Documents 03 §11.6, 15 §4.12 |
| `decision` | `enum` | Required | PUBLISH, PUBLISH_WITH_CAVEATS, HOLD_FOR_REVIEW, REJECT. | Document 03 §11.6 |
| `reason_codes` | `list<string/enum>` | Required | Controlled vocabulary is TBD; must be stable and auditable. | Document 03 §11.6 |
| `explanation` | `string` | Required | Rationale for the decision; exact constraints TBD. | Document 03 §11.6 |
| `caveats` | `Optional<list/string>` | Nullable | Required in meaningful form for PUBLISH_WITH_CAVEATS; exact representation TBD. | Document 03 §11.6 |
| `policy_version` | `Version` | Required | Exact publication policy version. | Document 03 §11.6 |
| `actor_type` | `ActorType` | Required | Authenticated actor category from trusted command context; allowed values are governed by the security identity contract, not caller-supplied role text. | Documents 03 §11.6, 08 §5 |
| `actor_reference` | ``ActorReference`` | Required | Authenticated human or service identity; must resolve through the security layer. | Documents 03 §11.6, 08 §5 |
| `authorization_reference` | ``AuthorizationReference`` | Required | Immutable authorization/audit reference for the exact decision action; must be resolvable and valid at decision time. | Documents 03 §11.6, 08 §5 |
| `decided_at` | `Instant` | Required | Immutable decision time. | Document 03 §11.6 |
| `supersedes_decision_id` | `Optional<ID<PublicationDecision>>` | Nullable | If present, must belong to the same exact report version and be the effective predecessor. | Document 03 §11.6 |
| `metadata` | `JSON/object` | Optional | Typed decision fields remain authoritative. | Document 03 §11.6 |

**Resolved provenance contract:** Document 03 §11.6 and this DTO now use the same required `actor_type`, `actor_reference`, and `authorization_reference` fields. Values originate from authenticated command/security context; repositories persist validated references and must not infer authorization from caller-supplied role strings. The security/audit layer must be able to resolve the authorization reference to actor, action, resource, scope, policy/version, timestamp and result. A missing, invalid, stale or unverifiable reference blocks the append. **Effective-successor contract:** the first decision has no predecessor; each successor names the current effective decision for the exact report version. Only one direct successor may reference a predecessor. Append validates expected aggregate version and predecessor, then persists the decision and effective pointer atomically. A stale/concurrent append returns CONFLICT. See GENI-FOUNDATION-017 §8.

### 10.6 CreateProcessingRun

| Field | Type | Requiredness | Validation / invariant | Authority |
|---|---|---|---|---|
| `id` | `ID<ProcessingRun>` | Required or server-assigned | Stable logical run identity; assignment ownership must be fixed by implementation contract. | Document 03 §13.1 |
| `run_type` | `string/enum` | Required | Must identify the workflow kind; vocabulary is not closed in Document 03. | Document 03 §13.1 |
| `target_type` | `string/enum` | Required | Must pair with target_id and resolve to a supported target family. | Document 03 §13.1 |
| `target_id` | `ID<target>` | Required | Polymorphic reference; application validates existence and target_type agreement. | Document 03 §13.1 |
| `idempotency_key` | `string` | Required | Unique within canonical operation/target scope; exact format/length TBD. | Documents 03 §13.1, §13.2.2 |
| `input_fingerprint` | `Fingerprint` | Required | Same key + same fingerprint reuses logical operation; changed fingerprint conflicts. | Documents 03 §§13.1, 13.2.2 |

Server assigns the run ID and initial PENDING status. started_at remains null until the first valid transition to RUNNING; lease and heartbeat fields are initialized only when a worker lease is acquired. Retry scheduling is represented separately from lifecycle status. Terminal-run retry creates a successor run with parent_run_id; PARTIALLY_COMPLETED recovery resumes the same run under explicit recovery authorization. See GENI-FOUNDATION-017 §4.

### 10.7 TransitionProcessingRun

| Field | Type | Requiredness | Validation / invariant | Authority |
|---|---|---|---|---|
| `run_id` | `ID<ProcessingRun>` | Required | Exact durable run. | Document 03 §13.1 |
| `expected_version` | `Version` | Required | Compare-and-swap against current aggregate version. | Document 15 §§4.13, 7 |
| `new_status` | `ProcessingRunStatus` | Required | Must be one of the declared statuses and an allowed transition under GENI-FOUNDATION-017 §4; arbitrary status assignment is rejected. | Document 03 §13.1 |
| `actor/worker_reference` | ``ActorReference`` | Required | Authenticated service/worker identity; concrete representation TBD. | Documents 15 §3.2, 03 §13.2.1 |
| `fencing_token` | `integer` | Conditional | Required for every worker state-changing write when durable leases are enabled; must equal current token. | Document 03 §13.2.1 |
| `occurred_at` | `Instant` | Required | Server-trusted transition time; clock authority/precision TBD. | Document 15 §4.13 |
| `reason/error_category` | `Optional<string/enum>` | Conditional | Required when transition represents failure/cancellation or other reasoned outcome; exact categories TBD. | Document 15 §4.13 |

ProcessingRun transitions, terminal states, recovery identity, and step aggregation are defined in GENI-FOUNDATION-017 §4. This DTO must invoke that policy; it must not accept a caller-supplied arbitrary target status.

### 10.8 RecoverableRunQuery and shared query DTOs

| DTO | Fields established by source | Still unresolved |
|---|---|---|
| `RecoverableRunQuery` | Bounded page limit and optional cursor are required by the generic Page/query contract; optional filters may scope run type/target/status only if approved. | Exact filters, eligible statuses, ordering, lease-expiry cutoff, consistency semantics and max page size. |
| `CandidateListQuery` | Bounded limit, optional cursor, stable ordering. | Sort keys, filter set, maximum page size and cursor encoding. |
| `SourceCollectionQuery` | Optional source-type, language, geographic-scope and status filters; bounded limit; optional cursor. | Exact enum vocabularies, default/max page size, ordering and cursor format. |
| `EventCandidateQuery` | Candidate retrieval must be bounded, deterministic and stably ordered. | Filter fields, eligibility rules, tie-breakers and page bounds. |
| `AnalysisListQuery` | Query is scoped by event_id and analysis_type in repository signature. | Additional filters, sort order and page contract details. |

### 10.9 Explicit state-machine inventory

The state-machine gaps identified in version 1.9 have been closed at the logical policy level by GENI-FOUNDATION-017. That document is the normative, executable lifecycle contract for the initial implementation foundation. The Python policies and unit tests implement its transition guards and projection rules.

| Aggregate / concept | Closed lifecycle contract | Remaining implementation boundary |
|---|---|---|
| ProcessingRun | States, transitions, terminal states, recovery identity, and run aggregation are defined in GENI-FOUNDATION-017 §§4.1–4.3. | Durable history, fencing, attempts, and transactional persistence. |
| ProcessingStep | Closed status vocabulary, transitions, retry/block guards, and terminal semantics are defined in GENI-FOUNDATION-017 §5. | ProcessingStepAttempt persistence and run/step transaction implementation. |
| EventMatchCase | Initial state, decision-to-case projection, transitions, reopening, and terminal states are defined in GENI-FOUNDATION-017 §6. | Atomic persistence with effective decision and ArticleEventLink reconciliation. |
| EventMatchCandidate | GENERATED → EVALUATED/INELIGIBLE and immutable successor behavior are defined in GENI-FOUNDATION-017 §7. | Candidate persistence, uniqueness, and concurrent idempotency. |
| EventMatchDecision | Immutable outcome and linear successor semantics are defined in Documents 03/15 and GENI-FOUNDATION-017 §8. | Database uniqueness, authorization, and transaction proof. |
| PublicationDecision | Exact-report-version scope, linear effective successor, and outcome effects are defined in GENI-FOUNDATION-017 §8. | Caveat DTO, authorization, uniqueness, and persistence concurrency. |
| PublicationRecord / PublicationAttempt | EXECUTE/RECONCILE outcome mapping and unknown-outcome behavior are defined in GENI-FOUNDATION-017 §9. | Provider-specific reconciliation and durable attempt persistence. |
| DeliveryRecord / DeliveryAttempt | Same external-operation state model as publication, with recipient authorization revalidation, is defined in GENI-FOUNDATION-017 §9. | Destination-specific idempotency and reconciliation contract. |
| ReviewRecord / ReviewAction | Initial action, status projection, action guards, and successor-segment reopening are defined in GENI-FOUNDATION-017 §10. | Reviewer identity/authorization and persistence sequencing. |
| ExecutionLease / IdempotencyRecord | Ownership, fencing, and scoped replay semantics remain defined in Document 03 §13.2. | Concrete database atomicity, expiry policy, and operational tuning. |

A lifecycle being specified and unit-tested does not imply that its persistence adapter, authorization policy, or external capability is enabled.

### 10.10 Remaining contract blockers

The lifecycle transition tables previously listed as open questions are no longer open at the logical policy level. The following work remains mandatory before dependent persistence or external workflows are enabled.

#### 10.10.1 Field-level command and query schemas

For each first-slice DTO, define a versioned schema with:
- Exact field name, type, requiredness, and null semantics.
- String length, numeric range, enum vocabulary, canonicalization, and timezone rules.
- Server-owned versus caller-owned fields.
- Actor and authorization context requirements.
- Idempotency scope and request fingerprint inputs.
- Expected aggregate version and conflict behavior.
- Validation and typed failure outcomes.
- Data classification and permitted logging behavior.

For the deterministic fixture slice, complete only the DTOs exercised by its enabled operations: fixture-backed Source/Article references and article/revision append commands; pairwise DuplicateCandidate evaluation and DuplicateDecision append; EventCandidateQuery (if candidate retrieval is performed), CreateEventMatchCase, event candidate evaluation, EventMatchDecision append, ArticleEventLink activation/deactivation; Evidence append; deterministic fixture Analysis append; Report version append; and ProcessingRun commands/queries if run tracking is included. Each enabled query must define stable ordering, bounded page size, and cursor consistency. The following are not first-slice DTO requirements and remain deferred: SourceCollectionQuery, UpdateSourceConfiguration, production SourceArticleIdentity canonicalization, PublicationDecision append, material ReviewService commands, and provider-specific request/usage DTOs. A test-scoped fixture identity or deterministic fixture payload must not be promoted to a production canonicalization, analysis methodology, or report-format decision.

#### 10.10.2 Persistence and transaction proof

Before selecting or enabling the production PostgreSQL configuration, complete GENI-ADR-005 proof-of-concept and record:
- Exact PostgreSQL version and supported upgrade policy.
- Driver and synchronous/asynchronous access strategy.
- Migration tool and clean-install/upgrade behavior.
- Transaction isolation/locking and optimistic concurrency behavior.
- Unique constraints for idempotency and linear decision successors.
- Concurrent writer measurements under the expected deployment topology.
- Backup/restore and crash-recovery evidence.

For each multi-aggregate transition, identify the exact write set and prove atomicity. External effects must use durable intent and attempt records; they must never be included in a long-running database transaction.

#### 10.10.3 Authorization, policy, and capability gates

The following are separate from lifecycle mechanics and remain governed by their ADRs:
- GENI-ADR-002 article-deduplication/event-matching separation and pairwise duplicate-decision semantics.
- GENI-ADR-004 publication eligibility and publication policy.
- GENI-ADR-005 persistence selection.
- GENI-ADR-006 provider-independent LLM execution.
- GENI-ADR-011 event identity and matching policy.
- GENI-ADR-013 source-specific rights and content use.
- GENI-ADR-014 reviewer identity, authority, and material review actions.
- GENI-ADR-016 durable async execution, leases, idempotency, and recovery.
- GENI-ADR-017 LLM budget and evaluation policy.
- GENI-ADR-019 economic assessment methodology.
- GENI-ADR-020 privacy processing authorization.

No transition table grants authority. Every material command still requires server-side authorization and immutable provenance.

#### 10.10.4 Persistence-specific records still required

Before implementing the corresponding capability, add explicit contracts for:
- ProcessingStepAttempt and append-only run/step transition history.
- PublicationRecord and PublicationAttempt.
- DeliveryRecord and DeliveryAttempt.
- ExecutionLease and IdempotencyRecord adapters.
- Report provenance links and content-rights references.
- Review lifecycle segment identity and immutable action sequencing.
- Event identity operation reconciliation and affected-record lineage.

These records must not be collapsed into generic status fields or hidden inside an unrelated aggregate.


### 10.11 Core article-to-report command and query schemas (tranche v1.3)

This tranche makes the operation payloads explicit for the core article-to-report path. It supplements, and does not replace, the entity field catalogues in §§10.2–10.7. It is still a logical schema: concrete serialization, identifier encoding, string bounds, numeric precision, enum closure, and transport representation remain unselected.

#### 10.11.1 PersistArticleRevision

| Field | Type | Requiredness | Validation / ownership |
|---|---|---|---|
| `source_id` | `ID<Source>` | Required | Must resolve to the configured Source. |
| `source_article_identity.canonical_source_identifier` | `string` | Required | Stable canonical identity scoped to this Source; normalization is deterministic and versioned. |
| `source_article_identity.normalization_version` | `Version` | Required | Exact version of the source-identity canonicalization rules used to produce the canonical identifier. It is distinct from content normalization. |
| `source_article_identity.canonical_url` | `string/null` | Optional | Secondary lookup signal only; it does not replace source-scoped identity. |
| `original_url` | `string` | Required | Must pass URL validation; preserve separately from canonical_url. |
| `external_id` | `string/null` | Optional | Source-provided identifier; uniqueness is source-scoped and applies only when meaningful. |
| `normalized_title` | `string` | Required | The title stored on the immutable revision and current Article projection. |
| `content_availability` | `string/enum` | Required | Exactly one of `available`, `partial`, `metadata-only`, or `unavailable`; describes this exact revision, not merely the source's general capability. |
| `content_reference` | `reference/null` | Conditional | Required for `available` or `partial`; must be null for `metadata-only` or `unavailable`. It may point only to the exact content representation permitted for the relevant operation. |
| `content_hash` | `Fingerprint/null` | Required for `available`/`partial`; null for `metadata-only`/`unavailable` | Lowercase 64-hex SHA-256 of the exact UTF-8 bytes of the persistently retained normalized representation. It does not grant retrieval, processing, or retention rights. |
| `content_normalization_version` | `Version` | Required when a content representation is normalized or hashed | Identifies the exact normalization rules used for the hash and any offsets; must not be fabricated when no content representation exists. |
| `revision_fingerprint` | `Fingerprint` | Server-computed, required | SHA-256 of the versioned semantic revision manifest; separate from `content_hash`. | 
| `revision_fingerprint_schema_version` | `Version` | Server-computed, required | Identifies the exact manifest and canonicalization rules; v1 is `article-revision-fingerprint-v1`. |
| `summary` | `string/null` | Optional | May contain only source material or derived text permitted by the applicable rights decision; included in the semantic revision fingerprint. |
| `author` | `string/null` | Optional | Source-reported author snapshot; included in the semantic revision fingerprint and retained only when permitted. |
| `language` | `string/null` | Optional | Declared or detected language; exact language-tag format remains a serialization decision. |
| `published_at` | `Instant/null` | Optional | Source publication time; unknown remains null. |
| `observed_at` | `Instant` | Required | Trusted observation time for this revision. |
| `change_reason` | `string/enum` | Required | Explains why this revision is appended; controlled vocabulary and free-text bounds remain open. |
| `rights_assessment_references` | `List<ID<RightsAssessment>>` | Conditional | Required for every source-derived content operation that is governed by a rights assessment; each reference must cover the exact operation and content scope. |
| `metadata` | `object` | Optional | Versioned, non-secret extension; must not duplicate authoritative typed fields. |

The payload is wrapped by the application-layer `PersistArticleRevisionCommand` and the common `CommandMetadata` envelope. The envelope is not copied into the payload and is not duplicated as a second metadata structure:
- `metadata` carries command ID/schema version, actor, application authorization reference, correlation/causation, idempotency scope/key, and optional expected aggregate version.
- `revision` carries the immutable source/article revision data and its source-content rights-assessment references. The application authorization reference and content-rights assessment references are independent and neither substitutes for the other.
- `article_id` is null for a create-by-source-identity request. For an update to a known Article it is required, and `metadata.expected_aggregate_version` is also required. For a create request the expected aggregate version must be null. There is no separate `expected_article_version` command field; the repository receives the value from the common envelope.
- The idempotency key is scoped by `metadata.idempotency_scope`; the application service must bind it to a deterministic request fingerprint and reject reuse with a different request. Repository retries must not bypass rights re-evaluation when the relevant source permission changes.

Server-owned values include Article ID when first created, ArticleRevision ID, revision number, current_revision_id, rights_status and content_availability projections, created/updated timestamps, and resulting aggregate version. The application must atomically append/reuse the immutable ArticleRevision and update the Article current projection. The Article content_availability projection must equal the current revision's state.

ArticleRevision idempotency is defined by the semantic `revision_fingerprint` and its schema version, not by `content_hash`. Compare the incoming fingerprint only with the current revision for the same Article. An equal fingerprint reuses the current revision; a different fingerprint appends a new revision. Do not enforce uniqueness across all historical fingerprints: a return from A to B and later back to A is a new chronological revision. The fingerprint manifest and exclusions are specified in §4.3 and are implemented by the pure domain payload contract.

The selected content-retention direction is source-aware and operation-specific: persist full or partial text only when the applicable persistent-storage permission is current and verified; otherwise retain only permitted metadata or mark the revision unavailable. A retrieval or analysis permission does not imply persistent storage, external LLM transmission, quotation, or republication permission. Missing, unknown, expired, revoked, or unverifiable rights fail closed for the affected operation.

#### 10.11.2 EvaluateEventMatchCandidate

| Field | Type | Requiredness | Validation / ownership |
|---|---|---|---|
| `case_id` | `ID<EventMatchCase>` | Required | Case must belong to the exact ArticleRevision/development scope being evaluated. |
| `candidate_event_id` | `ID<Event>` | Required | Candidate Event must be eligible under the applicable matching policy. |
| `matching_method` | `string/enum` | Required | Method vocabulary is policy-governed and is not closed by this document. |
| `matching_policy_version` | `Version` | Required | Exact matching policy/configuration version. |
| `candidate_input_fingerprint` | `Fingerprint` | Required | Covers ArticleRevision, development scope, candidate Event version, and evaluation inputs/configuration. |
| `lexical_similarity` | `number/null` | Nullable | Null when not evaluated; scale and precision require policy definition. |
| `semantic_similarity` | `number/null` | Nullable | Must remain null when semantic retrieval is disabled or not evaluated. |
| `entity_overlap_score` | `number/null` | Nullable | Null when not evaluated; never default to zero. |
| `temporal_compatibility_score` | `number/null` | Nullable | Null when not evaluated; never default to zero. |
| `geographic_compatibility_score` | `number/null` | Nullable | Null when not evaluated; never default to zero. |
| `overall_score` | `number/null` | Nullable | Null when not evaluated; not a decision confidence. |
| `evaluation_reason` | `string` | Required | Safe explanation of eligibility/evaluation; exact length bound remains open. |

The candidate record ID, candidate processing status, evaluated_at, and created_at are server-owned. The idempotency scope is the exact case, candidate Event, matching-policy version, and candidate-input fingerprint. A repeated identical evaluation resolves to the same logical evaluation; changed inputs or policy create a successor immutable evaluation. Candidate evaluation never creates an EventMatchDecision or ArticleEventLink.

#### 10.11.3 AppendEventMatchDecision

| Field | Type | Requiredness | Validation / ownership |
|---|---|---|---|
| `case_id` | `ID<EventMatchCase>` | Required | Exact case being resolved. |
| `outcome` | `string/enum` | Required | MATCH, NEW_EVENT_CANDIDATE, NO_MATCH, AMBIGUOUS, or REVIEW_REQUIRED. |
| `selected_candidate_id` | `ID<EventMatchCandidate>/null` | Conditional | Required exactly for MATCH; candidate must belong to this case and be eligible. |
| `proposed_event_reference` | `ID<Event>/null` | Conditional | Required exactly for NEW_EVENT_CANDIDATE; stable preassigned ID, not an instruction to create an Event. |
| `decision_method` | `string/enum` | Required | Method vocabulary and permitted actor/policy combinations remain governed by the matching policy. |
| `decision_confidence` | `number/null` | Optional | Null unless the method defines semantics; never copy candidate similarity into this field. |
| `decision_rationale` | `string` | Required | Explains the outcome and material evidence/limitations; exact length/format remain open. |
| `matching_policy_version` | `Version` | Required | Exact policy version used. |
| `supersedes_decision_id` | `ID<EventMatchDecision>/null` | Conditional | Absent for the first decision; otherwise must identify the current effective predecessor in the same case. |

The decision ID, trusted actor identity, authorization reference, decision timestamp, effective-decision pointer, and aggregate version are server/application-owned. Actor identity and authorization are taken from authenticated command/security context, never caller-supplied role text. The authorization reference must resolve to the exact decision action, case/resource, actor/service, scope, policy/version, timestamp, and result; missing, stale, revoked, or unverifiable references fail closed. The append, effective-pointer update, case projection, and any ArticleEventLink reconciliation form one atomic local write set. A stale predecessor/version or competing successor returns CONFLICT.

#### 10.11.4 ActivateArticleEventLink and DeactivateArticleEventLink

**ActivateArticleEventLink**

| Field | Type | Requiredness | Validation / ownership |
|---|---|---|---|
| `case_id` | `ID<EventMatchCase>` | Required | Exact case whose effective decision is being applied. |
| `event_match_decision_id` | `ID<EventMatchDecision>` | Required | Must be the current effective MATCH decision for the same case. |
| `expected_case_version` | `Version` | Required | Compare-and-swap guard for the case and decision/link write set. |
| `relationship_type` | `string/enum` | Required | Must use an allowed ArticleEventLink relationship type; final enum governance remains open. |
| `association_confidence` | `number/null` | Explicit null or calibrated value; persistence nullability must be reconciled with Document 03 | Never copy candidate similarity into this field; a non-null value requires documented calibration semantics. |
| `association_method` | `string/enum` | Required | Derived from the effective decision and matching policy; callers must not override it. Allowed values remain policy-governed. |

ArticleRevision ID, Event ID, matching-policy version, link ID, associated_at, and active state are derived from the exact case, selected candidate, and effective decision or assigned by the application. They must not be independently supplied in a way that can contradict those references.

**DeactivateArticleEventLink**

| Field | Type | Requiredness | Validation / ownership |
|---|---|---|---|
| `case_id` | `ID<EventMatchCase>` | Required | Exact case owning the active link. |
| `link_id` | `ID<ArticleEventLink>` | Required | Must identify the active link for this case. |
| `successor_decision_id` | `ID<EventMatchDecision>` | Required | Must be the authorized successor decision in the same case and supersede the link's authorizing decision. |
| `expected_case_version` | `Version` | Required | Compare-and-swap guard for the atomic decision/link update. |

The application assigns deactivated_at. The prior link is preserved; the command cannot delete or repoint it. Both operations require the application authorization boundary and must commit with the effective-decision pointer update in one UnitOfWork.

#### 10.11.5 AppendEvidence

| Field | Type | Requiredness | Validation / ownership |
|---|---|---|---|
| `origin_type` | `string/enum` | Required | Determines which origin reference is required; the complete vocabulary remains open. |
| `source_id` | `ID<Source>/null` | Conditional | Required when origin_type identifies a configured Source. |
| `article_id` | `ID<Article>/null` | Conditional | Optional current-article navigation reference; must agree with article_revision_id when both are present. |
| `article_revision_id` | `ID<ArticleRevision>/null` | Conditional | Required for article-revision-origin evidence. |
| `source_document_reference` | `reference/null` | Conditional | Required for a non-article source document when no ArticleRevision identifies the origin. |
| `evidence_text` | `string` | Required by the current entity model | Must contain only the exact quotation/extract/derived text permitted for this operation; metadata-only rights do not authorize text storage. |
| `evidence_type` | `string/enum` | Required | Uses the documented illustrative types; final exhaustive enum remains open. |
| `observed_at` | `Instant` | Required | Time the evidence was observed or obtained; source-event time must not be substituted without provenance. |
| `content_location` | `EvidenceLocation/null` | Optional | Exact page/section/paragraph/offset/locator when available; never fabricate a location. |
| `language` | `string/null` | Optional | Language of the evidence text, if known. |
| `content_fingerprint` | `Fingerprint/null` | Optional | Fingerprint of the exact permitted representation; null when not available. |
| `rights_assessment_references` | `List<ID<RightsAssessment>>` | Conditional | Required whenever source-derived evidence storage or use is governed by rights assessment; scope must cover the exact evidence operation. |

Evidence ID and created_at are server-owned. An origin must be resolvable or explicitly recorded as unavailable under a separately approved representation. Because the current Evidence entity requires evidence_text, this command cannot be used for metadata-only evidence when text storage is not authorized; a separate metadata-only evidence representation remains unresolved. Evidence creation does not itself verify a claim or establish independent corroboration.

#### 10.11.6 AppendAnalysis

| Field | Type | Requiredness | Validation / ownership |
|---|---|---|---|
| `event_id` | `ID<Event>` | Required for event-scoped analysis | Must resolve to the exact Event version used by the analysis input manifest. |
| `analysis_type` | `AnalysisType` | Required | Importance, economic relevance, and economic impact are separate types and schemas. |
| `version` | `Version` | Server-assigned | Allocated under the event/type uniqueness rule; callers cannot overwrite an existing result. |
| `content` | `string/object` | Required | Human-readable or structured analysis representation; representation must be identified by schema/version. |
| `structured_output` | `object` | Required | Must validate against the exact result-schema version for analysis_type. |
| `confidence` | `number/null` | Nullable | Semantics must be defined by the analysis methodology; not forecast probability unless separately calibrated. |
| `status` | `string/enum` | Server/workflow-owned | Must follow the applicable processing policy; caller cannot mark an unvalidated result completed. |
| `model_provider` | `string/null` | Conditional | Required when a model provider was used; otherwise null. |
| `model_id` | `string/null` | Conditional | Required when a model was used; provider/model must be permitted by the applicable authorization decision. |
| `prompt_version` | `Version/null` | Conditional | Required when a prompt was used; otherwise null. |
| `schema_version` | `Version` | Required | Exact structured-output schema version. |
| `analysis_policy_version` | `Version` | Required | Exact methodology/policy version, distinct from model and prompt versions. |
| `input_fingerprint` | `Fingerprint` | Required | Covers exact immutable inputs, evidence set, and relevant processing versions. |
| `evidence_references` | `List<ID<Evidence>>` | Required | Exact evidence set considered; an empty set must be explicit and cannot be represented as successful evidential support. |
| `input_references` | `List<typed AnalysisInput references>` | Required | Typed references and versions for every non-evidence input consumed. |

Analysis ID, created_at, completed_at, and the next version are server-owned. Provider/model/prompt fields are provenance, not authorization. Every actual provider request must produce an LLMUsageRecord linked to the exact Analysis and/or ProcessingRun/ProcessingStep, with the applicable `privacy_authorization_decision_id`, `processing_purpose_id`, `data_category`, `processing_region`, `transfer_assessment_id`, `content_rights_decision_refs`, provider/model, prompt/schema versions, outcome and retry provenance required by Document 03 §13.5. The PrivacyAuthorizationDecision must independently ALLOW the exact purpose, operation, data category, provider/model and region; source-content rights must separately cover the exact payload and use. Missing, unknown, expired, revoked or mismatched references block egress. A successful result is immutable; corrections or re-analysis create a successor record.

#### 10.11.7 AppendReportVersion

| Field | Type | Requiredness | Validation / ownership |
|---|---|---|---|
| `event_id` | `ID<Event>/null` | Conditional | Required for an event-specific report; null only when report_scope explicitly describes a non-event report. |
| `report_type` | `string/enum` | Required | Uses the documented report types; final exhaustive vocabulary remains open. |
| `report_scope` | `string/typed scope` | Required | Must identify the exact subject/scope; polymorphic scope representation remains to be standardized. |
| `title` | `string` | Required | Report title for this immutable version. |
| `content` | `string/object` | Required | Explicit content representation; source-derived content must comply with rights and distribution constraints. |
| `content_format` | `string/enum` | Required | Declares the representation; allowed formats and limits remain open. |
| `language` | `string` | Required | Language of this report version. |
| `template_version` | `Version` | Required | Exact template or generation-layout version. |
| `input_fingerprint` | `Fingerprint` | Required | Deterministic fingerprint of the exact generation inputs and versions. |
| `generation_provenance` | `object` | Required | Must identify the generation workflow/version and applicable model/prompt/schema provenance; schema remains to be closed. |
| `article_revision_references` | `List<ID<ArticleRevision>>` | Required | Exact article revisions used; never resolve through a mutable current Article pointer at read time. |
| `event_references` | `List<ID<Event>>` | Required | Exact Event references used, consistent with report_scope. |
| `analysis_references` | `List<ID<Analysis>>` | Required | Exact immutable analyses used. |
| `evidence_references` | `List<ID<Evidence>>` | Required | Exact evidence references supporting the report. |
| `rights_assessment_references` | `List<ID<RightsAssessment>>` | Conditional | Complete applicable set for source-derived content and any operation-specific use. |

Report ID, version, generation_status, generated_at, created_at, and supersedes_report_id are server-owned. Report content and all provenance links must commit atomically. Report generation does not create a PublicationDecision, authorize recipient distribution, or execute publication/delivery.

#### 10.11.8 Shared query and pagination contract

Every collection query returns a bounded page with stable ordering and a deterministic tie-breaker. The logical page request contains:

| Field | Type | Requiredness | Validation / ownership |
|---|---|---|---|
| `limit` | `integer` | Required or defaulted by service | Positive and bounded; default and maximum values are operational configuration, not invented here. |
| `cursor` | `opaque string/null` | Optional | Must be bound to the query/filter/sort context; exact encoding and consistency semantics remain open. |
| `sort` | `typed sort specification` | Service-defined | Only explicitly supported sort keys; stable tie-breaker is mandatory. |
| `filters` | `typed query-specific fields` | Optional | Unknown filters are rejected rather than ignored. |

Query-specific fields established by the current contracts:

- `SourceCollectionQuery`: optional source type, language, geographic scope, and status filters; bounded limit; optional cursor.
- `EventCandidateQuery`: candidate retrieval must be deterministic, bounded, and stably ordered. Filter fields, eligibility criteria, and tie-breakers remain unresolved.
- `CandidateListQuery`: case-scoped results, stable ordering, bounded limit, optional cursor. Sort keys and filters remain unresolved.
- `AnalysisListQuery`: exact event and analysis_type scope from the repository signature; any additional filters and sort keys remain unresolved.
- `EvidenceListQuery`: exact subject scope and access-controlled evidence references; filter and sort vocabulary remains unresolved.

A cursor from one query/filter/sort context must not be reusable against another. Revoked access must be re-evaluated on each page; a previously issued cursor does not preserve authorization.

#### 10.11.9 Remaining field-level blockers after this tranche

This tranche does not claim that Gate A is complete. The following remain unresolved and must be closed before their corresponding operations are implemented or enabled:

- `UpdateSourceConfiguration`: writable configuration fields, source-type enum, URL-change validation, configuration versioning, and audit payload.
- `SourceArticleIdentity`: exact canonical identifier grammar and collision/redirect rules.
- Article projection creation/update DTO: explicit ownership and field mapping between Article and ArticleRevision, including metadata-only content availability.
- `EventCandidateQuery`, `CandidateListQuery`, `AnalysisListQuery`, and `EvidenceListQuery`: complete filters, sort vocabulary, cursor consistency, and default/maximum page size.
- Evidence origin-type mapping and the complete EvidenceType vocabulary.
- Analysis structured-output schemas for each enabled analysis_type; the generic Analysis record is not a substitute for those schemas.
- Report scope/type/content-format vocabularies, generation_provenance schema, and exact report-family/version allocation rules.
- Exact string lengths, numeric precision/ranges, timestamp precision, canonical serialization, and identifier encodings across all DTOs.
- Persistence-specific attempt/history/lease/idempotency records listed in §10.10.4.

No unresolved item above may be filled with an arbitrary default. A capability remains blocked until its own contract and governing ADR/authorization gates are satisfied.


### 10.12 Source registry and collection query contracts (tranche v1.4)

This tranche closes the source-configuration and source-identity payload catalogue to the extent supported by Documents 02, 03, 08, and the existing repository signatures. It does not authorize source discovery or collection. Source operations remain subject to operation-specific content-rights decisions and the applicable security controls.

#### 10.12.1 UpdateSourceConfiguration

The command is scoped to one existing Source and participates in optimistic concurrency through the repository method's expected_version. The command is a change set, not permission to replace the Source identity.

| Field | Type | Requiredness | Validation / ownership |
|---|---|---|---|
| source_id | ID<Source> | Required | Must identify an existing Source; identity is immutable. |
| changes.name | string | Optional change | If supplied, must be non-empty after normalization; exact length and normalization remain open. |
| changes.source_type | string/enum | Optional change | Must select a supported source adapter type. RSS, API, web, and official dataset are examples, not a closed enum. |
| changes.base_url | URL | Optional change | Must pass URL validation and the Document 08 SSRF/redirect policy; DNS and redirect destinations require revalidation at use time. |
| changes.language | string/null | Optional change | Null clears the declared primary language; language-tag format remains to be selected. |
| changes.country_code | string/null | Optional change | Null clears the declared country; country-code format remains to be selected. |
| changes.ownership_group | string/null | Optional change | Null means unknown/unrecorded, not proof of independent ownership. |
| changes.syndication_group | string/null | Optional change | Null means unknown/unrecorded; do not infer a group from domain similarity alone. |
| changes.collection_config | object | Optional change | Non-secret, source-type-specific configuration only; schema must be validated by the selected adapter. Credentials and secret values are prohibited. |
| changes.is_active | boolean | Optional change | Enables/disables collection eligibility only; it does not grant content-access or retention rights. |

The command must contain at least one actual change. Omitted fields mean unchanged; explicit null is accepted only for fields declared nullable. The exact serialized patch representation and distinction between omitted and explicit null must be fixed before implementation. The expected_version argument is supplied separately as required by the repository signature in §4.1; it is the compare-and-swap guard and is not duplicated inside the command payload. The application/server owns Source ID, created_at, updated_at, resulting version, and audit provenance.

**Excluded from this generic command:** reliability_profile and reliability_profile_version. Source reliability is an assessed attribute with its own evidence and version semantics; it must not be silently overwritten as ordinary collection configuration. A dedicated reliability-profile update/evaluation contract remains to be specified.

Changing is_active does not rewrite collection history or rights assessments. Changing base_url or source_type must not silently transfer existing rights decisions to the new endpoint or adapter. Re-evaluate applicable access permissions before the next source operation. No credential, token, cookie, or secret may be included in collection_config, command errors, or ordinary logs.

#### 10.12.2 SourceCollectionQuery

| Field | Type | Requiredness | Validation / ownership |
|---|---|---|---|
| source_type | string/enum or list | Optional filter | Only supported source types; exact scalar/list semantics remain open. |
| language | string or list | Optional filter | Matches declared source language; unknown language is not treated as a match. |
| geographic_scope | string/typed scope | Optional filter | Scope vocabulary and whether it maps to country_code or a broader coverage model remain open. |
| status | string/enum | Optional filter | Must map to an explicitly defined source lifecycle/collection state; it must not be silently interpreted as a rights decision. |
| limit | integer | Required or service-defaulted | Positive and bounded; default and maximum are deployment settings not specified here. |
| cursor | opaque string/null | Optional | Bound to the exact filter and sort context; encoding and consistency model remain open. |

The query returns only collection-enabled Sources for the list_collection_enabled operation, uses stable ordering with a deterministic tie-breaker, and never returns secret values. A cursor cannot be reused with different filters or sort order. Authorization to view Source configuration is checked independently of collection eligibility. Access to a Source record does not authorize any NewsCollector operation.

#### 10.12.3 SourceArticleIdentity

| Field | Type | Requiredness | Validation / ownership |
|---|---|---|---|
| canonical_source_identifier | string | Required | Stable identity within one Source, produced by deterministic, versioned source-specific normalization. |
| canonical_url | URL/null | Optional | Secondary lookup signal only; not globally unique and not a substitute for source-scoped identity. |
| normalization_version | Version | Required | Identifies the exact identity-normalization rules used. |

The enclosing repository call supplies source_id; the identity must never be compared across different Sources as though globally unique. The original article URL and source-provided external_id remain separately preserved on Article. The algorithm for selecting the canonical source identifier, precedence between external_id and other source-specific identifiers, redirect handling, URL canonicalization, collision resolution, and migration between normalization versions remain explicit open decisions. A collision returns CONFLICT; it never silently merges Articles.

#### 10.12.4 Article projection ownership and revision boundary

The Article record is a current projection, not a second independently editable copy of revision content.

| Article field group | Contract ownership |
|---|---|
| id, source_id, source-scoped identity | Stable identity; assigned/validated by the application and never silently changed by a revision update. |
| external_id, url, canonical_url | Source identity and URL references; preserve original and canonical forms separately. |
| title, content, summary, language, content_hash | Current projection derived from the latest valid ArticleRevision; content remains subject to exact rights and retention permissions. |
| current_revision_id | Server-owned pointer updated atomically with ArticleRevision append/reuse. |
| collected_at, last_seen_at | Server-owned observation projections; first successful collection and latest observation are distinct. |
| content_availability | Explicit state; the documented examples are available, partial, metadata-only, and unavailable. Missing content is never represented as an empty successful article. |
| rights_status | Summary projection only; never a substitute for operation-specific RightsAssessment records. |
| author, published_at, metadata | Historical snapshots on ArticleRevision; the Article projection derives these values from its current revision. Metadata contains only permitted, normalized semantic source fields; volatile collection/transport data belongs in separate collection records. |
| created_at, updated_at | Server-owned timestamps. |

ArticleRevision creation/reuse and Article projection update remain one UnitOfWork. A repeated unchanged normalized revision must not create a new revision; the same hash under a different normalization version is not presumed equivalent. The projection may expose only content permitted for the current operation and retention state. A later rights revocation or content restriction must not be bypassed by reading the Article projection or an old cache.

#### 10.12.5 Remaining source-contract blockers

The following remain open and block the corresponding implementation detail:

- Exact patch wire representation, omitted-versus-null serialization, and field-level string/URL bounds for UpdateSourceConfiguration.
- Supported source_type vocabulary and source-adapter configuration schemas.
- Dedicated Source reliability-profile update/evaluation contract, evidence requirements, and version/supersession rules.
- Geographic-scope vocabulary and its relationship to Source.country_code and source coverage.
- SourceArticleIdentity canonicalization algorithm, external_id precedence, redirect handling, collision remediation, and normalization-version migration.
- Source-specific metadata field allowlists and canonicalization profile; the core ArticleRevision author/summary/language/published_at snapshot fields and fingerprint inclusion are now defined.
- Cursor encoding, default/max page sizes, stable sort keys, and page consistency under concurrent source configuration changes.
- Secret-reference management, if source adapters require credentials; this contract intentionally prohibits secret values and does not select a secret manager.

#### 10.12.6 Executable SourceRecord baseline

The current executable foundation implements immutable `SourceRecord` and `SourceArticleIdentity` value objects plus a read-only `SourceRepository.get_by_id` port. `SourceArticleIdentity` validates the required canonical source identifier and normalization-ruleset version and structurally validates an optional canonical HTTP(S) URL. The enclosing repository call supplies `source_id`; equal identifier values across different Sources are valid and are not globally unique. The record represents source identity, descriptive/configuration metadata, an opaque configuration version, activation state, optional context, non-secret JSON collection configuration, and server-owned timestamps. Its basic HTTP(S) URL checks reject embedded credentials, fragments, invalid ports, credential-like query parameters, whitespace, control characters, and backslashes. These checks are structural only and do not replace Document 08's DNS/redirect/SSRF/egress controls. Obvious credential-like configuration keys are rejected as defense in depth, but adapter schemas and trusted secret-reference handling remain separate responsibilities.

This implementation does not close the open items above. In particular, no `UpdateSourceConfiguration` change-set or `SourceCollectionQuery` cursor/filter contract is inferred; no concrete persistence adapter or source acquisition path is enabled. The SourceRepository port is deliberately read-only until the field-level command/query DTOs, authorization policy, and use-time network controls are approved and testable.

The executable value object intentionally does not choose or perform canonicalization, external-ID precedence, redirect resolution, collision remediation, or normalization-version migration. Those remain explicit policy/adapter decisions. These gaps must remain explicit. They must not be filled by silently choosing a provider, URL policy, identity algorithm, page-size limit, or credential mechanism.


### 10.13 Authorization crosswalk for first-slice operations (tranche v1.5)

This section maps the first-slice application commands and queries to the proposed permission identifiers in Document 08 §5.2. It is a contract crosswalk, not a grant of permissions, a completed role assignment, or acceptance of the governing ADRs. All state-changing commands require the common `authorization_reference` in §3.2. The operation-specific permissions below must be evaluated against the exact resource and scope. Rights and privacy decisions remain separate, additional gates.

| Application command/query | Minimum permission identifier(s) | Exact authorization binding | Additional independent gate / restriction |
|---|---|---|---|
| Read Source configuration / `SourceCollectionQuery` | `source.config.read` | Exact Source or bounded result set and requested fields | Never expose secrets; collection eligibility is not content-access authorization |
| `UpdateSourceConfiguration` | `source.config.update` | Exact Source, changed field set and expected version | Re-evaluate rights after source type or endpoint change; secret values prohibited |
| Source discovery / collection execution | `source.collect` | Exact Source, adapter, endpoint and collection purpose | Current source-specific access/collection rights; SSRF/egress controls; no blanket permission from `is_active` |
| `PersistArticleRevision` | `article.revision.append` and the applicable `source.collect` grant | Exact Source, source-scoped Article identity, revision fingerprint and content-availability state | Every retained/processed content field must be covered by the exact current rights/retention assessment; metadata-only permission cannot authorize content storage |
| `EvaluateArticleDuplicate` | `article.duplicate.evaluate` plus applicable article metadata/content read permission | Exact pair of ArticleRevision records, owning Articles, comparison method/policy version and input fingerprint | Current content-rights authorization for every content operation and derived candidate storage; candidate evaluation cannot decide, merge, or delete |
| `ApplyDuplicateDecision` | `article.duplicate.decide` | Exact DuplicateCandidate, outcome, effective predecessor and candidate scope | Approved duplicate-decision policy and immutable authorization reference; pairwise decisions are not transitive and cannot alter EventMatchDecision/ArticleEventLink |
| `ResolveEventDevelopment` | `event.match.case.create` and `event.match.evaluate` | Exact ArticleRevision, development scope, matching-policy version and candidate set | Candidate evaluation is not an authoritative decision and cannot create an Event or ArticleEventLink |
| `ApplyEventMatchDecision` | `event.match.decide` | Exact case, decision, predecessor, selected candidate and expected case version | Approved matching policy and immutable authorization reference; Event creation separately requires `event.create` and EventCreationPolicy |
| `RecordEvidence` | `evidence.append` | Exact evidence origin, subject, stored representation and content location | Rights/retention decision must cover the exact quotation, extract or derived text being stored |
| `PersistAnalysis` | `analysis.append`; plus `privacy.processing.authorize` for provider requests | Exact immutable input manifest, evidence set, analysis type and methodology version; exact purpose/category/provider/model/region for egress | Provider execution additionally requires an immutable ALLOW PrivacyAuthorizationDecision, applicable transfer assessment, source-content rights for the exact payload/use, and LLMUsageRecord provenance under Document 03 §13.5 |
| `CreateReportVersion` | `report.generate` | Exact report aggregate, input revisions, evidence/analysis references, template and fingerprint | Provenance and content-rights checks; report generation does not authorize publication or delivery |
| `DecidePublicationEligibility` | `publication.decide` | Exact immutable report version and publication scope | Approved publication policy, required review references and current rights/security context; decision is not a dispatch command |
| `CreateReviewTask` | `review.task.create` | Exact review family, typed subject, assignment and reviewer-visible context | Approved trigger/priority policy; authorize access to every linked context item |
| `AppendReviewAction` | `review.action` | Exact assigned ReviewRecord, action, actor and expected version | Approved transition graph, assignment and separation-of-duties rules; review action cannot bypass the authoritative domain command |
| `AttachReviewContext` | `review.context.attach` | Exact ReviewRecord and every typed context reference | Independently authorize access to each referenced object; no content copy or scope expansion |
| Start/transition a `ProcessingRun` | `processing.run.start` / `processing.run.transition` | Exact run, workflow, step, transition and aggregate version | Approved state machine, idempotency and transaction contract |
| Recover/resume a `ProcessingRun` | `processing.run.recover` | Exact run/step, lease owner, fencing generation and recovery reason | Explicit operational grant and append-only recovery audit; recovery cannot rewrite completed domain history |

The permission reference above is a minimum requirement, not an exhaustive authorization context. If a command performs multiple protected actions, each action must be authorized independently; authorization for the outer workflow does not implicitly authorize a nested Event creation, content read, provider request, publication, or delivery.

For read queries not listed individually, the application must authorize the requested resource and fields before returning data. A query cursor never carries or preserves authorization: every page re-evaluates the caller's current access. Sensitive read decisions are audited according to Document 08 §5.3 without logging restricted payloads.

The following remain deliberately outside this first-slice command crosswalk and must not be inferred from `publication.decide`: `distribution.authorize` and `delivery.dispatch`. They require the separate immutable DistributionAuthorizationDecision, complete RightsAssessment link set, exact content-scope manifest/fingerprint and immediate pre-dispatch revalidation specified in Document 02. A PublicationDecision, subscription, report-generation permission or general service identity is insufficient.

#### 10.13.1 Authorization denial and audit behavior

- Missing authentication returns `AUTHENTICATION_REQUIRED`; authenticated but ungranted, out-of-scope or policy-denied operations return `AUTHORIZATION_DENIED`.
- Missing, expired, revoked, stale, mismatched or unverifiable rights decisions return the rights-specific denial defined by GENI-API-009; they must not be converted into a generic successful metadata-only operation.
- A privacy authorization failure blocks provider egress even if execution permission and content rights are otherwise allowed.
- Denial and REQUIRES_REVIEW outcomes are auditable, but denied commands do not append domain records, advance aggregate versions, create links, or trigger external side effects.
- Re-evaluate authorization on retries, changed payloads, changed resource versions, changed provider/region, and immediately before irreversible external side effects.
- Authorization failures are not retried unchanged. A new grant or policy decision requires a new authorized command attempt and idempotency handling consistent with the original operation.

#### 10.13.2 Approval and implementation blockers

The crosswalk does not complete Gate A. The final role-to-permission assignments, grant administration, identity/session lifecycle, policy decision point, break-glass rules, separation-of-duties exceptions, and exact permission schema remain open in Document 08 §9. Review workflow remains blocked by GENI-ADR-014 and its unresolved state/assignment contracts. Source collection and content operations remain blocked by applicable rights/retention approvals and GENI-ADR-013. Provider-backed analysis remains blocked by GENI-ADR-006/017/020 and the exact rights/privacy decisions. No ADR is accepted by this revision.


### 10.14 Structured output contracts for the three core economic assessments (tranche v1.6)

This section defines a language-neutral logical field baseline for the three separate event assessments already required by Documents 02 and 03. It does not approve assessment methodology, scoring scales, calibration, or production execution. GENI-ADR-019 and the Project Owner approval gates remain applicable.

All three outputs are stored as distinct immutable `Analysis` records with separate `analysis_type`, `schema_version`, `analysis_policy_version`, input fingerprint, exact evidence/input references, and uncertainty representation. They must never be collapsed into one composite score or stored as interchangeable Event fields.

#### 10.14.1 ImportanceAssessmentOutput

Applies only to `IMPORTANCE_ASSESSMENT`.

| Field | Logical type | Requiredness | Contract |
|---|---|---|---|
| `dimensions_considered` | `List<ImportanceDimensionResult>` | Required; may be explicitly empty only when no dimension could be assessed | Records the dimensions actually considered. Dimension vocabulary and per-dimension scales remain methodology-governed. |
| `qualitative_rank` | `string/null` | Conditional | Required when the approved methodology produces a qualitative rank; value must belong to that versioned scale. |
| `numeric_score` | `number/null` | Conditional | Null unless the approved methodology defines a numeric scale, range, direction and interpretation. Never invent a default score. |
| `rationale` | `string` | Required | Explains the importance result and material factors; cannot merely repeat a rank. |
| `evidence_references` | `List<ID<Evidence>>` | Required | Exact supporting and, where applicable, contradicting evidence; empty means no evidence was available, not successful support. |
| `uncertainty` | `UncertaintyRepresentation` | Required | Must identify material uncertainty and limitations; exact schema and calibration remain governed by Document 03 §9.4 and GENI-ADR-008. |

Importance measures significance/attention priority. It must not encode economic relevance, effect magnitude, market direction, or forecast probability. The numeric score and qualitative rank are not both mandatory; the selected representation must be consistent with the exact methodology version.

#### 10.14.2 EconomicRelevanceAssessmentOutput

Applies only to `ECONOMIC_RELEVANCE_ASSESSMENT`.

| Field | Logical type | Requiredness | Contract |
|---|---|---|---|
| `relevance_classification` | `enum` | Required | Proposed values: `DIRECT`, `INDIRECT`, `CONTEXTUAL`, `NO_MATERIAL_LINK_ESTABLISHED`, `UNKNOWN`. Unknown must not be converted to no relevance. |
| `transmission_pathways` | `List<TransmissionPathway>` | Required; empty is valid only with an explicit no-pathway/unknown rationale | Identifies direct, indirect or contextual pathways and explains the economic connection. |
| `affected_entities` | `List<TypedEntityReference>` | Required; may be empty when unknown | Identifies supported countries, institutions, sectors, industries, commodities, markets or other affected entities. |
| `affected_geographies` | `List<GeographicReference>` | Required; may be empty when unknown | Records supported geographic scope; do not infer a geography from an unrelated entity label. |
| `rationale` | `string` | Required | Explains why the classification and pathways are supported or remain unknown. |
| `supporting_evidence_references` | `List<ID<Evidence>>` | Required | Exact evidence supporting the relevance assessment. |
| `uncertainty` | `UncertaintyRepresentation` | Required | Preserves missing information, competing interpretations and limitations. |

The classification is descriptive, not a numeric magnitude. The result must not estimate the size, direction or certainty of economic consequences and must not reuse an ImportanceAssessment result as a substitute.

#### 10.14.3 EconomicImpactAssessmentOutput

Applies only to `ECONOMIC_IMPACT_ASSESSMENT`.

| Field | Logical type | Requiredness | Contract |
|---|---|---|---|
| `channel_impacts` | `List<ChannelImpact>` | Required; empty only when no impact channel is established or assessable | One record per distinct transmission channel; never merge unlike channels into a single aggregate. |
| `channel` | `string/typed channel reference` | Required within each ChannelImpact | Uses a versioned channel vocabulary; final vocabulary remains methodology-governed. |
| `affected_entities_or_geographies` | `List<TypedEntityOrGeographyReference>` | Required within each ChannelImpact; may be empty only when unknown | Identifies the supported affected entity/geography for this channel. |
| `transmission_mechanism` | `string` | Required within each ChannelImpact | Describes how the event may or did produce the effect; causal attribution must not be implied without evidence. |
| `direction` | `enum` | Required within each ChannelImpact | `POSITIVE`, `NEGATIVE`, `MIXED`, `NEUTRAL`, or `UNCLEAR`; direction is not magnitude. |
| `magnitude_or_range` | `number/range/null` | Conditional | Only when defensible and supported; preserve units, basis and range semantics. Unsupported magnitude is null, never zero or fabricated precision. |
| `time_horizon` | `typed period/null` | Conditional | Required when the assessment can defensibly identify a horizon; exact period encoding remains open. |
| `duration` | `typed period/null` | Conditional | Distinct from time_horizon; null when unknown or not established. |
| `evidence_status` | `enum` | Required within each ChannelImpact | `OBSERVED_ECONOMIC_EFFECT`, `SOURCE_REPORTED_EFFECT`, `INFERRED_POTENTIAL_EFFECT`, or `UNKNOWN`. |
| `evidence_references` | `List<ID<Evidence>>` | Required within each ChannelImpact | Exact evidence supporting or qualifying this channel-level effect. |
| `uncertainty` | `UncertaintyRepresentation` | Required within each ChannelImpact | Captures uncertainty, limitations, counterevidence and missing data for this channel. |

A channel-level impact may describe realized or potential consequences. `OBSERVED_ECONOMIC_EFFECT` requires an identified economic/market observation; `SOURCE_REPORTED_EFFECT` is not independently verified merely because it is reported; `INFERRED_POTENTIAL_EFFECT` is an analytical inference; `UNKNOWN` means insufficient information. Market reaction is a separate assessment/evidence category and does not prove economic causality.

#### 10.14.4 Shared assessment invariants

- `IMPORTANCE_ASSESSMENT`, `ECONOMIC_RELEVANCE_ASSESSMENT`, and `ECONOMIC_IMPACT_ASSESSMENT` are separate immutable Analysis records and separate structured-output schemas.
- Each output is validated against its exact `schema_version`; methodology changes increment `analysis_policy_version` independently of schema, model and prompt versions.
- Every material conclusion must be traceable to exact evidence/input references and an explicit uncertainty representation. Missing evidence is not represented as a successful supported conclusion.
- The Analysis `confidence` field remains distinct from qualitative rank, numeric importance score, relevance classification, impact direction/magnitude and forecast probability.
- Forecast probability is not part of these baseline schemas. It may be added only through a separately defined and calibrated forecasting contract.
- A correction or re-analysis creates a successor immutable Analysis version; it never overwrites a completed result.
- An LLM may propose structured fields only. Application validation, rights/privacy authorization and the approved methodology govern acceptance and persistence.

#### 10.14.5 Explicitly unresolved schema details

The following details remain open and block a production schema or methodology release: complete importance-dimension vocabulary and scales; transmission-pathway and channel taxonomies; canonical typed entity/geography reference forms; numeric precision, units and range representation; period/time-horizon encoding; uncertainty object structure and calibration; treatment of conflicting evidence; minimum evidence sufficiency rules; and version migration/compatibility rules. These must be closed through the relevant controlled specification and GENI-ADR-008/019 approval process. No arbitrary defaults are introduced by this tranche.


### 10.15 Report content and generation-provenance contracts (tranche v1.7)

This section makes the semantic structure of a report version and its generation provenance explicit, using the responsibilities in Document 02 §§4.20 and 7.6 and the Report/ReportLink entities in Document 03 §11. It does not select a serialization format, template engine, or publication target.

#### 10.15.1 ReportContent

A report version must distinguish the kinds of statements it contains. A single untyped text blob is insufficient as the only representation of material conclusions.

| Field | Logical type | Requiredness | Contract |
|---|---|---|---|
| `sections` | `List<ReportSection>` | Required | Ordered sections for this immutable report version; an empty list is not a successfully generated substantive report. |
| `section_reference` | `string` | Required within each section | Stable unique reference within this report version; used by ReportEvidenceLink and ReportAnalysisLink. |
| `heading` | `string` | Required within each section | Human-readable section heading; exact length/format bounds remain open. |
| `blocks` | `List<ReportContentBlock>` | Required within each section | Ordered content units; each block has an explicit semantic type. |
| `block_type` | `enum` | Required within each block | Proposed values: `OBSERVED_FACT`, `SOURCE_ATTRIBUTED_CLAIM`, `ANALYTICAL_INTERPRETATION`, `FORECAST_OR_SCENARIO`, `LIMITATION_OR_UNCERTAINTY`. |
| `content` | `string/object` | Required within each block | Content in the declared versioned format; source-derived text remains subject to exact rights and retention scope. |
| `article_revision_references` | `List<ID<ArticleRevision>>` | Conditional | Exact source revisions supporting or supplying the block; never resolve a mutable current Article projection. |
| `evidence_references` | `List<ID<Evidence>>` | Conditional | Exact evidence supporting or qualifying the block. |
| `analysis_references` | `List<ID<Analysis>>` | Conditional | Exact immutable analytical results used by the block. |
| `uncertainty_or_limitation_reference` | `typed reference/null` | Conditional | Required where a material conclusion is qualified by a separately represented uncertainty/limitation; exact reference schema remains open. |

A source-attributed claim must retain enough attribution and evidence provenance to distinguish what a source reported from what GENI independently observed or inferred. An analytical interpretation must not be presented as an observed fact. A forecast/scenario block is permitted only when its separate methodology and calibration requirements are satisfied; this section does not authorize forecast probabilities. Unsupported precision, invented citations, and source quotations outside the exact allowed rights scope are prohibited.

The outer AppendReportVersion DTO's article, event, analysis, evidence and rights references must be the complete version-level provenance set. Section-level references must be subsets of those exact version-level references; they cannot silently add new inputs. The ReportEventLink, ReportArticleLink, ReportAnalysisLink and ReportEvidenceLink records must agree with the immutable content manifest and section references.

#### 10.15.2 ReportGenerationProvenance

The `generation_provenance` object in AppendReportVersion must identify how this exact report version was produced. Its minimum logical fields are:

| Field | Logical type | Requiredness | Contract |
|---|---|---|---|
| `generator_component` | `string/enum` | Required | Identifies the generating component; the current logical owner is `ReportGenerator`. |
| `generator_version` | `Version` | Required | Exact generator implementation/version identifier. |
| `workflow_version` | `Version` | Required | Exact reporting workflow contract/version used. |
| `template_reference` | `string/reference` | Required | Stable identity of the template used; display name alone is insufficient. |
| `template_version` | `Version` | Required | Must equal the outer AppendReportVersion template_version. |
| `content_schema_version` | `Version` | Required | Exact schema for ReportContent and its block types. |
| `input_fingerprint` | `Fingerprint` | Required | Must equal the outer input_fingerprint and cover the exact immutable input manifest and all generation-relevant versions. |
| `generation_run_reference` | ``ID<ProcessingRun>/null`` | Conditional | Required when generation is executed under a persisted ProcessingRun; otherwise null with an explicit execution mode. |
| `model_usage_references` | `List<ID<LLMUsageRecord>>` | Conditional | Exact usage records when a model was used to generate or transform report content; empty when no model was used. |

The generation-provenance object is evidence of how the report was produced, not authorization. It cannot replace the common command authorization reference, content-rights assessments, privacy-processing decisions, or publication/distribution decisions. Provider/model/prompt/region details must resolve through the referenced LLMUsageRecord when applicable; secrets and raw credentials are never included.

#### 10.15.3 Report identity, lineage and state invariants

- `report_type` is limited to the documented proposed families: `INITIAL_EVENT_REPORT`, `EVENT_UPDATE`, `EVENT_CLOSURE_REPORT`, and `PERIODIC_SUMMARY`; adding a type requires a controlled schema/version change.
- `report_scope` is mandatory and authoritative. `event_id` is nullable and may identify a primary event only where the report type/scope supports it. For multi-event reports, ReportEventLink is authoritative.
- `version` is server-assigned and unique under the Report aggregate's versioning rule. A material correction creates a successor version; no generated or published version is overwritten.
- `generation_status` is server/workflow-owned and limited to the documented states `DRAFT`, `GENERATED`, `FAILED`, and `SUPERSEDED`, subject to the approved transition contract.
- Publication state is not stored on Report. PublicationDecision is an immutable eligibility decision; PublicationRecord is the history of external publication operations. Neither is inferred from generation_status.
- Report generation does not authorize external publication, recipient distribution, or delivery dispatch. Those require the separate publication/distribution/delivery authorization contracts and immediate pre-side-effect validation.
- All version-level links, the immutable content manifest, input fingerprint and Report version must commit atomically. A failed write must not leave orphaned report links or a partially updated effective-version projection.

#### 10.15.4 Remaining report-contract blockers

The following remain open and must be resolved before production report generation: exact ReportContent serialization and content_format vocabulary; section/block schema and stable section-reference grammar; source-attribution representation; template identity and immutable template storage; canonical input-manifest serialization and fingerprint algorithm; version-allocation and supersession concurrency contract; generation-run and LLMUsageRecord reference lifecycle; and report-family-specific content/required-section rules. No HTML/Markdown/JSON format, template engine, or provider is selected by this tranche.

### 10.16 Article duplicate candidate and decision contracts (tranche v1.8)

This tranche closes the missing first-slice repository and logical DTO boundary for article deduplication, using GENI-ADR-002, Document 02 §§4.4/4.4.1, Document 03 §§5.8–5.9 and §16, and Document 08 §5.2. It does not approve a matching algorithm, score scale, threshold, physical schema, or human-review workflow. GENI-ADR-002 is Accepted; production duplicate decisions remain gated by representative evaluation, authorization, persistence, and operational qualification.

#### 10.16.1 AppendDuplicateCandidate

| Field | Logical type | Requiredness | Validation / invariant |
|---|---|---|---|
| `article_id_a` | `ID<Article>` | Required | Must own `article_revision_id_a`. |
| `article_revision_id_a` | `ID<ArticleRevision>` | Required | Exact immutable revision in the canonical pair. |
| `article_id_b` | `ID<Article>` | Required | Must own `article_revision_id_b`. |
| `article_revision_id_b` | `ID<ArticleRevision>` | Required | Exact immutable revision; must differ from revision A. |
| `similarity_score` | `number/null` | Nullable | Null when no score was evaluated; scale, direction and interpretation are method/policy-specific. Never coerce missing to zero or call it a probability without calibration. |
| `matching_method` | `DuplicateMatchingMethod` | Required | Exact candidate-generation/evaluation method; vocabulary remains policy-governed. |
| `matching_policy_version` | `Version` | Required | Exact policy/configuration version used. |
| `input_fingerprint` | `Fingerprint` | Required | Deterministic fingerprint of the canonical exact revision pair and all comparison-relevant inputs/configuration. Canonical serialization remains open. |
| `evaluated_at` | `Instant` | Required | Server-trusted evaluation time. |
| `actor_reference` | ``ActorReference`` | Required | Authenticated service/human identity from trusted command context. |
| `authorization_reference` | ``AuthorizationReference`` | Required | Immutable ALLOW reference for the exact `article.duplicate.evaluate` action, canonical revision pair, scope, policy/version and input fingerprint. |
| `metadata` | `JSON/object` | Optional | Versioned extension only; cannot override typed fields or contain secrets/restricted content by default. |

Candidate ID and creation metadata are server-owned. The revision pair must be canonicalized so reverse-order requests resolve to the same logical candidate. The exact canonical ordering rule must be deterministic and versioned; it must not depend on an unapproved identifier encoding. Repeated evaluation with the same canonical pair, method/policy version and input fingerprint is idempotent. Changed inputs or policy create a new immutable candidate.

Candidate generation failure, timeout, insufficient content or unavailable signals must not create a negative DuplicateDecision. A null similarity score is not a zero score. Candidate similarity is not EventMatch confidence.

#### 10.16.2 AppendDuplicateDecision

| Field | Logical type | Requiredness | Validation / invariant |
|---|---|---|---|
| `duplicate_candidate_id` | `ID<DuplicateCandidate>` | Required | Exact immutable pairwise candidate. |
| `outcome` | `enum` | Required | Exactly `CONFIRMED_DUPLICATE`, `NOT_DUPLICATE`, or `REVIEW_REQUIRED`. |
| `decision_reason` | `string` | Required | Explains the outcome; exact length and controlled reason-code vocabulary remain open. |
| `decision_method` | `string/enum` | Required | Method that produced/authorized the decision; vocabulary remains policy-governed. |
| `decision_policy_version` | `Version` | Required | Exact decision policy version. |
| `decision_confidence` | `number/null` | Nullable | Null when not assessed; semantics and calibration must be explicit and distinct from candidate similarity. |
| `actor_reference` | ``ActorReference`` | Required | Authenticated actor/service identity from trusted command context. |
| `authorization_reference` | ``AuthorizationReference`` | Required | Immutable ALLOW reference for the exact `article.duplicate.decide` action, candidate, outcome, effective predecessor and policy/version. |
| `decided_at` | `Instant` | Required | Server-trusted immutable decision time. |
| `supersedes_decision_id` | `Optional<ID<DuplicateDecision>>` | Nullable | Null only for the first decision; otherwise must identify the current effective decision for the same candidate. |
| `metadata` | `JSON/object` | Optional | Versioned extension only; cannot override typed decision fields. |

The common command metadata in §3.2 also applies, including immutable `authorization_reference`, schema version, correlation/causation, scoped idempotency key and request fingerprint. The repository receives `expected_effective_decision_id` separately as the compare-and-swap predecessor. The first decision is accepted only when no prior decision exists; a successor must name the current terminal decision. Enforce one root decision per candidate and at most one direct successor per decision. A stale or competing append returns CONFLICT. The effective decision is the unique terminal decision in the linear chain, not a mutable flag on an immutable decision.

A correction creates a successor decision and preserves the previous decision. Only an effective `CONFIRMED_DUPLICATE` establishes a confirmed pairwise duplicate relationship. `REVIEW_REQUIRED` preserves uncertainty and does not enable a material review action unless GENI-ADR-014 and its contracts are accepted. Duplicate decisions do not merge/delete Articles or ArticleRevisions, do not modify source identity, and do not create or modify EventMatchDecision or ArticleEventLink.

#### 10.16.3 Pairwise and group semantics

- Duplicate decisions are pairwise and scoped to the exact two ArticleRevision records.
- Pairwise duplicate decisions are not transitive: A–B and B–C do not establish A–C.
- A connected component may be exposed only as a non-authoritative candidate/review cluster.
- Exact-duplicate grouping is permitted only when the same documented normalization/fingerprint rule yields the same exact-content identity.
- A near-duplicate group is authoritative only when every member pair has an effective `CONFIRMED_DUPLICATE` decision (complete-link), or when a separately versioned and approved group-decision contract is introduced by a future ADR.
- Missing, conflicting, or superseded pairwise decisions prevent automatic promotion to an authoritative group.
- Group reconstruction must be deterministic and retain the exact pairwise decisions, candidate inputs and policy versions used.
- Duplicate identity decisions remain separate from event identity and independent-source corroboration.

#### 10.16.4 Remaining duplicate-contract blockers

The following remain open and block production implementation of the corresponding detail: canonical revision-pair ordering rule; matching-method vocabulary and score semantics/ranges; exact candidate input fingerprint serialization; decision-method and reason-code vocabularies; decision-confidence semantics/calibration; and any authoritative multi-article group-decision model. These values must be established by approved policy, representative evaluation data and the relevant ADRs, not invented in repository code. The first-slice baseline is pairwise only and must not implement transitive near-duplicate clustering.


### 10.17 Event identity operation application contracts (gated tranche v1.0)

This tranche makes the application boundary reviewable without enabling it. It is subordinate to GENI-ADR-011 and Documents 02/03. All methods below remain unavailable to production flows while the ADR, authorization, persistence, and release gates are open. A command name or repository signature is not approval to execute MERGE, SPLIT, or IDENTITY_CORRECTION.

#### 10.17.1 Command envelope and immutable request

PrepareEventIdentityOperation is the initial command envelope; apply and reconciliation are separate authorized workflow commands. It composes the common CommandMetadata in §3.2 exactly once and contains:

| Field | Type | Requiredness | Validation |
|---|---|---|---|
| operation_id | `ID<EventIdentityOperation>` | Required | Stable, preassigned identifier; same logical retry reuses it. |
| operation_type | MERGE, SPLIT, or IDENTITY_CORRECTION | Required | Closed vocabulary; policy must explicitly permit the type. |
| inputs | `NonEmptyList<EventIdentityInputRequest>` | Required | Ordered; each input contains Event ID, expected `EventHistory` version, role and position. |
| outputs | `NonEmptyList<EventIdentityOutputRequest>` | Required | Ordered; each output contains preassigned Event ID, role and position. |
| allocations | `List<EventIdentityAllocationRequest>` | Required | Complete examined-subject set; each item contains supported subject type/ID, assigned output or explicit UNRESOLVED result, method, rationale and evidence references. Empty is valid only when no affected subjects exist and that absence is established. |
| reason | string | Required | Human-readable explanation; exact length/normalization remains a transport-schema decision. |
| decision_method | string | Required | Versioned method identifier; vocabulary is policy-owned. |
| decision_confidence | number/null | Optional | Semantics and range must be established by approved policy; absence is not zero. |
| policy_version | Version | Required | Exact immutable identity-policy version used for validation and allocation. |
| evidence_references | `List<TypedEvidenceReference>` | Required | Exact evidence/context references; no untyped free-form IDs. |
| actor_type, actor_reference | `ActorReference` | Required | Authenticated actor or approved system-policy identity. |
| authorization_reference | `AuthorizationReference` | Required | Resolvable, immutable, operation/resource/scope-bound authorization; caller-supplied role text is not authority. |
| processing_run_id | `ID<ProcessingRun>/null` | Conditional | Required when invoked as a managed processing step. |
| idempotency_key | IdempotencyKey | Required | Stable for the logical operation and unique within the canonical operation scope. |
| request_fingerprint | Fingerprint | Server-derived | Canonical fingerprint over operation type, ordered inputs/outputs, allocations, policy, evidence, reason/method and authorization-relevant scope; callers cannot choose it. |

The command must not accept client-supplied status, identity_effect_state, sequence numbers, created/started/completed timestamps, effective identity pointers, or downstream completion projections. Those are server-owned. Canonical serialization and fingerprint algorithm are Gate A decisions; ad hoc JSON serialization is prohibited.

#### 10.17.2 Typed results and queries

The workflow commands after preparation are distinct from the initial request and must carry the common CommandMetadata, expected aggregate version, authenticated actor context, and current lease/fencing context where worker-owned execution is required.

| Command | Required fields | Contract |
|---|---|---|
| ApplyEventIdentityOperationCommand | operation_id, expected_operation_version, lease_id, owner_id, fencing_token | Claims and applies the core effect only for the current operation version and current fenced worker. The application revalidates the stored authorization and policy references; callers cannot supply a success/effect state. |
| ReconcileEventIdentityOperationCommand | operation_id, expected_operation_version, bounded reconciliation cursor or exact durable work-item references, lease/fencing context | Resumes discovery or one identified downstream unit after the core effect. It cannot reapply the core identity projection. Each work-item reference must be proven to belong to this operation. |
| FinalizeEventIdentityOperationCommand | operation_id, expected_operation_version, lease/fencing context | Requests finalization; the application derives completion from durable core-effect, discovery, case/analysis reconciliation, and report-impact records. A caller-supplied completion flag or target status is forbidden. |

GENI-DATA-003 §13.2 now defines each reconciliation work item as a typed ProcessingStep within a ProcessingRun targeted at the exact EventIdentityOperation; no parallel queue entity is introduced. The ProcessingStepRepository adapter, lease/attempt persistence, and cursor serialization remain Gate A/B dependencies. Until they are implemented and qualified, the corresponding command cannot be enabled; in-memory queues or worker memory are not durable recovery evidence.

- PrepareEventIdentityOperationResult: operation ID, current operation status, request fingerprint, created/replayed indicator, and current aggregate version. Preparation persists a PENDING operation and its ordered input/output/allocation records only after validation and authorization; it does not apply the identity effect.
- ApplyEventIdentityOperationResult: operation ID, identity_effect_state, operation status, resulting `EventHistory` versions, durable reconciliation references, and whether the core effect was newly applied or already confirmed. It never returns guessed success after an unknown commit outcome.
- ReconcileEventIdentityOperationResult: operation ID, confirmed core-effect state, reconciled work-item summary, remaining unresolved counts, and resulting operation status. It distinguishes confirmed NOT_APPLIED from APPLIED with outstanding downstream work.
- ResolveEventIdentityQuery: historical Event ID plus optional exact EventMatchCase/evidence context. Result is exactly one of CANONICAL, MULTIPLE_SUCCESSORS, or UNRESOLVED, with complete operation lineage and the full successor set. The resolver never selects one successor from a split without case/evidence context and a new authorized EventMatchDecision.
- GetEventIdentityOperationQuery: operation ID and optional history cursor; returns the operation projection, ordered input/output/allocation records, immutable operation history, and reconciliation summary under caller authorization.



All query pagination is bounded and deterministic. A missing operation is NOT_FOUND; unknown identity effect or insufficient lineage is UNRESOLVED, not an empty successful result.

#### 10.17.3 Repository port contracts

The following are logical ports, not current executable adapters:

| Repository | Method | Signature | Contract |
|---|---|---|---|
| EventIdentityOperationRepository | get_by_id | get_by_id(operation_id, uow?) -> `Optional<EventIdentityOperationAggregate>` | Loads operation plus ordered inputs, outputs and allocations consistently. |
| EventIdentityOperationRepository | find_by_idempotency | find_by_idempotency(scope, key, request_fingerprint, uow) -> `Optional<EventIdentityOperationAggregate>` | Resolves the canonical IdempotencyRecordRepository claim and loads its linked operation; same fingerprint returns the existing operation, different fingerprint is CONFLICT. This is a query convenience, not a second idempotency store. |
| EventIdentityOperationRepository | create_pending | create_pending(command, uow) -> `EventIdentityOperationAggregate` | Atomically inserts the PENDING operation, ordered input/output/allocation links and initial operation-history action. Enforces cardinality, unique positions, subject uniqueness and output membership. It does not create a second idempotency record; the caller coordinates IdempotencyRecordRepository in the same UnitOfWork. |
| IdempotencyRecordRepository | claim_or_get_identity_operation | claim_or_get_identity_operation(operation_scope, idempotency_key, request_fingerprint, operation_id, uow) -> `IdempotencyRecord` | Atomically creates or returns the single `IN_PROGRESS` idempotency record linked to the exact operation. Same scope/key and same fingerprint reuses it; a different fingerprint is CONFLICT. The record and PENDING operation commit in the same UnitOfWork. |
| IdempotencyRecordRepository | mark_identity_reconciliation_required | mark_identity_reconciliation_required(record_id, expected_version, result_reference, uow) -> `IdempotencyRecord` | Records `RECONCILIATION_REQUIRED` when the core effect is UNKNOWN or APPLIED with required downstream work outstanding. It must never report FAILED for an UNKNOWN/APPLIED identity effect. |
| IdempotencyRecordRepository | complete_identity_operation | complete_identity_operation(record_id, expected_version, result_reference, uow) -> `IdempotencyRecord` | Marks the idempotency record COMPLETED only in the same UnitOfWork that confirms EventIdentityOperation SUCCEEDED and its required reconciliation dispositions. |
| IdempotencyRecordRepository | fail_identity_operation | fail_identity_operation(record_id, expected_version, result_reference, uow) -> `IdempotencyRecord` | Marks FAILED only after durable reconciliation proves the core identity effect is NOT_APPLIED; rejects APPLIED or UNKNOWN effects and any terminal conflict. |
| EventIdentityOperationRepository | apply_core_effect | apply_core_effect(operation_id, expected_operation_version, fencing_context, uow) -> `CoreIdentityEffectResult` | Validates the operation aggregate, complete allocations and operation ownership; records the core-effect result and operation-history transition atomically. It does not own or directly update Event current-state projections. |
| EventIdentityOperationRepository | list_unresolved_for_events | list_unresolved_for_events(event_ids, query) -> `Page<EventIdentityOperation>` | Bounded lookup used to reject or serialize overlapping nonterminal identity operations. |
| EventRepository | apply_identity_projection | apply_identity_projection(command, expected_event_history_versions, uow) -> `IdentityProjectionResult` | Under one UnitOfWork, locks/validates the complete affected Event set, applies only the approved canonical/successor projection and disposition changes, and returns the exact Event changes to be recorded by EventHistoryRepository. It never mutates ArticleEventLink. |
| EventIdentityOperationHistoryRepository | append_action | append_action(operation_id, action, expected_version, uow) -> `EventIdentityOperationHistory` | Allocates sequence atomically; enforces unique sequence/idempotency key and legal state/effect transition; projection and history commit together. |
| EventHistoryRepository | append_identity_change | append_identity_change(event_id, expected_history_version, change, uow) -> `EventHistory` | Appends one immutable event change using compare-and-swap; never rewrites prior history. |
| EventMatchCaseRepository | list_affected_by_events | list_affected_by_events(event_ids, query) -> `Page<EventMatchCase>` | Finds cases whose effective candidate/decision/association scope intersects the affected identity set; deterministic and bounded. |
| AnalysisRepository | list_affected_by_events | list_affected_by_events(event_ids, query) -> `Page<Analysis>` | Finds immutable analyses whose exact AnalysisInput references affected events; does not mutate or silently invalidate them. |
| ReportRepository | list_affected_versions | list_affected_versions(event_ids, query) -> `Page<Report>` | Discovers exact immutable Report versions through both primary Event references and ReportEventLink, deduplicated by report-version ID. |
| ReportRepository | append_identity_impact | append_identity_impact(command, uow) -> `EventIdentityOperationReportImpact` | Atomically persists one unique (operation, exact report-version) impact aggregate and its initial append-only history action. Repeated discovery is idempotent. |
| ReportRepository | append_identity_impact_action | append_identity_impact_action(command, expected_version, uow) -> `EventIdentityOperationReportImpactHistory` | Appends assessment/remediation/resolution action and updates the rebuildable impact projection atomically. |
| EventRelationshipRepository | append_identity_relationships | append_identity_relationships(operation_id, inputs, outputs, uow) -> `List<EventRelationship>` | Persists policy-defined identity lineage only where the accepted taxonomy requires it; no inferred relationship type or deletion is permitted. |
| ProcessingStepRepository | create_or_get_identity_work_item | create_or_get_identity_work_item(run_id, step_name, typed_metadata, input_fingerprint, uow) -> `ProcessingStep` | Creates or returns exactly one durable reconciliation step for the operation/work-kind/typed-target fingerprint. Enforces the GENI-DATA-003 §13.2 step-kind and metadata contract; a same identity with a different fingerprint is a conflict or successor step under approved reprocessing policy. | 
| ProcessingStepRepository | append_attempt | append_attempt(step_id, attempt, expected_version, fencing_context, uow) -> `ProcessingStepAttempt` | Atomically allocates attempt number and appends immutable attempt evidence; validates current fencing token. Retry never overwrites an earlier attempt. |
| ProcessingStepRepository | acquire_step_lease | acquire_step_lease(step_id, worker_id, expected_lease_version, trusted_now, configured_lease_policy, uow) -> `ExecutionLease` | Atomically claims an eligible step, increments its fencing token, and records exclusive ownership. Expiry/heartbeat values come from validated deployment policy and a trusted clock, not arbitrary caller values. | 
| ProcessingStepRepository | renew_step_lease | renew_step_lease(lease_id, owner_id, fencing_token, trusted_now, configured_lease_policy, uow) -> `ExecutionLease` | Renews only the current active lease for the exact owner/token; stale or expired ownership is rejected. | 
| ProcessingStepRepository | release_step_lease | release_step_lease(lease_id, owner_id, fencing_token, trusted_now, uow) -> `ExecutionLease` | Releases only the current active lease for the exact owner/token and records the terminal lease action. |
| ProcessingStepRepository | list_identity_work_items | list_identity_work_items(operation_id, work_kind?, query) -> `Page<ProcessingStep>` | Returns bounded deterministic work items for one operation, filtered by the typed operation/work-kind metadata; it does not treat worker memory as durable state. |

The EventIdentityOperation aggregate repository owns the operation and its input/output/allocation child records. `EventIdentityOperationHistory` and `EventHistory` remain separate append-only aggregates but participate in the same UnitOfWork as the core identity effect. Report-impact records and their history are owned by ReportRepository as a report-impact aggregate. Private persistence adapters may combine physical tables but must preserve logical ownership and transaction boundaries.

#### 10.17.4 Workflow orchestration and atomicity

The workflow has four distinct phases:

1. Prepare: authenticate actor; resolve exact authorization; load and validate policy version; validate input/output cardinality, roles, preassigned output Events, subject ownership, allocation completeness, evidence references and request fingerprint; check for conflicting active operations; then persist PENDING operation, links, initial history and the linked IdempotencyRecord in IN_PROGRESS atomically through EventIdentityOperationRepository and IdempotencyRecordRepository. No Event identity projection changes in this phase.
2. Claim and apply core effect: acquire the approved durable execution lease/fencing token; transition PENDING to IN_PROGRESS with history; within one UnitOfWork revalidate authorization/policy freshness and every expected `EventHistory` version, lock/serialize the complete input/output identity set, validate no conflicting operation has become active, coordinate EventRepository.apply_identity_projection, append each affected `EventHistory` record through EventHistoryRepository, persist operation effect state APPLIED through EventIdentityOperationRepository, and, within that same UnitOfWork, create or retrieve the initial bounded discovery/finalization ProcessingStep records through `ProcessingStepRepository.create_or_get_identity_work_item` under a ProcessingRun targeted at the exact operation. These typed ProcessingStep records are the authoritative durable reconciliation intent; no separate outbox/queue entity is required. In the same UnitOfWork, transition the linked IdempotencyRecord to RECONCILIATION_REQUIRED because the logical operation is not complete until downstream reconciliation is finalized. A broker notification, if later adopted, is only a wake-up hint and must be recoverable from persisted ProcessingStep state. If the transaction outcome is uncertain, do not repeat the effect; reconcile by operation ID and durable history.
3. Reconcile downstream: enumerate affected EventMatchCase, Analysis and exact Report versions. Re-evaluate cases only through Event Resolution Workflow; any changed association requires a new case-scoped EventMatchDecision and EventService application. Analyses remain immutable; create a successor analysis only when the approved analytical workflow determines it is required. For every affected report version, create exactly one `EventIdentityOperationReportImpact` and initial history action; ReportVersionService assesses it and assigns an owned remediation work item when correction is required. PublicationService and ReportDelivery are never invoked implicitly.
4. Finalize: mark SUCCEEDED only when core effect is APPLIED, discovery is complete, every required case/analysis reconciliation step is complete, and every discovered report impact is ASSESSED, REMEDIATION_REQUIRED with a valid owned work-item reference, or RESOLVED. A case-reconciliation step is complete only after a successor EventMatchDecision is applied, an explicit unresolved/no-link disposition is permitted by the approved policy, or a required human review is handed to a durable, correctly scoped and assigned ReviewRecord under GENI-ADR-014. An analysis-reconciliation step is complete only after a documented no-change assessment or an immutable successor Analysis is persisted. A merely queued/in-memory task, open case without an accountable review task, or pending analysis step is not completion. Otherwise remain RECONCILIATION_REQUIRED. The linked IdempotencyRecord remains RECONCILIATION_REQUIRED until this operation reaches SUCCEEDED; it becomes COMPLETED in the same UnitOfWork as successful finalization. FAILED/CANCELLED is permitted only when the core effect is definitively NOT_APPLIED, and the idempotency record may become FAILED only for that confirmed NOT_APPLIED outcome.

The core identity transaction must not call network services, LLMs, publication targets, or recipient channels. External work is never hidden inside the identity UnitOfWork. A post-commit worker failure cannot roll back an already applied identity effect; it leaves durable reconciliation work outstanding.

#### 10.17.5 Operation-specific invariants

- MERGE: at least two distinct inputs including the survivor; exactly one output equal to that survivor; only the survivor may overlap input/output sets. Every resolved allocation targets the survivor.
- SPLIT: exactly one original input; at least two distinct preassigned successor outputs; input/output sets are disjoint. Every assigned allocation targets exactly one output; unresolved allocations remain unlinked.
- IDENTITY_CORRECTION: cardinality and permitted transitions are defined by the exact approved policy version. No generic fallback cardinality is allowed.
- Every affected subject is validated through its authoritative repository inside the application-controlled boundary. subject_id is never trusted as an unchecked polymorphic reference.
- Event IDs are never deleted or reused. Historical `EventHistory`, operation, allocation, ArticleEventLink, report, publication and delivery records remain immutable.
- An active ArticleEventLink is never directly repointed by this workflow. Affected cases are re-resolved; only a successor MATCH decision in the exact case can authorize a new link.
- An unresolved allocation or unknown core effect never becomes a guessed canonical assignment.
- A compensating correction after an applied operation is a new authorized IDENTITY_CORRECTION operation; no historical operation is reversed in place.

#### 10.17.6 Durable recovery, idempotency and failure matrix

| Failure point | Required durable state | Recovery rule |
|---|---|---|
| Before PENDING commit | No operation or identity effect | Safe to retry the same command; same key/fingerprint creates one operation. |
| PENDING committed, worker not claimed | PENDING operation and initial history | A later worker may claim it under the approved lease/fencing contract. |
| Worker lease lost before core transaction | No core effect; operation remains recoverable | Stale fencing token must fail every write. Reclaim only after lease ownership is safely established. |
| Core transaction rolls back | Effect NOT_APPLIED; no partial `EventHistory` or projection writes | Retry only after confirmed rollback and current authorization/policy/input versions are revalidated. |
| Core commit outcome unknown | Effect UNKNOWN; operation RECONCILIATION_REQUIRED | Read durable operation and `EventHistory` under a fresh transaction; never blindly reapply. |
| Core effect applied, downstream discovery incomplete | Effect APPLIED; operation RECONCILIATION_REQUIRED | Resume idempotent discovery from durable operation ID and deterministic page/cursor; do not repeat core effect. |
| One report impact append/assessment fails | Core effect remains APPLIED; that report impact or discovery work remains pending/reconciliation-required | Retry per exact (operation, report-version) uniqueness; preserve history and work-item ownership. |
| One case/analysis reconciliation fails | Core effect remains APPLIED; operation remains RECONCILIATION_REQUIRED | Resume only the failed durable work item; decisions and successor analyses are append-only and idempotent. |
| Final status commit outcome unknown | Query operation/history and all durable work references | Derive status from committed evidence; do not trust worker memory or a timeout response. |

The request fingerprint binds the complete ordered command and policy/evidence context. Same key plus same fingerprint replays the same operation/result; same key plus a different fingerprint is CONFLICT. Per-operation history actions and per-report impact history actions use their own stable idempotency identities and unique sequence constraints. A retry must not create duplicate identity effects, `EventHistory` actions, report impacts, remediation work items, or successor decisions.

#### 10.17.7 Acceptance and implementation gates

Before this tranche can be implemented or enabled, all of the following are required:

- GENI-ADR-011 is formally Accepted; GENI-ADR-016 is accepted for durable lease, fencing, idempotency and recovery mechanisms used by the workflow.
- Project Owner-approved survivor-selection, identity-correction cardinality, allocation, authorization, evidence sufficiency, and human-review policies are versioned and testable. Any required human-review handoff must satisfy GENI-ADR-014 and its approved ReviewRecord lifecycle, assignment, authorization and typed-subject contracts.
- ProcessingStep, ProcessingStepAttempt, ExecutionLease and IdempotencyRecord persistence ports/adapters are specified and transactionally qualified; each reconciliation unit has a deterministic typed reference to its operation and target aggregate.
- Concrete EventRepository, EventHistoryRepository, EventIdentityOperationRepository, EventIdentityOperationHistoryRepository, EventMatchCase/Decision/ArticleEventLink repositories, ReportRepository impact aggregate, and UnitOfWork adapters exist.
- PostgreSQL concurrency tests cover overlapping operations, stale `EventHistory` versions, competing survivor selection, allocation uniqueness, transaction rollback, fencing, and concurrent idempotent retries.
- Failure-injection tests cover every row in §10.17.6, including uncertain commit outcomes and worker crashes after core effect but before downstream completion.
- Property/scenario tests prove merge/split cardinality, complete successor resolution, no arbitrary split selection, no direct ArticleEventLink repointing, report-version immutability, and no implicit publication/delivery action.
- Exact-commit CI and PoC evidence is recorded. Documentation or isolated row-lock PoC evidence alone is not production qualification.

The tranche remains Proposed and disabled. Numeric retry/lease/time limits, canonical fingerprint encoding, exact SQL lock strategy, discovery cursor serialization and operational SLAs remain explicit Gate A/B decisions; implementations must not invent defaults.


### 10.18 Retained-content object identity, shared references, and deletion execution (gated tranche v1.0)

This section defines the application and infrastructure boundary needed to turn the isolated PostgreSQL retained-content deletion outbox into a safe, provider-backed lifecycle. It is a proposed contract only. It does not select an object-storage provider, authorize source-content retention/deletion policy, implement a production worker, or relax GENI-ADR-005, GENI-ADR-013, GENI-ADR-016, privacy, security, or release gates.

#### 10.18.1 Separate logical retention records from physical stored objects

A retained ArticleRevision and the physical bytes it references are different identities. Multiple revisions or derived records may legitimately reference one immutable physical object. Deleting one logical reference must never delete bytes still required by another permitted reference.

Define these logical records:

| Record | Responsibility | Required identity/invariants |
|---|---|---|
| `StoredContentObject` | One immutable physical object in an approved storage namespace | Stable object ID; provider/namespace; bucket or container; immutable key; exact provider generation/version when available; SHA-256; byte length; creation time; object state. A key must not be silently overwritten with different bytes. |
| `ContentObjectReference` | One typed logical owner retaining or depending on an object | Stable reference ID; object ID; owner type and owner ID; exact content/revision/artifact version; retention basis and policy version; state and timestamps. Enforce uniqueness for the same owner/object/reference purpose. |
| `ContentObjectDeletionWork` | Durable request to delete one exact physical object version | Stable work ID; object ID and immutable generation/version; deletion-intent generation; reason set; state; attempts; next-attempt time; lease owner/token/expiry; verification evidence and timestamps. |
| `DerivedArtifactDependency` | Directed provenance edge from an upstream source/object/artifact to a derived artifact | Exact upstream and downstream version IDs; processing method/version; rights and privacy decision references; dependency type; creation time. Edges are version-specific and append-only. |

A caller-supplied URI, URL, content hash, ArticleRevision ID, or storage key alone is not a sufficient physical object identity. The adapter must resolve and persist the exact storage namespace and immutable object version/generation. The hash verifies bytes; it does not authorize retention or deletion.

#### 10.18.2 Shared-object reference counting and concurrency

The authoritative reference count is the number of active, policy-valid `ContentObjectReference` rows for the exact `StoredContentObject`. Prefer deriving the count transactionally from reference rows; a denormalized counter is permitted only if every increment/decrement is atomic, auditable, repairable, and covered by reconciliation tests.

The following invariants are mandatory:

1. Attaching or releasing a reference and changing the object's deletion eligibility occur in one UnitOfWork transaction.
2. Reference attach/release operations serialize on the same object row (or an equivalent proven concurrency primitive). A concurrent attach must either commit before deletion eligibility is established and prevent deletion, or observe the committed deletion tombstone and fail closed.
3. Deletion work may be created only when the exact object has zero active references, no applicable legal/contractual hold, no required retention exception, and no unresolved dependency that policy says must preserve the object.
4. Once deletion intent for an exact object version is committed, no new reference may attach to that version. Re-ingestion or later retention must allocate a new immutable object version/key and a new object identity.
5. A reference release is idempotent and owner-scoped. It cannot decrement or release another owner's reference.
6. Reconciliation must detect orphan objects, dangling references, inconsistent hashes/lengths for one immutable identity, negative or mismatched materialized counts, and objects marked deletable while active references remain. Ambiguous cases are quarantined; they are never resolved by deleting bytes.

The zero-reference decision and insertion of the deletion outbox item must be atomic. A periodic reconciliation scan is a repair mechanism, not a substitute for transactional eligibility checks.

#### 10.18.3 Durable deletion work and worker fencing

The deletion worker consumes durable work, not an in-memory queue. Claiming work must use bounded batches, row-level concurrency control (for PostgreSQL, a qualified `FOR UPDATE SKIP LOCKED` pattern is acceptable), database-authoritative lease time, unique claim tokens, and monotonically increasing fencing/version values.

A work item must bind to the exact immutable object identity and deletion-intent generation. Every renewal, retry scheduling, failure transition, and completion must compare the current token/fencing value and an unexpired lease. A stale worker must not be able to confirm, overwrite, or reschedule a newer claim.

The worker must re-check the object's zero-reference/tombstone state immediately before the external delete operation. The database lock must not be held across the network call. The workflow is:

1. Claim the durable work item and commit the lease.
2. Re-read the immutable object identity and verify that the deletion-intent generation is still current, no active references or holds exist, and no newer object state supersedes it.
3. Call the provider adapter to delete the exact object version conditionally; never delete by a mutable key alone when the provider supports object generations/versions.
4. Verify absence of that exact version (or obtain provider evidence with equivalent semantics).
5. In a new UnitOfWork, record completion only if the claim token/fencing value is still current and unexpired. Otherwise leave the work for reconciliation; never let a stale worker finalize it.
6. On timeout or unknown external outcome, inspect/reconcile the exact object version before retrying. Do not assume that a timeout means deletion failed or succeeded.

A successful database update is not proof that external bytes were deleted. A worker may call the completion method only after provider-side deletion and verification have succeeded. If the provider cannot verify exact-version deletion, the adapter is not qualified for this contract.

#### 10.18.4 Object-storage port and failure semantics

The infrastructure boundary must expose provider-neutral operations equivalent to:

| Operation | Contract |
|---|---|
| `delete_exact_object(identity, expected_generation)` | Deletes only the exact immutable object version; conditional mismatch is a conflict, not permission to delete a newer object. |
| `verify_exact_object_absent(identity, expected_generation)` | Returns a typed verified-absent / still-present / unknown result. A transport error or permission failure is unknown, not absent. |
| `inspect_exact_object(identity)` | Returns only the metadata required to reconcile identity, generation, size and digest; never logs or returns source bytes. |

Classify outcomes explicitly: verified deletion; already absent for the exact version; retryable provider failure; unknown outcome requiring reconciliation; permanent authorization/configuration failure; identity/generation conflict; and policy/legal hold. Retryable failures use bounded exponential backoff with jitter and an approved maximum-attempt/escalation policy. Unknown outcomes are reconciled before another destructive call. Permanent failures and conflicts are quarantined for accountable operator action.

The provider adapter must use least-privilege credentials scoped to the required namespace and exact operations. Credentials, signed URLs, raw provider responses, and source bytes must not enter ordinary logs or audit payloads. Provider selection, versioning/conditional-delete support, encryption/key custody, region, lifecycle rules, durability, and deletion-evidence semantics remain explicit deployment/security decisions.

#### 10.18.5 Derived-artifact and downstream dependency invalidation

Deleting an original object does not by itself complete a rights or privacy action. Before execution, the application must traverse the versioned dependency graph to identify affected derived artifacts and downstream copies, including translations, embeddings, extracted passages, summaries, analyses, report snapshots, caches, search indexes, queues, temporary files, backups, and external processors where applicable.

For each dependent target, an approved policy must select one of: delete; restrict/suppress; rebuild from still-authorized inputs; retain under a documented exception/hold; or request deletion/acknowledgement from an external processor. The policy must not infer that a derived artifact is unrestricted because it was generated internally. Rebuild is permitted only after revalidating all required upstream rights/privacy decisions and the exact processing operation.

Each target receives a durable, idempotent remediation work item with its own outcome and evidence. A failed or unavailable target does not block unrelated safe remediation, but it prevents the parent request from being reported globally complete. Historical report, publication, and delivery facts remain immutable; any correction, withdrawal, recipient notification, or external recall is a separate workflow whose outcome must be verified.

#### 10.18.6 Backup, restore, and tombstone reconciliation

Deletion tombstones and unresolved remediation work must survive database restore and backup replay. Before a restored environment is exposed or processing resumes, reconcile tombstones against primary object storage, derived stores, indexes, caches, and supported processors. A restored copy of deleted/restricted content must remain quarantined until the applicable deletion/restriction state is re-applied and verified.

Backup expiration and deletion follow separately approved retention/legal-hold policy. Do not claim immediate erasure from immutable/off-site backups where the approved design instead requires access restriction, tombstone propagation, and expiry. Record per-backup reconciliation evidence and unresolved exceptions without copying restricted content into the evidence record.

#### 10.18.7 Required acceptance tests and open gates

At minimum, integration and failure-injection tests must prove:

- Two or more ArticleRevision/artifact references to one object: releasing one reference never makes the object deletable while another active reference remains.
- Concurrent final-reference release and new-reference attach serialize safely; no interleaving can delete an object that gained a valid reference.
- Duplicate release, duplicate outbox creation, duplicate worker delivery, and provider "already absent" outcomes are idempotent.
- Two workers cannot hold valid leases for the same object deletion generation; expired/stale tokens cannot renew, retry, or confirm.
- Object key reuse, generation mismatch, digest mismatch, and conflicting object metadata fail closed.
- Provider timeout after a successful delete is reconciled as exact-version absence before completion; timeout before deletion remains retryable/unknown.
- A provider permission error, unavailable provider, or failed verification never produces a confirmed-deleted state.
- A new reference cannot attach after deletion intent; re-retention uses a new immutable object identity.
- Derived dependency traversal covers transitive descendants, cycles/invalid edges, duplicate targets, legal holds, and partial target failure.
- Backup restore re-applies tombstones before data is exposed or reprocessed.
- Every state transition and operator override has immutable actor, reason, policy/version, correlation, attempt, and verification provenance without storing restricted payloads.

Provider selection, source-specific retention/deletion rules, legal holds, exact retry/escalation thresholds, object identity format, production schema, worker deployment, credentials/key custody, external processor capabilities, and production qualification and source-specific authorization under the accepted GENI-ADR-013/016 decisions remain open. Until those gates and the tests above pass, the existing PostgreSQL lifecycle remains an isolated PoC outbox and no production deletion guarantee may be claimed.


## 11. Related documents

- Document 02 — Component Architecture and Interface Contracts.
- Document 03 — Data Model and Storage Design.
- Document 04 — Implementation Plan and Development Roadmap.
- Document 05 — Architecture Decision Records Governance.
- Document 08 — Security Architecture and Threat Model.
- Document 09 — API and Integration Contracts.
- Document 12 — Testing and Evaluation Strategy.
- Document 13 — Deployment, Operations, and Observability.
- Document 14 — Data Protection and Privacy Specification.
- GENI-ADR-004, 005, 006, 011, 013, 014, 016, 017, 019 and 020.
- GENI-FOUNDATION-017 — Executable Foundation and Domain Lifecycle Contracts.

---

**Document ID:** GENI-IMPL-015  
**Version:** 4.47  
**Status:** Accepted — bounded synthetic first-slice implementation; production gates remain  
**Last Updated:** 2026-12-27

**Revision Note (v2.8):** Tightened provider-backed analysis provenance by requiring each provider request to create an LLMUsageRecord linked to the exact Analysis/ProcessingRun and to preserve privacy, purpose, data-category, region, transfer and content-rights decision references. Added the explicit privacy-processing authorization permission to the PersistAnalysis crosswalk. No provider egress is authorized by this contract.

**Revision Note (v3.3):** Gate B now requires the reproducible GENI-ADR-005-POC-001 evidence protocol, predeclared workload thresholds, complete correctness gates, and an accepted engine decision before persistence adapter selection. Added explicit actor and immutable authorization-reference fields to DuplicateCandidate and DuplicateDecision persistence contracts, and bound each reference to the exact deduplication permission and operation scope. This aligns the data model, security catalogue and first-slice DTOs; no decision policy or ADR status changed.

**Revision Note (v3.4):** Separates the deterministic fixture-slice repository/DTO subset from adjacent dormant contracts. Source collection/configuration, production source identity, PublicationDecision, material review actions, and provider-backed LLM execution are explicitly excluded from first-slice acceptance. The broader contract inventory remains available for later gated capabilities; no ADR is accepted by this revision.

**Revision Note (v3.5):** Records the Project Owner-selected source-aware mixed content-retention direction, adds revision-level content-availability states, and makes the content-reference invariant explicit. It also identifies the unresolved metadata-only revision idempotency fingerprint and content-hash semantics as blockers; no repository implementation or source-specific content permission is implied.

**Revision Note (v3.6):** Makes the source-identity canonicalization version an explicit required field, separate from content-normalization version, so identity normalization can be reproduced and audited. The metadata-only revision idempotency fingerprint and exact content-hash semantics remain open.

**Revision Note (v3.7):** Defines a versioned semantic revision fingerprint separate from retained-content SHA-256, specifies its exact JCS manifest and metadata-only behavior, and limits idempotency comparison to the current revision so historical returns remain append-only.

**Revision Note (v3.8):** Adds `author` as a historical ArticleRevision snapshot and fingerprint input, aligns the command schema and current-projection ownership, and closes the prior author/published-at/metadata snapshot gap for the core revision fields.

**Revision Note (v3.9):** Adds the application-layer PersistArticleRevisionCommand envelope, composes it with the shared CommandMetadata exactly once, and places expected aggregate version only in the common envelope. Application authorization and source-content rights references remain independent.

**Revision Note (v4.0):** Defines the typed ArticleRevisionRecord persistence result and aligns the repository port signatures with its fingerprint-verification contract. The port remains technology-neutral; no database adapter or ArticleRepository implementation is implied.

**Revision Note (v4.1):** Records PostgreSQL as the owner-selected target while keeping production qualification and exact tooling gated; removes stale wording that treated the physical database engine itself as still undecided.

**Revision Note (v4.32):** Removes ambiguity in the core-transaction handoff by requiring initial bounded discovery/finalization work to be persisted as typed ProcessingStep records in the same UnitOfWork as the applied identity effect and its history. ProcessingStep is authoritative; any future broker message is only a wake-up hint. Runtime execution remains gated.

**Revision Note (v4.33):** Defines the Event Identity mapping to the shared IdempotencyRecord aggregate, including atomic claim/replay, reconciliation-required state, completion and the NOT_APPLIED-only failure rule. Prevents operation and idempotency projections from disagreeing after an applied or uncertain core effect.

**Revision Note (v4.34):** Makes IdempotencyRecordRepository the single canonical owner of Event Identity idempotency claims. EventIdentityOperationRepository.find_by_idempotency is explicitly a lookup projection, and create_pending no longer duplicates the claim/result write.

**End of Document**

**Revision Note (v4.2):** Makes the formal ADR-005 acceptance prerequisite explicit in the technology gate while preserving PostgreSQL as the already owner-selected target and retaining the production qualification boundary.


**Revision Note (v4.3):** Defines the ArticleRevisionService orchestration contract, typed current Article projection, authorization and persistent-storage rights revalidation, atomic command-idempotency port, source-identity create/reuse behavior, optimistic concurrency, and shared UnitOfWork ownership. The application service is implemented against ports and covered by synthetic unit tests; concrete security/rights/idempotency/PostgreSQL adapters and production activation remain gated.


**Revision Note (v4.4):** Closes the application-service metadata-rights enforcement gap: every revision now requires a separate `METADATA_ACCESS`/metadata-preservation check, while `available` and `partial` revisions additionally require `PERSISTENT_STORAGE`. The source-specific metadata-preservation rule remains governed by the approved rights profile because the canonical operation catalog does not define a separate `METADATA_RETENTION` operation.


**Revision Note (v4.5):** Makes the absence of rights-assessment references an explicit fail-closed condition for every persisted ArticleRevision, including metadata-only and unavailable revisions. No write transaction may begin without at least one applicable rights-evidence reference.

**Revision Note (v4.6):** Aligns the ArticleRevisionService contract with the reviewed implementation: the request fingerprint now binds the optional canonical URL; Article/aggregate-version/current-revision invariants are verified identically for ID-addressed and identity-addressed commands; rollback covers cancellation and interruption; and the untrusted `observed_at` rights-evaluation time is recorded as an open hardening requirement. No ADR approval is implied.


**Revision Note (v4.7):** Hardens ArticleRevisionService rights checks to use a validated trusted application Clock rather than source-supplied `observed_at`, and captures one evaluation instant for all required rights checks. Defines source identity by source ID, canonical source identifier and normalization version; treats canonical URL, original URL and external ID as mutable projection attributes. When semantic revision fingerprint is unchanged, the service refreshes those projection attributes with optimistic concurrency without appending a new immutable ArticleRevision. Production Clock, repository adapters and PostgreSQL concurrency/integration tests remain required.


**Revision Note (v4.8):** Records the initial executable SourceRecord and read-only SourceRepository retrieval port. The implementation intentionally does not resolve the still-open SourceCollectionQuery and UpdateSourceConfiguration DTO semantics, adapter schemas, SSRF/egress policy, secret management, or production collection authorization.


**Revision Note (v4.9):** Tightens SourceRecord's structural URL validation to reject whitespace, control characters and backslashes before URL parsing, with unit-test coverage. This is input hygiene only; DNS resolution, redirect validation, SSRF prevention and egress authorization remain separate mandatory controls.

**Revision Note (v4.10):** Requires a versioned, unambiguous structured serialization for source-scoped authorization resource references, preventing delimiter-collision ambiguity when source identity components contain punctuation. The ArticleRevisionService uses a fixed-order JSON tuple and includes regression coverage; this does not authorize any source collection or production persistence.


**Revision Note (v4.11):** Clarifies the PostgreSQL persistence candidate's deferred ArticleRevision-owner foreign key requirement, derived from the implemented service write order (revision append before initial Article projection insert). PoC migration 005 and POC-30 verify atomic creation and rejection of an orphan revision at commit. This is experimental evidence only; production migration strategy and ADR-005 acceptance remain open.


**Revision Note (v4.12):** Adds transaction-bound revalidation of application authorization and source-content rights before idempotency replay or ArticleRevision persistence. Requires the verifier to bind authoritative grant/policy/RightsAssessment versions to the same UnitOfWork and hold them stable through commit/rollback. The application service passes the active UnitOfWork; concrete database locking/serialization adapters and integration tests remain unimplemented and mandatory. No source-content authorization or production readiness is implied.


**Revision Note (v4.13):** Makes Article and current-ArticleRevision reads explicitly participate in the active UnitOfWork used by ArticleRevisionService. This prevents repository adapters from silently performing pre-transaction or independently scoped reads while the service assumes transaction consistency. It is a port-contract correction only; concrete PostgreSQL adapters and race/integration qualification remain unimplemented.


**Revision Note (v4.14):** Requires the active UnitOfWork for `find_current_by_revision_fingerprint`, aligning every current-ArticleRevision lookup with the transaction-bound repository-read rule. This is an application-port contract correction; it does not provide a durable adapter or database-level concurrency proof.


**Revision Note (v4.15):** Records the temporary finding that the EventMatchCase lifecycle was not defined in the data-model section; this finding is superseded by v4.16 after reconciliation with the executable lifecycle contract in Document 17, Section 6.


**Revision Note (v4.16):** Aligns the EventMatchCase repository/application contract with the canonical initial-state, decision projection, and transition policy in Document 17, Section 6. It requires atomic status, effective-decision, supersession, and ArticleEventLink reconciliation under expected-version concurrency, without implying ADR-002/011 acceptance or production enablement.


**Revision Note (v4.17):** Aligns CreateEventMatchCase DTO authority with the canonical `OPEN` initial state and Document 17 §6 transitions; aligns candidate interruption semantics through Document 17 §7; and explicitly marks EventIdentityOperation execution as outside the current first slice until dedicated commands, persistence contracts, concurrency/reconciliation tests, ADR-011 acceptance, and release gates are satisfied.


**Revision Note (v4.18):** Clarifies that Document 02 assigns EventService architectural ownership of approved identity operations, while the current first-slice contract and executable foundation still lack the dedicated operation command, method-level repository contract, and workflow implementation. This removes an ambiguity without enabling merge/split execution.


**Revision Note (v4.19):** Extends the disabled EventIdentityOperation implementation gate to include explicit per-subject allocation persistence and type-specific validation, aligned with Document 03 §7.5. Clarifies that the new logical allocation record does not constitute an executable command, repository contract, or workflow and does not enable merge/split execution.


**Revision Note (v4.20):** Extends the disabled EventIdentityOperation contract gate to cover durable discovery and assessment of affected immutable report versions, and explicitly separates report correction from publication and recipient-delivery remediation. Aligns with Documents 02 v1.55 and 03 v1.58; no implementation or capability enablement is implied.


**Revision Note (v4.21):** Requires append-only report-impact history and a durable owned remediation work-item reference for every unresolved report correction. An impact note without an accountable persisted work item cannot satisfy the EventIdentityOperation completion gate. Aligns with Documents 02 v1.57 and 03 v1.60.


**Revision Note (v4.22):** Synchronizes active cross-document references with Documents 02 v1.57 and 03 v1.60 after the report-impact history subsection was placed under the correct Event Identity Operations section. No implementation gate is relaxed.

**Revision Note (v4.23):** Adds a gated Event Identity Operation application-contract tranche covering typed command/result/query envelopes, aggregate repository methods, prepare/apply/reconcile/finalize phases, per-subject allocation validation, affected-case/analysis/report discovery, immutable report-impact persistence, idempotency, fencing, uncertain-outcome recovery, and acceptance tests. This closes the documentation-level command/repository/workflow definition gap but does not accept GENI-ADR-011/016, create production adapters, or enable merge/split execution.


**Revision Note (v4.24):** Tightens Event Identity Operation command semantics by distinguishing the initial prepare envelope from subsequent apply/reconciliation commands and restores aggregate ownership boundaries: EventRepository owns Event current-state projection writes, EventHistoryRepository owns append-only `EventHistory`, and EventIdentityOperationRepository owns operation/allocation/effect state. All remain coordinated through one UnitOfWork; no execution capability is enabled.


**Revision Note (v4.25):** Formats generic type expressions in the Event Identity Operation DTO and repository tables as code spans so Markdown cannot interpret their angle-bracket notation as HTML. No contract semantics, approval gate, or runtime capability changes.


**Revision Note (v4.26):** Corrects malformed inline-code boundaries in generic repository return types and restores the complete EventHistoryRepository, EventIdentityOperationHistoryRepository, and EventIdentityOperationReportImpactHistory identifiers. This is a Markdown/type-name presentation correction only; the contract and gates are unchanged.


**Revision Note (v4.27):** Adds explicit apply, reconcile, and finalize command envelopes after preparation, including expected-version and fencing requirements. Clarifies that durable reconciliation-work storage/cursor contracts remain Gate A/B blockers and cannot be replaced by in-memory queues. No implementation or capability activation is implied.


**Revision Note (v4.28):** Removes a duplicated copy of the typed result/query list in §10.17.2, leaving one authoritative result/query catalogue after the command-envelope table. No contract semantics or approval gates change.


**Revision Note (v4.29):** Aligns the Event Identity application contract with GENI-DATA-003 v1.61 by defining durable reconciliation work items as typed ProcessingStep records, and adds the ProcessingStepRepository create/replay, immutable attempt, and bounded lookup methods. The separate queue/entity design is no longer an open choice; durable adapters, fencing and cursor serialization remain gated.


**Revision Note (v4.30):** Completes the ProcessingStepRepository contract for identity reconciliation by adding atomic step-lease acquisition, renewal, and release methods with trusted-time, configured-policy and fencing-token requirements. Numeric lease/heartbeat settings remain deployment decisions; no lease adapter or runtime capability is enabled.


**Revision Note (v4.31):** Tightens Event Identity operation finalization so durable existence of downstream work alone cannot be mistaken for completed reconciliation. Defines completion criteria for affected EventMatchCases and immutable Analyses, requires accountable ReviewRecord handoff when human review is necessary, and adds GENI-ADR-014 as a dependency for that handoff. The operation remains disabled until the relevant review and persistence gates pass.


**Revision Note (v4.35):** Removes duplicated/contradictory wording in the ArticleRevision rights sequence and makes the missing ingestion-scope fingerprint contract an explicit blocker. Distinguishes semantic revision identity and distribution authorization manifests from metadata and retained-content authorization scopes; no adapter or production capability is enabled.


**Revision Note (v4.36):** Defines and implements separate versioned JCS/SHA-256 manifests for ArticleRevision metadata-retention and retained-content rights scopes. Specifies exact field sets, exclusions, UTC timestamp normalization, assessment-to-operation binding, and fail-closed behavior. The metadata and retained-content fingerprints are distinct from semantic revision identity and report-distribution authorization. This closes the manifest-definition blocker only; authoritative rights repositories, metadata policy binding, transaction-bound revocation serialization, and production adapters remain open.


**Revision Note (v4.37):** Clarifies that the ContentRightsVerifier dependency must separately revalidate the metadata-access scope and, for available/partial content, the retained-content persistent-storage scope at one trusted evaluation instant. This synchronizes the application dependency list with the v4.36 dual-scope manifest contract.


**Revision Note (v4.38):** Adds a gated application/infrastructure contract for immutable physical object identity, shared-object references, transactional zero-reference deletion eligibility, fenced durable deletion work, exact-version provider deletion/verification, derived-artifact dependency remediation, and backup-restore tombstone reconciliation. This closes a documentation-level contract gap only; no provider, production adapter, worker, legal policy, ADR acceptance, or production deletion capability is selected or enabled.


**Revision Note (v4.39):** Records the isolated PostgreSQL PoC tranche for source-scoped logical object identity, atomic active-reference counting, object-level deletion work leasing, and a database guard that prevents per-lifecycle confirmation from bypassing object-level confirmation. The legacy lifecycle acknowledgement is no longer sufficient. Provider-specific immutable object locators, exact-version deletion/verification, and production worker qualification remain unimplemented.


**Revision Note (v4.40):** Records the Project Owner's 2026-12-13 approval of GENI-IMPL-015 for bounded synthetic first-slice implementation only. The approval does not accept any ADR, select production persistence tooling, grant source rights, authorize personal-data processing or provider egress, or enable production collection, publication, or delivery.

**Revision Note (v4.41):** Extends the synthetic PostgreSQL PoC proof from ArticleRevision-only persistence to fixture-only Evidence, Analysis, and Report aggregate persistence. The PoC now persists Evidence plus EvidenceLocation, Analysis plus ArticleRevision/Evidence inputs and usage links, and Report plus Event/Article/Analysis/Evidence/provenance links. Each aggregate write uses its own UnitOfWork; failure-injection assertions prove that invalid Analysis evidence references and invalid Report analysis links roll back the corresponding parent and child writes. The event is pre-seeded fixture data and the report composer remains test-support code. This does not implement application-level orchestration, EventMatch/duplicate lifecycle, production adapters, production source collection, publication, delivery, or any production qualification.


**Revision Note (v4.42):** Adds PoC-only PostgreSQL persistence for EventMatchCase, candidate evaluations, immutable EventMatchDecision supersession, gated ArticleEventLink activation/deactivation, pairwise DuplicateCandidate records, and linear DuplicateDecision history. Activation requires the current effective MATCH decision and expected case version; deactivation requires the effective non-MATCH successor; stale case versions and stale decision predecessors are rejected. Candidate evaluations and decisions, ArticleEventLinks, duplicate candidates, and duplicate decisions are append-only in the disposable PoC. The integration suite verifies event-link lifecycle, pairwise duplicate decision history, stale-write rejection, and append-only database guards. No matching algorithm, automatic duplicate classifier, transitive grouping, Event creation, production adapter, source ingestion, or production capability is enabled; all values are synthetic fixture inputs.


**Revision Note (v4.43):** Adds application-layer `EventMatchDecisionService` and `DuplicateDecisionService` for decision writes and ArticleEventLink activation/deactivation. These services perform authorization preflight and transaction-bound rechecks, claim and complete generic idempotency records in the same UnitOfWork as the decision mutation, replay identical completed requests, and reject same-key/different-payload reuse. The PostgreSQL PoC integration test verifies authorization revocation between checks, exact replay, key-reuse conflict, stale decision predecessor rejection, stale case-version rejection, and append-only decision/link history. EventMatch case creation/candidate evaluation and DuplicateCandidate evaluation remain PoC repository operations without production rights-aware application services; no matching algorithm, automatic duplicate classifier, transitive grouping, production source acquisition, or production adapter is enabled.


**Revision Note (v4.44):** Documents the existing immutable `SourceArticleIdentity` value object from the ArticleRevision domain contract, including required canonical source identifier and normalization version plus optional structurally validated canonical URL. The enclosing ArticleRepository call supplies `source_id`; canonicalization, redirect handling, collision policy, and normalization migration remain intentionally unresolved; no source acquisition is enabled.


**Revision Note (v4.45):** Corrects the controlled footer version to match the document header and updates the source-identity contract documentation. No scope or approval status changes.


**Revision Note (v4.46):** Strengthens ArticleRepository contract tests to require the identity tuple `(source_id, canonical_source_identifier, normalization_version)` and prove that canonical_url is only a mutable secondary lookup hint. Removes a duplicate SourceArticleIdentity definition so the ArticleRevision and repository ports share one canonical domain type.


**Revision Note (v4.47):** Aligns first-slice contracts with the Project Owner's accepted status for all twenty ADRs. Replaces the obsolete ADR-005 pre-acceptance blocker with its still-open PostgreSQL qualification gate, updates ADR-002 implementation gating, and synchronizes footer metadata. No production adapter, source-rights authorization, privacy authorization, provider egress, or publication/delivery capability is enabled by this document update.
