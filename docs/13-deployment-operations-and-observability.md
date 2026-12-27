# GENI-OPS-013 — Deployment, Operations, and Observability

**Project:** Global Economic News Intelligence  
**Document ID:** GENI-OPS-013  
**Version:** 1.15  
**Status:** Draft — Under Architecture Review  
**Owner:** Project Owner  
**Last Updated:** 2026-12-27

---

## 1. Purpose and Status

Defines operational architecture and readiness requirements for deployment, observability, backup/recovery, incident response, and procedures. It does not select a cloud, host, database, container platform, or production topology. The initial product is text-first; distributed infrastructure/microservices require measured need and an accepted ADR.

## 2. Environment Separation

Distinguish Development, Test/CI, Staging, and Production. Use isolated credentials and controlled fixtures in CI; production-like but non-publishing configuration in staging; restricted access, protected secrets, monitored workloads, and approved content policies in production. Never copy production secrets or restricted data into developer/CI environments.

## 3. Logical Runtime Responsibilities

Provide logical capabilities required by approved workflows: application/API entry points if exposed; scheduled acquisition; bounded workflow/background processing; persistence/migrations; LLM/provider adapters with budgets/deadlines; review/publication coordination; observability/health controls.

Whether these run in one process, separate workers, containers, or managed services remains a deployment decision. Minimize initial complexity while preserving durable work state, idempotency, and recovery.

## 4. Configuration and Release

Configuration is typed, validated, environment-specific, and versioned where it affects domain behavior. Inject secrets through protected mechanisms; never commit them. Startup fails clearly for invalid required configuration; unsafe defaults must not enable public or privileged behavior.

A release identifies source commit, artifact, dependency lock state, schema/migration version, policy/config versions, and evaluation results. Use repeatable deployment, pre-checks, migration compatibility review, health verification, and rollback/forward-fix plan. Destructive migrations require verified backup and recovery plan.

## 5. Observability

Structured logs include timestamp, severity, component, environment, correlation ID, workflow/run/step IDs, outcome, duration, retry class, and safe error code. Exclude credentials, tokens, full article bodies, raw provider payloads, and unnecessary personal data.

Define metrics for acquisition success/failure/freshness; queue depth/age/throughput/duration/retries; event matching and review volumes; LLM calls/latency/tokens/cost provenance/budget denials/fallback; publication/delivery/unknown outcomes/reconciliation backlog; database health/transaction failures/storage/backups; and security events/authorization denials/rate limits. Every metric has owner, definition, cardinality policy, and dashboard/alert purpose. High-cardinality IDs belong in logs/traces, not unbounded metric labels.

Trace/correlation should connect acquisition, normalization, article processing, event resolution, evidence assessment, report generation, publication decision, and delivery. Preserve causation across async boundaries; no secrets or unrestricted source content in trace attributes.

## 6. Health and Alerts

Separate liveness, readiness, and functional health. A single source outage need not make the entire application unready; expose component-level degradation. Candidate alerts include critical-source staleness, sustained acquisition failures, queue-age growth, repeated workflow failures, database integrity errors, budget exhaustion/cost drift, provider outage, unresolved publication outcomes, failed backup/restore, rights-revocation propagation failure, and security incidents.

Thresholds, windows, escalation, and on-call responsibilities derive from measured objectives and operating capacity, not invented here.

## 7. Reliability, Backup, and Recovery

Preserve durable workflow state and GENI-ADR-016 idempotency/reconciliation. Define/test backup scope/frequency/encryption/access/retention; restore and integrity verification; interrupted workflow recovery; external-operation reconciliation; replay without duplicate side effects; migration recovery; and rights-driven restriction/deletion across storage, caches, indexes, queues, derived artifacts, and supported processors.

Project Owner selects RPO/RTO after workload, data criticality, and cost are understood. Do not publish unsupported guarantees.

### 7.1 Backup protection requirements

A production backup procedure must define and verify all of the following before activation:

- **Scope:** database contents, schema/migration history, required cluster-level roles and grants, tablespaces/configuration where applicable, and the separate evidence needed to reconstruct the service. A per-database logical dump does not by itself preserve cluster-global objects.
- **Creation:** use a supported, repeatable backup mechanism with a consistent database snapshot. Record source database identity, server version, schema/migration version, source commit, start/end time, outcome, and artifact identifier without recording secrets or restricted row content.
- **Confidentiality and integrity:** protect backup data with authenticated encryption using an approved key-management process. Verify integrity/authenticity before decryption or restore. Encryption keys must not be stored beside backups or in logs; define custody, access, rotation, revocation, and recovery of keys separately from backup retention.
- **Access:** use dedicated least-privilege backup and restore identities. Restrict filesystem/object-store permissions, administrative access, download, and restore operations; audit access and denied attempts. Separate backup creation from approval to restore into an exposed environment.
- **Retention and resilience:** define owner-approved frequency, retention, deletion, off-site/independent failure-domain copies, immutability where required, and disposal evidence. Do not invent retention periods or recovery objectives. Retention automation must fail closed when policy is absent or invalid, preserve legal holds and active immutability windows, and maintain the approved minimum number of verified copies. A candidate planner is not deletion authorization; every deletion must be separately authorized and auditable.
- **Monitoring:** alert on missed, incomplete, unexpectedly small, unverifiable, or expired backups; record backup age, duration, size, integrity result, and restore-test status.

### 7.2 Restore and recovery procedure

A restore must first target an isolated environment with no production traffic or external side effects. Verify artifact identity and authenticated integrity before decryption. Restore database objects and required cluster-global objects using an explicitly reviewed ownership/privilege plan; do not silently discard or broaden grants. Treat the database dump and cluster-global dump as separate recovery artifacts. Restore user-defined roles and memberships into an isolated target before restoring database ACLs; retain or deliberately map the destination bootstrap administrator, and never import role passwords from a no-password globals dump. Validate role attributes and memberships, then separately validate tablespaces, configuration, extensions, ownership, grants, and any external identity dependencies. Do not expose the restored instance until the full target-specific recovery manifest is reconciled. Apply only the migration path approved for the target release, then verify schema history, database constraints, application-level invariants, and representative reads/writes. Reconcile privacy deletion/restriction tombstones and external-operation ledgers before data is exposed or processing resumes. Quarantine any unresolved reconciliation result and require the authorized operator's recorded sign-off. Preserve the restore logs and verification evidence.

A failed or interrupted restore must not be treated as successful because the database process is accepting connections. Define cleanup of partial targets, safe retry behavior, escalation, and rollback/forward recovery before operational use.

### 7.3 Current PostgreSQL PoC evidence boundary

The latest verified exact-main PostgreSQL 18.7 / Python 3.15.3 disposable PoC ran on repository HEAD `effc2d44c9432fab839965b0c28158744c3a600b`; the executable code/test baseline is `5a1cae5d4ded3967f2eb076e2e2622e2a0a2bfa2` (the intervening main commit is documentation-only). PostgreSQL PoC run `52105332337` passed **105 tests in 20.771 seconds** and uploaded artifact `17973779397` (SHA-256 `b9e963abf6a18e57ef7487442af243acf830b81cebbae2eb2a7946b64f890b62`). On the same exact HEAD, Application CI `52105332327` passed 415 tests with lockfile verification, Ruff, and strict mypy; Documentation Validation `52105332321` passed 23 validator tests and repository-wide checks.

The current PoC evidence includes:
- POC-14: migration upgrade from the initial schema preserves existing source, article, and decision rows.
- POC-15: a logical database dump runs during concurrent application activity; a 50,000-row synthetic payload is restored into an isolated database, and application rows plus migration history are verified. The test exercises a disposable encrypted/authenticated backup envelope, file permissions, wrong-key rejection, and ciphertext-tampering detection.
- POC-16 and POC-41: a fresh process observes committed state after restart; a hard-killed worker's uncommitted claim/effect rolls back, after which a fresh worker safely retries.
- POC-19: user-defined roles and memberships are restored into a clean instance of the pinned PostgreSQL image while retaining its bootstrap administrator.
- POC-20: separate least-privilege backup and restore identities are tested; the backup identity can dump but cannot write application rows, and the restore identity is scoped to the isolated target.
- POC-22 through POC-24: failed migration DDL and history roll back together, migration reapplication preserves history/timestamps, and concurrent migration runners serialize correctly.
- POC-52 through POC-55: recovery outcomes, provider-error safety, heartbeat renewal, and stale-worker fencing are exercised.

These results are isolated, synthetic PoC evidence only. They do not qualify production backup encryption or KMS/HSM custody, key rotation/revocation, off-site or immutable storage, production credential provisioning, restore authorization, tablespace/configuration recovery, full-cluster recovery, privacy-ledger reconciliation, real object-store deletion, production recovery scheduling, monitoring, operator procedures, or an approved RPO/RTO. The ephemeral test passphrase is not a production key-management design. Production persistence and operational activation remain gated by GENI-ADR-005/016 and the applicable owner, security, privacy, and operational approvals.

## 8. Capacity and Cost

Measure source count/poll frequency, throughput, payload size, concurrency, database growth, indexing/embedding workload, LLM tokens/cost, provider quotas, and delivery volume. Start with bounded concurrency, queue limits, per-source/provider limits, request-size limits, deadlines, and budgets. Scale out only when evidence shows the simpler deployment cannot meet an approved objective.

### 8.1 Versioned workload profile worksheet

**Profile ID:** GENI-WORKLOAD-001  
**Profile version:** 0.1  
**Status:** Draft worksheet — no workload or capacity targets approved  
**Owner:** Project Owner  
**Prepared:** 2026-12-27  
**Scope:** Future production workload definition; not a deployment authorization

The fields below are deliberately unset. CI test counts, test durations, synthetic row counts, and disposable-PoC throughput are not substitutes for owner-approved workload assumptions. Do not infer values or convert the PoC into capacity claims.

| Dimension | Required definition / unit | Current value | Decision status |
|---|---|---|---|
| Enabled service scope | Capabilities included in the first production workload | UNSET | Owner decision required |
| Active sources | Count, source classes, and jurisdiction/region | UNSET | Owner decision required; collection disabled |
| Collection schedule | Poll frequency, burst and backfill policy | UNSET | Owner decision required; collection disabled |
| Article intake | Average and peak articles per day; burst window | UNSET | Owner decision required |
| Payload size | Average, p95 and maximum metadata/content bytes | UNSET | Owner decision required |
| Event/evidence volume | New and updated records per day | UNSET | Owner decision required |
| Analysis/report volume | Runs and immutable report versions per day | UNSET | Owner decision required; production analysis/reporting disabled |
| Read/write profile | Operation mix, average rate and peak rate | UNSET | Owner decision required |
| Concurrency | Simultaneous API clients, transactions and workers | UNSET | Owner decision required |
| Data growth | Initial database size and expected daily/monthly growth | UNSET | Owner decision required |
| Retention | Per-category retention, legal holds and deletion lag | UNSET | Rights/privacy policy and owner decision required |
| Availability | Service objective, measurement window and exclusions | UNSET | Owner decision required |
| Recovery point | RPO and the data-loss measurement boundary | UNSET | Owner decision required |
| Recovery time | RTO, service restoration boundary and verification steps | UNSET | Owner decision required |
| Backup policy | Frequency, copy count, retention, off-site and immutability requirements | UNSET | Owner decision required |
| Restore exercise | Frequency, target environment and integrity criteria | UNSET | Owner decision required |
| Data location | Hosting region, residency and transfer boundaries | UNSET | Owner/security/privacy review required |
| Cost envelope | Infrastructure, storage, backup and provider budget limits | UNSET | Owner decision required |
| Evidence window | Representative observation period, dataset and provenance | UNSET | Owner decision required |

Before a capacity experiment can be interpreted, the owner-approved profile must define the workload, the benchmark must record exact commit/image/dependency/configuration and test-data shape, and results must report distributions (including tail latency), errors, resource use and limitations. Any proposed acceptance threshold must be recorded with rationale and approval before the corresponding qualification run. Until then, measurements are exploratory only and all capacity, availability, RPO and RTO claims remain unset.

### 8.2 Exploratory synthetic PostgreSQL benchmark

The repository provides a separate, manually dispatched workflow named PostgreSQL synthetic benchmark. It runs only against a fresh disposable PostgreSQL 18.7 service database and creates a uniquely named temporary schema. The operator must explicitly supply the synthetic row count, write batch size, writer concurrency, and indexed lookup sample count; there are no production-derived defaults or pass/fail performance thresholds.

The run reports the commit, Python/psycopg/PostgreSQL versions, pinned image digest, dataset parameters, committed write-batch p50/p95/p99/mean latency, aggregate write throughput, indexed source-identity lookup p50/p95/p99/mean latency, database-wide size before/after, and schema/table/index size. The synthetic lookup key mirrors the repository identity contract: source_id, canonical_source_identifier, and normalization_version; canonical_url is stored only as a secondary hint and is not part of the unique key. It also records errors and schema-cleanup outcome in a machine-readable JSON artifact. The temporary schema is dropped after measurements. Database-wide growth is contextual only because it can include objects outside the benchmark schema.

This benchmark is exploratory and non-gating. It is not a production workload profile, capacity forecast, latency SLO, database-selection decision, or qualification result. A run must record its exact parameters and environment; comparisons are meaningful only when those conditions are sufficiently comparable. Project Owner workload, retention, availability, RPO/RTO, and cost decisions remain UNSET until explicitly supplied and approved.

## 9. Runbooks and Incident Management

Maintain runbooks for provider/source failure and credential rotation; queue backlog/stuck workflow; backup/restore/migration/integrity; LLM outage/budget exhaustion; publication timeout/duplicate risk/reconciliation; rights revocation/deletion; security incident; and release rollback.

Each runbook states trigger/severity, prerequisites, authorized operator, safe diagnostics, recovery action, verification, escalation, and audit evidence. Destructive or externally visible actions require explicit authorization.

## 10. Production Readiness Gate

Require documented topology; environment/secret controls; tested migrations/rollback; dashboards/actionable alerts; backup and successful restore evidence; recovery/reconciliation exercises; security/rights checks; assigned runbook owners; capacity/cost measurements; and release evaluation evidence. Document presence alone does not complete a gate: cite an actual test, operational artifact, or accepted exception.

## 11. Open Decisions

Hosting model/region/network; process/worker/scheduler; database/backup tooling under GENI-ADR-005; monitoring/logging/tracing providers; RPO/RTO/service objectives/on-call; deployment/migration strategy; and log/trace/evaluation retention. Resolve using workload evidence and approval where architecture changes.

## 12. Related Documents

Documents 04, 08, 09, and 12; GENI-ADR-005, 013, 016, and 017.

## 13. Privacy Operations Runbooks

These runbooks are required before enabling personal-data processing in production. Each identifies an authorized owner, trigger/severity, prerequisites, approval boundary, safe diagnostics, execution, target-level verification, escalation and retained evidence.

### 13.1 Data-subject request

Intake through the approved channel; verify identity/authority; determine scope under approved jurisdictional policy; run lineage-backed discovery; review holds/exceptions with authorized humans; execute actions idempotently; reconcile every target; prepare a safe response; record dispatch and closure. Never infer statutory deadlines or exemptions.

### 13.2 Provider/model deletion and restriction

Discover provider requests through PersonalDataLineage and LLM usage metadata; verify current provider deletion capability and contract posture; submit authorized action; capture external reference/acknowledgement; retry only under safe idempotency/reconciliation; mark unavailable or unverifiable outcomes explicitly. Local deletion does not prove provider deletion.

### 13.3 Backup restore reconciliation

Before restored data is exposed or reprocessed, replay deletion/restriction tombstones and action ledger against restored stores, caches and derived artifacts. Produce reconciliation evidence, quarantine unresolved targets and require authorized sign-off before traffic resumes. Exercise on a representative restore.

### 13.4 Privacy incident and transfer control

Contain suspected disclosure/unauthorized transfer; preserve minimized evidence; identify affected purposes, records, processors and regions through lineage; revoke credentials/authorization as appropriate; engage designated privacy/legal owner to assess notification obligations under applicable law; document decisions and corrective actions. Do not invent notification deadlines.

Runbook publication is not evidence of successful exercise. See Documents 02, 03, 08, 09, 12 and 14; GENI-ADR-020.

---

**Document ID:** GENI-OPS-013  
**Version:** 1.15  
**Status:** Draft — Under Architecture Review  


**Revision Note (v1.3):** Adds explicit cluster-global role/membership restore guidance and records the POC-19 evidence boundary. It distinguishes tested user-defined role recovery from untested tablespace, configuration, password/secret, and full-cluster recovery.

**Revision Note (v1.4):** Records POC-20's synthetic-data evidence for a read-only `pg_read_all_data` backup identity and clarifies that production credential lifecycle, retention enforcement, restore identity separation, and full cluster recovery remain untested.

**Revision Note (v1.5):** Clarifies the tested separation between the read-only backup identity and the target-scoped restore identity. The test does not approve production credential provisioning, rotation/revocation, restore authorization, or full cluster recovery.

**Revision Note (v1.6):** Adds the POC-21 retention-planning evidence boundary and fail-closed operational requirements. The planner does not delete backups, schedule work, or define production retention values; owner-approved retention and enforcement remain release gates.

**Revision Note (v1.7):** Records four standalone retention unit tests that run without PostgreSQL and validate malformed/future-dated metadata, immutability expiry boundaries, and deterministic ordering. The planner remains non-destructive; owner-approved production retention and enforcement remain release gates.

**Revision Note (v1.8):** Records POC-22's successful synthetic failed-migration rollback test. It verifies partial DDL and migration-history changes roll back together; production migration tooling, recovery procedures, and operator authorization remain open.

**Revision Note (v1.9):** Records POC-23's successful idempotent reapplication of migrations 001–003, preserving migration history and original timestamps. This does not approve production migration tooling or a production rollback strategy.

**Revision Note (v1.10):** Records the 77-method/14-migration development-branch PoC evidence for the retained-content lifecycle ledger, expiry and rights-change queueing, and database-clock lease fencing. Explicitly distinguishes the database outbox from actual object-storage deletion and records missing shared-object reference counting, derived-artifact invalidation, and production worker/reconciliation controls. Exact-main CI/PoC verification and production qualification remain open.

**End of Document**

**Revision Note (v1.11):** Refreshes exact-main PostgreSQL PoC evidence to commit `effc2d44c9432fab839965b0c28158744c3a600b` (executable baseline `5a1cae5d4ded3967f2eb076e2e2622e2a0a2bfa2`): 105 PostgreSQL tests passed in 20.771 seconds (run `52105332337`, artifact `17973779397`, SHA-256 `b9e963abf6a18e57ef7487442af243acf830b81cebbae2eb2a7946b64f890b62`); Application CI `52105332327` passed 415 tests and Documentation Validation `52105332321` passed 23 validator tests and repository-wide checks. Documents the current migration, backup/restore, least-privilege, cluster-global restore, crash-recovery and lease-fencing PoC evidence without implying production qualification. Adds the versioned workload-profile worksheet with all operational targets explicitly UNSET pending owner decisions.


**Revision Note (v1.12):** Adds a manually dispatched, non-gating synthetic PostgreSQL benchmark with explicit workload parameters, latency/throughput and storage-growth measurements, machine-readable evidence, and temporary-schema cleanup. No production workload or performance threshold is assumed.


**Revision Note (v1.13):** Corrects the controlled footer version after adding the exploratory benchmark protocol; all benchmark scope and non-gating boundaries remain unchanged.


**Revision Note (v1.14):** Records the benchmark harness and its seven helper tests, and clarifies that the manual workflow has not yet been run. No measured performance result, workload assumption, or production SLO is asserted.


**Revision Note (v1.15):** Aligns the benchmark schema and lookup measurement with the canonical source identity tuple `(source_id, canonical_source_identifier, normalization_version)` and explicitly excludes canonical_url from the unique lookup key. Exact-HEAD validation includes 113 PostgreSQL PoC tests; the manual benchmark remains undispatched and has no performance result.
