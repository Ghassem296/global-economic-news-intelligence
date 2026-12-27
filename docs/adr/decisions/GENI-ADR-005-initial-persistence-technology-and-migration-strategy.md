# GENI-ADR-005 — Initial Persistence Technology and Migration Strategy

**Project:** Global Economic News Intelligence  
**ADR ID:** GENI-ADR-005  
**Title:** Initial Persistence Technology and Migration Strategy  
**Status:** Accepted
**Version:** 4.8
**Date:** 2026-11-18
**Last Updated:** 2026-12-27
**Decision Owner:** Project Owner  
**Prepared By:** AI Architecture Assistant  
**Approved By:** Project Owner
**Approval Date:** 2026-12-27

---

## 1. Context and Problem Statement

GENI requires durable relational relationships across articles, revisions, events, evidence, decisions, reports, and workflow records. On 2026-11-26, the Project Owner explicitly directed that PostgreSQL be the target relational database for GENI. This supersedes the earlier SQLite-first planning preference and removes SQLite from the active initial-engine selection. The PostgreSQL target is the accepted architectural direction. Production qualification, exact engine/driver/tool versions, transaction and concurrency strategy, and operational readiness remain gated by their respective evidence and approval requirements.

This ADR records the Project Owner's accepted PostgreSQL-first architectural direction. It does not approve a production implementation or waive the independent production, security, privacy, rights, workload, or operational gates.

## 2. Decision Question

What persistence architecture and selection criteria should govern the initial database, repository boundary, migration strategy, and future database portability?

## 3. Requirements and Constraints

### 3.1 Functional Requirements
- Use a relational model for strongly related domain records and integrity constraints.
- Keep domain/application logic independent of database-specific types and SQL dialects.
- Use explicit transaction boundaries for critical aggregate and workflow state transitions.
- Version schema changes and test forward migration, rollback or recovery, and backup/restore.
- Prove concurrency, async-access, and workload assumptions before selecting the initial engine.
- Preserve referential integrity, uniqueness, and audit-history requirements.

### 3.2 Technical Constraints
- PostgreSQL is the accepted target relational engine; production use remains gated by qualification and explicit production-readiness approval.
- SQLite is not an active implementation or comparison target for the initial GENI persistence layer.
- Repositories must preserve aggregate and transaction boundaries rather than simply wrap every table.
- External side effects require durable intent and reconciliation, not a long database transaction.

### 3.3 Business and Product Constraints
- The initial product remains text-based economic intelligence.
- The approach must support incremental implementation and traceable quality evaluation.
- Deferred technology and policy parameters remain unset unless explicitly selected through their applicable approval gates.

### 3.4 Security and Privacy Constraints
- External source content and model outputs are untrusted until validated.
- Apply least privilege to tools, services, and external integrations.
- Do not expose secrets or unnecessary protected content through ordinary logs.

### 3.5 Operational and Cost Constraints
- The initial deployment should avoid unnecessary distributed infrastructure.
- Operational cost and complexity must be measured against expected workload.
- Timeouts, retries, recovery, and observability must be explicitly designed.

### 3.6 Legal and Content-Rights Constraints
- Technical access to source content does not imply permission to store, process externally, transform, quote, or republish it.
- Applicable licensing, privacy, contract, and jurisdictional requirements must be reviewed before production use.

### 3.7 Explicit Non-Goals
- This ADR does not select unmeasured numeric thresholds or invent performance claims.
- This ADR accepts PostgreSQL as the target relational engine only; it does not select a provider, model, driver, ORM/query layer, migration tool, or production hosting service.
- This ADR does not replace the approval process defined in the ADR governance document.

## 4. Alternatives Considered

### 4.1 Alternative A — SQLite-first implementation (not selected)

**Description:** Select SQLite immediately and design the first release around its transaction and write-concurrency characteristics.

**Advantages:**
- Simple local deployment
- low operational overhead
- suitable for small single-node workloads.

**Disadvantages:**
- Single-writer constraints and concurrent-write behavior may limit throughput.

**Risks:**
- Workload growth may require early redesign or migration.

**Estimated Complexity:** Low initially

### 4.2 Alternative B — PostgreSQL-first implementation (owner-selected target)

**Description:** Use PostgreSQL from the first release and operate a client-server database.

**Advantages:**
- Stronger multi-client concurrency and mature operational capabilities.

**Disadvantages:**
- Requires database service operations, backups, access control, and deployment management.

**Risks:**
- Operational complexity may be premature for an early single-node product.

**Estimated Complexity:** Medium

### 4.3 Alternative C — Portable relational boundary with evidence-based engine selection (superseded)

**Description:** Define relational contracts, repositories, migrations, and transaction semantics first; select SQLite or PostgreSQL after a workload and deployment proof.

**Advantages:**
- Avoids premature commitment while preserving explicit selection criteria.

**Disadvantages:**
- Requires a comparative proof-of-concept and careful avoidance of false portability claims.

**Risks:**
- Abstraction can hide engine-specific behavior if tests are inadequate.

**Estimated Complexity:** Medium

## 5. Evaluation and Comparison

The comparison is qualitative and reflects architectural fit, not measured performance or cost.

| Evaluation Criterion | SQLite-first implementation | PostgreSQL-first implementation | Portable relational boundary with evidence-based engine selection |
|---|---|---|---|
| Initial operational simplicity | High | Medium | High with selected engine |
| Concurrent write capacity | Limited by design | High | Measured before selection |
| Transactional capabilities | Adequate for constrained workloads | Strong | Must be proven |
| Migration portability | Low to Medium | Medium | Designed and tested, not assumed |
| Operational burden | Low | Medium to High | Depends on selected engine |

The principal evaluation priorities are:
- Use a relational model for strongly related domain records and integrity constraints.
- Keep domain/application logic independent of database-specific types and SQL dialects.
- Use explicit transaction boundaries for critical aggregate and workflow state transitions.
- Version schema changes and test forward migration, rollback or recovery, and backup/restore.

Unmeasured latency, throughput, quality, and cost are intentionally left unspecified.

## 6. Recommended Decision

**Recommended Alternative:** Alternative B — PostgreSQL-first implementation, explicitly selected by the Project Owner on 2026-11-26.

Implement the persistence boundary against PostgreSQL only: repository contracts, UnitOfWork, versioned migrations, database constraints, and PostgreSQL-specific integration tests. Do not introduce SQLite as a second supported engine or maintain a dual-dialect abstraction merely for hypothetical portability. Before production activation, qualify PostgreSQL against the approved workload profile and mandatory correctness, concurrency, async, migration, backup/restore, recovery, security, and operational checks in GENI-ADR-005-POC-001. Exact PostgreSQL version, driver, query/ORM layer, migration tool, async strategy, isolation/locking approach, pool configuration, and deployment topology remain open until supported by qualification evidence.

**Rationale:**
- Records the Project Owner's explicit PostgreSQL direction.
- Provides a client-server relational engine for concurrent application access and mature operational controls.
- Keeps domain/application contracts independent of database-specific implementation details without promising cross-engine portability.
- Makes production readiness dependent on reproducible PostgreSQL-specific evidence.

**Assumptions:**
- PostgreSQL is the sole target for initial persistence implementation.
- Workload, concurrency, availability, retention, RPO/RTO, hosting, and budget values remain unknown until explicitly approved.
- Relational integrity, transaction consistency, and recoverability take precedence over unmeasured performance claims.

**Deferred Questions:**
- Exact PostgreSQL version and supported upgrade policy.
- Driver and ORM/query-layer selection.
- Migration tool and execution policy.
- Async access, transaction isolation, lock/fencing strategy, and connection-pool limits.
- Quantitative throughput, concurrency, availability, RPO/RTO, and retention targets.

The architectural direction is Accepted. Acceptance is not production authorization; production qualification and operational approval remain separate gates.

## 7. Final Decision

**Selected Alternative:** Alternative B — PostgreSQL-first implementation (Project Owner direction recorded 2026-11-26)  
**Decision Status:** Accepted
**Decision Owner:** Project Owner  
**Approved By:** Project Owner
**Approval Date:** 2026-11-26

**Decision Rationale:** The Project Owner explicitly selected and accepted PostgreSQL as the target database. This direction does not establish measured capacity or production readiness; those claims remain subject to PostgreSQL-specific correctness, workload, security, recovery, and operational qualification.

**Conditions or Restrictions:**
- PostgreSQL is the sole target for new persistence implementation; do not add a parallel SQLite adapter.
- Production activation requires passing the PostgreSQL qualification gates and separate explicit production-readiness approval.
- Do not treat deferred versions, drivers, migration tools, async strategies, or numeric workload targets as approved implementation values.
- Database-specific implementation must remain behind infrastructure boundaries.

## 8. Consequences and Trade-Offs

### 8.1 Positive Consequences
- Establishes PostgreSQL as the single target for persistence implementation and removes ambiguity about a parallel SQLite path.
- Clarifies transactional and repository boundaries while keeping database-specific behavior inside infrastructure adapters.
- Makes migration, concurrency, backup, restore, and recovery qualification explicit and testable.

### 8.2 Negative Consequences
- PostgreSQL introduces database-service operations, access control, monitoring, backup, restore, upgrade, and maintenance responsibilities that are heavier than an embedded database.
- Production readiness cannot be claimed until the PostgreSQL-specific PoC evidence is supplemented by approved workload thresholds, production tooling, security, recovery, and operational qualification.
- Exact driver, query/ORM layer, migration tool, async strategy, and transaction/locking configuration remain open and must be selected from reproducible evidence.

### 8.3 Technical Trade-Offs
The recommendation favors deliberate portability of logical contracts, not lowest-common-denominator SQL. Database-specific features may be used behind infrastructure boundaries when justified and tested. Switching engines later remains a planned migration project, not an automatic consequence of repository abstraction.

### 8.4 Operational Consequences
The selected engine must have documented backup, restore, monitoring, migration, concurrency, and upgrade procedures. Production capacity must be monitored against the original workload assumptions.

### 8.5 Product and Business Consequences
Database choice should not change user-facing domain semantics or the traceability of events and reports.

### 8.6 Risks and Mitigations
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| False portability | Medium | High | Run repository contract tests and document engine-specific behavior. |
| Unqualified PostgreSQL activation | Medium | Critical | Keep production activation blocked until the PostgreSQL PoC passes its correctness, workload, recovery, security, and operational gates and this ADR is formally accepted. |
| Operationally premature PostgreSQL | Low to Medium | Medium | Compare operational capacity and deployment constraints. |
| Migration drift | Medium | High | Version migrations, review schema changes, and test clean installs. |

## 9. Impact on Architecture and Documentation

### 9.1 Affected Components
- Repository implementations
- UnitOfWork / transaction boundary
- Migration tooling
- WorkflowOrchestrator
- Persistence adapters

### 9.2 Affected Data Models and Interfaces
- All relational domain entities
- Migration history
- Transaction and processing records

### 9.3 Affected Documents
- docs/02-component-architecture-and-interfaces.md
- docs/03-data-model-and-storage-design.md
- docs/04-implementation-plan-and-roadmap.md

### 9.4 Related ADRs
| ADR ID | Relationship | Explanation |
|---|---|---|
| GENI-ADR-016 | Depends on / Related to | Defines persistence consistency, async execution, idempotency, and recovery. |
| GENI-ADR-001 | Related to | The event-centric domain model determines relational aggregates and relationships. |
| GENI-ADR-002 | Related to | Deduplication and event matching require reliable unique constraints and transactions. |

These relationships do not imply that any related ADR's production, rights, privacy, or capability gates have been satisfied.

## 9.1 Required persistence proof-of-concept protocol

The PostgreSQL qualification test method, workload-profile template, mandatory correctness/failure matrix, measurement controls, decision method, and evidence-artifact requirements are defined in GENI-ADR-005-POC-001, `docs/adr/evidence/GENI-ADR-005-persistence-proof-of-concept-protocol.md`.

The latest verified exact-main executable baseline is `f8ed6d63ef0d1dfeb1ac9f6578460a0db55fe119` (2026-12-27). Application CI run `52093955791` passed 415 tests with lockfile verification, Ruff, and strict mypy. Documentation Validation run `52093955801` succeeded. PostgreSQL 18.7 / Python 3.15 disposable PoC run `52093955906` passed 88 tests in 18.748 seconds and uploaded artifact `17970305384` (SHA-256 `904fc5dcd7f91856738ff153e3e205e7003665b7a2a1de829d2e7137d77aab93`). The exact-main PoC exercises migration, integrity, transaction, concurrency, idempotency, lease/fencing, authorization/rights revocation serialization, backup/restore, least-privilege roles, and recovery behaviors using synthetic data and a disposable database. Application CI independently verifies the Python application/test suite; it is not PostgreSQL production qualification.

This exact-main result supersedes the older development-branch-only evidence previously cited in this section. All adapters/migrations remain isolated PoC experiments, not production schema or production infrastructure. The evidence does not establish an approved representative workload profile or numeric thresholds, production key custody/rotation, production retention enforcement, shared-object reference counting, derived-artifact invalidation, off-site/immutable protection, restore authorization, full cluster/tablespace/configuration/secret recovery, formal security review, or production toolchain approval. The ADR is Accepted; production qualification remains open.

The PoC tests the persistence semantics required by GENI-ADR-016, including atomic idempotency state, lease ownership, fencing, unknown-outcome recovery, and stale-worker rejection. GENI-ADR-016 is Accepted; the PoC provides implementation evidence against its requirements but does not authorize production durable execution or establish production qualification.

The evidence package must include raw results and failed runs, exact versions/configuration, workload profile, commit SHA, migration and backup/restore logs, and a reproducible qualification analysis. A narrative statement that a test passed without reproducible artifacts is insufficient.

The PoC may use a separately documented, disposable experimental stack to execute the qualification protocol. Candidate PostgreSQL, driver, query/ORM, migration, and async tools may be selected provisionally for the PoC only; their exact versions and rationale must be recorded as experimental evidence. Such selection does not approve those tools for the product, add them to production dependencies, or authorize production migrations. The PoC must be reproducible and isolated from production data, secrets, and services. The Project Owner has accepted ADR-005; after qualification, only an Accepted ADR may promote a candidate stack into the production implementation baseline.

---

## 10. Implementation Implications

### 10.1 Required Implementation Work
- Approve and complete the workload profile and predeclare mandatory thresholds using the GENI-ADR-005 PoC protocol.
- Implement an isolated PostgreSQL schema/migration prototype using the logical repository contracts and synthetic workload.
- Execute every applicable correctness/failure case in PoC-001 before considering performance results.
- Measure operation-class throughput/latency, lock contention, async behavior, resource use, migration, backup/restore, crash recovery, and operational effort under controlled and recorded configurations.
- Retain raw outputs, failed runs, exact environment/configuration, commit SHA, and a reproducible analysis; do not report unrun tests as passing.
- Document PostgreSQL-specific constraints and migration implications; PostgreSQL is the owner-selected target, while qualification and production acceptance remain pending.
- Permit provisional PostgreSQL/driver/query-layer/migration/async candidates only inside a disposable, separately scoped PoC environment; record exact versions and evidence, and do not promote them to production dependencies or architecture without separate production-tooling approval and qualification.

### 10.2 Migration or Compatibility Requirements
Existing data and implementation choices must be inspected before migration is designed. No production migration is claimed by this ADR. Any schema or interface migration must preserve historical traceability and must be tested from the current baseline.

### 10.3 Dependencies
- GENI-ADR-016 — Defines persistence consistency, async execution, idempotency, and recovery.
- GENI-ADR-001 — The event-centric domain model determines relational aggregates and relationships.
- GENI-ADR-002 — Deduplication and event matching require reliable unique constraints and transactions.

### 10.4 Implementation Sequence
1. Define critical aggregates, write sets, and transaction boundaries from the approved domain contracts.
2. Approve the PostgreSQL workload profile and predeclare mandatory thresholds before measurement.
3. Select and record a provisional PoC-only PostgreSQL toolchain; build an isolated, synthetic-data proof-of-concept without enabling production use.
4. Execute the correctness/failure matrix first; stop performance qualification if a hard correctness gate fails.
5. Measure concurrency, latency, locking, async behavior, recovery, and operational effort against the approved workload profile.
6. Retain reproducible artifacts and submit the results for formal ADR-005 acceptance; only after acceptance may the Project Owner promote and record exact production tooling and configuration.

### 10.5 Verification Requirements
- Test foreign keys, unique constraints, and transactional invariants against PostgreSQL.
- Simulate concurrent aggregate updates and workflow ownership using synthetic fixtures.
- Test crash recovery, backup consistency, restore, stale-worker fencing, and idempotent replay.
- Run migrations from an empty PostgreSQL database and from every supported prior schema.
- Verify repository contract behavior against the single supported PostgreSQL target; do not imply multi-engine support.

Implementation verification remains deferred subject to the documented implementation and capability gates and the corresponding capability is implemented.

## 11. Acceptance Criteria
| ID | Acceptance Criterion | Verification Method |
|---|---|---|
| AC-01 | PostgreSQL is qualified against an approved workload profile and documented operational requirements before production activation. | Review of GENI-ADR-005 PoC-001 evidence |
| AC-02 | Domain and application layers do not expose database-specific types. | Code review and dependency tests |
| AC-03 | Critical state transitions have explicit transaction boundaries. | Repository integration tests |
| AC-04 | Migrations are versioned and tested from empty and prior schemas. | CI migration tests |
| AC-05 | Backup and restore procedures are tested. | Recovery exercise |
| AC-06 | Portability claims are limited to behavior proven by repository contract tests. | Architecture review |
| AC-07 | The PostgreSQL qualification PoC is executed with an approved workload profile, predeclared thresholds, raw reproducible evidence, and all mandatory correctness gates. | Review of GENI-ADR-005 PoC-001 artifacts |
| AC-08 | The exact PostgreSQL version, driver, query/ORM layer, migration/async strategy, transaction model, and operational procedures are explicitly recorded only after separate production-tooling selection and qualification. | Accepted ADR plus approved production-tooling record |

Any quantitative threshold must be grounded in representative datasets, operational measurements, contractual requirements, or formal policy review.

## 12. Review and Reconsideration

### 12.1 Review Triggers
- Write concurrency exceeds measured initial capacity.
- Multi-process or multi-node deployment becomes necessary.
- Backup, recovery, or availability requirements change.
- The selected engine reaches end-of-life or loses required capabilities.

### 12.2 Review Schedule
**Review Date:** Not scheduled  
**Review Owner:** Project Owner

### 12.3 Reconsideration Conditions
Write concurrency exceeds measured initial capacity. Multi-process or multi-node deployment becomes necessary. Backup, recovery, or availability requirements change. The selected engine reaches end-of-life or loses required capabilities.

Reconsider this recommendation when its core assumptions are no longer valid or measured evidence demonstrates that it does not meet project requirements. A replacement decision must be recorded in a new or superseding ADR.

## 13. References and Supporting Evidence

The references below are internal project documents used to establish the current documented context. They are not claimed as empirical performance measurements or legal opinions.

| Reference | Type | Relevance |
|---|---|---|
| `docs/02-component-architecture-and-interfaces.md` | Internal | Defines repository and workflow boundaries. |
| `docs/03-data-model-and-storage-design.md` | Internal | Defines relational entities, integrity constraints, and transactions. |
| `docs/04-implementation-plan-and-roadmap.md` | Internal | Records PostgreSQL as the accepted target, subject to production qualification and separate tooling approval. |
| `GENI-ADR-016` | Internal | Defines persistence and recovery behaviors that constrain engine selection. |
| `docs/adr/evidence/GENI-ADR-005-persistence-proof-of-concept-protocol.md` | Internal evidence protocol and partial results | GENI-ADR-005-POC-001 v1.42 defines the reproducible workload, correctness/failure matrix, measurement controls, and required decision artifacts. The latest exact-main PoC run passed 113 tests on executable baseline `ce3941cbee2ac8b8edd46acb11357afb367538ca` (run `52120633078`, artifact `17981030852`) using the isolated disposable PostgreSQL 18.7 / Python 3.15 environment. The evidence remains correctness/recovery proof, not production qualification; workload/performance, production security/operations, and operational readiness remain open. |

External legal review, provider measurements, market-data coverage measurements, and model-quality benchmarks remain outstanding wherever relevant.

## 14. Decision History

| Version | Date | Status | Change Summary | Author or Reviewer |
|---|---|---|---|---|
| 1.0 | 2026-11-18 | Proposed | Initial proposal prepared for architecture review | AI Architecture Assistant |
| 1.1 | 2026-11-18 | Proposed | Standardized decision authority terminology to Project Owner, consistent with GENI-GOV-005. | AI Architecture Assistant |
| 1.2 | 2026-11-18 | Proposed | Aligned decision and review authority terminology with the Project Owner role defined in GENI-GOV-005. | AI Architecture Assistant |
| 1.3 | 2026-11-24 | Proposed | Added reproducible PoC protocol, predeclared workload/threshold requirements, correctness gates, and evidence-artifact criteria; database selection remains pending. | AI Architecture Assistant |
| 1.4 | 2026-11-24 | Proposed | Added the stable GENI-ADR-005-POC-001 identifier to the ADR evidence reference. | AI Architecture Assistant |
| 1.5 | 2026-11-26 | Proposed | Records the Project Owner-selected PostgreSQL target and PostgreSQL-specific qualification gate; production acceptance remains pending reproducible evidence. | AI Architecture Assistant |
| 1.6 | 2026-11-27 | Proposed | Removes stale SQLite-selection language and aligns consequences, implementation sequence, verification, and acceptance criteria with the owner-selected PostgreSQL target and its remaining qualification gates. | AI Architecture Assistant |
| 1.7 | 2026-11-27 | Proposed | References the explicit owner-approved workload-profile template in PoC-001 §3.2; numeric values and thresholds remain unset until Project Owner approval. | AI Architecture Assistant |
| 1.8 | 2026-11-27 | Proposed | Removes the PoC/production tooling-selection deadlock by allowing explicitly provisional, isolated PoC-only candidates while keeping production dependencies and architecture gated by formal ADR acceptance. | AI Architecture Assistant |
| 1.9 | 2026-11-27 | Proposed | Records the first 18-test PostgreSQL PoC evidence, including concurrent-write full-database backup/restore and the third migration, while explicitly retaining security, workload, performance, and formal production-acceptance gates. | AI Architecture Assistant |
| 2.0 | 2026-11-27 | Proposed | Records the latest successful 18-test run with private backup-file permissions and experimental authenticated encryption/tamper checks; production key management, retention, off-site protection, restore authorization, workload/performance qualification, and formal acceptance remain open. | AI Architecture Assistant |
| 2.1 | 2026-11-27 | Proposed | Records the successful 19-test run, including user-defined cluster-role and membership restoration into a clean PostgreSQL instance; full cluster recovery, secrets, tablespaces, production key management, retention, restore authorization, workload/performance qualification, and formal acceptance remain open. | AI Architecture Assistant |
| 2.2 | 2026-11-27 | Proposed | Records the successful 20-test run, including a dedicated read-only database backup identity that can dump and restore synthetic data without write, superuser, CREATEDB, or CREATEROLE privileges; production credential custody, retention, restore authorization, full cluster recovery, workload/performance qualification, and formal acceptance remain open. | AI Architecture Assistant |
| 2.3 | 2026-11-27 | Proposed | Refines the 20-test evidence to use distinct least-privilege backup and restore identities; restore is limited to an isolated database owned by the restore role, which cannot write to the source database. Production credential lifecycle, retention, off-site protection, restore authorization, full cluster recovery, workload/performance qualification, and formal acceptance remain open. | AI Architecture Assistant |
| 2.4 | 2026-11-27 | Proposed | Records the successful 21-test run and a PoC-only fail-closed retention planner; it does not implement deletion, scheduling, storage enforcement, or production retention values. Production credential lifecycle, owner-approved retention/enforcement, off-site protection, restore authorization, full cluster recovery, workload/performance qualification, and formal acceptance remain open. | AI Architecture Assistant |
| 2.5 | 2026-11-27 | Proposed | Records 24 passing test methods: 20 PostgreSQL integration methods and four standalone retention-policy unit tests. Adds strict metadata validation, future-date rejection, immutability expiry-boundary checks, and deterministic candidate ordering. No deletion, scheduling, storage enforcement, or production retention values are implemented. | AI Architecture Assistant |
| 2.6 | 2026-11-27 | Proposed | Records 25 passing test methods, including POC-22's synthetic failed-migration rollback check. Partial DDL and migration-history updates are rolled back together. Production migration tooling, rollback policy, recovery procedures, retention enforcement, and all remaining production qualification gates remain open. | AI Architecture Assistant |
| 2.7 | 2026-11-27 | Proposed | Records 26 passing test methods, including POC-23's idempotent reapplication of migrations 001–003 with unchanged migration history and timestamps. Production migration tooling, rollback/recovery policy, retention enforcement, and all remaining production qualification gates remain open. | AI Architecture Assistant |
| 2.8 | 2026-11-27 | Proposed | Reconciles the evidence reference table with the latest 26-test PoC result and explicitly identifies POC-22 migration rollback and POC-23 migration reapplication idempotency; production qualification and formal acceptance remain open. | AI Architecture Assistant |
| 2.9 | 2026-11-27 | Proposed | Updates the evidence register to the latest 30-test PoC run and POC-24 through POC-27; records the exact run, commit, artifact, and digest. The ADR remains Proposed and production qualification remains incomplete. | AI Architecture Assistant |
| 3.0 | 2026-11-27 | Proposed | Records the 31-test PoC run and POC-28's atomic synthetic legacy Article revision backfill candidate. | AI Architecture Assistant |
| 3.1 | 2026-11-27 | Proposed | Refreshes the evidence register to the reproducible 32-test run `45963235373` / artifact `15182595241`; adds POC-29 concurrent ArticleRevision append/current-pointer compare-and-swap evidence. Production qualification and formal ADR acceptance remain open. | AI Architecture Assistant |
| 3.2 | 2026-11-27 | Proposed | Synchronizes the evidence reference with GENI-ADR-005-POC-001 v1.25 and the successful 32-test PostgreSQL 18.7 / Python 3.15 run `45980652401` on commit `fd30de42a32c577ca8745055355583e8b0baa30a` (artifact `15189785653`). Production qualification, workload thresholds, security/operations, and formal ADR acceptance remain open. | AI Architecture Assistant |
| 3.3 | 2026-11-27 | Proposed | Refreshes the PoC evidence reference to protocol v1.26 and the successful exact-current-main run `45981896934` on commit `1a02755f8356aa2263246c9c08ab13bfdd41bc70` (32 test methods; artifact `15189922078`). The rerun verifies the current code snapshot only; production qualification, workload thresholds, security/operations, and formal ADR acceptance remain open. | AI Architecture Assistant |
| 3.4 | 2026-11-27 | Proposed | Refreshes the evidence reference to protocol v1.27 and the successful 32-method PostgreSQL 18.7 / Python 3.15 PoC run `45982963505` on snapshot `7714cb393a0340cd4b117e9edcc3d8ba70d9a1a7` (artifact `15189763965`). This is isolated correctness evidence only; workload/performance, production security/operations, and formal ADR acceptance remain open. | AI Architecture Assistant |
| 3.5 | 2026-11-27 | Proposed | Synchronizes GENI-ADR-005-POC-001 v1.28 with the successful 33-test PostgreSQL 18.7 / Python 3.15 run `45983781671` on snapshot `4ce279e7786270475ae2618c484f2404c47b82a4` (artifact `15190297773`), including POC-30 deferred ArticleRevision-owner FK create-order evidence. Production qualification, workload/performance, security/operations, and formal ADR acceptance remain open. | AI Architecture Assistant |
| 3.6 | 2026-11-27 | Proposed | Refreshes GENI-ADR-005-POC-001 to v1.29 and re-verifies all 33 PoC methods on snapshot `4cd09ad5203552d0b2df851ad0aa76f892779c20` (run `45984540878`, artifact `15191416174`). | AI Architecture Assistant |
| 3.7 | 2026-11-27 | Proposed | Synchronizes GENI-ADR-005-POC-001 v1.30 with the successful 34-method PostgreSQL PoC run `45990509038` on source-code snapshot `962ab7ed99f1653e027deb731ee48d7e74a98a8a` (artifact `15193098149`). Adds POC-31 concurrent same-key idempotency claim/replay and one-time domain-effect evidence. Production qualification, workload thresholds, production security/operations, and formal ADR acceptance remain open. | AI Architecture Assistant |
| 3.8 | 2026-11-27 | Proposed | Synchronizes GENI-ADR-005-POC-001 v1.31 with the successful 36-method PostgreSQL PoC run `45991426435` on source-code snapshot `d4867a29f75a1d504e13dad67b292cd16d1724c3` (artifact `15193857191`). Adds POC-32 interrupted idempotency-claim rollback and POC-33 expired-lease takeover/fencing evidence. Production qualification, workload thresholds, security/operations, and formal ADR-005/ADR-016 acceptance remain open. | AI Architecture Assistant |
| 3.9 | 2026-11-27 | Proposed | Synchronizes GENI-ADR-005-POC-001 v1.32 with the successful 37-method PostgreSQL PoC run `45992353372` on source-code snapshot `4aa5fd0d0b6bfcd3b4f239ed2fbad0f323cfa9f6` (artifact `15194047538`). Adds POC-34 unknown external outcome reconciliation and the PoC-only operation/attempt guard migration 007. Production qualification, workload thresholds, security/operations, and formal ADR-005/ADR-016 acceptance remain open. | AI Architecture Assistant |
| 4.0 | 2026-11-27 | Proposed | Synchronizes GENI-ADR-005-POC-001 v1.33 with the successful 37-method PostgreSQL PoC run `45993074511` on source-code snapshot `dd7d69e2b97cbf89c3ab1eda656964283a3aca9e` (artifact `15195155946`). Strengthens POC-34 with database-managed unknown-outcome transition, reconciliation gate, and terminal-state enforcement through PoC-only migrations 007–008. Production qualification, workload thresholds, security/operations, and formal ADR-005/ADR-016 acceptance remain open. | AI Architecture Assistant |

**End of ADR**


| 4.1 | 2026-11-27 | Proposed | Synchronizes the PoC evidence reference with GENI-ADR-005-POC-001 v1.36 and the successful exact-main 41-method freshness rerun on commit `cb258297a4568e6eec2083a0803e36caf61198e1` (run `46001262732`, artifact `15198735753`). The rerun adds no PoC scope; production qualification, workload/performance thresholds, security/operations, and formal ADR-005/ADR-016 acceptance remain open. | AI Architecture Assistant |
| 4.2 | 2026-11-29 | Proposed | Synchronizes the evidence reference with GENI-ADR-005-POC-001 v1.39 and the successful exact-main 63-method rerun on commit `8b533a7de0b291a287d688b379478e5183db46fc` (run `46258807475`, artifact `15308459861`). The PoC remains isolated and partial; production qualification, approved workload/performance thresholds, security/operations, production adapters, and formal ADR-005/ADR-016 acceptance remain open. | AI Architecture Assistant |
| 4.3 | 2026-12-02 | Proposed | Synchronizes the evidence reference with GENI-ADR-005-POC-001 v1.40 and the 77-method/14-migration development-branch PoC run `46822325423` on commit `4d70696fa08981bf100d71f15a0a100c8dde5137` (artifact `15575044723`). Explicitly marks the direct-main port's exact-main CI/PoC verification as unconfirmed. Production qualification, workload/performance thresholds, security/operations, production adapters, and formal ADR-005/ADR-016 acceptance remain open. | AI Architecture Assistant |
| 4.4 | 2026-12-27 | Proposed | Refreshes the evidence record to exact-main executable commit `f8ed6d63ef0d1dfeb1ac9f6578460a0db55fe119`: Application CI passed 415 tests, Documentation Validation succeeded, and PostgreSQL 18.7 / Python 3.15 disposable PoC passed 88 tests (artifact `17970305384`). Clarifies that this verifies the main-branch PoC but does not establish workload qualification, production operations, or formal ADR acceptance. | AI Architecture Assistant |
| 4.5 | 2026-12-27 | Proposed | Synchronizes the internal evidence reference to PoC protocol v1.42 and the latest exact-main 88-test / 18-migration PostgreSQL run `52094170988` (artifact `17969039258`), replacing stale development-branch-only evidence. All production qualification and formal acceptance gates remain open. | AI Architecture Assistant |
| 4.6 | 2026-12-27 | Accepted | Records the Project Owner's acceptance of this architectural direction; production and capability gates remain separate. | Project Owner |
| 4.7 | 2026-12-27 | Accepted | Removes stale proposal/pre-acceptance wording from the current ADR body and distinguishes accepted PostgreSQL target direction from independent production qualification and activation gates. | AI Architecture Assistant |
| 4.8 | 2026-12-27 | Accepted | Aligns the GENI-ADR-016 cross-reference with its Accepted status and clarifies that PoC evidence does not authorize production durable execution. | AI Architecture Assistant |


### Approval Record

**Approval Record — 2026-12-27**

- **Decision:** Accepted.
- **Decision authority:** Project Owner.
- **Approval basis:** Explicit Project Owner instruction in this conversation: approve the ADRs and proceed without further approval prompts.
- **Scope:** Acceptance applies to the architectural direction and constraints recorded in this ADR, including its explicit fail-closed boundaries and non-goals. It does not constitute implementation completion, production readiness, legal advice or legal compliance certification, a third-party licence or authorization, a provider contract, an operational SLO/workload selection, or activation of gated capabilities.
- **Open inputs:** Any explicitly unresolved provider, jurisdiction, retention, workload, threshold, authorization, cost, or operational parameter remains unset and must be resolved through its stated gate before the dependent capability is enabled.
