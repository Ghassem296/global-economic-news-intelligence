# GENI-ADR-005 Evidence — Persistence Proof-of-Concept Protocol

**Project:** Global Economic News Intelligence  
**Evidence ID:** GENI-ADR-005-POC-001  
**Related ADR:** GENI-ADR-005 — Initial Persistence Technology and Migration Strategy  
**Version:** 1.42
**Status:** Proposed PostgreSQL qualification protocol — production qualification not yet passed  
**Owner:** Project Owner  
**Prepared By:** AI Architecture Assistant  
**Last Updated:** 2026-12-27

---

## 1. Purpose and authority

This protocol defines a reproducible PostgreSQL qualification proof-of-concept (PoC). The Project Owner selected PostgreSQL as GENI's target relational engine on 2026-11-26; this protocol verifies whether the proposed PostgreSQL implementation satisfies the approved workload, correctness, recovery, security, and operational requirements before production activation.

It is a test plan, not test evidence, a benchmark result, or production approval. The engine direction is owner-selected, but no qualification result may be reported as measured until the test has actually run and its raw artifacts, environment, commit SHA, and analysis are retained.

The PoC supplies the evidence required for the Project Owner to complete formal acceptance of GENI-ADR-005. Passing this protocol does not automatically accept the ADR or authorize production deployment.

## 2. Questions the PoC must answer

1. Can the selected PostgreSQL version enforce the required relational integrity and append-only history?
2. Can PostgreSQL preserve the documented UnitOfWork write sets under success, conflict, cancellation, and injected failure?
3. What happens under the approved number of concurrent readers and writers, including lock contention and stale aggregate updates?
4. Can asynchronous application workers access PostgreSQL safely without blocking the event loop or exhausting connections?
5. Can idempotency, lease ownership, fencing tokens, and recovery survive process termination and competing workers?
6. Can a clean install, schema upgrade, backup, restore, and post-restore integrity check be repeated reliably?
7. Can the project reliably operate PostgreSQL, including deployment, security, monitoring, maintenance, backup, restore, and recovery?
8. Does PostgreSQL satisfy every approved workload and operational requirement without relying on unverified portability assumptions?

## 3. Preconditions: define the workload before measuring

### 3.1 Owner-selected PostgreSQL target

PostgreSQL is the Project Owner-selected target relational engine. The initial baseline remains a Single application instance and local/early-validation deployment; this is a planning topology, not a measured capacity or a production deployment authorization.

The Project Owner explicitly selected PostgreSQL as GENI's target relational engine on 2026-11-26. The initial qualification topology assumes a single application instance and local/early-validation deployment; any move beyond that topology requires an updated workload profile. This supersedes the earlier SQLite-first planning assumption. SQLite is not an active candidate or implementation target. The initial deployment topology, workload volumes, concurrent readers/writers, retention, availability, RPO/RTO, hosting, and budget must still be explicitly established; no numeric values may be invented.

The engine direction is an owner decision, not a measured capacity claim or production authorization. The PoC qualifies PostgreSQL itself and verifies that the selected configuration meets approved workload and operational requirements. The project must not introduce distributed infrastructure or numeric service guarantees without evidence.

No numeric article volume, concurrent-writer count, event/report volume, retention duration, availability target, RPO/RTO, hosting specification, or budget has been established in the available project decisions. These values remain unknown and must not be invented. The Project Owner must approve any numeric workload and operational thresholds before results are examined. If those figures remain unavailable, the PoC may complete correctness and operational-feasibility tests, but it cannot claim workload capacity or final production readiness.

The Project Owner must record a workload profile before running qualification measurements. Unknown values remain explicitly unknown; they must not be filled with convenient guesses.

The workload profile must identify the source and confidence of each value. Product aspirations are not workload measurements. If a mandatory target has not been approved, record it as an unresolved decision and do not declare a candidate compliant with it.

### 3.2 Workload-profile record template

Create one versioned workload-profile record before any qualification measurement. The following fields are mandatory. A field without an approved value must remain `UNSET — Project Owner input required`; do not substitute a convenient default or infer a numeric target from product aspirations.

| Profile field | Required content | Current state |
|---|---|---|
| Profile identity | Profile ID, version, owner, approval date, and evidence references for each approved value | UNSET |
| Deployment topology | Application instance count, worker topology, hosting model, and whether the local/early-validation baseline remains applicable | Single application instance is a planning baseline only; owner confirmation required |
| Article workload | Average and peak articles per day, burst window, payload-size distribution, source mix, and expected growth horizon | UNSET |
| Concurrent access | Concurrent readers, writers, background workers, and expected contention patterns | UNSET |
| Domain workload mix | Expected rates and proportions for article/revision writes, duplicate evaluation/decisions, event matching, evidence, analysis, report versions, and workflow state transitions | UNSET |
| Read workload | Critical query classes, read/write ratio, pagination patterns, and expected hot-key or skew behavior | UNSET |
| Dataset shape | Synthetic row counts by aggregate, relationship cardinalities, index expectations, and retained-data horizon | UNSET |
| Recovery objectives | Approved RPO, RTO, backup frequency, backup retention, restore target, and acceptable recovery intervention | UNSET |
| Availability and operations | Availability objective, maintenance window, monitoring/alerting expectations, and operator support capacity | UNSET |
| Resource and cost envelope | CPU, memory, storage/IOPS, network, hosting constraints, and approved recurring cost ceiling | UNSET |
| Correctness gates | Required outcomes for every POC-01 through POC-40 scenario; all are hard gates, not weighted scores | Defined in §5; owner approval of profile pending |
| Performance thresholds | Predeclared per-operation throughput and p50/p95/p99 latency limits, lock/retry limits, resource ceilings, and measurement duration/repetition policy | UNSET |
| Migration and recovery thresholds | Approved clean-install/upgrade, backup, restore, and crash-recovery limits | UNSET |

For every non-UNSET value, record its unit, source, confidence, owner, and rationale. Distinguish measured workload observations from estimates and product requirements. Any estimate must be explicitly labeled and approved; it must not be represented as measured evidence.

The workload profile must be approved before benchmark results are collected or examined. If the owner has not approved numeric workload or performance thresholds, correctness and operational-feasibility experiments may be recorded separately, but no workload-capacity or final production-readiness claim may be made. Updating the workload profile after seeing results requires a new profile version and a documented reason; thresholds must not be retrofitted to make an observed result pass.

## 4. Candidate implementations and fairness controls

Evaluate only the PostgreSQL implementation against the same logical repository contracts, domain write sets, synthetic fixtures, application revision, and approved workload profile. SQLite comparison runs are out of scope.

For each run, capture:

- Repository commit SHA and clean/dirty working-tree state.
- Operating system, kernel, CPU, RAM, storage device/filesystem, and available disk space.
- Database engine and exact version; relevant compile/build options.
- Driver, ORM/query layer, migration tool, and exact versions.
- Python/runtime version and dependency lockfile hash.
- Connection/pool configuration and worker topology.
- PostgreSQL transaction isolation, connection limits, pool settings, checkpoint/autovacuum-relevant configuration, durability settings, and deployment/storage characteristics.
- Dataset seed, row counts, payload distribution, workload generator version, and test duration.
- Warm-up, repetitions, cache state, measurement method, raw output, errors, and deviations.

Do not compare different hardware, durability guarantees, transaction semantics, dataset sizes, or application behavior as if they were equivalent. Any engine-specific tuning must be documented and reviewed; default and tuned results must be distinguished. PostgreSQL durability must not be weakened merely to improve benchmark numbers.

### 4.1 Provisional PoC-only toolchain boundary

The PoC must execute against a real, isolated PostgreSQL instance; a design-only review is not a substitute for integration evidence. To avoid blocking the experiment on production approval, the PoC may provisionally select a candidate PostgreSQL major/minor version, Python driver, query/ORM layer (or direct SQL), migration tool, async execution approach, and connection-pool configuration solely for the disposable PoC environment. These are experimental candidates, not approved production selections.

Before a run, record the exact candidate versions, source, rationale, configuration, lockfile or immutable image digest, and any known limitations. Keep the candidate stack in a dedicated PoC dependency group/environment and isolated test infrastructure. Do not add it to the production runtime dependency set, expose its types through domain/application ports, create production migrations, connect to production systems, or use production data/secrets. A candidate may be changed between PoC revisions only with a recorded reason and a new run identity; results from different stacks must not be merged as if they were one run.

**Experimental candidate stack (2026-11-27):** PostgreSQL 18.7 (`postgres:18.7`, image digest `sha256:32f5fdbf4d27ebe0d4552313126a593400f40b21bff207e43617b2305838bce3`), CPython 3.15.2, Psycopg 3.3.9 with its binary extra, native `AsyncConnection`, direct SQL (no ORM), and a small versioned SQL migration runner. The immutable image digest and exact Python/package versions were captured in successful GitHub Actions run `45941330079` for commit `d0f8cec8f0df07373bf69178bd626d477a2edb9e`. This is a provisional PoC stack only; it is not the selected production toolchain.

The PoC may report correctness and operational-feasibility evidence for its exact experimental stack. It may report capacity/performance compliance only against an approved workload profile and thresholds. No experimental result automatically approves the candidate for production. Production promotion requires completed evidence review and formal acceptance of GENI-ADR-005; ADR-016 remains independently Proposed unless separately accepted.

## 5. Mandatory correctness and failure matrix

Correctness gates are pass/fail. A fast result cannot compensate for a violated invariant.

| ID | Scenario | Required observation |
|---|---|---|
| POC-01 | Foreign keys enabled and invalid references attempted | Invalid relationships are rejected by the database |
| POC-02 | Canonical unique keys and duplicate idempotency replay | One logical record/effect; same key with different fingerprint is a conflict |
| POC-03 | Immutable candidate/decision append and successor chain | History is preserved; at most one effective successor under concurrent attempts |
| POC-04 | Atomic EventMatchDecision and ArticleEventLink write set | Injected failure leaves neither a partial decision/link state nor an inconsistent projection |
| POC-05 | Atomic EvidenceLocation, AnalysisInput/AnalysisEvidenceLink, and Report provenance child writes through parent repositories | A failure rolls back the entire parent aggregate write set |
| POC-06 | Optimistic concurrency with two stale writers | At most one update succeeds for the same expected aggregate version; the other receives a typed conflict |
| POC-07 | Competing lease acquisition/renewal | Ownership is atomic; one current owner is authoritative |
| POC-08 | Stale worker resumes after lease takeover | A stale fencing token cannot commit any protected state change |
| POC-09 | Process termination during a transaction | Transaction is wholly committed or rolled back; no partial write set |
| POC-10 | Process termination after durable local commit but before acknowledgement | Same-fingerprint retry safely returns/resumes the existing logical operation |
| POC-11 | Concurrent read/write workload | No lost updates, dirty reads, or violations of the documented isolation contract |
| POC-12 | Async load and cancellation | Event loop remains responsive; cancellation and connection cleanup are deterministic |
| POC-13 | Clean migration from empty database | All migrations apply in order and schema constraints are present |
| POC-14 | Upgrade from each supported prior schema | Data, history, constraints, and application compatibility are preserved |
| POC-15 | Backup during representative activity and restore to isolated target | Restored database passes integrity checks and application-level invariant checks |
| POC-16 | Crash/restart and recovery exercise | Durable operations are discoverable and recoverable without blind duplicate effects |
| POC-17 | Backup protection and access-control review | Backup access, encryption, retention, and restore permissions meet approved security policy |
| POC-18 | Query plans and representative read paths | Required queries are correct and their plans/latency are recorded; no unsupported performance claim |
| POC-19 | Restore user-defined cluster-global roles and memberships into a clean instance | Role attributes and memberships are restored without importing role passwords or replacing the destination bootstrap administrator |
| POC-20 | Separate least-privilege backup and restore identities | Backup identity can dump but cannot write; restore identity can restore only into its owned isolated target and cannot write to the source database |
| POC-21 | Fail-closed backup retention planning | Explicit policy, minimum verified-copy count, legal holds, immutability windows, invalid metadata, and deterministic candidate ordering are enforced; no deletion occurs |
| POC-22 | Failed migration after partial DDL execution | Transaction rollback removes all partial schema changes and does not record the failed migration as applied |
| POC-23 | Reapply every already-applied migration | Repeated migration execution is idempotent; schema-migration records and original application timestamps remain unchanged |
| POC-24 | Concurrent migration runners and complete SQL-file execution | Advisory-lock serialization prevents duplicate migration application; PL/pgSQL bodies containing internal semicolons execute intact |
| POC-25 | Article current-revision ownership | A composite foreign key rejects a current-revision pointer to a revision owned by another Article |
| POC-26 | Decision case and outcome integrity | A decision cannot reference a missing case or an outcome outside the constrained vocabulary |
| POC-27 | Source-identity lookup index integrity | Exactly one unique source-identity lookup index exists; a redundant non-unique index is absent |
| POC-28 | Atomic legacy Article revision backfill candidate | An invalid deferred current-revision pointer rolls back both revision insert and pointer update; a valid same-Article pair commits together |
| POC-29 | Concurrent ArticleRevision append and current-projection compare-and-swap | Two writers using the same expected Article version cannot both advance the current pointer; the losing transaction rolls back its revision insert, leaving one new revision and one consistent current pointer |
| POC-30 | New Article and first ArticleRevision creation order | A revision may be inserted before its new Article projection within one UnitOfWork because the owner FK is deferred until commit; the Article/current-revision pair commits atomically, while a revision with no parent Article is rejected at commit |
| POC-31 | Concurrent same-key idempotency claims and domain effects | Two workers using the same operation scope, key, and fingerprint produce one claim and one replay of the same completed result; the protected domain effect commits exactly once, and a different fingerprint is rejected |
| POC-32 | Interrupted transaction during idempotency claim | Connection loss before commit rolls back both the CLAIMED record and local domain effect; a same-fingerprint retry can claim and commit the operation exactly once |
| POC-33 | Expired execution-lease takeover and fencing | A new owner atomically takes over an expired lease with a strictly higher fencing token; the stale owner cannot mutate protected state, while the current owner can advance it |
| POC-34 | Unknown external outcome and reconciliation gate | An EXECUTE attempt with an unknown outcome atomically moves the operation to RECONCILIATION_REQUIRED; another EXECUTE attempt is rejected until a RECONCILE attempt resolves the operation, and a confirmed reconciliation automatically advances the operation to a terminal state |
| POC-35 | Authorization revocation versus protected write | A transaction-bound `SELECT ... FOR SHARE` on the exact active grant holds the grant version stable through the protected write and commit; a concurrent revocation UPDATE cannot complete until that transaction commits |
| POC-36 | Authorization revocation committed before verification | A verifier that locks and reads the authoritative grant after revocation observes REVOKED and must deny the protected operation |
| POC-37 | Content-rights revocation versus protected content write | A transaction-bound `SELECT ... FOR SHARE` on the exact source/content-scope/operation assessment holds its allowed version stable through the protected write and commit; a concurrent revocation UPDATE cannot complete until that transaction commits |
| POC-38 | Content-rights revocation committed before verification | A verifier that locks and reads the exact rights assessment after revocation observes REVOKED and must deny content persistence |

Tests must use synthetic data with no personal data, licensed source text, production credentials, or external provider calls. Failure injection must be deterministic and repeatable.

Any POC scenario not exercised by an exact-commit run with retained evidence must be reported as **remain untested**; a passing subset does not imply that omitted scenarios passed. A scenario that is skipped, unavailable, or lacks its required artifact is not a pass.

## 6. Performance and operational measurements

After correctness gates pass, measure PostgreSQL using the approved workload profile:

- Throughput by operation class, not only aggregate transactions per second.
- Median, p95, and p99 latency for reads and writes.
- Lock wait, busy/serialization errors, retries, deadlocks, and transaction duration.
- Queue depth, connection utilization, worker idle/busy time, and event-loop responsiveness.
- CPU, memory, disk I/O, database size, index size, and backup size.
- Migration duration and restore duration.
- Recovery behavior and data loss, measured against approved RPO/RTO.
- Operational steps, manual interventions, failure modes, and maintenance burden.

Record warm-up separately. Run enough repetitions to show variability; publish the raw observations and method. Do not claim qualification from a single run or from a synthetic microbenchmark that does not represent the workload.

No numeric pass threshold is defined in this protocol. Predeclared thresholds must be approved from the workload profile, product requirements, and operational policy before results are examined. Do not invent thresholds after seeing the results to make a preferred engine pass.

## 7. Decision method

Apply the following order:

1. **Hard correctness gates:** Any reproducible integrity, atomicity, fencing, migration, or recovery failure is a blocker until fixed and retested.
2. **Mandatory workload gates:** PostgreSQL must satisfy every approved workload, deployment, security, availability, backup, and recovery requirement.
3. **Operational feasibility:** Confirm that the project can reliably deploy, monitor, back up, restore, secure, upgrade, and support PostgreSQL.
4. **Comparative evidence:** Review measured performance, resource use, cost, complexity, and growth headroom using the approved workload and documented methodology.
5. **Selection:** If every mandatory PostgreSQL gate passes, submit the reproducible evidence for formal ADR-005 acceptance. If any mandatory gate fails, do not authorize production activation; revise the implementation or requirements and repeat the affected tests.

A repository abstraction is not proof of portability. This project targets PostgreSQL only; engine-specific locking, isolation, migrations, indexes, and backup procedures remain explicitly documented. Engine-specific locking, isolation, migrations, indexes, and backup procedures remain explicitly documented.

## 8. Required evidence artifacts

The completed PoC package must include:

- Approved workload profile and target thresholds, with owners and sources.
- Reproducible setup instructions and exact PostgreSQL version/configuration.
- Synthetic dataset generator, seed, and dataset summary.
- Correctness/failure test results for every currently defined POC-01 through POC-40 case.
- Raw benchmark output and machine-readable summary (CSV or JSON).
- Backup/restore and migration logs, including integrity-check output.
- Deviations, failed runs, fixes, and retest links.
- Operational runbook drafts and estimated recurring effort/cost with assumptions.
- Qualification analysis, limitations, and recommendation.
- Commit SHA and CI evidence for the exact tested revision.

### 8.1 Results register

| Field | PostgreSQL |
|---|---|
| Exact version/configuration | PostgreSQL 18.7; linux/amd64 image manifest `sha256:32f5fdbf4d27ebe0d4552313126a593400f40b21bff207e43617b2305838bce3`; CPython 3.15.2; Psycopg 3.3.9; OpenSSL CLI AES-256-CBC/PBKDF2 (200,000 iterations) plus HMAC-SHA256 encrypt-then-MAC envelope; native async connection; 18 versioned SQL migrations (PoC-only) in the latest verified exact-main run |
| Workload profile ID | Not established; no capacity claim permitted |
| Correctness matrix | The latest verified exact-main run passed 88 test methods. It includes migration rollback/reapplication and concurrent migration runners; relational/domain integrity; ArticleRevision ownership, compare-and-swap, idempotency, lease fencing, and unknown-outcome reconciliation; payload schemas; transaction-bound authorization/content-rights revocation ordering; retained-content lifecycle and shared-object deletion guards; and Evidence/Analysis/Report plus EventMatch/duplicate-decision persistence with provenance. The test suite remains a disposable PoC with synthetic inputs; it is not production adapter qualification. |
| Migration/upgrade | The latest exact-main run installed and exercised 18 PoC-only SQL migrations. Production migration selection, deployment sequencing, rollback policy, and upgrade qualification remain open. |
| Backup/restore | Earlier PoC evidence covers concurrent-write logical backup/restore, experimental encrypted/authenticated backup envelopes, private file permissions, least-privilege backup identity, and user-defined role/membership restore. Full cluster/global-object recovery, tablespaces/configuration/secrets, production KMS/HSM custody, rotation, retention, off-site/immutable storage, restore authorization, and operator procedures remain unqualified. |
| Concurrency and async | The verified PoC run covers ArticleRevision concurrency/idempotency, grant and content-rights revocation ordering, and retained-content lease fencing using database time. These patterns remain isolated PoC implementations, not production adapters. |
| Performance results | Not measured; workload profile and thresholds remain unset; no capacity or latency claim is permitted. |
| Operational assessment | Partial synthetic-data evidence only. Production key management, retention, off-site/immutable storage, object-store deletion, restore authorization, monitoring, alerting, and operator runbook exercise remain pending. |
| Mandatory gates | The 88-method exact-main PoC passed on a disposable PostgreSQL 18.7 instance. Qualification remains partial: production key management, retention/off-site controls, object-store deletion and shared-object handling, restore authorization, full cluster recovery, approved workload profile, performance thresholds, formal security review, and ADR-005 acceptance remain open |

The latest verified exact-main PostgreSQL PoC execution completed on 2026-12-27 in GitHub Actions run `52094170988` against documentation snapshot `4659555d057ec31395e3a5812d325b1d6d36af16`: all 88 test methods passed in 13.056 seconds against 18 PoC-only migrations. The uploaded artifact is `17969039258` (archive SHA-256 `dbd63f4b87f3b3d3ece2f9d228410f9e0146e6a9671965d269b030dc9389c063`). The exact-main source/test baseline is `f8ed6d63ef0d1dfeb1ac9f6578460a0db55fe119`; the later commit only synchronized documentation. Application CI on that source/test baseline passed 415 tests, and Documentation Validation succeeded. The exact-main PoC supersedes the older development-branch-only 77-method result. PostgreSQL remains unqualified for production and GENI-ADR-005/016 remain Proposed.

The follow-up run completed successfully in GitHub Actions run `45941330079` (commit `d0f8cec8f0df07373bf69178bd626d477a2edb9e`). All 18 test methods passed. The machine-readable artifact `postgres-poc-d0f8cec8f0df07373bf69178bd626d477a2edb9e` was uploaded with archive SHA-256 `70d12c61e62accfb54c162dad5e5c5ea6bf966656828f6fb67c8e855de0311b9`. The latest protection-enhanced run completed successfully in GitHub Actions run `45942169818` on commit `13555a16fe4eb26cb665c3505e37d1f3c5190fe7`; all 18 test methods passed, and artifact `postgres-poc-13555a16fe4eb26cb665c3505e37d1f3c5190fe7` was uploaded with archive SHA-256 `e78d8e607d07165de480d2e8f631f0ed518dbfae673abf07be4feedf5992fb52`. POC-15 checks remote and local backup file mode `0600`, uses an ephemeral random passphrase for an AES-256-CBC/PBKDF2 envelope, verifies a separate HMAC-SHA256 authentication tag before decryption, and checks that wrong-key and modified-ciphertext tags do not verify before restoring the database. The test uses a disposable key only; it is not a KMS/HSM or production key-custody implementation. POC-16 uses a child process and fresh process to verify committed state after restart; POC-17 checks a read-only least-privilege role. Production key management/rotation, retention, off-site/immutable storage, restore authorization, cluster-global-object recovery, formal security review, monitoring, and operator runbooks remain open. POC-18 captures a query plan only; no latency, throughput, capacity, or workload compliance is claimed. The approved workload profile and thresholds remain unset. PostgreSQL is not production-qualified and ADR-005 remains Proposed.

The least-privilege database backup run completed successfully in GitHub Actions run `45943882536` on commit `5d5167b8661db50c0c2de56abecfbb6f4963cf07`; all 20 test methods passed. The machine-readable artifact `postgres-poc-5d5167b8661db50c0c2de56abecfbb6f4963cf07` was uploaded with archive SHA-256 `4b2e52b82b33f8a078930ec4f5df699cdf07b089d45c644ae7d81dc82c104554`. POC-20 verified that a dedicated login role inheriting `pg_read_all_data` could dump the synthetic database, could not write application rows, and lacked superuser, CREATEDB, and CREATEROLE attributes; the dump had file mode `0600` and restored application rows plus migration history into an isolated database. The refined POC-20 rerun completed successfully in GitHub Actions run `45944498523` on commit `ee82192a9b8c5dedbc1c8480076cf44338d57ae4`; all 20 test methods passed. The machine-readable artifact `postgres-poc-ee82192a9b8c5dedbc1c8480076cf44338d57ae4` was uploaded with archive SHA-256 `134b8871f1400918e6297654de08c8611821954d1137670e4f5500d111bd00d4`. The refined test uses distinct backup and restore identities: the backup role is read-only and can dump the database; the restore role owns only the isolated target database, can restore there, and is denied writes to the source database. Both are non-superuser and lack CREATEDB/CREATEROLE. This does not establish production credential custody/rotation/revocation, backup retention enforcement, production restore authorization, cluster-wide restore, or production authorization.

The refactored retention-planner suite completed successfully in GitHub Actions run `45946823488` on commit `41a6254e36c56e45477309c76f31f532f0b907c4`; all 24 test methods passed, comprising 20 PostgreSQL integration methods and four standalone retention-policy unit tests. The machine-readable artifact `postgres-poc-41a6254e36c56e45477309c76f31f532f0b907c4` was uploaded with archive SHA-256 `ec66adfe28fc205b1e72568f4fe27734df7feab44319d37f60af4d39d930c1be`. The standalone tests validate strict input metadata, reject future-dated artifacts and invalid policy values, check exact immutability expiry behavior, and enforce deterministic tie ordering. The initial run exposed an incorrect expected candidate order; the assertion was corrected to chronological order and the complete rerun passed. This remains synthetic, non-destructive PoC evidence only.

POC-22's failed-migration rollback test completed successfully in GitHub Actions run `45947579755` on commit `a1ed856641d9c029f92fabb50005f1bd0f44addc`; all 25 test methods passed, comprising 21 PostgreSQL integration methods and four standalone retention-policy unit tests. The machine-readable artifact `postgres-poc-a1ed856641d9c029f92fabb50005f1bd0f44addc` was uploaded with archive SHA-256 `8f8ff8a98a6ae944d2eb6132b3dc4037d8d409f379a5e5bab5814461748a5b38`. POC-22 injected a failure after creating a table and inserting a row, then verified the DDL and migration-history entry were both rolled back. This tests transactional migration atomicity in the PoC runner; it does not establish a production migration toolchain, rollback policy, or recovery runbook.

POC-23's migration reapplication idempotency test completed successfully in GitHub Actions run `45948260054` on commit `49a7690e40dbac2c5e0a1afd0cf8229e78a10ed6`; all 26 test methods passed, comprising 22 PostgreSQL integration methods and four standalone retention-policy unit tests. The machine-readable artifact `postgres-poc-49a7690e40dbac2c5e0a1afd0cf8229e78a10ed6` was uploaded with archive SHA-256 `3f7c2a1d92fdfedcede614923edc8359a409c76c8d66cd2948e59c9c8b3f06b9`. POC-23 verifies reapplying migrations 001–003 leaves the migration history and original `applied_at` timestamps unchanged. This is evidence for the PoC runner only, not approval of a production migration framework or release/rollback policy.

The refactored retention-planner test suite completed successfully in GitHub Actions run `45946823488` on commit `41a6254e36c56e45477309c76f31f532f0b907c4`; all 24 test methods passed, comprising 20 PostgreSQL integration methods and four standalone retention-policy unit tests. The machine-readable artifact `postgres-poc-41a6254e36c56e45477309c76f31f532f0b907c4` was uploaded with archive SHA-256 `ec66adfe28fc205b1e72568f4fe27734df7feab44319d37f60af4d39d930c1be`. The standalone tests validate strict input metadata, reject future-dated artifacts and invalid policy values, check exact immutability expiry behavior, and enforce deterministic tie ordering. The initial run exposed an incorrect expected candidate order; the assertion was corrected to chronological order and the complete rerun passed. This remains synthetic, non-destructive PoC evidence only.

The cluster-global role restore run completed successfully in GitHub Actions run `45943124060` on commit `bcb01f142d46ff57142baa019f0531a8a4faf95d`; all 19 test methods passed. The machine-readable artifact `postgres-poc-bcb01f142d46ff57142baa019f0531a8a4faf95d` was uploaded with archive SHA-256 `2614565d170abccf424a27898267d04dcef03f358e3032f7ec2405bf163ef897`. POC-19 restored user-defined roles and membership into a clean PostgreSQL 18.7 instance using the pinned image digest, retained the destination's bootstrap `postgres` administrator, and verified role attributes and membership. The dump omitted role passwords. It does not qualify password/secret recovery, tablespaces, configuration, full cluster recovery, or production restore authorization.


The latest reproducible 30-test execution completed successfully on 2026-11-27 in GitHub Actions run `45955820635` against commit `fe0975033b81227c95c75d6564897a9beafe70fc`: 26 PostgreSQL integration methods plus four standalone retention-policy unit tests. The uploaded machine-readable evidence artifact is `postgres-poc-fe0975033b81227c95c75d6564897a9beafe70fc` (artifact ID `15178617050`, archive SHA-256 `e403f15e2d4bd49d7261d0831a706d5f47a7caa179925e1ac4ea67d84139d7f9`). The run used PostgreSQL 18.7, Psycopg 3.3.9, CPython 3.15.2, and the pinned linux/amd64 image manifest `sha256:32f5fdbf4d27ebe0d4552313126a593400f40b21bff207e43617b2305838bce3`. POC-24 through POC-27 are included. This is a successful correctness PoC run only; it does not satisfy the outstanding production security, workload, operational, formal ADR-005 acceptance, or legacy current-revision backfill gates.


The latest reproducible 31-test execution completed successfully on 2026-11-27 in GitHub Actions run `45961988925` against commit `428e6b6d3ea142175373246bba209476c50cd5c6`: 27 PostgreSQL integration methods plus four standalone retention-policy unit tests. POC-28 verifies an atomic legacy Article revision backfill candidate using synthetic data, including rollback on an invalid deferred current-revision pointer. The uploaded machine-readable evidence artifact is `postgres-poc-428e6b6d3ea142175373246bba209476c50cd5c6` (artifact ID `15180889132`, archive SHA-256 `c306b10267d9bd46988c5bf8cf15b2af0ddcb7add4bf191ab8edfbb98f7d9fe0`). The run used PostgreSQL 18.7, Psycopg 3.3.9, CPython 3.15.2, and the pinned linux/amd64 image manifest `sha256:32f5fdbf4d27ebe0d4552313126a593400f40b21bff207e43617b2305838bce3`. This remains PoC-only correctness evidence; it does not select or approve the production legacy-data backfill policy, make current_revision_id non-null, or satisfy production qualification and formal ADR-005 acceptance.

The latest reproducible 32-test execution completed successfully on 2026-11-27 in GitHub Actions run `45963235373` against commit `5c9e34af98a97326c22ac756f306225493f91e29`: 28 PostgreSQL integration methods plus four standalone retention-policy unit tests. POC-29 verifies concurrent ArticleRevision append and Article current-pointer compare-and-swap: exactly one writer commits for the shared expected version, while the stale writer's revision insert rolls back. The uploaded machine-readable evidence artifact is `postgres-poc-5c9e34af98a97326c22ac756f306225493f91e29` (artifact ID `15182595241`, archive SHA-256 `5eac19ecfcb8c73cd40af1b54187f0eea28001371fd0e9bb11198df0eaf553b5`). The run used PostgreSQL 18.7, Psycopg 3.3.9, CPython 3.15.2, and the pinned linux/amd64 image manifest `sha256:32f5fdbf4d27ebe0d4552313126a593400f40b21bff207e43617b2305838bce3`. This is isolated PoC correctness evidence only; it does not implement a production repository/UnitOfWork adapter, establish workload performance, authorize production use, or satisfy formal ADR-005 acceptance.

The latest reproducible rerun completed successfully on 2026-11-27 in GitHub Actions run `45980652401` against commit `fd30de42a32c577ca8745055355583e8b0baa30a`: all 32 test methods passed (28 PostgreSQL integration methods plus four standalone retention-policy unit tests). The uploaded evidence artifact is `postgres-poc-fd30de42a32c577ca8745055355583e8b0baa30a` (artifact ID `15189785653`). The run used PostgreSQL 18.7, Psycopg 3.3.9, CPython 3.15.2, and the pinned linux/amd64 image manifest `sha256:32f5fdbf4d27ebe0d4552313126a593400f40b21bff207e43617b2305838bce3`. POC-29 again verifies one-winner ArticleRevision append/current-pointer compare-and-swap with rollback of the losing writer. This remains isolated correctness evidence only; workload thresholds, production security/operations, formal ADR-005 acceptance, and production activation remain open.

## 9. Approval and implementation boundary

Until the PoC is complete and GENI-ADR-005 is formally Accepted:

- Do not add a production database dependency or treat any PoC-only ORM, driver, migration tool, or async strategy as a production selection.
- Do not create production migrations or claim database-backed repository implementation.
- Do not treat SQLite as the default merely because it is convenient for local development.
- Do not treat PostgreSQL as production-qualified merely because it supports higher concurrency.
- Pure domain contracts, synthetic fixtures, and database-independent repository interfaces may continue only within their approved scope.
- A temporary experimental adapter and its dependencies must be isolated, explicitly non-production, recorded as PoC-only, and must not leak database-specific types into domain/application contracts.

After qualification and formal acceptance, review the experimental evidence and explicitly select or replace the production PostgreSQL version, driver, query/ORM layer, migration tool, async strategy, transaction/locking model, connection lifecycle, supported deployment topology, and backup/restore procedure. Record only the accepted production choices in the implementation baseline and update the affected documents.

---

## 10. Change history

| Version | Date | Status | Change Summary |
|---|---|---|---|
| 1.0 | 2026-11-24 | Proposed | Initial reproducible persistence PoC protocol; no engine selected |
| 1.1 | 2026-11-24 | Proposed | Clarified the stale-worker fencing acceptance criterion for machine-checkable alignment. |
| 1.2 | 2026-11-24 | Proposed | Recorded the previously stated single-instance/local SQLite-first planning baseline while preserving unknown workload figures and the unselected ADR status. |
| 1.3 | 2026-11-26 | Proposed | Re-scoped the protocol to qualify the Project Owner-selected PostgreSQL target; removed SQLite comparative testing while preserving workload, correctness, recovery, and production-approval gates. |
| 1.40 | 2026-12-02 | Proposed | Records the 77-method/14-migration development-branch PoC with ContentRightsVerifier and retained-content lifecycle coverage; explicitly marks the later main-branch port as pending exact-main CI/PoC verification and retains all production qualification gates. |
| 1.42 | 2026-12-27 | Proposed | Refreshes the active results register to the exact-main 88-method / 18-migration PostgreSQL 18.7 PoC on source/test baseline `f8ed6d63ef0d1dfeb1ac9f6578460a0db55fe119` (run `52094170988`, artifact `17969039258`). Records the successful exact-main rerun while preserving workload, production operations, security, and formal ADR-005/ADR-016 acceptance gates. |

| 1.4 | 2026-11-27 | Proposed | Clarifies that PostgreSQL is already the owner-selected target but is not production-qualified by virtue of its concurrency capabilities; qualification remains evidence-based. |
| 1.5 | 2026-11-27 | Proposed | Adds an explicit owner-approved workload-profile template with unset values, evidence provenance, and a prohibition on inventing or retrofitting numeric thresholds. |
| 1.6 | 2026-11-27 | Proposed | Defines provisional, isolated PoC-only technology candidates and explicitly separates experimental evidence from production tool/dependency approval. |
| 1.7 | 2026-11-27 | Proposed | Records the first reproducible PostgreSQL 18.7/Psycopg 3.3.9 PoC run and its 16 passing test methods, while explicitly retaining backup/restore, security review, full restart, workload, performance, and production-acceptance gates as open. |
| 1.8 | 2026-11-27 | Proposed | Records the follow-up run with all 18 PoC test methods passing, including full-database logical backup/restore, child-process restart/reconnect, and least-privilege role smoke tests; retains concurrent-write backup, backup security/retention, workload, performance, and production-acceptance gates. |
| 1.9 | 2026-11-27 | Proposed | Records the successful concurrent-write full-database backup/restore exercise and three-migration clean-install/upgrade run; all 18 tests pass, while backup security/retention, workload, performance, and formal production-acceptance gates remain open. |
| 1.10 | 2026-11-27 | Proposed | Records experimental backup encryption/authentication, wrong-key/tamper detection, private file permissions, and successful restore in the latest 18-test run; production key management, retention, off-site protection, restore authorization, workload/performance, and formal acceptance remain open. |
| 1.11 | 2026-11-27 | Proposed | Records the successful 19-test run, adding clean-instance restoration and verification of user-defined PostgreSQL roles and role membership; full cluster recovery, secrets, tablespaces, production key management, retention, authorization, workload/performance, and formal acceptance remain open. |
| 1.12 | 2026-11-27 | Proposed | Records the successful 20-test run, adding a dedicated read-only backup role that can dump and restore synthetic database contents while lacking write, superuser, CREATEDB, and CREATEROLE privileges; production credential custody, retention, restore authorization, full cluster recovery, workload/performance, and formal acceptance remain open. |
| 1.13 | 2026-11-27 | Proposed | Refines POC-20 to use distinct backup and restore identities; verifies the restore identity can restore only into its isolated owned target and cannot write to the source database. Production credential lifecycle, retention, off-site protection, restore authorization, full cluster recovery, workload/performance, and formal acceptance remain open. |
| 1.14 | 2026-11-27 | Proposed | Records the successful 21-test run and a PoC-only fail-closed retention planner covering explicit policy, minimum verified-copy count, legal holds, immutability windows, unverified backups, and deterministic candidate ordering. No deletion, scheduler, production retention values, or enforcement is implemented; all production recovery, credential, workload, and formal acceptance gates remain open. |
| 1.16 | 2026-11-27 | Proposed | Records 25 passing test methods: 21 PostgreSQL integration methods and four standalone retention-policy unit tests. POC-22 verifies a failed migration rolls back partial DDL and does not record the migration as applied. Production migration tooling and recovery policy remain unapproved. |
| 1.17 | 2026-11-27 | Proposed | Records 26 passing test methods: 22 PostgreSQL integration methods and four standalone retention-policy unit tests. POC-23 verifies reapplying migrations 001–003 leaves migration history and original application timestamps unchanged. Production migration tooling and recovery policy remain unapproved. |
| 1.18 | 2026-11-27 | Proposed | Refreshes the results register to the latest successful 30-test run on commit `fe0975033b81227c95c75d6564897a9beafe70fc`; adds POC-24 through POC-27 and records the pinned PostgreSQL image digest and artifact evidence. Production qualification and formal ADR acceptance remain open. |
| 1.19 | 2026-11-27 | Proposed | Records the latest successful 31-test run and POC-28's atomic legacy Article revision backfill candidate test. The test is synthetic PoC evidence only; production backfill policy, non-null enforcement, security, workload, and formal ADR-005 acceptance remain open. |
| 1.20 | 2026-11-27 | Proposed | Refreshes the latest reproducible 31-test PostgreSQL 18.7 / Python 3.15 PoC evidence to run `45961720585` on commit `7e124789d02a95992c28fb559a625155bbf43a96`, artifact `15180963314`. All 31 tests pass; POC-28 remains synthetic candidate evidence only, and production qualification, workload thresholds, security/operations, and formal ADR-005 acceptance remain open. |
| 1.21 | 2026-11-27 | Proposed | Refreshes the latest reproducible 31-test PostgreSQL 18.7 / Python 3.15 PoC evidence to run `45961988925` on commit `428e6b6d3ea142175373246bba209476c50cd5c6`, artifact `15180889132`. All 31 tests pass; POC-28 remains synthetic candidate evidence only, and production qualification, workload thresholds, security/operations, and formal ADR-005 acceptance remain open. |
| 1.22 | 2026-11-27 | Proposed | Adds POC-29 and records its successful execution: 32 total test methods (28 PostgreSQL integration and four retention-policy unit tests), run `45962990616`, artifact `15181591814`. Production workload/security/operations qualification and formal ADR-005 acceptance remain open. |
| 1.23 | 2026-11-27 | Proposed | Refreshes the latest 32-test POC-29 evidence to run `45963235373` on commit `5c9e34af98a97326c22ac756f306225493f91e29`, artifact `15182595241`. All 32 methods pass; production qualification and formal ADR-005 acceptance remain open. |
| 1.24 | 2026-11-27 | Proposed | Corrects the workload-profile correctness-gate range to include POC-29 and reconciles the mandatory-gates summary with the latest 32-method result (28 PostgreSQL integration methods plus four standalone retention-policy unit tests). Production qualification and formal ADR-005 acceptance remain open. |
| 1.25 | 2026-11-27 | Proposed | Records the successful 32-method rerun on commit `fd30de42a32c577ca8745055355583e8b0baa30a`, run `45980652401`, artifact `15189785653`. POC-29 remains synthetic concurrency evidence; workload, production security/operations, and formal ADR-005 acceptance gates remain open. |


**End of Evidence Protocol**


An earlier reproducible 32-test execution completed successfully on 2026-11-27 in GitHub Actions run `45981896934` against exact main commit `1a02755f8356aa2263246c9c08ab13bfdd41bc70`: all 32 test methods passed (28 PostgreSQL integration methods plus four standalone retention-policy unit tests). The uploaded machine-readable evidence artifact is `postgres-poc-1a02755f8356aa2263246c9c08ab13bfdd41bc70` (artifact ID `15189922078`). The artifact records PostgreSQL 18.7, Psycopg 3.3.9, CPython 3.15.2, and the pinned linux/amd64 image manifest `sha256:32f5fdbf4d27ebe0d4552313126a593400f40b21bff207e43617b2305838bce3`; it reports `successful: true`, with no failures or skipped tests. This rerun verifies the current main commit but does not expand the PoC's scope or close any production qualification gate. Workload profile and thresholds, production key custody/rotation, retention enforcement, off-site/immutable protection, restore authorization, full cluster/tablespace/configuration/secret recovery, formal security review, and formal ADR-005 acceptance remain open.



An earlier reproducible 41-test execution completed successfully on 2026-11-27 in GitHub Actions run `45999022538` against source-code snapshot `87db2fc5f22ac9530e47c12febc4eb4793e9b772`: all 41 methods passed (37 PostgreSQL integration methods plus four standalone retention-policy unit tests; 9.056 seconds). The uploaded machine-readable evidence artifact is `postgres-poc-87db2fc5f22ac9530e47c12febc4eb4793e9b772` (artifact ID `15196813815`). The artifact records PostgreSQL 18.7, Psycopg 3.3.9, CPython 3.15.2, and the pinned linux/amd64 image manifest `sha256:32f5fdbf4d27ebe0d4552313126a593400f40b21bff207e43617b2305838bce3`; it reports `successful: true`, with no failures or skipped tests. POC-35/36 exercise authorization-grant revocation before and during a protected transaction; POC-37/38 exercise the corresponding content-rights assessment race. In the lock-first ordering, `FOR SHARE` keeps the decision row stable and the revocation UPDATE waits until the protected transaction commits; when revocation commits first, the subsequent verifier observes REVOKED. PoC-only migration 009 creates synthetic test tables and is not a production schema migration. This proves only a candidate row-lock pattern; it does not exercise concrete application adapters, full policy/profile version locking, or the production ArticleRepository/UnitOfWork. Production application adapters, workload/performance qualification, security/operations, and formal ADR-005/ADR-016 acceptance remain open.

The latest exact-main freshness rerun completed successfully on 2026-11-29 in GitHub Actions run `46258807475` against commit `8b533a7de0b291a287d688b379478e5183db46fc`: all 63 methods passed (53 PostgreSQL integration methods plus ten standalone unit tests). The machine-readable evidence artifact is `postgres-poc-8b533a7de0b291a287d688b379478e5183db46fc` (artifact ID `15308459861`). The run used PostgreSQL 18.7, Psycopg 3.3.9, CPython 3.15.2, 11 PoC-only migrations, and the pinned linux/amd64 image manifest `sha256:32f5fdbf4d27ebe0d4552313126a593400f40b21bff207e43617b2305838bce3`. It includes POC-39/40 payload-schema checks, six UnitOfWork lifecycle/failure-ordering tests, 12 ArticleRevisionService PostgreSQL integration tests, two authorization-adapter tests, and four standalone retention-policy unit tests. The service integration tests use an injected test ContentRightsVerifier; no concrete content-rights adapter or production ArticleRevisionService adapter is qualified. Regression coverage verifies immutable nested JSONB metadata reconstruction, same-fingerprint revision reuse, non-semantic URL/external-ID projection refresh, and canonical-URL advisory-lock contention observed through `pg_locks`. Workload/performance, production security/operations, and formal ADR-005/ADR-016 acceptance gates remain open.

**Revision Note (v1.28):** Adds POC-30 for atomic first-Article/ArticleRevision creation using a deferred owner foreign key, adds PostgreSQL migration 005, and refreshes the reproducible result to 33 methods (29 PostgreSQL integration plus four standalone retention-policy unit tests) on snapshot `4ce279e7786270475ae2618c484f2404c47b82a4`, run `45983781671`, artifact `15190297773`. This is isolated correctness evidence only; production qualification and formal ADR-005 acceptance remain open.


**Revision Note (v1.29):** Re-runs the unchanged 33-method PostgreSQL correctness/recovery PoC against snapshot `4cd09ad5203552d0b2df851ad0aa76f892779c20` (GitHub Actions run `45984540878`, artifact `15191416174`). All 29 PostgreSQL integration methods and four standalone retention-policy unit tests passed. This is a freshness re-verification only; it adds no new PoC scope and closes no production qualification or formal ADR-005 acceptance gate.

**Revision Note (v1.30):** Adds POC-31 for concurrent same-key idempotency claims and one-time domain effects, upgrades POC-02 to exercise database-backed replay/fingerprint conflict, and strengthens POC-10 to verify commit-before-lost-ack replay without duplicating the ArticleRevision write. Adds PoC-only migration 006 for the transactional CLAIMED-to-COMPLETED record lifecycle. The exact source-code snapshot `962ab7ed99f1653e027deb731ee48d7e74a98a8a` passed all 34 methods (30 PostgreSQL integration plus four standalone retention-policy tests) in run `45990509038`, artifact `15193098149`. PostgreSQL qualification, production tooling, workload thresholds, security/operations, and formal ADR-005 acceptance remain open.


**Revision Note (v1.31):** Adds POC-32 for rollback of an interrupted uncommitted idempotency claim and local effect, and POC-33 for expired-lease takeover with monotonic fencing-token advancement and stale-worker rejection. The exact source-code snapshot `d4867a29f75a1d504e13dad67b292cd16d1724c3` passed all 36 methods (32 PostgreSQL integration plus four standalone retention-policy tests) in run `45991426435`, artifact `15193857191`. These remain isolated correctness experiments; workload/performance qualification, production security/operations, and formal ADR-005/ADR-016 acceptance remain open.

**Revision Note (v1.32):** Adds POC-34 for external side-effect outcome reconciliation: after an unknown publication/delivery outcome, a database trigger blocks blind execution retries until a reconciliation attempt resolves the operation. Adds PoC-only migration 007 for operation intent, attempt history, and the reconciliation gate. The exact source-code snapshot `4aa5fd0d0b6bfcd3b4f239ed2fbad0f323cfa9f6` passed all 37 methods (33 PostgreSQL integration plus four standalone retention-policy tests) in run `45992353372`, artifact `15194047538`. This remains isolated correctness evidence; production adapters, workload/performance qualification, security/operations, and formal ADR-005/ADR-016 acceptance remain open.

**Revision Note (v1.33):** Strengthens POC-34 so the database itself atomically transitions unknown EXECUTE outcomes to RECONCILIATION_REQUIRED and confirmed reconciliation outcomes to SUCCEEDED; the test also rejects execution attempts both while the outcome is unknown and after terminal success. Adds PoC-only migration 008 for automatic external-operation state transitions. Source snapshot `dd7d69e2b97cbf89c3ab1eda656964283a3aca9e` passed all 37 methods in run `45993074511`, artifact `15195155946`. This remains isolated correctness evidence; production adapters, workload/performance qualification, security/operations, and formal ADR-005/ADR-016 acceptance remain open.

**Revision Note (v1.34):** Extends the protocol through POC-38 and records the successful 41-method run `45999022538` on source snapshot `87db2fc5f22ac9530e47c12febc4eb4793e9b772` (artifact `15196813815`). Adds POC-35/36 for authorization-grant revocation ordering and POC-37/38 for content-rights assessment revocation ordering, using transaction-held `FOR SHARE` row locks in an isolated PoC-only migration 009. The results validate a candidate serialization pattern, not production adapters or complete policy/profile locking. Production qualification and formal ADR-005/ADR-016 acceptance remain open.


**Revision Note (v1.35):** Corrects the current results-register migration inventory to reflect PoC-only migration 009 and the expanded clean-install, upgrade, and backup/restore verification. The 41-method result and POC-35–38 locking evidence remain unchanged; migration 009 remains isolated PoC evidence and is not a production migration selection.


**Revision Note (v1.38):** Records the exact-main 60-method run `46033471023` on commit `64693999aafd1815f8b9f248c2339e622a29e6cf` (artifact `15215770894`). Adds nine ArticleRevisionService PostgreSQL integration tests and two tests of the PoC grant-authorization adapter, while retaining explicit test-double use for content rights. This remains isolated PoC evidence; production rights enforcement, workload qualification, and formal ADR-005/ADR-016 acceptance remain open.


**Revision Note (v1.39):** Records the exact-main 63-method PostgreSQL 18.7 / Psycopg 3.3.9 / Python 3.15.2 run `46258807475` on commit `8b533a7de0b291a287d688b379478e5183db46fc` (artifact `15308459861`). Adds regression evidence for deeply immutable JSONB projection metadata, same-fingerprint revision reuse, non-semantic URL/external-ID projection refresh, and deterministic observation of canonical-URL advisory-lock contention. The run includes 53 PostgreSQL integration methods and ten standalone tests. The content-rights verifier remains a test double in ArticleRevisionService integration; this is isolated correctness evidence only, not production qualification or ADR acceptance.

**Revision Note (v1.41):** Clarifies that scenarios without exact-commit execution and retained evidence remain untested; a partial passing run cannot imply full protocol qualification.


**Revision Note (v1.42):** Supersedes the stale development-branch-only active results register with exact-main PostgreSQL 18.7 / Python 3.15 evidence: 88 tests passed in 13.056 seconds on 18 PoC-only migrations (run `52094170988`, executable source/test baseline `f8ed6d63ef0d1dfeb1ac9f6578460a0db55fe119`, artifact `17969039258`, SHA-256 `dbd63f4b87f3b3d3ece2f9d228410f9e0146e6a9671965d269b030dc9389c063`). The PoC remains disposable and synthetic; workload/performance, production security/operations, source rights, production adapters, and formal ADR-005/ADR-016 acceptance remain open.
