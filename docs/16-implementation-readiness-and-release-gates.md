# GENI-READY-016 — Implementation Readiness and Release Gates

**Project:** Global Economic News Intelligence  
**Document ID:** GENI-READY-016  
**Version:** 6.10  
**Status:** Proposed — Readiness assessment; not an architectural approval  
**Owner:** Project Owner  
**Last Updated:** 2026-12-27  
**Baseline:** Exact `main` HEAD `93cb659ee691486e0cc70db0ef46a18dcb8fa425` (2026-12-27); executable code/test baseline remains `5783e2b0b586dd2984bab826a9b7d9d2208a243e` because the intervening commits are documentation-only. On exact HEAD, Application CI run `52128341433` passed 473 tests with lockfile verification, Ruff, and strict mypy; Documentation Validation run `52128341237` completed successfully; PostgreSQL 18.7 / Python 3.15.3 disposable PoC run `52128341420` completed successfully and uploaded artifact `17982998743` (artifact digest `sha256:2535aa8a80370f31ac2bbcb27c397638e7fe6c542607ddc0f9d45aac898492cb`). PostgreSQL was pinned to `postgres:18.7@sha256:32f5fdbf4d27ebe0d4552313126a593400f40b21bff207e43617b2305838bce3`; the runner recorded container ID `a5646f3a7a64a318410bbb4777c47e58e12d7ad32c67d8f834480ed94311152d` and completed container/network cleanup. These remain development/PoC evidence; production workload, SLO, capability, and release gates remain unchanged.

---

## 1. Purpose and authority

This document records the implementation-readiness assessment of the published repository and defines the evidence required to move from architecture review into implementation.

It is a coordination and readiness document. It does not approve an ADR, select a technology, grant a source license, authorize personal-data processing, or override Documents 01–15. Where a required decision remains Proposed or a contract remains explicitly unresolved, this document preserves that gate rather than inventing a default.

The authority order is:

1. An accepted ADR governs the architectural decision within its scope.
2. Approved product, architecture, data, security, privacy, and implementation specifications define the applicable requirements.
3. Document 15 v4.47 is approved for bounded synthetic first-slice implementation; unresolved DTO/query schemas and all applicable ADR, rights, privacy, security, and production gates remain binding.
4. This document reports readiness and links the outstanding evidence; it cannot supersede those sources.

A published file, passing documentation check, or merged change is not by itself an approval of an architectural decision.

## 2. Assessment result

**Overall status: FOUNDATION IMPLEMENTED; bounded synthetic ArticleRevision-to-Report orchestration verified; NOT READY for production operation or complete product capability.**

The executable code/test baseline is `5a1cae5d4ded3967f2eb076e2e2622e2a0a2bfa2`; the inspected repository HEAD is `effc2d44c9432fab839965b0c28158744c3a600b`, a documentation-only successor. Exact-HEAD Application CI `52105332327` passed 415 tests with lockfile verification, Ruff, and strict mypy; Documentation Validation `52105332321` passed 23 validator tests and repository-wide checks; PostgreSQL 18.7 / Python 3.15.3 disposable PoC `52105332337` passed 105 tests in 20.771 seconds and uploaded artifact `17973779397`. The PoC evidence includes backup/restore and cluster-global role restoration, least-privilege backup/restore identities, migration upgrade preservation and rollback/idempotency/concurrency, process-kill rollback/retry, and recovery-worker lease-heartbeat/fencing regressions. These strengthen experimental persistence/recovery evidence only; they do not qualify production backup/key custody, production recovery, off-site/immutable storage, operational procedures, or external side-effect exactly-once behavior. The synthetic ArticleRevision-to-Report orchestration remains bounded fixture-only and does not establish production readiness.

The prior exact-main repository snapshot `92bc721ccded26b188b6feeee9f1486c6a22f105` is historical evidence and is superseded by the verified synthetic orchestration baseline above. Exact-HEAD Application CI (`49120521909`) passed 395 tests, Documentation Validation (`49120521939`) succeeded, and the PostgreSQL 18.7 / Python 3.15 disposable PoC (`49120521957`) passed 88 tests in 15.340 seconds with artifact `16679300260` (SHA-256 `f0b1caabc26dd4ce1310212ccc72213d74b9a0195952171504a00257984d76e5`). The executable baseline includes economic-observation status/value invariants and duplicate-decision actor/authorization provenance parity. These changes strengthen bounded synthetic and local-only capabilities; they do not complete production adapters, source acquisition, application orchestration, or production qualification. All production readiness gates and Proposed ADR statuses remain unchanged.

The repository is no longer documentation-only. It now contains an installable Python package, a minimal CLI, pure domain lifecycle policies, unit tests, Ruff/mypy configuration, and a dedicated application CI workflow.

Earlier exact-main baselines established the initial executable foundation; the current audited snapshot is `66582dc953e54a69377b20d12313b589b9d7f196`, with source/test snapshot `bc713916ad3f4c387d5a126f75ad8acc5b7355aa`. The current Application CI passed 328 tests, Documentation Validation passed 23 validator tests, and the isolated PostgreSQL 18.7 / Python 3.15 PoC passed 88 tests. These results confirm the implemented development foundation and isolated PoC only; they do not qualify production persistence or authorize source processing, LLM egress, publication, or delivery.

These exact-main results apply to the inspected `main` commit. The PostgreSQL run remains an isolated correctness PoC, not production qualification or authorization.

The earlier 77-method development-branch snapshot `4d70696fa08981bf100d71f15a0a100c8dde5137` remains historical evidence. It is superseded as the latest verification baseline by exact-main repository snapshot `66582dc953e54a69377b20d12313b589b9d7f196`, whose PostgreSQL 18.7 / Python 3.15 disposable PoC passed 88 tests in 15.272 seconds (run `49107809666`). The PoC remains isolated experimental evidence, not production qualification.

The content-rights and retained-content lifecycle PoC includes database-trigger regression methods for missing, expired, future-dated, or policy-invalid storage authorization and rights-policy-change deletion scheduling, plus PostgreSQL database-clock lease timing. The latest exact-main 88-test result on repository snapshot `66582dc953e54a69377b20d12313b589b9d7f196` verifies the current disposable PoC suite. It remains PoC-only and does not qualify production persistence, rights authorization, or external object deletion.

- Python package metadata and supported runtime range (Python 3.15 only; `>=3.15,<3.16`).
- Pure lifecycle policies for ProcessingRun, ProcessingStep, EventMatchCase, EventMatchCandidate, publication/delivery external operations, and ReviewRecord actions.
- An executable ArticleRevisionService with technology-neutral ArticleRepository and ArticleRevisionRepository ports. It coordinates authorization, fail-closed rights checks, command idempotency, immutable revision append/reuse, and Article projection updates through one injected UnitOfWork. PoC-only PostgreSQL Article, ArticleRevision, idempotency, UnitOfWork, authorization, and content-rights adapters now exercise the actual service in isolated integration tests; the new content-rights adapter is exercised by exact-commit PostgreSQL integration tests on branch `poc/postgres-content-rights-verifier`.
- A CLI that reports package version and disabled capability boundaries, using validated settings and safe logging initialization.
- Unit tests for transition guards, aggregation, successor-decision linearity, review projection, external-outcome reconciliation, validated configuration, safe errors/logging, and domain dependency boundaries.
- Application CI for Python 3.15 only, running locked dependency checks, Ruff, mypy, and pytest; audited exact-main snapshot `e02e2971d8bf1e735f22e335d768b38749d96537` passed 332 tests (run `49109231286`).
- Existing documentation CI and registry validation remain separate and are preserved.

The lifecycle rules are now specified in GENI-FOUNDATION-017 and cross-referenced by Documents 03 and 15. This closes the prior logical state-machine specification gap; it does not implement durable state persistence, attempt storage, or transaction enforcement.

The project package-management choice is now uv 0.13.9, pinned by `[tool.uv].required-version` in `pyproject.toml`; the setuptools build backend is pinned to 84.2.1. A committed `uv.lock` records the complete resolved development dependency graph with artifact hashes for the Python 3.15 target. Application CI verifies lock freshness with `uv lock --check`, installs with `uv sync --locked --extra dev`, and runs Ruff, mypy, and pytest without re-resolving dependencies. The lock was generated and its locked installation and quality checks were verified on CPython 3.15.2 using uv 0.13.9. This closes the current dependency-resolution reproducibility gap for the declared Python project environment. It does not establish artifact provenance for every upstream package, guarantee offline builds, or approve any database, LLM provider, source, or deployment architecture.

The following remain absent or incomplete:

- PostgreSQL is the Project Owner-selected target relational engine. The latest exact-main isolated PoC run is on repository snapshot `66582dc953e54a69377b20d12313b589b9d7f196`: PostgreSQL 18.7 / Python 3.15 run `49107809666` passed 88 tests in 15.272 seconds. It includes ArticleRevisionService integration through PoC-only Article, revision, idempotency, authorization, ContentRightsVerifier, retained-content lifecycle, shared-object lifecycle guards, and database-clock lease fencing. This evidence does not establish production adapters, legal sufficiency, or production authorization. The PoC remains partial and non-production. Production KMS/HSM integration, key custody/rotation, object-store deletion worker, production shared-object reference-count enforcement, derived-artifact invalidation, off-site/immutable protection, restore authorization, full cluster/tablespace/configuration/secret recovery, approved workload values, performance thresholds, formal security review, and production qualification remain outstanding. GENI-ADR-005 and GENI-ADR-016 are Accepted as architectural directions; production qualification remains open.
- PoC-only synchronous UnitOfWork, ArticleRepository, ArticleRevisionRepository, IdempotencyRepository, and PostgreSQLAuthorizationVerifier adapters now exist under `tools/postgres_poc`; they are exercised only in an isolated test schema. They are not production adapters or production migrations. The pure-domain metadata and retained-content rights-scope fingerprint contracts are now defined and tested; a production ContentRightsVerifier, production authoritative assessment/profile repositories, production metadata-retention policy binding, production lease/fencing persistence, and ProcessingStepAttempt adapter remain absent. The PoC verifier resolves exact assessment references and locks both assessment and source-rights profile rows in the same UnitOfWork; it is not production infrastructure.
- Document 15 v4.47 defines the first source/article-to-report DTO tranches, the versioned ArticleRevision metadata/retained-content rights-scope manifests, a gated Event Identity Operation application-contract tranche, and a gated shared-content-object/deletion-worker contract (typed prepare/apply/reconcile/finalize commands, repository ports, allocation validation, report-impact tracking, idempotency and recovery). GENI-DATA-003 v1.66 maps durable reconciliation work to typed ProcessingStep records and defines immutable StoredContentObject identity, ContentObjectReference, exact-version deletion work, and derived-artifact dependency edges, and GENI-ARCH-002 v1.60 aligns WorkflowOrchestrator ownership. These are proposed logical contracts only: GENI-ADR-011/014/016 are Accepted; ProcessingStep attempts/leases and Event Identity repositories have no qualified durable adapters; merge/split execution remains disabled. Document 08 v1.10 defines deny-by-default role boundaries and a minimum operation-permission catalogue; final role-to-permission grants, policy administration, exact field bounds/canonicalization, and Project Owner approval remain incomplete.
- Validated environment/log-level configuration, safe error-envelope primitives, and allowlisted structured JSON logging now exist. Non-finite numeric metadata is omitted and strict JSON serialization is enforced; centralized exception mapping, metrics, tracing, alerting, and operational telemetry remain incomplete.
- Pure, fail-closed ArticleRevision rights-scope fingerprints now exist for metadata preservation and retained-content persistence, and the existing policy gate evaluates exact PERSISTENT_STORAGE assessments against both policy version and rights-profile reference. Production authoritative rights-evidence verification, production metadata-preservation policy binding, assessment freshness, limited-retention enforcement, temporary-content lifecycle, durable persistence, revocation propagation, deletion, and operation-specific external-processing enforcement remain unimplemented. The isolated PoC verifier now covers exact scope, active profile/version matching, metadata-preservation policy, persistent-storage assessment, expiry, and transaction-bound revocation serialization for the ArticleRevision write path only.
- No source acquisition, production rights adapter, LLM execution adapter, completed economic-analysis workflow, production report workflow/persistence, publication client, or delivery client. The deterministic composer under `tests/unit/fixture_report_slice.py` remains synthetic test support; its structured content manifest and provenance links do not infer, persist, or publish.
- No production application integration or complete end-to-end vertical-slice tests. The isolated PostgreSQL PoC does contain ArticleRevisionService integration, concurrency, rollback, idempotency, and authorization-lock tests; these are experimental evidence only and do not qualify production adapters or crash recovery.
- All 20 ADRs are Accepted in the current registry snapshot; implementation and production qualification remain separate.

Therefore, the repository is ready for continued foundation and domain implementation. It is not yet ready to claim a complete first-slice implementation or to process production content.

## 3. What may proceed now

The following work can proceed without pretending that unresolved architecture has been approved:

1. Documentation maintenance, cross-document reconciliation, and automated documentation checks.
2. Review of ADR alternatives and recording of explicit decisions by the Project Owner.
3. Completion and review of remaining field-level DTO schemas, final role-to-permission assignments, persistence/transaction proofs, attempt/history records, and integration contracts. The initial deny-by-default authorization matrices and first-slice command crosswalk now exist in Documents 08 and 15, but they do not grant runtime permissions or complete the approval gate. The logical lifecycle tables for the implemented pure policies are already specified in GENI-FOUNDATION-017; their durable persistence and transactional enforcement remain outstanding.
4. Technology proof-of-concepts that are isolated, disposable, and clearly labelled as experiments; they must not become hidden production commitments.
5. Fixture design and human-reviewed evaluation-dataset preparation, provided fixtures are synthetic or their use is authorized.
6. The existing Python 3.15-only package and CLI are a bounded development foundation recorded in GENI-FOUNDATION-017, not an approval of the production application stack. Additional application capabilities that depend on unresolved technology or architecture decisions may proceed only after the relevant ADR and specification gates are satisfied.

The following must remain disabled until their gates pass: production source collection, full-text retention, external LLM transmission of source content, automatic event creation/matching, material review actions, publication execution, delivery dispatch, and processing of personal data beyond an approved test context.

## 4. First-slice decision scope

Do not require all 20 ADRs to be accepted before any work begins. Accept or explicitly defer decisions according to the capabilities actually included in the first slice.

### 4.1 Foundational decisions

The following decisions affect the architecture or invariants of the first slice and must be resolved before dependent application code treats their recommendations as policy:

- **GENI-ADR-001 and 002:** event-centric architecture and the separation of article deduplication from event matching.
- **GENI-ADR-005:** production qualification and activation of the owner-selected PostgreSQL target, including exact version and migration strategy, after the workload/backup/concurrency proof-of-concept and all production qualification gates pass.
- **GENI-ADR-007:** deterministic workflow boundaries. GENI-ADR-006 is capability-dependent because the first slice makes no provider or LLM call.
- **GENI-ADR-008:** evidence provenance and uncertainty representation.
- **GENI-ADR-011:** event identity and matching lifecycle.

### 4.2 Capability-dependent decisions

These decisions are required before enabling the corresponding capability:

| Decision | Required before |
|---|---|
| GENI-ADR-003 | Finalizing editorial scope and economic-intelligence prioritization |
| GENI-ADR-004 | Enabling publication eligibility policy, creating an authoritative PublicationDecision, or any publication operation |
| GENI-ADR-006 | Enabling provider-backed LLM execution or external LLM transmission; not required for deterministic fixture analysis |
| GENI-ADR-009 | Selecting and operating near-real-time acquisition mechanisms |
| GENI-ADR-012 | Enabling semantic retrieval or embedding persistence |
| GENI-ADR-013 | Accessing, transmitting, retaining, deriving from, or republishing real source content under the relevant rights rules |
| GENI-ADR-014 | Enabling material human-review actions, corrections, or withdrawals |
| GENI-ADR-015 | Integrating market data or describing market observations as measured |
| GENI-ADR-016 | Enabling durable asynchronous execution, leases, fencing, idempotency, and recovery |
| GENI-ADR-017 | Enabling governed LLM budgets, usage accounting, and evaluation policy |
| GENI-ADR-018 | Enabling cross-language analytical processing, multilingual model-based classification/matching, or translation; source-language identification and preservation remain baseline metadata requirements |
| GENI-ADR-019 | Enabling the governed importance/relevance/impact assessment methodology |
| GENI-ADR-020 | Processing personal data or enabling provider/region-specific privacy authorization |

An ADR may be deferred only when its capability is excluded and the implementation boundary enforces that exclusion. A deferred ADR must not be treated as implicitly accepted.

## 5. Remaining implementation blockers

The logical lifecycle contracts for the first-slice state machines are now specified and implemented as pure policies in GENI-FOUNDATION-017. The blockers below concern the persistence, authorization, integration, and operational enforcement of those rules.

### 5.1 Field-level DTO and command schemas

Document 15 §10.11–10.13 provides field-level DTO tranches for the core article-to-report flow, source configuration/identity and command-to-permission crosswalk. Section 10.14 defines separate structured-output baselines for Importance, Economic Relevance and Economic Impact; §10.15 defines ReportContent and ReportGenerationProvenance; §10.16 adds the pairwise article-deduplication repository, authorization and DTO contracts. These are proposed logical baselines only. Document 03 v1.56 requires actor and immutable authorization references on both duplicate candidate and decision records, bound to their exact operation scope; v1.54 also makes the Source configuration aggregate version explicit. Neither change approves the proposed contracts or enables production persistence.
For every actual provider request, Document 15 v4.47 requires an LLMUsageRecord linked to the exact Analysis and/or ProcessingRun/ProcessingStep and carrying the applicable privacy-authorization decision, processing purpose, data category, region, transfer assessment, content-rights decision references, provider/model, prompt/schema versions, outcome and retry provenance. Document 08 v1.10 adds the independent `privacy.processing.authorize` permission bound to the exact purpose, operation, data category, payload/input fingerprint, provider/model and region. Privacy authorization must independently ALLOW that exact request, and source-content rights must separately cover the exact payload and use; missing, unknown, expired, revoked or mismatched references block egress.
Remaining work includes the explicit blockers in Document 15 §§10.10.1, 10.11.9, 10.12.5, 10.13.2, 10.14.5, 10.15.4 and 10.16.4: exact serialization/bounds/canonicalization, remaining query/report-family schemas, assessment vocabularies/scales/uncertainty calibration, template/input-manifest identity, duplicate-pair canonicalization and score/decision calibration, final grant assignments and policy-administration contracts. These documents remain Proposed and do not authorize execution.

### 5.2 Persistence and transaction implementation

The latest exact-main PostgreSQL PoC run is repository snapshot `66582dc953e54a69377b20d12313b589b9d7f196`, run `49107809666`: 88 tests passed in 15.272 seconds against PostgreSQL 18.7 in a disposable environment. These results remain partial PoC evidence, not production qualification or approval of a production backfill policy. Production key custody/rotation, off-site/immutable backup storage, external object-store deletion, shared-object reference counting, derived-artifact invalidation, retention enforcement, restore authorization, full cluster-global recovery, privacy-ledger reconciliation, monitoring, alerting, and operator procedures remain outstanding. Obtain an approved workload profile and predeclared thresholds before making capacity claims; retain raw results, failed runs, exact experimental versions/configuration, commit SHA, migration and backup/restore evidence. Correctness and operational-feasibility experiments may be recorded while numeric workload targets remain unset, but no capacity or final production-readiness claim is permitted. PostgreSQL is the Project Owner-selected target, but the protocol is a test plan, not a production authorization. GENI-ADR-005 is Accepted; all applicable PostgreSQL qualification gates must pass before production dependencies, production migrations, or production activation.

The 63-method run on `4c7d64dbaf89226065f6bde28c0f282503ecbfbf` and the 77-method run on `4d70696fa08981bf100d71f15a0a100c8dde5137` are retained as historical evidence only. Current `main` commit `c5deef08bd0e8cf68afe5fbcf2f425bcf3b6d947` passes the 84-test PostgreSQL 18.7 PoC, including the later content-rights and shared-object lifecycle changes. Neither the old nor current PoC qualifies production adapters, external object-store deletion, or production ArticleRepository/UnitOfWork. Policy/profile locks and transitions remain PoC evidence only; production qualification and production qualification under the accepted ADR-005 decision remain open.

#### 5.2.1 Next bounded integration tranche: ArticleRevisionService over PostgreSQL

The isolated qualification PoC for the existing `ArticleRevisionService` is implemented through PoC-only PostgreSQL adapters and disposable-schema migrations. It must not introduce production dependencies, production migrations, or an enabled source-ingestion capability. The service's synchronous application ports and the PoC's synchronous Psycopg integration tests are aligned; preserve one connection per UnitOfWork/thread and do not share a connection across concurrent tasks. The exact-main application and PoC verification is recorded by Application CI run `49107809696` and PostgreSQL PoC run `49107809666`; the adapters remain PoC-only and production qualification remains open.

The tranche was implemented in this order; the current PoC status follows:

1. **Transaction boundary — completed in the PoC:** a synchronous Psycopg UnitOfWork/factory now has single-use ACTIVE/COMMITTED/ROLLED_BACK states, thread ownership, and failure-safe cleanup. Regression tests cover rollback/close and commit/close failure ordering; service integration tests verify the multi-repository write set rolls back after injected failure.
2. **Revision and Article persistence — PoC adapters implemented:** PoC-only ArticleRepository and ArticleRevisionRepository adapters persist/reconstruct the full typed ArticleRevision payload and Article projection, enforce v2 source identity uniqueness, detect canonical-URL collisions without merging distinct identities, append revision numbers, and use aggregate-version compare-and-swap. Twelve ArticleRevisionService integration tests exercise new Article creation, existing Article append, stale versions, and concurrent identity collisions. Append-only and production concurrency qualification remain open.
3. **Transactional idempotency — PoC adapter implemented:** the PostgreSQL adapter performs claim, exact typed-result replay, key/fingerprint conflict detection, and completion in the same UnitOfWork as Article/revision writes. Integration tests verify exact replay, concurrent same-key requests create one effect, and a failure after completion rolls back all three record sets. Production qualification remains open.
4. **Authorization adapter and PoC-only content-rights verifier implemented; production qualification remains blocked:** the PoC PostgreSQL authorization verifier matches the exact grant reference, actor, action, resource, effective time, and expiry, and holds a `FOR SHARE` lock through the protected transaction. Integration tests verify fail-closed behavior for a missing grant and observe the revocation UPDATE waiting until commit. The pure-domain metadata and retained-content scope manifests are now defined and tested. A PoC-only content-rights adapter now resolves exact METADATA_ACCESS and PERSISTENT_STORAGE assessment references, binds policy/profile versions and metadata-preservation policy, and locks both assessment and source-rights profile rows through the protected UnitOfWork. New PostgreSQL tests cover exact-scope denial, metadata-preservation denial, separate retained-content permission, and concurrent assessment/profile revocation. These six tests passed in PostgreSQL PoC run `46820370137`; production adapters and operational/legal approval remain absent. Do not infer a permission from a fingerprint, article identity, or content hash alone.
5. **Service-level integration tests — partial PoC coverage:** twelve tests execute the actual ArticleRevisionService with PostgreSQL Article/revision/idempotency adapters, including new Article creation, existing Article append, stale-version rejection, changed-request idempotency conflict, exact replay, concurrent same-key replay, canonical URL collision, concurrent source-identity collision, available-content persistence, and rollback after idempotency completion. Two further tests exercise the real PostgreSQL authorization verifier, including grant-revocation serialization. The earlier baseline service tests retain their test double; six new tests exercise the concrete PoC verifier, including assessment/profile revocation serialization. Semantic revision reuse and non-semantic projection refresh remain covered.
6. **Evidence and isolation:** the PoC suite uses disposable schemas and synthetic fixtures. The exact-commit content-rights verifier run records commit `f286199fd8beb34c2fe9888493aa791773c73610`, Python 3.15.2, PostgreSQL 18.7, Psycopg 3.3.9, 12 PoC migrations, 69 passing methods (59 PostgreSQL integration and ten standalone tests), and artifact `15575517849` (archive SHA-256 `f7a0d8feb8d304512ef8c1fbdb6a87c78d1fd54ef6bcd49430c0293c17243eda`). The subsequent retained-content lifecycle run on `4d70696fa08981bf100d71f15a0a100c8dde5137` covers 14 PoC migrations and passes 77 methods (run `46822325423`, artifact `15575044723`, SHA-256 `a96504a85d02828a41f219388d64783299f52172d4c3a3a94a3704bca5857087`). Keep this evidence separate from production qualification.

The PoC now demonstrates that ArticleRevision append, Article projection update, and idempotency completion either commit together or roll back together when an injected failure occurs after idempotency completion. It also demonstrates same-key replay concurrency, source-identity uniqueness under a forced race, and grant revocation serialized after the protected commit. The exact-commit run `46820370137` now passes the concrete PoC-only verifier tests, including assessment/profile row-lock revocation ordering. Production adapters, full policy/profile lifecycle, and all failure points remain open. If the current schema cannot faithfully represent the domain payload or version-bound policy state, extend the PoC schema first rather than silently dropping fields.

This tranche does **not** authorize real-source collection, full-text persistence, production database adapters, or production activation. GENI-ADR-005/016 and the existing rights/security approval gates remain in force.

Production work remains:
- Production-qualified database adapters, production migrations, durable repository implementations, and UnitOfWork behind the existing application ports.
- Optimistic concurrency and unique constraints for idempotency and linear decision successors, including canonical DuplicateCandidate pairs and one linear DuplicateDecision chain per candidate.
- ProcessingStepAttempt, state-transition history, PublicationAttempt, and DeliveryAttempt persistence.
- Atomic write sets for decision pointer and ArticleEventLink reconciliation.
- EventIdentityOperation persistence, merge/split application commands, per-subject EventIdentityOperationAllocation records, type-specific validation of affected Article/Claim/Evidence/MarketObservation references, event-scoped overlap serialization, historical-identity resolution, downstream reconciliation through successor EventMatchDecision records, and durable discovery/assessment of affected immutable Report versions through EventIdentityOperationReportImpact and append-only EventIdentityOperationReportImpactHistory records, explicit impact-state transitions, and durable accountable remediation work-item references are not implemented. Documents 03 §7.5 and §7.5.1 define the logical allocation and report-impact records, but no executable persistence/workflow exists. These capabilities remain disabled pending the dedicated Document 15 contract, durable persistence/reconciliation, and failure-injection tests.
- Atomic EvidenceLocation, AnalysisInput/AnalysisEvidenceLink, and ReportEventLink/ReportEvidenceLink/ReportArticleLink/ReportAnalysisLink writes through the parent aggregate repositories; child link persistence must not commit independently.
- Atomic review action sequencing and projection updates.
- Production-qualified leases, fencing, idempotency records, and recovery.
- Backup/restore and crash-recovery tests.

### 5.3 Security, source rights, and privacy

Implement and test fail-closed authorization at each operation boundary using the proposed deny-by-default baseline in Document 08 §5 and the first-slice crosswalk in Document 15 §10.13. Final role grants, identity/session lifecycle, policy decision point, grant administration, separation-of-duties exceptions and break-glass controls remain open. GENI-ADR-013 must govern real source-content access/retention/transmission; GENI-ADR-020 and Document 14 govern personal-data processing and provider/region authorization. Unknown, expired, revoked, or mismatched authorization must deny the operation.

**Additional ArticleRevision authorization/rights race gate:** The application service now performs preflight authorization/rights checks and repeats both checks inside the active UnitOfWork before idempotency claim/replay or Article/ArticleRevision writes. The verifier ports receive the UnitOfWork explicitly; deterministic unit tests cover grant/rights revocation between preflight and transaction-bound validation, including denial of a replay after authority is revoked. The isolated PostgreSQL PoC now additionally locks exact assessment/profile rows through commit and verifies revocation ordering; production adapters and durable authoritative assessment repositories remain absent. Before any real source-derived record is persisted, adapters must bind the exact immutable authorization-decision identity/version and RightsAssessment identity/version, actor/service, action, resource, source, the appropriate metadata_scope_fingerprint or retained_content_scope_fingerprint, operation (METADATA_ACCESS or PERSISTENT_STORAGE), policy/profile version, and validity interval to the transaction. They must lock or otherwise serialize those authoritative versions through commit/rollback so a concurrent revocation, expiry or superseding assessment cannot permit a stale write. Integration race tests must exercise real PostgreSQL transactions for both new writes and identical replays, including metadata preservation and persistent-content scopes. Rights changes after a successful commit must trigger the GENI-ADR-013 dependency invalidation, restriction/deletion, and downstream reauthorization workflow; they must not rewrite immutable historical decisions. Until production database adapters, serialization guarantees, legal/source policy approval, and operational integration evidence are implemented and verified, ArticleRevision persistence of real source-derived content remains disabled.

### 5.4 LLM and analysis execution

Complete the bounded provider-independent execution contract, structured output validation, budgets, usage tracking, model/prompt/schema provenance, timeout classification, and retry behavior under ADRs 006, 007, and 017. Before any provider network egress, enforce the independent privacy-processing authorization and exact source-content-rights decision for the immutable payload/input fingerprint, purpose, operation, data category, provider/model and region; require an applicable transfer assessment and persist the resulting references in the LLMUsageRecord linked to the exact Analysis and/or ProcessingRun/ProcessingStep. Re-evaluate authorization for retries or any changed request context. Missing, unknown, expired, revoked, or mismatched authorization/rights references fail closed. Provider egress remains disabled until the applicable provider, privacy, rights, transfer, and operational authorization gates pass. Model output remains a proposal and cannot directly mutate authoritative state.

### 5.5 Review, publication, and delivery

Lifecycle mechanics are specified, but material review actions, publication policy, and external operations remain disabled until reviewer authorization, publication target contracts, distribution authorization, and rights/privacy gates are satisfied. External unknown outcomes must be reconciled before retry.

### 5.6 End-to-end verification

Build a synthetic/authorized-fixture vertical slice from Source and ArticleRevision through deduplication, event matching, evidence, analysis, and Report version. Verify exact provenance, idempotency, concurrency, rollback, recovery, and absence of unauthorized external effects. PublicationDecision and publication eligibility are explicitly outside this slice until dependent implementation, review, rights, authorization, and target contracts are complete and verified.

### 5.7 Review findings recorded on 2026-11-27

A full review of the published `main` snapshot at `8b486f3` produced the initial findings below. Their status is reconciled with the subsequent application and PostgreSQL PoC evidence: (1) rights-evaluation time is resolved at the application-contract level; a production Clock adapter and integration evidence remain open; (2) the isolated PoC migration runner correction is exercised by POC-24, but the runner remains experimental and is not an approved production migration tool; (3) the migration 004 schema-integrity corrections are exercised by POC-25 through POC-27, while the production legacy-revision backfill/non-null policy remains open; (4) the PostgreSQL PoC image and GitHub Actions are pinned, with routine supply-chain refresh retained as maintenance; (5) ArticleRevision identity and projection refresh are resolved at the application-service level, and the PoC now exercises concrete repository lookup, source-identity/canonical-URL races, same-fingerprint revision reuse, and non-semantic projection refresh; this is experimental adapter evidence only, and production adapter qualification remains open; and (6) the bounded Ruff/mypy scope is an intentional, documented validation-harness boundary, not an unresolved application-quality failure. PoC evidence does not remove production qualification gates.

1. **Rights-evaluation time:** Resolved in the reviewed application service: a validated Clock supplies one trusted evaluation instant for metadata and persistent-storage rights checks. The source-provided `observed_at` remains provenance only. A production Clock adapter and integration evidence remain open.
2. **PoC migration runner hardening:** Corrected in the isolated PoC runner. It acquires a schema-scoped transaction advisory lock before checking migration history and executes each SQL file whole. POC-24 now tests concurrent runners and PL/pgSQL bodies containing internal semicolons; it passed in the 33-test run `45983781671` on snapshot `4ce279e7786270475ae2618c484f2404c47b82a4`. This remains an experimental runner, not an approved production migration tool.
3. **PoC schema integrity corrections verified.** Migration 004 adds `articles.current_revision_id` with a composite FK that prevents cross-Article revision pointers, adds/backfills `decision_cases` before constraining `decision_records.case_id`, adds a CHECK for the exercised `OPEN`/`MATCH`/`NO_MATCH` outcome vocabulary, and removes the redundant `articles_source_identity_idx`. POC-25 through POC-27 passed in the 33-test run. Migration 005 also defers the ArticleRevision owner FK so the service's revision-before-Article-projection create order can commit atomically; POC-30 verifies that an orphan is rejected at commit. The pointer remains nullable for legacy rows; a production backfill/non-null policy is still open.
4. **Supply-chain pinning:** The PostgreSQL PoC service image is pinned to the linux/amd64 manifest digest `sha256:32f5fdbf4d27ebe0d4552313126a593400f40b21bff207e43617b2305838bce3` for `postgres:18.7`, and that image was successfully used by the 33-test run. GitHub Actions are pinned to commit SHAs; continue scheduled Dependabot/manual refresh and review.
5. **Revision identity and projection refresh:** Resolved at the application-service level. The semantic fingerprint continues to exclude `original_url`, `external_id` and `canonical_url`; those fields are treated as mutable source-routing attributes. An unchanged semantic fingerprint now triggers an optimistic-concurrency projection refresh without appending a new ArticleRevision. The source identity key is the tuple `(source_id, canonical_source_identifier, normalization_version)`. Concrete repository lookup semantics and PostgreSQL race/integration tests remain open.
6. **Quality tooling scope — intentionally bounded.** Ruff covers the repository's Python files, while strict mypy is applied to the shipped application package. `scripts`, `tests`, and `tools/postgres_poc` are validation/development harnesses, not runtime product modules; they are not promoted into the strict application typing target. If any of these directories becomes shipped runtime code, strict typing and corresponding CI coverage become a pre-merge requirement. This is a documented scope decision, not an unresolved application-quality failure.

## 6. Cross-document consistency rules

The following rules apply across Documents 01–17 and all ADRs:

1. **Selected project tooling is distinct from unresolved architecture candidates.** Document 04 §4.1 records CPython 3.15, uv 0.13.9, setuptools 84.2.1, pytest, Ruff, and mypy as the bounded development toolchain. Pydantic, LiteLLM, SQLAlchemy, Alembic, exact PostgreSQL driver/version, source-acquisition mechanisms, and deployment choices remain candidates or pending decisions; they must not be treated as approved application architecture until their relevant ADR and evidence gates pass. A candidate may be pinned in an isolated PoC-only environment for reproducible testing without becoming a production selection. PostgreSQL itself is the owner-selected target, subject to its qualification and production-activation gate.
2. **Language-neutral contracts remain language-neutral until approval.** Document 15's `ID<T>`, `Version`, `Instant`, `Fingerprint`, and DTO notation must not be silently translated into a concrete representation before the runtime/serialization decision.
3. **Domain decisions remain distinct from workflow state.** Candidate evaluation, case resolution, review tasks, publication eligibility, external publication attempts, and delivery attempts are separate concepts.
4. **Unknown is not failure, zero, denial, or absence.** Unknown external outcomes require reconciliation; unknown rights/authorization context fails closed.
5. **No LLM output directly performs a material domain transition.** LLM results are validated inputs to deterministic application/domain policies.
6. **Rights and privacy are operation-specific.** Permission to fetch does not imply permission to retain, embed, send to an LLM, derive, publish, or deliver.
7. **Provenance is version-bound.** Reports and assessments must retain exact input revisions, evidence references, methodology/prompt/model versions where applicable, and uncertainty.
8. **No production capability is enabled by documentation alone.** Each capability requires accepted decisions, implementation, tests, and operational evidence.

## 7. Readiness gates and evidence

A first-slice implementation may start only when all applicable gates below have evidence recorded in the repository.

| Gate | Required evidence | Pass condition |
|---|---|---|
| R0 — Product and architecture baseline | Scope statement, accepted foundational ADRs, reconciled architecture/data/component documents | No unresolved contradiction affecting the selected slice; deferred capabilities are explicitly disabled |
| R1 — Technology baseline | Exact-main PostgreSQL 18.7 / Python 3.15 disposable PoC run `49107809666` on `66582dc953e54a69377b20d12313b589b9d7f196` passed 88 tests in 15.272 seconds; Application CI run `49107809696` passed 328 tests with lockfile verification, Ruff, and strict mypy; Documentation Validation run `49107809714` passed 23 validator tests and repository-wide checks. The PoC remains isolated experimental correctness/recovery evidence and does not qualify production adapters, toolchain, workload capacity, security operations, or production authorization. Machine-readable artifact `16673945326` has SHA-256 `0b94adb93f3b302ebf931030bd0d21f77596866f321a2cc4ff9c81e2202674a6`; PostgreSQL 18.7 linux/amd64 image digest remains pinned to `sha256:32f5fdbf4d27ebe0d4552313126a593400f40b21bff207e43617b2305838bce3`. Production credential/key management, retention enforcement, off-site/restore controls, restore authorization/credential lifecycle, full cluster/tablespace recovery, approved workload profile and thresholds, production qualification under the accepted ADR-005/016 decisions, production adapters, and production-toolchain selection remain open | All mandatory correctness, backup/security, recovery, and approved workload gates pass; reproducible evidence and operational feasibility are reviewed; production engine/tooling/configuration are explicitly recorded in the Accepted ADR. PoC-only candidates do not satisfy production selection by themselves |
| R2 — Contract baseline | Approved Document 15; complete DTO schemas and transition matrices for every enabled workflow | No enabled workflow depends on an unresolved state, field, authorization, or concurrency rule |
| R3 — Security, rights, and privacy | Threat-model controls, operation-specific rights decisions, privacy authorization boundaries, secret handling | Deny/unknown/expired/revoked/scope-mismatch cases fail closed; test-source permissions are documented |
| R4 — Executable foundation | Installable application package, pinned dependencies, validated configuration, safe errors, structured logging, CI, migrations | Clean setup succeeds; tests/lint/type checks run without paid production services |
| R5 — Domain and persistence verification | Contract tests, schema constraints, transaction tests, concurrency/idempotency/failure-injection tests | Required invariants are demonstrated, not merely documented |
| R6 — Vertical-slice verification | End-to-end fixture run and trace preserving provenance from ArticleRevision through duplicate/event decisions, Evidence, Analysis, and Report | Reproducible run; no unauthorized side effect; all enabled-slice quality gates and budgets enforced |
| R7 — Operational release | Backup/restore, recovery, observability, incident and rollback procedures, deployment security | Operational acceptance criteria in Documents 13 and 04 are demonstrated |

Passing an earlier gate does not imply that a later gate has passed. A gate may be passed for a limited capability while other capabilities remain disabled.

## 8. CI and repository automation

The repository now has three independent CI workflows:

- Documentation validation: .github/workflows/docs-validation.yml runs documentation validator unit tests and checks controlled document versions and ADR inventory.
- Application CI: .github/workflows/ci.yml installs the package and development tools on Python 3.15 only, then runs Ruff, mypy, and pytest. Ruff covers `src`, `tests`, `scripts` and `tools` with import-order checking enabled; mypy strict mode covers the application package only.
- PostgreSQL persistence PoC: .github/workflows/postgres-poc.yml runs the isolated PostgreSQL 18.7 migration, transaction, concurrency, rights, and lifecycle test suite against synthetic fixtures.

Passing application CI proves package quality checks and unit tests for the implemented foundation only. It does not prove database transactions, migrations, concurrency, provider contracts, source rights, LLM quality, or end-to-end product behavior. Those require separate integration and release evidence.

## 9. First-slice scope guard

The first executable vertical slice should remain deliberately narrow and fixture-driven until the relevant source and privacy decisions are accepted.

The slice should prove the core chain:

1. Persist an authorized test Source and Article/ArticleRevision.
2. Normalize and fingerprint the revision.
3. Evaluate duplicate candidates and record an explicit immutable decision.
4. Create/reuse an EventMatchCase and immutable candidate evaluations.
5. Record an explicit EventMatchDecision; apply ArticleEventLink only for the effective MATCH outcome.
6. Attach typed evidence with exact provenance and rights references.
7. Persist a versioned structured analysis with uncertainty.
8. Create an immutable Report version with provenance.
9. Stop at the immutable Report version and its provenance. Publication eligibility is outside this slice.

For `NEW_EVENT_CANDIDATE`, persist the proposal only; do not create an Event until the applicable policy, authorization, and implementation gates are satisfied. For `AMBIGUOUS` or `REVIEW_REQUIRED`, preserve the unresolved outcome and do not execute a material ReviewService action until its dependent contracts, reviewer authorization, and integration tests are complete. Analysis and Report in this slice use deterministic fixtures; no LLM or provider call is part of first-slice acceptance. Do not create or persist an authoritative `PublicationDecision`, evaluate publication eligibility, create a `PublicationRecord`/`PublicationAttempt`, or dispatch delivery; those capabilities remain disabled until all dependent review, rights, authorization, and target contracts are complete and verified. The `PublicationDecisionRepository` contract in Document 15 is dormant in this slice.

The first slice must not silently expand to production crawling, full-text retention, semantic search, market data, cross-language analytical processing, translation, provider-backed LLM execution, publication eligibility, audio/video, user personalization, external publication, or delivery. Source-language identification and preservation of the original-language representation are metadata/provenance requirements, not a claim of multilingual analytical coverage. Each excluded capability is separately gated.

## 10. Correction policy and limitations

This assessment is based on the published repository snapshot identified above. It does not claim that local uncommitted work, external legal advice, provider agreements, or unlinked operational evidence do not exist.

If new evidence changes readiness, update this document and the affected source-of-truth documents together. Do not change an ADR status merely to make a readiness table appear complete. An ADR becomes Accepted only through the approval process defined in Documents 05 and the ADR registry.

---

## 11. Related documents

- README.md — repository status and entry point.
- Document 01 — Product and System Architecture.
- Document 02 — Component Architecture and Interface Contracts.
- Document 03 — Data Model and Storage Design.
- Document 04 — Implementation Plan and Development Roadmap.
- Document 05 — Architecture Decision Records Governance.
- Document 07 — Documentation Registry.
- Document 08 — Security Architecture and Threat Model.
- Document 09 — API and Integration Contracts.
- Document 12 — Testing and Evaluation Strategy.
- Document 13 — Deployment, Operations, and Observability.
- Document 14 — Data Protection and Privacy Specification.
- Document 15 — First-Slice Implementation Contracts.
- Document 17 — Executable Foundation and Domain Lifecycle Contracts.
- GENI-ADR-001 through GENI-ADR-020, as applicable to the enabled capability.

---

**Document ID:** GENI-READY-016  
**Snapshot Version:** 6.08  
**Status:** Proposed — Readiness assessment; not an architectural approval  
**Last Updated:** 2026-12-27

**Revision Note (v5.14):** Records exact-main Python 3.15 verification on commit `2ac253d7f93a04d06ff9861d809d4cfdc6840070`: Application CI passed 303 tests with Ruff and mypy; Documentation Validation passed all 23 validator tests; PostgreSQL 18.7 / Psycopg 3.3.9 PoC passed 49 methods across 11 PoC migrations. Marks the synchronous PoC UnitOfWork tranche complete and explicitly distinguishes schema-level JSONB checks from missing application repositories and service-level PostgreSQL integration. The project remains not ready for production; rights-scope canonicalization, concrete adapters, accepted ADRs, and operational gates remain open.

**Revision Note (v5.15):** Records exact-main verification on commit `64693999aafd1815f8b9f248c2339e622a29e6cf`: Application CI passed 303 tests, Documentation Validation passed all 23 validator tests, and the PostgreSQL 18.7 / Psycopg 3.3.9 PoC passed 60 methods across 11 PoC migrations. Marks PoC-only Article, ArticleRevision, idempotency, and grant-authorization adapters plus service-level integration tests as implemented, while preserving the content-rights adapter, canonical rights-scope, production qualification, and formal ADR approval gates.

**Revision Note (v2.8):** Tightened R1 and persistence blockers to require completed GENI-ADR-005-POC-001 evidence and formal ADR-005 acceptance before selecting a production database. Aligned the first-slice scope guard with Document 04 v1.31: new-event proposals remain proposals, ambiguous/review-required outcomes remain unresolved without material review actions, and Analysis/Report are fixture-driven with no LLM or external side effects. No ADR approval is implied.

**Revision Note (v3.0):** Recorded successful Python 3.15 main-branch Application CI verification and the then-open dependency reproducibility gap.

**Revision Note (v3.1):** Records uv 0.13.9 as the selected package manager, setuptools 84.2.1 as the pinned build backend, the committed Python 3.15 `uv.lock`, and successful locked dependency installation and quality checks. This resolves the package-resolution gap only; database selection, persistence proofs, contracts, security, rights, and vertical-slice gates remain open.

**Revision Note (v3.3):** Makes provider-independent LLM execution capability-dependent rather than a prerequisite for the deterministic first slice; removes authoritative PublicationDecision creation from that slice until ADR-004 is accepted; separates source-language metadata preservation from multilingual analysis/translation gated by ADR-018; and records the corresponding disabled capabilities. No ADR is accepted by this documentation change.

**Revision Note (v3.4):** Aligns the persistence readiness gate with the Project Owner-selected PostgreSQL target. PostgreSQL qualification and formal ADR-005 acceptance remain mandatory before production activation.

**Revision Note (v3.5):** At that revision, the source-aware mixed content-retention direction from GENI-ADR-013 Alternative C had been selected, while the ArticleRevision metadata-only fingerprint and exact content-hash semantics were still open. Document 15 v4.0 and Document 03 v1.52 now resolve the fingerprint/hash contract; source-specific rights and production authorization remain gated. ADR-013 remains Proposed.

**Revision Note (v3.7):** Records the versioned ArticleRevision semantic fingerprint and separate retained-content hash contract defined in Document 15 v4.0 / Document 03 v1.52. Metadata-only/unavailable revisions persist no content reference/hash/normalization version; current-revision-only comparison preserves append-only history when content later returns to an earlier state. Source-specific rights, production persistence and PostgreSQL qualification remain gated; ADR-013 remains Proposed.

**Revision Note (v3.8):** Aligns the readiness baseline with the ArticleRevision author snapshot added to Documents 03 v1.50 and 15 v3.8. Source-specific metadata allowlists, production rights enforcement, retention deletion, repositories, and PostgreSQL qualification remain gated.

**Revision Note (v3.9):** Records the application-layer ArticleRevision command envelope, which composes the common CommandMetadata with the revision payload without duplicating expected-version or authorization metadata. This remains a command contract; ArticleRevisionService, rights enforcement, repositories, and persistence are not implemented.

**Revision Note (v4.0):** Records the immutable ArticleRevisionRecord persistence result and technology-neutral ArticleRevisionRepository port. The Article projection repository, application service, rights adjudication, and concrete persistence adapters remain unimplemented.

**Revision Note (v4.1):** Aligns the rights-status model with Document 03 v1.52: Article.rights_status is a display/monitoring summary only, while every restricted operation requires a current RightsAssessment for its exact operation and content scope.

**Revision Note (v4.2):** Adds the pure, fail-closed content-rights persistence gate for exact source/content scope and PERSISTENT_STORAGE operation. This is not legal validation or complete rights management: assessment evidence verification, freshness, retention deadlines, temporary-content lifecycle, persistence, revocation propagation, deletion, and external-provider enforcement remain gated.

**Revision Note (v4.3):** Records that LIMITED_RETENTION now requires an explicit positive maximum duration in the pure domain contract; expiry scheduling and deletion execution remain unimplemented.

**Revision Note (v4.4):** Corrects the persistence readiness statement to distinguish the Project Owner-selected PostgreSQL target from its still-pending production qualification, exact implementation choices, and formal ADR-005 acceptance. Refreshes the Python 3.15 CI evidence to the successful run for the current inspected `main` commit. No production authorization or ADR acceptance is implied.

**End of Document**

**Revision Note (v4.5):** Synchronizes current Document 15 references to v4.2 and preserves older version references only in historical revision notes. Aligns readiness evidence with the PostgreSQL target qualification gate.

**Revision Note (v4.6):** Refreshes the inspected `main` baseline and Python 3.15 CI evidence to commit `b869cf9cf77dd1305ea1ae71aedb900df8caaafc` and successful Application CI run 45939259661 (211 tests passed). This verifies the code-quality baseline only; it does not establish product or production readiness.


**Revision Note (v4.7):** Refreshes the inspected main-branch baseline to `b2e8ac5` and records the latest successful Python 3.15 Application CI run 45939388122 and Documentation validation run 45939388133. No ADR status, first-slice approval, or production authorization is changed.

**Revision Note (v4.8):** Resolves the ADR-005 PoC/production-tooling sequencing deadlock by permitting isolated, pinned PoC-only candidate stacks while retaining formal ADR acceptance and all production dependency/migration/activation gates. Numeric workload and capacity thresholds remain owner-approved inputs.

**Revision Note (v4.9):** Records the first successful PostgreSQL 18.7/Psycopg 3.3.9 PoC run (16 test methods) and distinguishes its partial correctness evidence from full qualification. Backup/restore, security/backup-control review, full process restart, approved workload profile, performance thresholds, and production approval remain open.

**Revision Note (v4.10):** Records the follow-up PoC run with all 18 test methods passing, including full-database logical backup/restore, a child-process restart/reconnect exercise, and least-privilege role smoke testing. Concurrent-write backup, backup encryption/retention/restore permissions, formal security review, workload approval, performance thresholds, and production acceptance remain open.

**Revision Note (v4.11):** Records the follow-up PoC run with all 18 tests passing after adding a concurrent-write backup window and a third migration. The full-database backup restored successfully to an isolated database. Backup protection/retention, restore authorization, formal security review, workload approval, performance thresholds, and production acceptance remain open.

**Revision Note (v4.12):** Records the successful 18-test run with private backup-file permissions and an experimental authenticated-encryption envelope, including wrong-key and tamper detection. Operations Document 13 v1.2 now specifies backup/restore requirements and the evidence boundary. Production key custody/rotation, retention, off-site/immutable storage, restore authorization, cluster-global recovery, workload/performance approval, and formal ADR-005 acceptance remain open.

**Revision Note (v4.13):** Records the successful 19-test PostgreSQL PoC run, adding restoration of user-defined cluster roles and role membership into a clean PostgreSQL 18.7 instance. The test retains the destination bootstrap administrator and excludes role passwords; full cluster/tablespace/configuration recovery, production key custody, retention, off-site protection, restore authorization, workload/performance approval, and formal ADR-005 acceptance remain open.

**Revision Note (v4.14):** Records the successful 20-test PostgreSQL PoC run, adding a dedicated `pg_read_all_data` backup identity that can dump and restore synthetic database contents while lacking write, superuser, CREATEDB, and CREATEROLE privileges. Production credential custody/rotation, retention enforcement, restore-identity separation, off-site/immutable protection, full cluster recovery, workload/performance approval, and formal ADR-005 acceptance remain open.

**Revision Note (v4.15):** Refines POC-20 to use separate backup and restore identities. The backup identity is read-only; the restore identity owns only the isolated target database and cannot write to the source database. Production credential provisioning/rotation/revocation, retention enforcement, restore authorization, off-site/immutable protection, full cluster/tablespace recovery, workload/performance approval, and formal ADR-005 acceptance remain open.

**Revision Note (v4.16):** Records the successful 21-test PostgreSQL PoC run, adding a fail-closed retention planner with explicit policy inputs, minimum verified-copy protection, legal holds, immutability windows, and deterministic candidate ordering. The planner performs no deletion or scheduling and uses fixture values only; production retention policy/enforcement, credential lifecycle, off-site protection, restore authorization, full cluster recovery, workload/performance approval, and formal ADR-005 acceptance remain open.

**Revision Note (v4.17):** Records the successful 24-test rerun, comprising 20 PostgreSQL integration methods and four independent retention-policy unit tests. The additional tests cover malformed/future-dated metadata, immutability expiry boundaries, and deterministic ordering. The planner remains non-destructive; owner-approved production retention and enforcement remain open.

**Revision Note (v4.18):** Records 25 passing test methods, including POC-22's transactional failed-migration rollback check. A failure after partial DDL leaves neither the schema object nor an applied-migration history entry. Production migration tooling and rollback/recovery procedures remain unapproved.


**Revision Note (v4.19):** Updated the readiness assessment against the 2026-11-27 main-branch snapshot and recorded the 26-test PostgreSQL PoC evidence while preserving the distinction between partial PoC results and production qualification.

**Revision Note (v4.20):** Reconciles the readiness blockers and R1 technology gate with the latest 26-test PostgreSQL PoC evidence (22 integration methods plus four standalone retention-policy tests), including POC-22 migration rollback and POC-23 migration reapplication idempotency. The evidence remains partial; production key/credential custody, retention enforcement, off-site protection, restore authorization, full cluster/tablespace recovery, approved workload and performance thresholds, formal ADR-005 acceptance, and production toolchain selection remain open.


**Revision Note (v4.21):** Updates active Document 15 references to v4.3 after specifying and implementing the ArticleRevisionService application orchestration contract. This does not close Gate R2: the Document 15 baseline remains Proposed pending formal approval, and production authorization, rights, idempotency, PostgreSQL adapters, and integration/recovery evidence remain required.


**Revision Note (v4.22):** Updates active Document 15 references to v4.4 after making metadata-rights verification an explicit ArticleRevisionService precondition. Metadata access/preservation and full-text persistent storage remain distinct checks; production rights adapters and approved source-specific rules remain gated.


**Revision Note (v4.23):** Updates active Document 15 references to v4.5 after requiring at least one applicable rights-assessment reference for every persisted ArticleRevision. Missing rights evidence now fails closed before transaction startup; production rights adapters and source-specific policy approval remain required.

**Revision Note (v4.24):** Records the 2026-11-27 full-repository review findings (§5.1), the widened Ruff scope, and the Document 15 v4.6 / Document 17 v2.4 alignment. The readiness verdict is unchanged.

**Revision Note (v4.25):** Records that all GitHub Actions in the three workflows are pinned to commit SHAs; the PostgreSQL service image digest pin remains open (§5.1 item 4).


**Revision Note (v4.26):** Refreshes the readiness review after resolving the two ArticleRevisionService findings: rights are checked against a trusted application Clock, and non-semantic source URL/external-ID changes refresh the current Article projection without creating a content revision. The production Clock/repository adapters, transaction race tests, PostgreSQL qualification, and all formal ADR gates remain open.


**Revision Note (v4.27):** Aligns the ArticleRevision application contract with Document 15 v4.7 and records the stable source identity tuple plus projection-refresh behavior. The inspected implementation baseline includes trusted-clock rights evaluation and synthetic tests; production adapters, PostgreSQL concurrency evidence, and formal ADR gates remain open.


**Revision Note (v4.28):** Refreshes the inspected source/test baseline after adding explicit coverage for invalid Clock values and shared rights-evaluation timestamps. CI status for the refreshed commit must be confirmed from the workflow run; no production readiness or ADR status is changed.


**Revision Note (v4.29):** Records the PostgreSQL PoC migration-runner correction: migration history is checked only after acquiring a schema-scoped transaction advisory lock, and SQL files are executed whole rather than split on semicolons. POC-24 covers concurrent runners and PL/pgSQL statement bodies; its execution evidence remains pending. The PoC remains isolated and does not qualify a production migration tool.


**Revision Note (v4.30):** Adds PostgreSQL PoC migration 004 for Article current-revision integrity, decision-case referential integrity/backfill, constrained decision outcomes, and removal of a duplicate source-identity index. Adds POC-25 through POC-27, updates migration coverage to 001–004, and pins the PostgreSQL 18.7 linux/amd64 service image by manifest digest. The 26-test historical run remains unchanged; the new migration and tests require fresh PostgreSQL workflow evidence. Production ADR-005 and all operational gates remain open.


**Revision Note (v4.31):** Refreshes the inspected baseline to the published main commit containing PostgreSQL migration 004, POC-25–27, and the immutable image pin. The Documentation Registry's self-inventory version row and snapshot baseline were also corrected after CI exposed stale registry self-metadata. The PostgreSQL workflow result remains the authority for the new PoC evidence.


**Revision Note (v4.32):** Records the successful 30-test PostgreSQL PoC run (26 PostgreSQL integration methods plus four standalone retention-policy unit tests), including POC-24 through POC-27 and migration 004, with PostgreSQL 18.7 / Psycopg 3.3.9 / Python 3.15.2 and the immutable linux/amd64 image digest. Captures the raw evidence artifact and explicitly retains the nullable legacy current-revision pointer as an open production data-backfill/non-null gate. This is stronger PoC correctness evidence, not production qualification or ADR-005 acceptance.


**Revision Note (v4.33):** Synchronizes the R1 technology gate with the latest successful 30-test PostgreSQL PoC evidence (26 PostgreSQL integration methods plus four standalone retention-policy tests), the four-migration schema, POC-24–27, immutable PostgreSQL image digest, and machine-readable artifact. The test run demonstrates PoC correctness only; production security/operations, workload approval, non-null legacy Article revision backfill, formal ADR-005 acceptance, and production toolchain selection remain gated.


**Revision Note (v4.34):** Clarifies that strict mypy is intentionally scoped to the shipped application package; repository scripts, tests, and the isolated PostgreSQL PoC remain development/validation tooling. Their promotion into runtime product code requires strict typing before merge. Refreshes the reviewed baseline to the successful 30-test PoC and green CI snapshot; no production authorization or ADR status changes.


**Revision Note (v4.35):** Refreshes both the persistence narrative and R1 gate to the latest successful 30-test PostgreSQL PoC execution on commit `8e4d9dd7f2118e385b08bc3c6e94c7a332cbcd68` (run `45955663899`, evidence artifact `15178467250`). Application CI and Documentation validation also passed on the same commit. Production ADR-005 acceptance, operational/security gates, approved workload thresholds, and the legacy current-revision non-null/backfill policy remain open.


**Revision Note (v4.36):** Aligns the §5.2 persistence narrative with the same latest successful 30-test PostgreSQL PoC run and raw evidence artifact already recorded in R1. The run is on commit `8e4d9dd7f2118e385b08bc3c6e94c7a332cbcd68`; production qualification remains separate.


**Revision Note (v4.37):** Refreshes the reviewed main-branch baseline to `fe0975033b81227c95c75d6564897a9beafe70fc` and synchronizes the current persistence narrative and R1 evidence to the successful 30-test PostgreSQL PoC run `45955820635` and artifact `15178617050`. POC-24 through POC-27 are recorded. The PoC remains partial; ADR-005 acceptance, production security/operations, approved workload thresholds, and the legacy current-revision backfill/non-null policy remain open.


**Revision Note (v4.38):** Refreshes the reviewed baseline to `c712d3cc314eb6bfccfb8e2e00a073681ce04aed` and records the successful 31-test PostgreSQL PoC run `45957594663` / artifact `15179457157`. POC-28 adds synthetic evidence that legacy Article revision backfill can be performed atomically. The production backfill policy, non-null enforcement, formal ADR-005 acceptance, and production qualification remain open.


**Revision Note (v4.39):** Reconciles readiness with the executable ArticleRevisionService and its Article/ArticleRevision repository ports, while keeping durable adapters and database-level concurrency/recovery qualification open. Refreshes the inspected baseline to `78c1c8d3635b5fd02e82d4c151245ca6942275e6`, records the latest successful 31-test PostgreSQL PoC run `45957897197` / artifact `15179627092`, and confirms Application CI `45957896978` plus Documentation validation `45957897026` passed. No ADR acceptance, production rights authorization, or PostgreSQL production qualification is implied.


**Revision Note (v4.40):** Records the ArticleRevisionService fixes for stale expected-version acceptance on semantic no-op updates and source-observation time being used as Article creation time. Explicit Article updates now fail with `STALE_VERSION` unless the caller's expected aggregate version matches, and new Article projections use the trusted application Clock for `created_at`. The updated Application CI run `45959116807` passes 247 tests, Ruff, and mypy; Documentation validation `45959116802` passes; PostgreSQL PoC `45959116833` passes 31 test methods with artifact `15180485680`. No ADR acceptance, production rights authorization, or PostgreSQL production qualification is implied.


**Revision Note (v4.41):** Records ArticleRevisionService hardening for expected aggregate versions, trusted Article creation timestamps, current-revision ownership, and immutable projection metadata. The latest Application CI run `45959463469` passes 248 tests, Ruff, and mypy; Documentation validation `45959463453` passes; PostgreSQL PoC `45959463464` passes 31 test methods with artifact `15180470998`. No ADR acceptance, production rights authorization, or PostgreSQL production qualification is implied.


**Revision Note (v4.42):** Aligns active references with the then-current Document 15 contract and Document 03 v1.53. Records the initial immutable SourceRecord and read-only SourceRepository port from Document 17 v2.9. This is a configuration-record/read-only retrieval foundation only: source discovery, collection, configuration mutation, concrete persistence, health/reliability/relationship assessment, SSRF/egress enforcement, and production rights authorization remain unimplemented and gated. The overall readiness verdict and ADR/production gates are unchanged.


**Revision Note (v4.43):** Refreshes the inspected main baseline to `5cb1c67d6bdcea911b10c62da4e1e6f17f18eaf2` after the SourceRecord URL-type validation correction. Document 15 and Document 17 v2.9 remain the active source-contract references; source collection and production authorization remain gated.


**Revision Note (v4.44):** Aligns the active Document 15 references after documenting and testing stricter structural URL input validation for SourceRecord. The change does not alter source acquisition, SSRF/egress, rights, persistence, ADR acceptance, or production-readiness gates.


**Revision Note (v4.45):** Refreshes the inspected `main` baseline to `1317bd65cd4d0ce098234e5d36fcebe27df28ca9` and synchronizes the readiness evidence with Application CI run `45961222822` (275 tests, Ruff and mypy successful), Documentation Validation run `45961222872`, and PostgreSQL 18.7 / Python 3.15 PoC run `45961222866` (31 tests; evidence artifact `15180438438`). All three workflows succeeded. The PoC remains isolated and partial; GENI-ADR-005 remains Proposed, production qualification and all applicable authorization/rights/security/operational gates remain open, and the overall readiness verdict is unchanged.


**Revision Note (v4.46):** Refreshes the inspected `main` baseline to `7e124789d02a95992c28fb559a625155bbf43a96` and synchronizes the latest verified evidence: Application CI run `45961720499` (275 tests, Ruff and mypy successful), Documentation Validation run `45961720518`, and PostgreSQL 18.7 / Python 3.15 PoC run `45961720585` (31 tests; artifact `15180963314`, archive SHA-256 `438cfa4d5a698a454de53e1cf87503e16f055ea14941aee9642642f084546ac3`). All three workflows succeeded. The PoC remains isolated and partial; GENI-ADR-005 remains Proposed, production qualification and all applicable authorization/rights/security/operational gates remain open, and the overall readiness verdict is unchanged.


**Revision Note (v4.47):** Refreshes the inspected `main` baseline to `428e6b6d3ea142175373246bba209476c50cd5c6` and synchronizes the latest verified evidence: Application CI run `45961988981` (275 tests, Ruff and mypy successful), Documentation Validation run `45961988971`, and PostgreSQL 18.7 / Python 3.15 PoC run `45961988925` (31 tests; artifact `15180889132`, archive SHA-256 `c306b10267d9bd46988c5bf8cf15b2af0ddcb7add4bf191ab8edfbb98f7d9fe0`). All three workflows succeeded. The PoC remains isolated and partial; GENI-ADR-005 remains Proposed, production qualification and all applicable authorization/rights/security/operational gates remain open, and the overall readiness verdict is unchanged.


**Revision Note (v4.48):** Refreshes the inspected `main` baseline to `a1f7398cad7aec5e9279fd6b96815c503739e73a` and records successful verification of POC-29 on source commit `a9dd0d9ab82a875fff19b05d0b26fafad82a607d`: Application CI run `45962990531` (275 tests, Ruff and mypy successful), Documentation Validation run `45962990536`, and PostgreSQL 18.7 / Python 3.15 PoC run `45962990616` (32 tests; artifact `15181591814`, archive SHA-256 `b900d487ed456dc0dc8297731b17f0eab4f4df9c8fa28e4f7767a23436425987`). All three workflows succeeded. The new test verifies atomic concurrent ArticleRevision append/current-pointer compare-and-swap. The PoC remains isolated and partial; GENI-ADR-005 remains Proposed, production qualification and all applicable authorization/rights/security/operational gates remain open, and the overall readiness verdict is unchanged.


**Revision Note (v4.49):** Refreshes the inspected `main` baseline to `aaeb4de0c9c498c6e172ee878d2ee70875027104` and synchronizes evidence with the successful 275-test Application CI run `45963235364`, Documentation Validation run `45963235243`, and PostgreSQL 18.7 / Python 3.15 PoC run `45963235373` (32 tests; artifact `15182595241`, archive SHA-256 `5eac19ecfcb8c73cd40af1b54187f0eea28001371fd0e9bb11198df0eaf553b5`) on source commit `5c9e34af98a97326c22ac756f306225493f91e29`. POC-29 verifies one-winner concurrent ArticleRevision append/current-pointer compare-and-swap with rollback of the losing insert. The PoC remains isolated and partial; GENI-ADR-005 remains Proposed and production qualification, security/operations, workload thresholds, and formal acceptance remain open.


**Revision Note (v4.50):** Corrects the full source commit SHA recorded in the historical v4.48 evidence note for the POC-29 test commit. No test result, architecture decision, readiness gate, or approval status changes.


**Revision Note (v4.51):** Synchronizes the document footer version with the controlled header version after the v4.50 historical SHA correction. No readiness verdict or evidence status changes.


**Revision Note (v4.52):** Refreshes the inspected baseline to `b154650c9cda341c71c7e25fe0e8c7825c6edb06` and synchronizes the PostgreSQL evidence references to the 32-test POC-29 run `45963235373` / artifact `15182595241`. The PoC remains partial; production qualification and formal ADR-005 acceptance remain open.


**Revision Note (v4.53):** Corrects the paragraph boundary after the PostgreSQL qualification gate and completes the R1 evidence coverage through POC-29. No readiness verdict or approval status changes.

**Revision Note (v4.54):** Aligns the controlled footer version with the v4.54 header. No readiness verdict, test result, or approval status changes.

**Revision Note (v4.55):** Reconciles the 2026-11-27 review-finding summary with the recorded POC-24 through POC-29 evidence, distinguishes experimental PoC completion from production qualification, and corrects the duplicate subsection number. No ADR approval or production authorization is implied.


**Revision Note (v4.56):** Updates the active Document 03 cross-reference from v1.53 to v1.54 and records the Source configuration aggregate-version addition without implying approval of the proposed data model or production persistence. No readiness verdict or production authorization changes.

**Revision Note (v4.57):** Clarifies the implementation baseline and records the GitHub comparison showing documentation-only changes after the 275-test Application CI commit. The existing application test evidence remains applicable to current code; fresh documentation validation remains pending. No readiness verdict or production authorization changes.

**Revision Note (v4.58):** Records the shared ArticleRevision URL-validation hardening and regression tests, and corrects the CI evidence boundary: the 275-test result belongs to commit `5c9e34a` and does not verify the later code/test changes. Current-main Application CI and Documentation Validation results remain unverified. No readiness verdict or production authorization changes.

**Revision Note (v4.59):** Advances the reviewed code/test snapshot to `6afdfe7a876b93f0f31cc7cc5f14eaf12b5feedb` after extending URL validation to Unicode whitespace and control/format characters and adding regression cases. Current-main Application CI and Documentation Validation remain pending; no production authorization changes.

**Revision Note (v4.60):** Advances the inspected code/test snapshot to `bb7681854d197ccf5e916362b6b1b5cbd3a763eb` after a non-functional standard-library import-order cleanup in the shared URL validator. Current-main Application CI and Documentation Validation remain pending.

**Revision Note (v4.61):** Advances the reviewed code/test snapshot to `d511108cfdb48873ec8fe98e0fa403fba86db259` after correcting the new regression fixtures to contain actual Unicode whitespace, format-control, and newline characters rather than escaped backslash sequences. Current-main Application CI and Documentation Validation remain pending.

**Revision Note (v4.62):** Advances the reviewed code/test snapshot to `c75f6e7ed81e60c7330e739181a252723c098b59` after normalizing the regression fixtures to test a single literal backslash. Current-main Application CI and Documentation Validation remain pending.

**Revision Note (v4.63):** Clarifies that the current-main CI workflows are configured for push events, but their run results were not available for verification in this review. The 275-test result remains tied only to commit `5c9e34a`; no current-code CI success is claimed.

**Revision Note (v4.64):** Aligns the duplicated document-control version metadata and records verified current-main results: Application CI and the PostgreSQL 18.7 / Python 3.15 correctness PoC succeeded on commit `1dadc81137a54cbf80b923b1a2af8b72e7dc605a`; documentation validation exposed this metadata mismatch. No readiness verdict or production authorization changes.

**Revision Note (v4.65):** Refreshes the reviewed baseline to `20050089eb3b20f12478f4cd6fa8eadb193d59e6` and records verified current-main results: Application CI run `45980103489` passed 295 tests plus Ruff and mypy; Documentation Validation run `45980103595` passed 23 validator tests and repository-wide checks; PostgreSQL 18.7 / Python 3.15 PoC run `45980103424` passed 32 test methods (28 PostgreSQL integration methods and four standalone retention-policy unit tests; artifact `15187974876`). The PoC remains isolated and partial. GENI-ADR-005 remains Proposed; no production qualification, capability enablement, or authorization is implied.

**Revision Note (v4.66):** Synchronizes active references with the then-current Document 15 version (4.10) and records the authorization-resource delimiter-collision hardening in ArticleRevisionService. Source-scoped authorization references now use a versioned fixed-order JSON tuple, with a regression test proving distinct identity tuples cannot collide. No readiness verdict, ADR approval, source-collection authorization, or production capability is implied.

**Revision Note (v4.67):** Refreshes the verified baseline to `999617c06fc9c8047c6eb588adb5438e62b9af17` after the source-identity authorization reference hardening. Application CI run `45981687648` passed 296 tests with Ruff and mypy; Documentation Validation run `45981687770` passed 23 validator tests and repository-wide checks; PostgreSQL 18.7 / Python 3.15 PoC run `45981687620` passed 32 test methods (artifact `15189951455`). The PostgreSQL result remains partial experimental evidence. GENI-ADR-005 remains Proposed and no production capability is authorized.

**Revision Note (v4.68):** Refreshes the inspected baseline to current `main` commit `1a02755f8356aa2263246c9c08ab13bfdd41bc70` and records the successful exact-commit reruns: Application CI `45981896909` (296 tests, Ruff and mypy), Documentation Validation `45981897073` (23 validator tests and repository-wide checks), and PostgreSQL 18.7 / Python 3.15 PoC `45981896934` (32 methods; artifact `15189922078`). The PoC remains partial correctness evidence; PostgreSQL production qualification, formal ADR-005 acceptance, and all production activation gates remain open.


**Revision Note (v4.69):** Records the structured-logging hardening that omits NaN and positive/negative infinity from allowlisted numeric metadata and enforces strict JSON serialization, with regression coverage. Application test coverage increases by one test; durable adapters, centralized telemetry, and production readiness remain unchanged.

**Revision Note (v4.70):** Refreshes the verified source-code baseline to `7714cb393a0340cd4b117e9edcc3d8ba70d9a1a7`; Application CI run `45982963407` passed 297 tests with Ruff and mypy, Documentation Validation run `45982963443` passed all 23 validator tests and repository-wide checks, and PostgreSQL 18.7 / Python 3.15 PoC run `45982963505` passed all 32 methods (artifact `15189763965`). PostgreSQL qualification, formal ADR-005 acceptance, and production activation gates remain open.

**Revision Note (v4.71):** Records PoC-30 and migration 005 for the deferred ArticleRevision-owner FK required by the current service write order. The exact snapshot `4ce279e7786270475ae2618c484f2404c47b82a4` passed 297 Application CI tests, all 23 documentation validator tests, and 33 PostgreSQL PoC methods (29 PostgreSQL integration plus four retention-policy tests; run `45983781671`, artifact `15190297773`). The deferred-FK design remains a PoC candidate only; production migration strategy and formal ADR-005 acceptance remain open.




**Revision Note (v4.72):** Synchronizes active Document 15 references with v4.11 after adding the PostgreSQL deferred ArticleRevision-owner FK requirement and POC-30 evidence. Historical v4.66 wording is preserved as a then-current version reference. The readiness verdict and production gates are unchanged.


**Revision Note (v4.73):** Refreshes the verified source-code baseline to commit `4cd09ad5203552d0b2df851ad0aa76f892779c20`. Application CI run `45984540841` passed all 297 tests; Documentation Validation run `45984540777` passed all 23 validator tests; PostgreSQL PoC run `45984540878` passed all 33 methods (artifact `15191416174`). No new capability or qualification scope is inferred.

**Revision Note (v4.74):** Records the latest fully verified published `main` snapshot `4b9e96f7f8c2ca2dc7c69c2b2ac3d415f2fb5576`, seven documentation-only commits after the executable source baseline. Snapshot reruns passed: Application CI `45988710895` (297 tests, lock verification, Ruff and mypy), Documentation Validation `45988710521` (23 validator tests and repository-wide checks), and PostgreSQL 18.7 / Python 3.15 PoC `45988710518` (33 methods; artifact `15193455731`). No executable capability, ADR acceptance, production qualification, or production activation is inferred.

**Revision Note (v4.75):** Records the expanded PostgreSQL PoC on source snapshot `962ab7ed99f1653e027deb731ee48d7e74a98a8a`: Application CI `45990509042` passed 297 tests with lock verification, Ruff and mypy; Documentation Validation `45990509064` passed 23 validator tests and repository-wide checks; PostgreSQL PoC `45990509038` passed 34 methods (30 PostgreSQL integration plus four retention-policy unit tests; artifact `15193098149`). POC-31 verifies concurrent same-key idempotency claim/replay with one domain effect; migration 006 is PoC-only. The overall readiness verdict remains FOUNDATION IMPLEMENTED; NOT READY for the complete first vertical slice or production operation. ADR-005 remains Proposed; production qualification, workload thresholds, security/operations, and formal acceptance remain open.

**Revision Note (v4.76):** Records POC-32 interrupted idempotency-claim rollback and POC-33 expired-lease takeover/fencing on source snapshot `d4867a29f75a1d504e13dad67b292cd16d1724c3`. Application CI `45991426456` passed 297 tests with lock verification, Ruff and mypy; Documentation Validation `45991426547` passed 23 validator tests and repository-wide checks; PostgreSQL PoC `45991426435` passed 36 methods (32 PostgreSQL integration plus four retention-policy unit tests; artifact `15193857191`). The readiness verdict remains FOUNDATION IMPLEMENTED; NOT READY for the complete first vertical slice or production operation. ADR-005/016 remain Proposed; production qualification, workload thresholds, security/operations, and formal acceptance remain open.

**Revision Note (v4.77):** Records POC-34 external outcome reconciliation on source snapshot `4aa5fd0d0b6bfcd3b4f239ed2fbad0f323cfa9f6`. Application CI `45992353319` passed 297 tests with lock verification, Ruff and mypy; Documentation Validation `45992353302` passed 23 validator tests and repository-wide checks; PostgreSQL PoC `45992353372` passed 37 methods (33 PostgreSQL integration plus four retention-policy unit tests; artifact `15194047538`). Unknown side-effect outcomes are now blocked from blind execution retries in the isolated PoC until reconciliation. The readiness verdict remains FOUNDATION IMPLEMENTED; NOT READY for the complete first vertical slice or production operation. ADR-005/016 remain Proposed; production qualification, workload thresholds, security/operations, and formal acceptance remain open.

**Revision Note (v4.78):** Records the strengthened POC-34 on source snapshot `dd7d69e2b97cbf89c3ab1eda656964283a3aca9e`: Application CI `45993074751` passed 297 tests with lock verification, Ruff and mypy; Documentation Validation `45993074538` passed 23 validator tests and repository-wide checks; PostgreSQL PoC `45993074511` passed 37 methods (33 PostgreSQL integration plus four retention-policy unit tests; artifact `15195155946`). The database now automatically transitions unknown external outcomes into reconciliation-required state and blocks blind retries until reconciliation. PoC-only migrations 007 and 008 implement this candidate behavior. The readiness verdict remains FOUNDATION IMPLEMENTED; NOT READY for the complete first vertical slice or production operation. ADR-005/016 remain Proposed; production qualification, workload thresholds, security/operations, and formal acceptance remain open.


**Revision Note (v4.79):** Corrects §5.2, which still described the superseded 33-method PostgreSQL PoC as the latest result. It now reconciles POC-29 through POC-34 and the 37-method result with the exact source snapshot, workflow run, and evidence artifact already recorded in §§2 and R1. No new test result, ADR acceptance, production qualification, or capability authorization is claimed.


**Revision Note (v4.80):** Adds an explicit concurrency gate for ArticleRevision content-rights verification: pre-transaction checks and replay revalidation alone do not prevent a concurrent rights revocation/expiry before commit. Requires immutable assessment-version binding, a proven serialization/locking protocol, deterministic write/replay race tests, and downstream invalidation handling. No implementation, ADR acceptance, source-content authorization, or production readiness is claimed.


**Revision Note (v4.81):** Extends the ArticleRevision check-to-commit concurrency gate to both application authorization and source-content rights, including immutable decision/version binding and deterministic write/replay race tests. No implementation, ADR acceptance, source-content authorization, or production readiness is claimed.


**Revision Note (v4.82):** Records the application-level implementation of transaction-bound authorization and rights revalidation, plus deterministic in-memory race tests for revocation before write and replay. Explicitly distinguishes this orchestration evidence from the still-missing PostgreSQL-backed locking/serialization adapters and integration race tests. No production authorization, ADR acceptance or readiness upgrade is implied.


**Revision Note (v4.83):** Refreshes the inspected baseline to exact `main` commit `e81a3012385d7dbb2bb2913d10629e66409a382f` and records successful exact-commit verification: Application CI run `45996786853` (302 tests, Ruff and mypy), Documentation Validation run `45996786754` (23 validator tests and repository-wide checks), and PostgreSQL 18.7 / Python 3.15 PoC run `45996786778` (37 methods: 33 PostgreSQL integration and four retention-policy unit tests). Clarifies that application-level transaction-bound authorization/rights revalidation is not database-level serialization or production adapter evidence. The readiness verdict and ADR/production gates remain unchanged.


**Revision Note (v4.84):** Records the exact-commit 41-method PostgreSQL 18.7 / Python 3.15 PoC run `45999022538` on `87db2fc5f22ac9530e47c12febc4eb4793e9b772` (37 PostgreSQL integration methods plus four retention-policy unit tests; artifact `15196813815`). Adds POC-35–38 evidence for authorization and content-rights revocation ordering using isolated `FOR SHARE` row-lock experiments and PoC-only migration 009. The result supports a candidate locking pattern only; production adapters, complete policy/profile version locking, qualification, and formal ADR-005/016 acceptance remain open.


**Revision Note (v4.85):** Synchronizes the readiness evidence narrative with GENI-ADR-005-POC-001 v1.35, which reconciles the current results register with PoC-only migration 009 and the nine-migration clean-install/upgrade/backup-restore checks. The 41-method run and POC-35–38 transaction-bound revocation experiments are unchanged. No production migration tool, adapter, ADR acceptance, or production qualification is implied.


**Revision Note (v4.86):** Records the ArticleRevisionService repository-port correction: Article projection identity reads and current-ArticleRevision resolution now receive the active UnitOfWork explicitly, and regression coverage asserts that the exact transaction is shared. This closes a transaction-boundary ambiguity at the application-port level only. PostgreSQL adapters, authorization/rights persistence, race integration tests, formal ADR approvals, and production qualification remain open.


**Revision Note (v4.87):** Refreshes the exact-commit readiness baseline and records successful verification for the UnitOfWork-bound Article/current-revision repository reads: 302 Application CI tests, 23 documentation validator tests, and 41 isolated PostgreSQL PoC methods. This remains application-port and PoC evidence only; concrete production adapters, full policy/profile locking, formal ADR acceptance, and production qualification remain open.


**Revision Note (v4.88):** Refreshes the exact inspected code baseline to `cb258297a4568e6eec2083a0803e36caf61198e1`. Exact-commit verification passed 302 Application CI tests, 23 documentation validator tests, and all 41 isolated PostgreSQL PoC methods. The additional regression assertion covers source-identity lookup inside the same active UnitOfWork. No production adapter or ADR approval is implied.


**Revision Note (v4.89):** Closes a remaining application-port inconsistency by requiring `find_current_by_revision_fingerprint` to receive the caller's active UnitOfWork, consistent with the transaction-bound current-revision read rule. The change updates the protocol, test fake, and Documents 15/17. It is not yet covered by a verified exact-commit Application CI run; durable adapters, database-level locking, and production qualification remain open.


**Revision Note (v4.90):** Synchronizes active readiness references with Document 03 v1.56, Document 15 v4.18, and Document 17 v3.4. The EventMatchCase initial state, decision-to-case projection, and transition graph are specified in Document 17 §6 and are now explicitly cross-referenced by Documents 03 and 15. This closes a documentation cross-reference inconsistency only; GENI-ADR-002/011 remain Proposed, and durable persistence, authorization, matching evaluation, and production activation remain gated.


**Revision Note (v4.91):** Synchronizes active references with Document 03 v1.56 and Document 15 v4.18. Records that EventIdentityOperation merge/split execution and identity resolution are not part of the current executable foundation and remain disabled pending dedicated application contracts, ADR-011 acceptance, durable concurrency/reconciliation, and failure-injection evidence. No new CI result or production authorization is implied.


**Revision Note (v4.92):** Clarifies the division between Document 02's architectural EventService ownership and the missing dedicated EventIdentityOperation command/repository contract and workflow implementation recorded in Document 15 v4.18. Merge/split execution remains disabled; no CI result or production authorization is implied.


**Revision Note (v4.93):** Records the missing per-subject allocation persistence discovered in the EventIdentityOperation audit. Aligns the readiness gate with Document 03 v1.57 and Document 15 v4.19; merge/split remains disabled and no new CI result or production authorization is implied.


**Revision Note (v4.94):** Adds affected-report discovery and per-report-version impact assessment to the EventIdentityOperation readiness blockers. Aligns with Documents 02 v1.55, 03 v1.58, and 15 v4.20. Merge/split remains disabled; no new CI result or production authorization is implied.


**Revision Note (v4.95):** Adds append-only report-impact lifecycle history, explicit resolution semantics, and durable remediation assignment to the EventIdentityOperation readiness blockers. Aligns with Documents 02 v1.56, 03 v1.59, and 15 v4.21. Merge/split remains disabled.


**Revision Note (v4.96):** Synchronizes readiness references with Documents 02 v1.57, 03 v1.60, and 15 v4.22 after correcting the structural placement of EventIdentityOperationReportImpactHistory. All implementation and ADR gates remain unchanged.

**Revision Note (v4.97):** Reconciles the readiness summary and PostgreSQL PoC description with the later exact-commit verification already recorded in the baseline header and R1 gate: source snapshot `cb258297a4568e6eec2083a0803e36caf61198e1`, 302 Application CI tests, 23 documentation validator tests, and 41 PostgreSQL PoC methods. No production qualification, ADR acceptance, or capability activation is implied.


**Revision Note (v4.98):** Reconciles the remaining PostgreSQL PoC narrative and detailed race-experiment paragraph with the latest verified source snapshot `cb258297a4568e6eec2083a0803e36caf61198e1` and run `46001262732` (41 methods). Earlier 37-method and 87db2fc evidence remains in historical revision notes only. No production qualification, ADR acceptance, or capability activation is implied.


**Revision Note (v4.99):** Records the new gated Event Identity Operation application-contract tranche in GENI-IMPL-015 v4.23 and clarifies that it closes a documentation contract gap only; durable work-item persistence, adapters, ADR acceptance, integration/failure-recovery tests, and capability activation remain outstanding. Reconciles the Application CI summary to the latest recorded exact source snapshot `cb258297a4568e6eec2083a0803e36caf61198e1` (302 tests); this is not verification of the subsequent documentation commits.


**Revision Note (v5.0):** Synchronizes the active provider-usage contract reference with GENI-IMPL-015 v4.24 and records the clarified Event Identity aggregate ownership boundaries: EventRepository owns current Event projections, EventHistoryRepository owns append-only EventHistory, and EventIdentityOperationRepository owns operation/allocation/effect state. This is a documentation contract clarification only; adapters, durable work-item persistence, ADR acceptance, and execution remain gated.


**Revision Note (v5.1):** Synchronizes the active GENI-IMPL-015 reference to v4.25 after the generic type-expression formatting correction in its Event Identity Operation contract tables. The contract remains Proposed and disabled; no runtime behavior or readiness gate changes.


**Revision Note (v5.2):** Synchronizes active references to GENI-IMPL-015 v4.26 after correcting malformed type-name formatting in the Event Identity Operation repository contracts. The gated application contract remains proposed and disabled; no implementation, test result, or readiness verdict changes.


**Revision Note (v5.3):** Synchronizes active GENI-IMPL-015 references to v4.27 after adding explicit apply, reconcile, and finalize command envelopes and documenting durable reconciliation-work persistence as a blocker. The readiness verdict and implementation gates are unchanged.


**Revision Note (v5.4):** Synchronizes active references to GENI-IMPL-015 v4.28 after removing a duplicated typed-result/query list in the gated Event Identity contract. No contract semantics, readiness verdict, or implementation gate changes.


**Revision Note (v5.5):** Synchronizes readiness with GENI-DATA-003 v1.61, GENI-ARCH-002 v1.59, and GENI-IMPL-015 v4.29 after defining typed durable Event Identity reconciliation work over ProcessingStep. The work-item model is now specified, but its repositories/adapters, attempts, leases, and end-to-end recovery evidence remain absent; the readiness verdict is unchanged.


**Revision Note (v5.6):** Synchronizes active GENI-IMPL-015 references to v4.30 after adding ProcessingStepRepository lease acquisition/renewal/release contracts with fencing and trusted-time requirements. Durable adapters and production qualification remain outstanding; the readiness verdict is unchanged.


**Revision Note (v5.7):** Synchronizes the active readiness reference with GENI-DATA-003 v1.62 after clarifying ProcessingStep identity uniqueness for multiple Event Identity reconciliation targets and adding ProcessingStepAttempt attempt-number/idempotency uniqueness. The readiness verdict and implementation gates are unchanged.


**Revision Note (v5.8):** Synchronizes readiness with GENI-IMPL-015 v4.31 after strengthening Event Identity finalization criteria for case and analysis reconciliation and requiring GENI-ADR-014 for accountable human-review handoff. The readiness verdict and implementation gates remain unchanged.

**Revision Note (v5.9):** Synchronizes the readiness assessment with GENI-IMPL-015 v4.32, GENI-DATA-003 v1.63, GENI-ARCH-002 v1.60 and GENI-SEC-008 v1.10. Records the atomic typed ProcessingStep handoff and gated Event Identity operation permissions; the existing not-ready verdict and all ADR/persistence/security activation gates remain unchanged.

**Revision Note (v5.10):** Synchronizes readiness with GENI-IMPL-015 v4.33, which now defines the Event Identity operation's linked IdempotencyRecord lifecycle and guards against false FAILED/COMPLETED outcomes. Durable idempotency and ProcessingStep adapters, atomicity tests and all ADR approvals remain outstanding; the not-ready verdict is unchanged.

**Revision Note (v5.11):** Synchronizes readiness with GENI-IMPL-015 v4.35, which establishes IdempotencyRecordRepository as the single canonical owner of Event Identity idempotency claims and removes duplicate claim ownership from EventIdentityOperationRepository. Durable adapters and transactional qualification remain open; readiness is unchanged.


**Revision Note (v5.12):** Synchronizes the PostgreSQL evidence reference with GENI-ADR-005-POC-001 v1.36 and GENI-ADR-005 v4.1. The exact-main 41-method rerun remains tied to source snapshot `cb258297a4568e6eec2083a0803e36caf61198e1` (run `46001262732`, artifact `15198735753`); readiness remains Not Ready for production because workload, security/operations, production adapters, and formal ADR acceptance gates remain open.

**Revision Note (v5.13):** Defines the next bounded PostgreSQL PoC tranche for integration of the actual ArticleRevisionService through concrete PoC-only UnitOfWork, Article/revision, idempotency, authorization and rights adapters. Adds service-level atomicity, concurrency, rollback and revocation-race acceptance criteria. This is an implementation sequence, not evidence that adapters exist, an ADR approval, production qualification, or permission to process real source content.

**Revision Note (v5.14):** Records exact-main Python 3.15 verification on commit `2ac253d7f93a04d06ff9861d809d4cfdc6840070`: Application CI passed 303 tests with Ruff and mypy; Documentation Validation passed all 23 validator tests; PostgreSQL 18.7 / Psycopg 3.3.9 PoC passed 49 methods across 11 PoC migrations. Marks the synchronous PoC UnitOfWork tranche complete and explicitly distinguishes schema-level JSONB checks from missing application repositories and service-level PostgreSQL integration. The project remains not ready for production; rights-scope canonicalization, concrete adapters, accepted ADRs, and operational gates remain open.

**Revision Note (v5.16):** Reconciles the readiness assessment with the current `main` tip `cb38588738ae456382079f891be3dbc3f05d1d82`. The latest executable changes after the last fully verified baseline `64693999aafd1815f8b9f248c2339e622a29e6cf` strengthen the PoC test for canonical-URL advisory-lock contention (including observation of PostgreSQL's actual lock wait). No exact-commit Application CI, Documentation Validation, or PostgreSQL PoC run is recorded for the current tip; the prior 303/23/60 evidence remains attributable only to its exact earlier commit. This update also distinguishes the existing PoC ArticleRevisionService integration/concurrency/rollback tests from missing production integration and complete end-to-end vertical-slice evidence. The PostgreSQL ContentRightsVerifier remains unimplemented: the service-level rights checks use injected test verifiers, and no database-backed adapter currently proves exact source/content-scope assessment matching, metadata-retention policy binding, immutable policy/profile version locking, expiry/revocation serialization through commit, or rights-change propagation. The canonical scope fingerprint and metadata-retention contract remain explicit blockers; no real source-content persistence or production authorization is enabled. The overall readiness verdict is unchanged.


**Revision Note (v5.17):** Aligns readiness references with GENI-IMPL-015 v4.35 and GENI-FOUNDATION-017 v3.5. Records that every ArticleRevision state now requires immutable rights-assessment provenance and that Document 15 explicitly blocks a concrete ContentRightsVerifier until separate, versioned metadata-scope and retained-content-scope manifests and assessment-coverage rules are specified. The semantic revision fingerprint and distribution manifest are expressly not interchangeable with ingestion authorization scopes. No exact-commit CI/PoC evidence has been added; production readiness and the existing fail-closed content-retention gate are unchanged.


**Revision Note (v5.18):** Synchronizes active Document 15 references with v4.35 and corrects the duplicated footer metadata to match the controlled header version. The 2026-11-28 exact-main Application CI, Documentation Validation, and PostgreSQL PoC runs exposed regressions in the ArticleRevision contract tests and PoC adapter/test harness; no passing rerun is claimed by this note. The overall readiness verdict, Proposed ADR statuses, source-rights gates, and production-activation restrictions remain unchanged.


**Revision Note (v5.19):** Refreshes exact-main evidence to commit `8b533a7de0b291a287d688b379478e5183db46fc`: Application CI run `46258807139` passed 306 tests with Ruff and mypy; Documentation Validation run `46258807131` passed all 23 validator tests and repository-wide checks; PostgreSQL 18.7 / Python 3.15 PoC run `46258807475` passed all 63 methods (53 PostgreSQL integration plus ten standalone tests; artifact `15308459861`). Records 12 ArticleRevisionService integration tests and two authorization-adapter tests, nested JSONB metadata reconstruction, semantic revision reuse, non-semantic projection refresh, and advisory-lock contention evidence. The PoC remains isolated and partial; the content-rights verifier, production adapters, approved workload/performance profile, security/operations qualification, and formal ADR-005/016 acceptance remain open.


**Revision Note (v5.20):** Removes stale active 49-method PoC summaries from the readiness assessment and aligns them with the verified 63-method exact-main run on commit `8b533a7de0b291a287d688b379478e5183db46fc`. Clarifies that repository lookup, identity races, same-fingerprint reuse, and URL-only projection refresh now have isolated PoC coverage, while production adapters, policy/profile locking, content-rights verification, and all production qualification gates remain open.


**Revision Note (v5.21):** Synchronizes readiness with GENI-IMPL-015 v4.36, GENI-DATA-003 v1.64, and GENI-FOUNDATION-017 v3.6. The two ArticleRevision rights-scope manifests are now implemented as pure deterministic fingerprints, so the prior manifest-definition blocker is closed. Concrete ContentRightsVerifier/assessment repository, metadata-preservation policy binding, transaction-bound policy/profile and revocation serialization, and production PostgreSQL qualification remain blocking; no real source-content persistence or production activation is enabled.


**Revision Note (v5.22):** Refines the remaining ArticleRevision rights gate after the two pure scope manifests were implemented. The canonical metadata/retained-content fingerprint definition is no longer an open blocker; authoritative assessment/profile retrieval, exact operation coverage, metadata-preservation policy, transaction-bound locking/revocation serialization, and production integration remain open. Synchronizes the ContentRightsVerifier dependency wording in GENI-IMPL-015 v4.36.


**Revision Note (v5.23):** Records the fail-closed ContentRetentionPolicy refinement requiring an exact rights-profile reference in addition to the policy version. GENI-FOUNDATION-017 advances to v3.7 and GENI-DATA-003 to v1.65; authoritative profile resolution, metadata policy binding, transaction-bound revocation serialization and production qualification remain open.


**Revision Note (v5.24):** Synchronizes active readiness references with GENI-IMPL-015 v4.37 and GENI-DATA-003 v1.65 after clarifying the separate metadata-access and retained-content rights checks. The remaining concrete verifier, authoritative assessment/profile repository, metadata-preservation policy, transaction-bound revocation serialization, and production qualification gates remain unchanged.


**Revision Note (v5.25):** Corrects the active Document 15 references to v4.37, including the first-slice DTO and provider-request provenance cross-references. Historical revision notes retain their recorded earlier implementation versions. The rights-scope and production-qualification verdicts are unchanged.


**Revision Note (v5.26):** Refreshes the exact-main evidence baseline to commit `4c7d64dbaf89226065f6bde28c0f282503ecbfbf`: Application CI run `46261825478` passed 314 tests with Ruff/mypy; Documentation Validation run `46261825461` passed all 23 validator tests and repository-wide checks; PostgreSQL 18.7 / Psycopg 3.3.9 / Python 3.15 PoC run `46261825548` passed all 63 methods (artifact `15310686593`, SHA-256 `0d6e829796dc49a1c13fa3717486ff1884f7bdab4c97fe1a15cfd415f1d2e3ba`). Records the dual ArticleRevision rights-scope manifests and policy/profile reference matching in the executable baseline; concrete rights assessment/profile repositories, metadata-preservation policy binding, production adapters and operational qualification remain open.


**Revision Note (v5.27):** Records the new isolated PostgreSQL ContentRightsVerifier tranche on development branch `poc/postgres-content-rights-verifier`: exact-reference METADATA_ACCESS/PERSISTENT_STORAGE assessment lookup, source-rights profile binding, metadata-preservation and retention-policy evaluation, and `FOR SHARE` locking of both assessment and profile through the ArticleRevision UnitOfWork. Adds integration coverage for wrong-scope denial, metadata-preservation denial, separate persistent-storage authorization, and concurrent assessment/profile revocation. Exact-commit CI and race-test results are pending; this is PoC-only evidence, not production infrastructure, legal approval, ADR acceptance, or authorization to process real source content.


**Revision Note (v5.28):** Records exact-commit verification for the PoC-only PostgreSQL ContentRightsVerifier on commit `f286199fd8beb34c2fe9888493aa791773c73610` (PR #13): Application CI run `46820370143` passed 314 tests with Ruff/mypy; Documentation Validation run `46820370144` passed all 23 validator tests; PostgreSQL 18.7 / Psycopg 3.3.9 PoC run `46820370137` passed 69 methods (59 PostgreSQL integration and ten standalone tests; artifact `15575517849`, archive SHA-256 `f7a0d8feb8d304512ef8c1fbdb6a87c78d1fd54ef6bcd49430c0293c17243eda`). Six new integration tests cover exact-scope matching, metadata-preservation policy, separate persistent-storage authorization, missing storage authorization, and assessment/profile revocation serialization. The verifier remains isolated PoC code; no source acquisition, production persistence, legal approval, ADR acceptance, or production authorization is implied.


**Revision Note (v5.29):** Adds PoC-only PostgreSQL transition guards for source-rights profiles and content-rights assessments. Active profile policy changes must change the policy version and increment the row version exactly once; profile identity is immutable and revocation is terminal. Assessment identity, scope, policy binding and effective window are immutable; the only permitted assessment update is a versioned ALLOWED-to-REVOKED transition. Four PostgreSQL integration tests exercise these constraints. Exact-commit CI and PoC verification are pending; no production rights authorization, source acquisition, or publication capability is implied.


**Revision Note (v5.30):** Records exact-commit verification of the immutable rights-policy transition tranche on `5e3fdb9c82fa2d13ec0853826f1c395cb00ad9eb`: Application CI run `46821363714` passed 314 tests with Ruff and mypy; Documentation Validation run `46821363657` passed all 23 validator tests and repository-wide checks; PostgreSQL 18.7 / Python 3.15 PoC run `46821363760` passed 73 methods in 11.130 seconds (artifact `15575592017`, SHA-256 `93f3d556210dd86bcd7755df5790cce4f836892b58838b6653a08d6e1dfd7d57`). The 73 methods include four new profile/assessment transition tests. This remains isolated PoC evidence; production rights lifecycle, legal approval, ADR acceptance, and production qualification remain open.


**Revision Note (v5.31):** Adds a PoC-only retained-content lifecycle ledger. Successful database-backed ArticleRevision writes with an exact persistent-storage assessment automatically register a retention record in the same transaction, including the earliest applicable assessment/profile expiry or maximum-retention deadline. Expiry and rights-profile/assessment revocation move retained content to a durable deletion queue; workers claim work with expiring leases, and stale claim tokens cannot confirm completion. Exact-commit verification on `4d70696fa08981bf100d71f15a0a100c8dde5137` passed 314 Application CI tests, 23 Documentation Validation tests, and 77 PostgreSQL PoC methods (artifact `15575044723`). The queue is not an object-store deletion adapter: an external worker must delete the referenced bytes before calling the confirmation method. Shared-object reference counting, derived-artifact invalidation, and production deletion guarantees remain open; no production content acquisition or rights authorization is implied.


**Revision Note (v5.32):** Ports the isolated PostgreSQL content-rights and retained-content lifecycle PoC to the published `main` branch. Hardens the ArticleRevision trigger to reject missing, ambiguous, future, or expired persistent-storage authorization; adds regression tests for missing and expired assessments; and uses PostgreSQL `clock_timestamp()` for retention scheduling, lease expiry/reclaim, and deletion confirmation so caller-supplied timestamps cannot bypass lease fencing. This main-branch change is committed at `b231d39d27e74fc102b4a388b31899a0cf690188`; exact-main Application CI, Documentation Validation, and PostgreSQL PoC results are pending. The ledger remains an outbox only: no object-store deletion worker, shared-object reference counting, derived-artifact invalidation, legal approval, production authorization, or ADR acceptance is implied.


**Revision Note (v5.33):** Reconciles the readiness narrative with the verified 77-method, 14-migration development-branch PoC run and the three configured CI workflows. Clarifies that the subsequent direct-main hardening adds two database-trigger rights regressions and makes retention scheduling, lease expiry/reclaim, and deletion confirmation use PostgreSQL time. The exact-main implementation/test commit is `27fe58f9c428112e62044074753f334a96cd0243`; its Application CI, Documentation Validation, and PostgreSQL PoC results remain unverified in this review. The readiness verdict is unchanged: the PoC is not production authorization or qualification.


**Revision Note (v5.34):** Adds PostgreSQL regression coverage for expired source-rights profiles and future-dated persistent-storage assessments. Together with the missing-assessment and expired-assessment cases recorded in v5.32, four direct-main tests now verify that the database trigger rejects retained-content writes without an effective storage authorization. The new tests are committed at `558ad113c426ff96e5f023f850b35e1ab10c5f27`; exact-main Application CI, Documentation Validation, and PostgreSQL PoC results remain pending. Production authorization, external object deletion, and all applicable ADR approval gates remain unchanged.


**Revision Note (v5.35):** Corrects the ArticleRevision persistence tranche status: the isolated synchronous PostgreSQL PoC is implemented, while production-grade adapters and production activation remain gated. Also corrects the execution-model description to match the synchronous Psycopg adapters/tests and clarifies that remaining durable lease/idempotency/recovery work is production qualification, not absence of the PoC. Exact-main workflow verification remains pending.


**Revision Note (v5.36):** Adds a PostgreSQL integration regression proving that changing an active source-rights profile's policy version queues every retained-content lifecycle row for deletion with reason `RIGHTS_POLICY_CHANGED`. This complements assessment revocation, profile revocation, expiry scheduling, and lease fencing tests. The new test is committed at `597acfd3c7acce31691ee37bdcf6fc2fb6d0c0db`; exact-main Application CI, Documentation Validation, and PostgreSQL PoC results remain pending.


**Revision Note (v5.37):** Updates the current-main pending-validation inventory to include the fifth added regression method: a rights-profile policy-version change must queue retained content with reason `RIGHTS_POLICY_CHANGED`. Corrects the R1 narrative to distinguish the earlier 63-method main baseline, whose service tests used a rights test double, from the later 77-method development-branch run, which exercised the PoC ContentRightsVerifier in six integration tests. No production authorization or qualification is implied.

**Revision Note (v5.38):** Reconciles the active readiness narrative with the direct-main port of the 77-method PostgreSQL content-rights/retained-content PoC tranche. Records the five additional main-only regression methods, database-clock lease enforcement, exact main source commit `597acfd3c7acce31691ee37bdcf6fc2fb6d0c0db`, and the published main tip at that revision `03d593be2ed087cd688ca8c86ef4d51217aaf678`. Explicitly attributes the 77-method passing run only to development commit `4d70696fa08981bf100d71f15a0a100c8dde5137`; exact-main Application CI, Documentation Validation, and PostgreSQL PoC results remain unconfirmed. Production qualification and all ADR approval gates remain unchanged.

**Revision Note (v5.39):** Corrects the published-main snapshot reference after repository inspection. Separates the inspected pre-update `main` tip `e0f7d92eb01f92cc8d03790c716642b52bafd4f0` from the executable source commit `597acfd3c7acce31691ee37bdcf6fc2fb6d0c0db`. The 77-method passing PoC remains development-branch evidence; exact-main CI and PoC results remain unconfirmed. No production qualification or ADR approval is implied.

**Revision Note (v5.40):** Preserves the historical v5.38 revision note's original published-main tip while retaining the v5.39 correction for the later inspected snapshot. No executable source changed; exact-main CI and PoC results remain unconfirmed.


**Revision Note (v5.41):** Synchronizes readiness with GENI-IMPL-015 v4.38 and GENI-DATA-003 v1.66. The proposed contract now specifies immutable physical object identity, transactionally serialized shared references and zero-reference deletion eligibility, fenced durable exact-version deletion work, provider-side verification, derived-artifact dependency remediation, and backup-restore tombstone reconciliation. This closes a documentation-level contract gap only. Production object-store adapters/workers, reference-count persistence and concurrency qualification, provider selection and credentials/key custody, source-specific legal/retention policy, derived-store integration, backup reconciliation, and failure-injection evidence remain outstanding. Exact-main CI/PoC remains unconfirmed; ADR-005/013/016 and production activation gates are unchanged.


**Revision Note (v5.42):** Records migration 015 and the PoC adapter path for shared logical content objects, atomic reference release, object-level fenced deletion work, and guarded object-level confirmation. This is an implementation increment, not a provider-backed deletion worker. Exact-main PostgreSQL PoC, Application CI, and Documentation Validation remain unverified after these changes; the prior 77-method pass remains development-branch evidence only. Exact-version provider deletion, independent absence verification, concurrency/failure-injection coverage, production policy, and ADR approvals remain open.


**Revision Note (v5.43):** Synchronizes the current readiness references with Document 15 (historical baseline) v4.40, including the first-slice duplicate-candidate and decision contracts. Historical revision notes retain their original version references.


**Revision Note (v5.44):** Refreshes the readiness baseline to exact `main` commit `db0772cd166600843b9494f38032dab52f6b876d` and records successful Application CI run `46867818109` (314 tests, Ruff and mypy), Documentation Validation run `46867818202` (23 validator tests and repository-wide checks), and PostgreSQL 18.7 / Python 3.15 disposable PoC run `46867818479` (84 tests in 14.950 seconds). Corrects prior pending/unavailable statements for the direct-main PoC tranche. The PostgreSQL adapters remain isolated PoC code; production qualification, workload approval, external deletion/recovery, formal ADR-005/016 acceptance, source rights, privacy, and all production activation gates remain open.


**Revision Note (v5.45):** Refreshes the active readiness baseline and R1 persistence evidence to exact `main` commit `c5deef08bd0e8cf68afe5fbcf2f425bcf3b6d947`: Application CI run `48830150303` passed 314 tests, Documentation Validation run `48830150240` passed 23 validator tests, and PostgreSQL 18.7 / Python 3.15 disposable PoC run `48830150259` passed 84 tests in 11.450 seconds (artifact `16546717466`, SHA-256 `f43a5dc0e564bab07b395e3f90a95bfbc7cf08fd850f7e9bd7e5697be2f81b68`). Corrects stale historical/current-main distinctions. The PoC remains non-production; ADR-005/016, production adapters, workload thresholds, rights/privacy/security and operational qualification gates remain open.


**Revision Note (v5.46):** Refreshes the exact-main baseline to `f02d871d113bedc5ac10d4e738fcc8b9d226e82a` and records successful exact-commit Application CI, Documentation Validation, and PostgreSQL PoC runs. All Proposed ADRs and production gates remain unchanged.

**Revision Note (v5.47):** Refreshes exact-main verification to commit `a5cfe115b43ea2f3079dd43c8787977efded6f4b`; all three exact-commit workflows succeeded. No test count was inferred. The readiness verdict and production gates remained unchanged.

**Revision Note (v5.48):** Records the isolated deterministic report-composition helper in `tests/unit/fixture_report_slice.py`, five additional unit tests, and exact-main verification on `925809260d0a8b13269d9e9b32283cc997b6cf6c` (319 Application CI tests; Documentation Validation and PostgreSQL disposable PoC succeeded). The helper consumes synthetic fixture inputs only and does not implement economic analysis, persistence, publication, or delivery. No ADR is accepted and no production capability is enabled.

**Revision Note (v5.49):** Expands the synthetic report fixture composer with a structured, versioned content manifest, typed analytical sections, deterministic section references, exact report-level and section-level Event/ArticleRevision/Analysis/Evidence links, provenance closure checks, and 8 focused tests (322 total Application CI tests). Removes the unsupported requirement that every report must contain all three assessment types; the types remain distinct and only supplied assessments are included. Exact code-commit Application CI (`48843963484`), Documentation Validation (`48843963517`), and PostgreSQL disposable PoC (`48843963716`) succeeded on `4f69609eb0473b6ffd0798599c1855de046c549a`. This remains synthetic test support; no production workflow, ADR acceptance, rights authorization, or capability activation is implied.

**Revision Note (v5.50):** Tightens the fixture composer to reject unreferenced evidence and duplicate evidence/usage links, and to validate confidence as a finite numeric value without inventing calibration or range semantics. The fixture suite now contains 10 tests; exact code commit `cb554bfc591cf565cf276879bdfa714767dcf206` passed 324 Application CI tests with Ruff and mypy, Documentation Validation, and PostgreSQL disposable PoC (runs `48845078692`, `48845078397`, `48845078372`). No production capability or ADR status changes.

**Revision Note (v5.51):** Adds explicit generic command DTO typing to EvidenceRepository and static protocol-conformance assignments for the Evidence, Analysis and Report repository ports. Exact main commit `35682f4ee4ae26fab22bd46039cce3ad2b8216d5` passed 327 Application CI tests with Ruff/mypy, Documentation Validation, and PostgreSQL 18.7 / Python 3.15 PoC (84 tests; artifact `16556741610`, SHA-256 `38eacc5ca2781aef6a99a30f8e53720a075f4f9ccd5769ac4c775de99cfb384b`). These are technology-neutral ports and static contract tests only; no Analysis/Report DTO schema or production adapter is inferred, and no production capability or ADR status changes.


**Revision Note (v5.52):** Refreshes the readiness baseline to exact documentation-only `main` snapshot `9dc3471e395711b8014eb40f7a5cd520c7d5b603` and records successful push-triggered Application CI (`48847581546`, 327 tests with Ruff/mypy), Documentation Validation (`48847581465`), and PostgreSQL 18.7 / Python 3.15 disposable PoC (`48847581556`, 84 tests). The executable code baseline remains `35682f4ee4ae26fab22bd46039cce3ad2b8216d5`; no application code changed in this refresh. Repository ports remain technology-neutral; Analysis/Report field-level DTO schemas and production adapters are absent. No ADR acceptance, production qualification, rights authorization, or capability activation is implied.


**Revision Note (v5.53):** Records the pre-publication source snapshot `7b0cf92cdbdf1d260aa171809a57c2750bc41034` and successful exact-commit Application CI (`48848655827`), Documentation Validation (`48848655670`), and PostgreSQL 18.7 / Python 3.15 disposable PoC (`48848655700`). The executable code baseline remains `35682f4ee4ae26fab22bd46039cce3ad2b8216d5`; no new test count or production qualification is claimed.

**Revision Note (v5.54):** Refreshes the audited exact-main baseline to documentation-only commit `f1194a18c0be7d24362a8f10acccf6a7a5ad3cdf` and records successful push-triggered Application CI (`49100428265`), Documentation Validation (`49100428244`), and PostgreSQL 18.7 / Python 3.15 disposable PoC (`49100428229`). Executable code remains at baseline `35682f4ee4ae26fab22bd46039cce3ad2b8216d5`. No test count, production qualification, ADR acceptance, rights authorization, or capability activation is inferred.


**Revision Note (v5.55):** Records the Project Owner's approval of GENI-IMPL-015 (historical) v4.40 for bounded synthetic first-slice implementation and refreshes exact-main verification to `08c8cca7b7f29876251a9dbba968dd0f22265904`: Application CI run `49101602418` passed 328 tests with Ruff/mypy; Documentation Validation run `49101602316` passed 23 validator tests; PostgreSQL 18.7 / Python 3.15 disposable PoC run `49101602420` passed 85 tests in 14.584 seconds (artifact `16671350797`). The new PoC test links a PostgreSQL-persisted ArticleRevision to a synthetic report using supplied Evidence/Analysis fixtures. It does not persist those aggregates or complete the first slice. ADRs remain Proposed; production qualification, rights/privacy/security authorization, source collection, provider egress, publication and delivery remain gated.


**Revision Note (v5.56):** Synchronizes readiness with GENI-IMPL-015 (historical) v4.41 and exact-main code/test snapshot `0b2a9ab74c2ea0634f3713c9c50ef3834868eb50`. Application CI run `49103798301` passed 328 tests with Ruff/mypy; Documentation Validation run `49103798315` passed 23 tests; PostgreSQL 18.7 / Python 3.15 PoC run `49103798309` passed 85 tests in 12.293 seconds (artifact `16671957083`). The PoC now persists ArticleRevision plus fixture-only Evidence, Analysis, and Report aggregates and child links in separate transactions, with failure-injection rollback tests. It remains PoC-only; Event is pre-seeded, report composition is test support, and no application-level orchestration or production qualification is claimed. ADRs remain Proposed; rights/privacy/security, source collection, provider egress, publication, and delivery remain gated.


**Revision Note (v5.57):** Synchronizes readiness with GENI-IMPL-015 (historical) v4.42 and exact-main code/test snapshot `8768855b5f130b392fbd60dc5e65caabe298383c`. Application CI run `49105833571` passed 328 tests with Ruff/mypy; Documentation Validation run `49105833634` passed 23 tests; PostgreSQL 18.7 / Python 3.15 PoC run `49105833619` passed 87 tests in 19.413 seconds (artifact `16672369178`). The PoC persists EventMatch/duplicate candidate and decision history, gated ArticleEventLink activation/deactivation, and ArticleRevision/Evidence/Analysis/Report aggregates with provenance. Stale case versions/predecessors are rejected and immutable records are guarded by database triggers. All evaluation inputs are synthetic; no matching algorithm, application-level orchestration, production qualification, ADR acceptance, or capability activation is claimed. All 20 ADRs remain Proposed; rights/privacy/security, source collection, provider egress, publication, and delivery remain gated.


**Revision Note (v5.58):** Corrects the readiness header baseline to the exact-main snapshot `8768855b5f130b392fbd60dc5e65caabe298383c`, aligning it with the already-recorded v5.57 assessment and the synchronized current-state audit. Exact-commit Application CI (`49105833571`, 328 tests), Documentation Validation (`49105833634`, 23 validator tests), and PostgreSQL 18.7 / Python 3.15 PoC (`49105833619`, 87 tests; artifact `16672369178`) succeeded. No readiness verdict, ADR status, production qualification, rights authorization, or capability activation changes.


**Revision Note (v5.59):** Refreshes exact-main readiness evidence to historical snapshot `048dbe800fc41d4ec86c642b0c6c02ff77788ec9`. Application CI (`49106496503`, 328 tests), Documentation Validation (`49106496517`, 23 validator tests), and PostgreSQL 18.7 / Python 3.15 PoC (`49106496487`, 88 tests; artifact `16672718109`) all succeeded. Adds database-failure rollback evidence for EventMatch and duplicate candidate/decision writes within caller-owned UnitOfWork transactions. All inputs remain synthetic; the readiness verdict, ADR status, production qualification, rights authorization, and capability gates are unchanged.


**Revision Note (v5.60):** Synchronizes readiness with GENI-IMPL-015 v4.43 and exact-main code/test snapshot `bc713916ad3f4c387d5a126f75ad8acc5b7355aa`. Application CI (`49107076619`, 328 tests with Ruff/mypy), Documentation Validation (`49107076544`, 23 tests), and PostgreSQL 18.7 / Python 3.15 PoC (`49107076522`, 88 tests in 15.533 seconds; artifact `16673471749`) all succeeded. Application-level EventMatch/duplicate decision services now enforce authorization rechecks and same-transaction idempotency for decision/link writes. Candidate creation/evaluation and rights verification remain incomplete at the application layer. The readiness verdict, ADR status, production qualification, rights authorization, and capability gates are unchanged.


**Revision Note (v5.61):** Refreshes readiness evidence to repository snapshot `66582dc953e54a69377b20d12313b589b9d7f196`; superseded by v5.62 below.


**Revision Note (v5.62):** Records exact-main snapshot `e02e2971d8bf1e735f22e335d768b38749d96537`, successful Application CI `49109231286` (332 tests), Documentation Validation `49109231263` (23 tests), and PostgreSQL 18.7 / Python 3.15 disposable PoC `49109231384` (88 tests in 18.275 seconds; artifact `16674146857`). Notes authorized/idempotent EventMatch case/candidate and pairwise duplicate-candidate application services. No Proposed ADR status or production readiness gate is changed.


**Revision Note (v5.63):** Updates the audited code snapshot to `882f2cd979bbcc720b8876b36a20c5a7e9c9eefa`. Exact-commit Application CI `49110763966` passed 356 tests with Ruff and strict mypy; Documentation Validation `49110763947` passed 23 validator tests; PostgreSQL 18.7 / Python 3.15 disposable PoC `49110763950` passed 88 tests in 19.716 seconds and uploaded artifact `16674752028` (SHA-256 `be8ea1cfa0f7d451b6e74e994bc299d66b7fe175924b2e7de049d1e993d60bd1`). Records descriptive economic observation arithmetic with explicit unavailable/conflicting states and evidence lineage. This does not implement economic impact assessment, accept GENI-ADR-019, authorize source acquisition, or change any production gate.


**Revision Note (v5.64):** Refreshes the exact-main baseline to `aae5e09fa7f567b1a046a9e1a92d16a05bb3244b`. Application CI `49115918494` passed 382 tests with lockfile verification, Ruff, and strict mypy; Documentation Validation `49115918451` succeeded; PostgreSQL 18.7 / Python 3.15 disposable PoC `49115918630` succeeded and uploaded artifact `16676693310` (SHA-256 `c946bc91f1ae8b327be17c2fa5b7d51790c845e6b61af7ab5acddc8b5bb48996`). Records strict decimal grammar and RFC-3339 input validation. The overall status remains FOUNDATION IMPLEMENTED; NOT READY for the complete first vertical slice or production operation. No ADR acceptance, source-rights authorization, production qualification, or capability activation is implied.


**Revision Note (v5.65):** Refreshes the readiness baseline to exact `main` commit `4cf10cb027c881e4ad2cb5829a7093b80abe8b5c` and records successful Application CI (`49116878120`, 382 tests), Documentation Validation (`49116878152`), and PostgreSQL disposable PoC (`49116878064`, 88 tests; artifact `16677098186`). Records output-schema metric-cardinality constraints. No ADR acceptance, production qualification, rights authorization, or capability activation is implied.


**Revision Note (v5.66):** Refreshes the exact-main readiness baseline to `eced3083b5fccd7be57ad92d7ae59f0a8bcf3435` and records successful Application CI (`49118367798`, 383 tests), Documentation Validation (`49118367779`), and PostgreSQL disposable PoC (`49118367772`, 88 tests; artifact `16678460355`). Records the input-schema OBSERVED/value consistency rule. The readiness verdict, ADR statuses, rights gates, and production capability boundaries are unchanged.


**Revision Note (v5.67):** Refreshes the readiness baseline to inspected exact `main` HEAD `3134010e8829a082b1001def6867752a3c19119b`, distinguishing the unchanged executable code/test snapshot `eced3083b5fccd7be57ad92d7ae59f0a8bcf3435`. Records successful HEAD-triggered Application CI (`49118524308`, 383 tests), Documentation Validation (`49118524302`), and PostgreSQL disposable PoC (`49118524367`, 88 tests; artifact `16677877333`, SHA-256 `b9cbb0114eb002fea324d1f7e082ded9e9802f12d82c9052b4a27b2272168a04`). The overall status remains FOUNDATION IMPLEMENTED; NOT READY for the complete first vertical slice or production operation. No ADR acceptance, rights authorization, production qualification, or capability activation is implied.


**Revision Note (v5.68):** Refreshes the readiness baseline to exact `main` HEAD `39e17d2c3c6d23c31587fe066d99d98898fc176e`, records 392 passing Application CI tests, successful Documentation Validation, and successful PostgreSQL disposable PoC with artifact `16678885534` (SHA-256 `b21769fdc213710efad43408485b24bf9c3928bcf68ee3214512d72210b7b9a0`). Confirms that expanded observation-state tests do not alter any production gate or capability status.


**Revision Note (v5.69):** Records the inspected exact-main repository HEAD `6fcf552f7afd16182623128872739fd13cacad68`, executable code/test snapshot `39e17d2c3c6d23c31587fe066d99d98898fc176e`, and successful exact-HEAD Application CI (392 tests), Documentation Validation, and PostgreSQL disposable PoC with artifact `16678387630` (SHA-256 `614c7096c273d55bed0dcb2be12ddf8c18d8e41a9fed86a53bbf1a16ea5e2335`). No production gate or capability status changes.


**Revision Note (v5.70):** Refreshes readiness evidence to exact-main code/test commit `4d798126aaf1375f891760b6be9789906e4f64a0`, records 395 passing Application CI tests, successful Documentation Validation, and 88 passing PostgreSQL PoC tests with artifact `16679140370` (SHA-256 `ea89a946a6021c2753d90ff6221dbbd883baf21492fed4c51f34a117a51943af`). Records duplicate-decision actor/authorization provenance parity enforcement. The overall status remains FOUNDATION IMPLEMENTED; NOT READY for complete first-slice production operation.


**Revision Note (v5.71):** Refreshes exact-main verification to `92bc721ccded26b188b6feeee9f1486c6a22f105`, distinguishes the unchanged executable snapshot `4d798126aaf1375f891760b6be9789906e4f64a0`, and records successful Application CI (395 tests), Documentation Validation, and PostgreSQL PoC (88 tests; artifact `16679300260`). No ADR acceptance, rights authorization, production qualification, or capability activation is implied.


**Revision Note (v5.72):** Refreshes the exact-main repository snapshot to `c72501bc8c562061232674af4f03815630b35fa7`. The executable code/test snapshot remains `4d798126aaf1375f891760b6be9789906e4f64a0`; all three push-triggered workflows on `c72501bc8c562061232674af4f03815630b35fa7` succeeded: Application CI `49121127074` (395 tests, Ruff, strict mypy and lockfile verification), Documentation Validation `49121127072`, and PostgreSQL disposable PoC `49121127130` (88 tests; artifact `16678837334`, SHA-256 `775e5bc2a1be318c142a835b55bc5330fb1bb34a723a02b7d8d1271a5be2a7fc`). No ADR acceptance, rights authorization, production qualification, or capability activation is implied.

**Revision Note (v5.73):** Refreshes readiness evidence to exact-main HEAD `68de7672962cef8a48f900c030199430ae9067fa`; all three workflows succeeded (Application CI `49121282036`, Documentation Validation `49121282072`, PostgreSQL PoC `49121281959`). Executable code/tests remained at `4d798126aaf1375f891760b6be9789906e4f64a0`. No new test count or production qualification is inferred.

**Revision Note (v5.74):** Refreshes readiness evidence to exact-main HEAD `9658faad475fe08db57a6c8a93c17b97c3372916`; Application CI `49123568066`, Documentation Validation `49123568065`, and PostgreSQL PoC `49123568097` all succeeded. The executable code/test snapshot remains `4d798126aaf1375f891760b6be9789906e4f64a0`; this documentation/registry maintenance does not close the first-slice DTO, authorization-policy, ADR, rights, privacy, security, or production-qualification gates. No ADR acceptance or capability activation is implied.


**Revision Note (v5.75):** Refreshes readiness to exact-main commit `b3e2895e83b3b2cb76b30cb7ea145dc2e6995322`. Application CI `49128331194` passed 413 tests with Ruff and strict mypy; Documentation Validation `49128331158` succeeded; PostgreSQL 18.7 / Python 3.15 disposable PoC `49128331191` passed 88 tests and uploaded artifact `16682276331` (SHA-256 `a65a2d7dd85834b2f8c6380b89c3ef7a13eb72f3194173a0bac68098c0badadb`). Records completion of the bounded synthetic ArticleRevision-to-Report orchestration and closure of issue #20. This does not authorize real source acquisition, content retention, provider egress, production grants/adapters, economic methodology, publication, delivery, or deployment; all independent ADR and production gates remain unchanged.


**Revision Note (v5.76):** Refreshes exact-main executable evidence to `f8ed6d63ef0d1dfeb1ac9f6578460a0db55fe119`. Application CI `52093955791` passed 415 tests with Ruff and strict mypy; Documentation Validation `52093955801` succeeded; PostgreSQL 18.7 / Python 3.15 disposable PoC `52093955906` passed 88 tests in 18.748 seconds and uploaded artifact `17970305384` (SHA-256 `904fc5dcd7f91856738ff153e3e205e7003665b7a2a1de829d2e7137d77aab93`). Records the replay-input consistency fix and regression tests for changed Evidence/Analysis arguments. No production authorization, source rights, provider egress, ADR acceptance, production qualification, or capability activation is implied.


**Revision Note (v5.77):** Refreshes the exact-main baseline to `6ea343f5576f4b2df0e30bf8a295c196028ec314`. Application CI `52094859542` passed 415 tests with lockfile verification, Ruff, and strict mypy; Documentation Validation `52094859477` succeeded; PostgreSQL 18.7 / Python 3.15 disposable PoC `52094859544` passed 88 tests and uploaded artifact `17969944206` (SHA-256 `0af2b5c29057dd81c2c7c6d5ff055d361a7807ac2cb607dc73ca7c88d796ca80`). All three workflows completed successfully on the same commit. This evidence refresh does not change the readiness verdict: the bounded orchestration remains fixture-only, the PostgreSQL adapters remain disposable PoC-only, ADR-005/016 and other applicable ADRs remain Proposed, and production rights, privacy, security, provider, publication, delivery, and operational gates remain open. No capability activation is implied.


**Revision Note (v5.78):** Refreshes the exact-main verification baseline to `8ac8f066c845bbcf613952ece3a502a449d8ce98`. Application CI `52095382841` passed 415 tests in 1.01 seconds with lockfile verification, Ruff, and strict mypy; Documentation Validation `52095382885` succeeded; PostgreSQL 18.7 / Python 3.15 disposable PoC `52095382889` passed 88 tests in 13.298 seconds and uploaded artifact `17970995495` (SHA-256 `4519af4e671f1c34957ac3e4d19af2ba7fa7cc04f2ad535d4bdc21fb903a32db`). The successful runs verify development correctness and disposable PoC behavior only. Production adapters, production recovery qualification, source-rights authority, external processing, economic methodology, publication, delivery, and all applicable ADR approvals remain gated.


**Revision Note (v5.79):** Records the PoC-only backup-retention UTC normalization and daylight-saving fold regression coverage at `8511487fa21f4fcb20afaa1bcfbc2c3c43474d95`. Application CI `52095817235` passed 415 tests in 0.96 seconds with lockfile verification, Ruff, and strict mypy; Documentation Validation `52095817161` succeeded; PostgreSQL 18.7 / Python 3.15 disposable PoC `52095817189` passed 90 tests in 14.060 seconds and uploaded artifact `17970592078` (SHA-256 `217f17fb4a8a92ac4f428cd017fb8694d6abc9b88413ad68c915d2eec6c62f10`). The change corrects elapsed-time and ordering semantics without defining a production retention period or performing deletion. Production backup/restore qualification and all applicable ADR, rights, privacy, security, and operational gates remain open.


**Revision Note (v5.80):** Refreshes exact-main readiness evidence to code/test commit `674f8db8eccf131bff69524a7d774c15e920b3e3`. Application CI `52096564552` passed 415 tests, Documentation Validation `52096564516` succeeded, and PostgreSQL 18.7 / Python 3.15 disposable PoC `52096564592` passed 91 tests in 20.432 seconds (artifact `17971185915`). Records hard process termination during an open transaction, rollback of uncommitted idempotency and local state, safe retry, and one-effect replay. Production crash recovery, external side-effect reconciliation, backup/restore qualification, and operational RPO/RTO remain unproven; all production gates and Proposed ADR statuses remain unchanged.


**Revision Note (v5.81):** Refreshes the repository snapshot to documentation-only `main` HEAD `662d6aa8f5558d2a2786dc64a6fbd1c5ab15a557`, retaining executable code/test baseline `674f8db8eccf131bff69524a7d774c15e920b3e3`. All three workflows succeeded on exact HEAD: Application CI `52096824836` (415 tests), Documentation Validation `52096824873`, and PostgreSQL disposable PoC `52096824882` (91 tests; artifact `17971395460`). No readiness gate changes: production crash recovery, external side-effect reconciliation, backup/restore qualification, operational RPO/RTO, and all applicable ADR/rights/privacy/security approvals remain outstanding.


**Revision Note (v5.82):** Records the three crash-window tests at executable baseline `579ecc923e0c24ce92b42af30202ca0e0ac4f8e5`: pre-commit rollback, post-commit/pre-ack idempotent replay, and post-external-effect/pre-outcome reconciliation using a synthetic external ledger. Application CI `52097749692` passed 415 tests with lockfile verification, Ruff, and strict mypy; Documentation Validation `52097749629` passed 23 tests; PostgreSQL 18.7 / Python 3.15 disposable PoC `52097749660` passed 93 tests in 22.886 seconds and uploaded artifact `17971795353`. The external effect is simulated in a separate transaction in the disposable test database, not against an actual external service. No production recovery, provider-specific reconciliation, external exactly-once, backup/restore, or RPO/RTO gate is marked complete.


**Revision Note (v5.83):** Refreshes the executable baseline to `cca3b82836552a1f333242672074414e59f2288c` and records test 44: retries remain blocked for unknown external outcomes until reconciliation explicitly confirms `RECONCILED_NOT_APPLIED`; only then is a new execution attempt permitted. Application CI `52098055937` passed 415 tests with lockfile verification, Ruff, and strict mypy; Documentation Validation `52098056016` passed 23 tests; PostgreSQL 18.7 / Python 3.15 disposable PoC `52098055923` passed 94 tests in 19.115 seconds and uploaded artifact `17970784746`. This remains synthetic PoC evidence only; real provider semantics, production worker recovery, durable external reconciliation, backup/restore, RPO/RTO, and all outstanding production readiness gates remain unqualified.


**Revision Note (v5.84):** Records the external-operation lease-fencing PoC at executable baseline `14dd5194b280ba0742eb904a8606cdd2ebd20dda`. Migration 019 adds a database-clock lease and fencing token to the external-attempt guard. Test 45 verifies that an expired lease can be taken over with a higher token, that the previous worker cannot record a late success, and that the current owner can reconcile an ambiguous outcome without repeating the side effect. Application CI `52099302695` passed 415 tests; Documentation Validation `52099302711` passed 23 tests; PostgreSQL 18.7 / Python 3.15 disposable PoC `52099302694` passed 95 tests in 22.814 seconds (artifact `17971229827`). No production worker recovery, heartbeat, provider-specific reconciliation, distributed exactly-once, backup/restore, RPO/RTO, or other outstanding production gate is marked complete.


**Revision Note (v5.85):** Adds PoC migration 020 and tests 46–49 for the external-operation lease lifecycle. The database function atomically claims only eligible operations, transitions PENDING to IN_PROGRESS, refuses a live lease, and increments the persisted fencing token after expiry; renewal and release require the current owner/token, while release preserves the token row. The reconciliation regression proves an expired lease can be reclaimed for reconciliation without repeating the side effect. Exact executable baseline `55608fcc6e16185a6fcd74f52ca4ed731f28364b`: Application CI `52100291132` passed 415 tests; Documentation Validation `52100291118` passed 23 tests; PostgreSQL 18.7 / Python 3.15 disposable PoC `52100291098` passed 99 tests in 16.483 seconds (artifact `17971893228`, SHA-256 `c414a900a18f4778c06b6a97c25e6d648b505c0dccaab54da41ee207a8f9dfbc`). The result does not qualify a production worker, automatic recovery, real provider reconciliation, distributed exactly-once, backup/restore, RPO/RTO, or any other outstanding production gate.


**Revision Note (v5.86):** Adds concurrent-claim regression test 50 to the lease lifecycle PoC. Two independent database connections race to claim one PENDING external operation; exactly one receives the initial fencing token, and the operation transitions to IN_PROGRESS once. Exact executable baseline `b00409db6f9605abc633dcb3570b71c07ca8b4ad`: Application CI `52100747643` passed 415 tests; Documentation Validation `52100747567` passed 23 tests; PostgreSQL 18.7 / Python 3.15 disposable PoC `52100747729` passed 100 tests in 20.823 seconds (artifact `17972990624`, SHA-256 `39f5c35fe6baafb134130bbe573c62c352173ab40721970ecf08c696949afdfa`). This does not qualify a production worker, automatic recovery, real provider reconciliation, distributed exactly-once, backup/restore, RPO/RTO, or any other outstanding production gate.


**Revision Note (v5.87):** Adds migration 021 and test 51 to prevent unsafe re-execution after an expired external-operation lease. A stale `IN_PROGRESS` operation is moved to `RECONCILIATION_REQUIRED` on atomic takeover. A new execution is rejected until reconciliation explicitly confirms `RECONCILED_NOT_APPLIED`; the reconciler then releases its lease, and a later worker claims a higher fencing token before retry. Exact executable baseline `51946f8a1cc95a36c0b6056f0cb909218aad7b45`: Application CI `52101430643` passed 415 tests; Documentation Validation `52101430634` passed 23 tests; PostgreSQL 18.7 / Python 3.15 disposable PoC `52101430666` passed 101 tests in 24.551 seconds (artifact `17972677745`, SHA-256 `16f62bda098cf7c4c3c2412996ef86c0c347613664e683bdda66689820fbb8b9`). No production recovery worker, provider integration, distributed exactly-once guarantee, backup/restore qualification, RPO/RTO, or production readiness is implied.


**Revision Note (v5.88):** Adds a PoC-level lease-fenced recovery worker and migration 022. The worker scans one expired/unleased `RECONCILIATION_REQUIRED` candidate, claims it with the atomic lease function, calls an injected read-only reconciliation interface outside the database transaction, and records the result using its current fencing token. Confirmed-applied transitions to SUCCEEDED; confirmed-not-applied transitions to PENDING and releases the lease; indeterminate remains RECONCILIATION_REQUIRED; provider exceptions leave the durable state unchanged for lease-expiry retry. Migration 022 makes indeterminate reconciliation a valid non-terminal audit outcome. Tests 52–53 exercise these paths. Exact executable code/test baseline `dfb1ece915d3ecba8b4108dec9d08bfb0bc2a868`: Application CI `52102674280` passed 415 tests with lockfile verification, Ruff, and strict mypy; Documentation Validation `52102674251` passed 23 tests; PostgreSQL 18.7 / Python 3.15 disposable PoC `52102674210` passed 103 tests in 25.018 seconds and uploaded artifact `17973297336` (SHA-256 `42b27c21db9ba7a8f395a49c2247de7a9e4746a2f56c5970ba775c02e87154f5`). This is not a production scheduler or provider integration: provider-specific reconciliation, lease heartbeat/renewal during long provider lookups, stale-operation scheduling, real external-side-effect semantics, distributed exactly-once, and production operational qualification remain unimplemented.


**Revision Note (v5.89):** Corrects the current executable baseline to `dfb1ece915d3ecba8b4108dec9d08bfb0bc2a868` and distinguishes the newly implemented disposable-PoC recovery worker from a production recovery service. CI evidence remains Application `52102674280`, Documentation `52102674251`, and PostgreSQL PoC `52102674210` (103 tests; artifact `17973297336`). No production provider integration, scheduler, heartbeat renewal, external exactly-once guarantee, or production qualification is implied.


**Revision Note (v5.90):** Adds PoC lease-heartbeat renewal during slow provider reconciliation. The worker periodically calls `renew_external_operation_lease` with its owner and fencing token while provider I/O runs outside database locks; a failed renewal causes `LEASE_LOST` and prevents stale outcome persistence. Test 54 holds provider reconciliation for 1.4 seconds against a one-second lease and verifies the lease remains valid and the confirmed result is committed. Exact executable code/test baseline `497588a931bdc94182098b84c0664ab5f4f4fe5c`: Application CI `52104435817` passed 415 tests with lockfile verification, Ruff, and strict mypy; Documentation Validation `52104435860` passed 23 tests; PostgreSQL 18.7 / Python 3.15 PoC `52104435797` passed 104 tests in 19.066 seconds and uploaded artifact `17973682964` (SHA-256 `4909dad5f62fe4d3355f34fe9f29471e14986dd256a6311685784363d5e2fec9`). This remains a disposable-database PoC: no production scheduler, real provider adapter, deployment, or external exactly-once guarantee is established.


**Revision Note (v5.91):** Adds test 55 for lease takeover during a provider lookup. A second connection expires and supersedes the recovery worker's lease while the provider lookup is in flight; the old worker observes renewal failure, returns `LEASE_LOST`, and does not append an outcome or change the operation state. Exact executable code/test commit `5a1cae5d4ded3967f2eb076e2e2622e2a0a2bfa2`: Application CI `52104665134` passed 415 tests with lockfile verification, Ruff, and strict mypy; Documentation Validation `52104665146` passed 23 tests; PostgreSQL 18.7 / Python 3.15 PoC `52104665141` passed 105 tests in 21.673 seconds and uploaded artifact `17974606192` (SHA-256 `793ed0277f731dad5ab3be46cd1562ed6c7361a59045a1af977cdb19201cf0ab`). This remains PoC-only; no production provider adapter, scheduler, deployment, or external exactly-once guarantee is established.


**Revision Note (v5.92):** Refreshes the readiness baseline to exact `main` HEAD `3df2c0629c12d7f82e8e6697a316c6349e066d40` and executable code/test commit `5a1cae5d4ded3967f2eb076e2e2622e2a0a2bfa2`. All three exact-HEAD workflows succeeded: Application CI `52104820132` (415 tests), Documentation Validation `52104820098` (23 validator tests and repository-wide checks), and PostgreSQL PoC `52104820102` (artifact `17974268101`). Corrects the stale recovery-worker description: lease heartbeat renewal is implemented in the PoC and test 55 verifies stale-worker fencing. Production recovery, scheduling, provider integration, and external exactly-once guarantees remain unqualified.


**Revision Note (v5.93):** Refreshes the exact-main baseline to `effc2d44c9432fab839965b0c28158744c3a600b` (executable baseline `5a1cae5d4ded3967f2eb076e2e2622e2a0a2bfa2`) and records successful Application CI `52105332327` (415 tests), Documentation Validation `52105332321` (23 validator tests and repository-wide checks), and PostgreSQL PoC `52105332337` (105 tests; artifact `17973779397`). Records current PoC backup/restore, migration and crash-recovery evidence and the GENI-OPS-013 §8.1 workload-profile worksheet. All production workload/SLO/retention/RPO/RTO values and production qualification gates remain unset or open.


**Revision Note (v5.94):** Refreshes the exact-main baseline to `c990ba7802d7d0441ea0df22da0f6707ee732289` and records successful Application CI `52106560067` (415 tests), Documentation Validation `52106560113` (23 validator tests and repository-wide checks), and PostgreSQL PoC `52106560083` (105 tests; artifact `17974414397`). Executable code/test baseline remains `5a1cae5d4ded3967f2eb076e2e2622e2a0a2bfa2`; all production qualification and owner-decision gates remain open.


**Revision Note (v5.95):** Adds the SourceArticleIdentity immutable value object and unit-test coverage to the executable contract tranche. This is a domain contract only; it does not authorize source collection, select identity normalization, or close persistence/security gates.


**Revision Note (v5.96):** Records the candidate SourceArticleIdentity implementation snapshot `6e5796f3177ca15e0cc69b348baa90c1892bec9b` and explicitly marks fresh CI validation pending. Prior fully verified evidence remains tied to its original exact commit; no new passing result is claimed.


**Revision Note (v5.97):** Updates all active GENI-IMPL-015 cross-references to v4.45 after adding SourceArticleIdentity and aligning its footer. Historical revision notes retain their original version references. No approval or capability scope changes.


**Revision Note (v5.98):** Replaces the pending candidate snapshot with exact-HEAD verified results on `8dac4d372285247caa8524c174081a852a84825a`: Application CI 429 tests, Documentation Validation 23 validator tests, and PostgreSQL PoC 105 tests. SourceArticleIdentity is recorded as a domain contract only; no source acquisition, production adapter, ADR acceptance, or production qualification is implied.


**Revision Note (v5.99):** Aligns the readiness references with GENI-IMPL-015 v4.46 and records the single canonical SourceArticleIdentity domain type plus repository identity-key tests. No source collection, adapter, or ADR gate is activated.


**Revision Note (v6.00):** Updates all active GENI-IMPL-015 references to v4.46 and records the corrected single-source-identity implementation snapshot `72483fc2bd372981878d7049ab641c4e157003ad` pending exact-HEAD validation. Historical revision notes retain their contemporaneous references.


**Revision Note (v6.01):** Records exact-HEAD successful validation on `84236539b361e1d4f46fc5bfae58b324d7613792`: Application CI 417 tests, Documentation Validation 23 validator tests, and PostgreSQL PoC 105 tests. SourceArticleIdentity is one canonical domain type; source collection, production adapters, ADR acceptance, and production qualification remain gated.


**Revision Note (v6.02):** Refreshes exact-main readiness evidence to `e27f5a068967dda4d19750513d452c5042f79342` with successful 417-test Application CI, 23-test Documentation Validation, and 105-test PostgreSQL PoC. Production adapters, source collection, ADR acceptance, and production qualification remain gated.


**Revision Note (v6.03):** Registers the non-gating synthetic PostgreSQL benchmark harness and seven helper tests. The workflow is manual-only and requires explicit workload parameters; no run or production performance qualification is claimed.


**Revision Note (v6.04):** Updates the synthetic benchmark lookup identity to the canonical three-part source key and records 113 passing PostgreSQL PoC tests. The manual benchmark remains unrun; no production workload, performance SLO, or capacity conclusion is approved.


**Revision Note (v6.05):** Records the source-identity-aligned benchmark harness and exact-main validation (417 Application CI, 23 Documentation Validation, 113 PostgreSQL PoC tests). The manual benchmark has not been run; no workload or SLO is approved.


**Revision Note (v6.06):** Records the Project Owner's explicit approval of all twenty ADRs on 2026-12-27. The ADR decision-status gate is closed; the overall readiness verdict is unchanged. PostgreSQL remains a disposable PoC rather than production qualification; workload/SLO/retention/RPO/RTO values remain UNSET; production adapters, credential/key custody, backup/restore operations, source-specific content rights, privacy/legal review, provider/region authorization, source acquisition, matching evaluation, publication, delivery, security review, operational runbooks, and release qualification remain independently gated. The manual synthetic benchmark workflow has not been run, and no performance/capacity claim is made.


**Revision Note (v6.07):** Synchronizes the readiness decision text and footer metadata with the Project Owner's accepted status for ADR-005, ADR-011, ADR-016, and all other registered ADRs. Production readiness remains unchanged: persistence qualification, provider egress, source rights, privacy authorization, review/publication/delivery operations, security, workload/SLO values, and release authorization remain separate gates.


**Revision Note (v6.08):** Synchronizes active first-slice contract references to GENI-IMPL-015 v4.47 after correcting the remaining pre-acceptance ADR-005/ADR-002 language. The overall readiness verdict and all production qualification, rights, privacy, security, provider, workload/SLO, and release gates remain unchanged.


**Revision Note (v6.09):** Refreshes the exact-main baseline to `5783e2b0b586dd2984bab826a9b7d9d2208a243e` and records successful Application CI (473 tests), Documentation Validation, and PostgreSQL 18.7 / Python 3.15.3 disposable PoC. The PoC uploaded machine-readable evidence artifact `17983451341`; its image digest and ephemeral container identity are recorded above. This is not production persistence qualification and does not close any workload, SLO, backup/key custody, security, rights, privacy, operational, or release gate.


**Revision Note (v6.10):** Refreshes the exact inspected `main` baseline to `93cb659ee691486e0cc70db0ef46a18dcb8fa425` and records successful exact-commit Application CI (473 tests), Documentation Validation, and PostgreSQL 18.7 / Python 3.15.3 disposable PoC evidence (run `52128341420`, artifact `17982998743`). The executable source/test baseline remains `5783e2b0b586dd2984bab826a9b7d9d2208a243e`; the inspected commits after it are documentation-only. This evidence does not qualify production persistence or activate source acquisition, provider egress, publication, or delivery.
