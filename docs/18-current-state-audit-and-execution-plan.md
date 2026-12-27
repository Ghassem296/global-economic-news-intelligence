# GENI-AUDIT-018 — Current-State Audit and Execution Plan

**Project:** Global Economic News Intelligence  
**Document ID:** GENI-AUDIT-018  
**Version:** 2.60  
**Status:** Reference — current-state audit; no approval implied  
**Owner:** Project Owner  
**Audit date:** 2026-12-27  
**Repository:** `Ghassem296/global-economic-news-intelligence`  
**Inspected branch:** `main`  
**Inspected exact-main repository commit:** `b6eb2507117e7bba984dccf6c756e7ed54d297ae`
**Audited executable code/test commit:** `ce3941cbee2ac8b8edd46acb11357afb367538ca` (verified by exact-commit CI)  
**Audit branch:** `main`  
**Purpose:** Record a source-backed repository snapshot and order the next implementation work while preserving implementation, legal, security, operational, and production qualification gates.

---

## 1. Executive finding

GENI is an executable development foundation with a substantial architecture/governance corpus, an isolated PostgreSQL proof of concept, and a completed bounded synthetic ArticleRevision-to-Report application-orchestration proof. It is **not** a production news-ingestion, economic-analysis, publishing, or delivery system.

On executable commit `ce3941cbee2ac8b8edd46acb11357afb367538ca`, Application CI `52120633121` passed 432 tests in 0.81 seconds with lockfile verification, Ruff, and strict mypy; Documentation Validation `52120633077` passed 25 validator tests and repository-wide checks; PostgreSQL 18.7 / Python 3.15 disposable PoC `52120633078` passed 113 tests in 26.312 seconds and uploaded artifact `17981030852` (SHA-256 `e5065c5740c6cec583a98e6015d8dbe4d703b65eef9e26290c0dbe218b7ae4a4`). The benchmark helper tests verify deterministic partitioning, percentile calculation, parameter validation, and synthetic rows keyed by `(source_id, canonical_source_identifier, normalization_version)`; canonical_url is recorded as a secondary hint, not part of the lookup key. The separate manually dispatched benchmark workflow is committed but has not been run; no throughput, latency, or capacity measurement is claimed. All results remain development/PoC evidence; production workload, SLO, capability, and release gates remain unchanged. All twenty ADRs were explicitly accepted by the Project Owner on 2026-12-27.

Passing CI or a disposable PoC does not qualify production infrastructure, grant third-party content rights, or authorize external processing.

## 2. Exact-commit verification

The current exact-main verification is the three successful push-triggered runs below. The executable code/test baseline is `ce3941cbee2ac8b8edd46acb11357afb367538ca`; inspected exact-main HEAD `b6eb2507117e7bba984dccf6c756e7ed54d297ae` adds documentation corrections only. The PostgreSQL PoC remains an independent disposable test environment.

| Workflow | Run | Result | Verified detail |
|---|---:|---|---|
| Application CI | 52121783765 | Success | 432 tests passed; lockfile verification, Ruff, and strict mypy succeeded. |
| PostgreSQL persistence PoC | 52121783793 | Success | 113 tests passed on PostgreSQL 18.7 / Python 3.15; artifact `17981555470`, SHA-256 `28393915b7d0d586db68d661e678a8c61bccc07cca42ed73e6a529ce67ae521a`. |
| Documentation Validation | 52121783783 | Success | 25 validator tests and repository-wide documentation validation passed. |


The PostgreSQL run used the pinned PostgreSQL image digest:
`sha256:32f5fdbf4d27ebe0d4552313126a593400f40b21bff207e43617b2305838bce3`.

The database log includes deliberate constraint violations, permission denials, cancellation/lock-timeout cases, and invalid state transitions exercised by negative tests. These log entries are not, by themselves, evidence of a failed workflow; the workflow conclusion and test result were successful.

Maintenance PR #16 merged the official `actions/upload-artifact` v7.0.2 immutable commit SHA `cf430e030ddbb5b0abf93d22962f4752f3646cd9`, whose action metadata declares `runs.using: node24`. Post-merge exact-main verification on commit `18e12d8f8bd5fc5fc14c179fda3ff483bb94b8b9`: Application CI run `48829710925` passed 314 tests; Documentation Validation run `48829710956` passed 23 validator tests and repository-wide checks; PostgreSQL PoC run `48829710917` passed 84 tests in 11.773 seconds. The v7 action successfully uploaded artifact `16545997797` (SHA-256 `6c9670b7b4c9bfb0a6ccc2d8a836a0b1a9c6ae842370141ef2d629df866d7da0`); the post-merge run logs contain no Node.js 20 deprecation warning.

The executable code baseline `cb554bfc591cf565cf276879bdfa714767dcf206` passed exact-commit Application CI run `48845078692` (324 tests, Ruff and mypy), Documentation Validation run `48845078397`, and PostgreSQL 18.7 / Python 3.15 disposable PoC run `48845078372`. The synthetic report fixture composer emits a structured content manifest, typed analytical sections, deterministic section references, and exact section-level Analysis/Evidence plus ArticleRevision lineage links. It validates event and article-revision scope closure, rejects duplicate evidence/usage links and unreferenced evidence, validates finite numeric confidence without asserting calibration, and does not require every report to contain all three assessment types. It remains test support only and does not complete the first vertical slice or enable production analysis, persistence, or publication.

## 3. Implemented foundation confirmed in repository

- Installable Python package, Python 3.15-only policy, pinned uv/setuptools and committed lockfile.
- CLI with version/readiness and local descriptive-metrics commands, validated configuration, safe error primitives, allowlisted structured logging.
- Pure domain lifecycle policies and dependency-boundary tests.
- ArticleRevision payload/rights-scope fingerprints and a service-level application contract.
- PostgreSQL-only disposable proof-of-concept adapters, migrations, and integration tests. Migrations 020–021 add atomic database-clock lease claim, renewal, release, monotonic fencing-token takeover, and a mandatory reconciliation transition for expired IN_PROGRESS operations; tests 46–50 exercise lease ownership and contention, while test 51 verifies that takeover blocks side-effecting execution until reconciliation confirms the prior effect was not applied and the reconciler releases its lease. A new process-level recovery regression (`test_poc_41_process_kill_rolls_back_uncommitted_claim_and_effect`) hard-kills a worker while its idempotency claim and local database effect are uncommitted, verifies PostgreSQL rollback, retries from a fresh worker process, and proves exactly one committed effect plus completed-result replay.
- Technology-neutral EvidenceRepository, AnalysisRepository and ReportRepository ports with statically checked structural conformance tests; these define no unresolved DTO schemas or production adapters.
- A pure `domain/economic_metrics.py` module that computes descriptive absolute changes, percentage changes, and actual-versus-consensus surprises from explicit, finite Decimal observations. It preserves observation availability/conflict states and evidence lineage; it does not infer economic significance, impact, causality, or forecast probability, and does not resolve GENI-ADR-019.
- A deterministic report-composition helper in `tests/unit/fixture_report_slice.py`, tested with synthetic inputs only; it emits a structured report-content manifest with typed sections and exact ReportEvent/ArticleRevision/Analysis/Evidence lineage links, validates provenance scope closure, preserves independent assessment types, rejects duplicate/unreferenced evidence links, validates finite numeric confidence without calibration assumptions, and fingerprints template plus exact input lineage.
- Extensive architecture, security, privacy, source-rights, data-model, API, roadmap, ADR and readiness documentation.
- A bounded synthetic application orchestration service now composes ArticleRevision, Evidence, deterministic Analysis, and immutable internal Report writes through one caller-owned UnitOfWork. It performs authorization preflight and in-transaction revalidation, exact provenance closure, idempotency recording, one commit on success, and full rollback on injected failures. Tests cover identical replay, same-key/different-request conflict, changed report-input replay conflict, changed Evidence/Analysis argument rejection, stale versions, and fail-closed authorization. This closes the approved fixture-only application-orchestration tranche; it does not enable production adapters or external side effects.
- Automated application CI and documentation validation.

## 4. Explicitly absent or not production-qualified

The repository README and readiness/ADR documents explicitly preserve these boundaries:

1. No production source acquisition or production collection/checkpoint workflow.
2. No production persistence adapter, production migration system, or production UnitOfWork.
3. No production key custody/rotation, qualified backup/restore and full recovery evidence, or production operational qualification.
4. No production object-store deletion worker, shared-object reference-count enforcement, or derived-artifact invalidation.
5. No production authoritative rights-evidence/assessment adapter or complete rights-revocation propagation.
6. No provider-backed LLM execution or external source-content egress.
7. No completed economic-analysis workflow or production report generator/persistence. The fixture-only composer serializes supplied completed analyses into a typed manifest; it does not perform economic inference, persist reports, or authorize publication. Publication and delivery clients remain absent.
8. The approved bounded synthetic ArticleRevision-to-Report application-orchestration tranche is now implemented and verified on main. The separate PostgreSQL PoC persists Article/ArticleRevision, EventMatch candidate/decision history, gated ArticleEventLink activation/deactivation, pairwise DuplicateCandidate/Decision history, Evidence/locations, Analysis/inputs/evidence links, and Report/provenance links. Candidate scores and decisions remain supplied synthetic inputs, Event is pre-seeded, and the PostgreSQL adapters remain PoC-only. No automatic matching/classification algorithm, production adapter, source acquisition, provider integration, or production workflow is implemented.
9. No approved workload profile and predeclared numeric capacity/availability/RPO/RTO thresholds.
10. No accepted open-source software license; public repository visibility is not a license.

These absences must remain visible in CLI capability reporting, docs, and runtime enforcement. Do not silently substitute SQLite, in-memory persistence, permissive rights defaults, mock production integrations, or unapproved providers.

## 5. Phase completion status

The requested completion of all project phases is tracked against the repository's actual approval and readiness gates, not inferred from code volume.

| Phase / track | Current status | Remaining closure condition |
|---|---|---|
| Repository foundation and CI | Implemented and verified | Continue routine maintenance and exact-commit verification. |
| Descriptive economic-metrics interchange | Implemented as a local-only calculation boundary | Economic interpretation, methodology, evidence verification, persistence, and report integration remain separate capabilities. |
| Synthetic ArticleRevision-to-Report orchestration | Bounded fixture-only application orchestration implemented and verified | Keep production adapters and external effects disabled; complete independent DTO/query, policy, rights, privacy, security, and release gates before expanding scope. |
| Event identity, matching, and duplicate evaluation | Candidate/decision foundations exist; automated policy is not implemented | Resolve matching/identity ADRs and policy contracts before enabling algorithms or automated decisions. |
| Production persistence and operations | Not production-qualified | Accept applicable ADRs; approve workload thresholds; qualify migrations, security, backup/restore, recovery, key custody, and operations. |
| Source acquisition, rights, privacy, and provider processing | Disabled / gated | Obtain operation- and source-specific authorization, implement authoritative rights/privacy controls, and qualify revocation/retention handling. |
| Economic analysis and production reporting | Not implemented end-to-end | Approve methodology and uncertainty/assessment DTOs; implement evidence-grounded analysis, report generation, persistence, and provenance tests. |
| Review, publication, and delivery | Disabled / gated | Approve publication/review authority, eligibility policy, rights, security, delivery contracts, and operational controls. |
| Production release | Not ready | Close every in-scope gate, pass release qualification, and obtain explicit owner approvals. |

Passing local tests or a disposable PostgreSQL PoC is evidence of development correctness only. It is not a substitute for any approval, rights grant, production qualification, or release decision.

## 6. Governance and open GitHub work


- The ADR registry records all twenty ADRs as Accepted by the Project Owner on 2026-12-27; CI evidence remains separate from that approval.
- GENI-ADR-005 and GENI-ADR-016 are Accepted architectural directions. PostgreSQL is the Project Owner-selected target, but production qualification, workload approval, production adapters, security operations, and release authorization remain separate gates.
- PR #13, “PoC: enforce content rights and retained-content lifecycle”, was closed as superseded after branch comparison. The content-rights adapter and migrations 012/013 had identical blob SHAs on main; the main retained-content adapter/migration and service tests contain later shared-content-object deletion guards and broader regression coverage. Its 31-ahead/63-behind branch was not merged to avoid reintroducing older code.
- Issue #20 is closed after the bounded synthetic orchestration acceptance checks; PR #21 is merged and adds conflicting fixture-report replay rejection. Repository issue/PR searches show no remaining open issues or pull requests at this audit snapshot.
- The documentation registry and readiness report now record the exact-main verification above, with exact commit/run references and a clear separation between PoC evidence and production qualification.

## 7. Ordered execution plan

### Track A — Close repository hygiene gaps

1. PR #13 has been reconciled and closed as superseded; no unique missing implementation was identified.
2. Upgrade the PostgreSQL PoC artifact-upload action to the verified Node.js 24-compatible immutable v7.0.2 SHA; PR #16 is merged and all three post-merge main workflows passed, including successful evidence artifact upload.
3. Keep the controlled readiness and registry snapshots synchronized with exact current-main commits and workflow evidence. Keep lifecycle/approval statuses unchanged unless approval evidence exists.
4. Run the full documentation validator and application suite after any documentation/workflow change.

### Track B — Complete production persistence qualification evidence

1. Keep the existing PoC isolated under `tools/postgres_poc`; do not promote its adapters or migrations into production paths.
2. A versioned workload-profile worksheet is now recorded in GENI-OPS-013 §8.1. Every workload, capacity, availability, retention, RPO and RTO value remains UNSET pending explicit owner decisions; no capacity claim is permitted.
3. The current disposable PoC has exact-main evidence for migration upgrade preservation, concurrent logical backup/restore, authenticated-envelope tamper checks, least-privilege backup/restore identities, cluster-global role restore into a clean pinned instance, process-kill recovery, migration rollback/idempotency/concurrency, and recovery-worker fencing. Extend these experiments only against an approved profile; do not treat them as production qualification.
4. Design and review production adapter/migration/UnitOfWork contracts, key custody, off-site/immutable storage, object-store deletion, shared-object accounting, privacy-ledger reconciliation, monitoring and recovery operations.
5. ADR-005/016 acceptance is recorded; complete the remaining production qualification evidence and operational owner inputs before considering any production persistence activation.

### Track C — Build the first safe vertical slice

1. GENI-IMPL-015 v4.47 is approved for bounded synthetic first-slice scope only. Before adding DTO-backed operations, close the remaining field-level decisions: Evidence origin vocabulary and metadata-only representation; exact rights-scope binding and EvidenceLocation locator semantics; Analysis structured-output/uncertainty schemas and input-reference vocabulary; Report content-block and generation-provenance schema details; bounded query ordering/cursor consistency; and final role-to-permission grants, grant administration, and policy-decision contracts. Do not infer defaults for any unresolved field or enum.
2. Implement only against synthetic or explicitly authorized fixtures.
3. The bounded synthetic application-level orchestration is implemented and verified in issue #20. Do not expand it into production source acquisition, automatic matching/duplicate decisions, provider egress, or publication until their separate DTO/query, authorization, rights, privacy, policy, and ADR gates are closed. Preserve transaction, idempotency, provenance, uncertainty, and fail-closed boundaries; keep the PoC adapters out of the production package.
4. Add integration tests for duplicate identity races, append-only revision behavior, event/evidence/report aggregate atomicity, authorization/rights revocation races, rollback, and recovery.
5. Keep real source collection, LLM egress, automatic event creation/matching, material review actions, publication and delivery disabled until their specific ADR, rights, privacy, security, and operational gates pass.

### Track D — Release readiness

A release candidate requires an exact-commit green CI set, complete synthetic/authorized-fixture end-to-end evidence, reviewed security/privacy/content-rights controls, production-qualified persistence and recovery, operational runbooks/observability, and explicit Project Owner authorization for each production capability; ADR acceptance alone is insufficient.

## 8. Operating rules for future work

- For this delegated execution, commit directly to `main` as explicitly instructed by the Project Owner; do not create pull requests. Keep each commit small and include the relevant tests and documentation.
- Do not force-push or rewrite shared history.
- Never merge a PR merely because the user asked to proceed autonomously; preserve branch protection and required review/check policies.
- Never enable a capability by changing a documentation label alone.
- Treat model/provider output and external source material as untrusted input.
- Fail closed on missing, expired, revoked, or mismatched authorization and rights evidence.
- Keep production credentials and secrets out of source, logs, fixtures, and reports.
- Record exact commit SHAs, workflow run IDs, environment versions, and artifacts for all qualification claims.

## 9. Audit limitations

This audit is based on GitHub repository contents, commit history, open PR/issue search, and exact-commit GitHub Actions runs/logs available at inspection time. It does not inspect a developer's local working tree, external infrastructure, cloud accounts, production secrets, or live news-source permissions. No production deployment or external side effect was attempted.

---

**Conclusion:** GENI now has a green-tested development foundation and a completed bounded synthetic ArticleRevision-to-Report application-orchestration tranche, alongside an isolated PostgreSQL correctness PoC and local descriptive-metrics interchange. This is not a production news-intelligence service. Production ingestion, economic assessment, provider processing, publication, and delivery remain gated until their independent contracts, approvals, and qualifications are satisfied.


**Revision Note (v1.1):** Updates the audit after merging PR #15, records PR #13's closure as superseded following exact blob/diff comparison with main, and records the verified Node.js 24 upload-artifact v7.0.2 SHA in the maintenance work. The workflow upgrade remains pending exact-commit CI verification; no production capability or ADR status changes.


**Revision Note (v1.2):** Records successful exact-head verification of PR #16's Node.js 24 artifact-upload upgrade: 314 Application CI tests, 23 documentation validator tests, and 84 PostgreSQL 18.7 PoC tests passed; the machine-readable evidence artifact uploaded successfully. The change remains on the maintenance branch until merge. No production capability or ADR status changes.


**Revision Note (v1.3):** Refreshes the repository snapshot to post-maintenance main commit `18e12d8f8bd5fc5fc14c179fda3ff483bb94b8b9`, records PR #16 as merged, and records successful post-merge Application CI (314 tests), Documentation Validation (23 validator tests), and PostgreSQL 18.7 PoC (84 tests) with uploaded artifact `16545997797`. Confirms the v7.0.2 upload action runs on Node.js 24 with no Node.js 20 deprecation warning. No production capability or ADR status changes.


**Revision Note (v1.4):** Refreshes the audit snapshot to exact current `main` commit `f02d871d113bedc5ac10d4e738fcc8b9d226e82a` and records successful exact-commit Application CI, Documentation Validation, and PostgreSQL disposable PoC workflow runs. Preserves the prior 84-test count as evidence for its original parent commit and makes no new test-count, production-qualification, ADR-acceptance, or capability-activation claim.


**Revision Note (v1.9):** Refreshes the exact-main audit to commit `35682f4ee4ae26fab22bd46039cce3ad2b8216d5` and records successful Application CI run `48847170924` (327 tests, Ruff and mypy), Documentation Validation run `48847170863`, and PostgreSQL 18.7 / Python 3.15 disposable PoC run `48847170869` (84 tests in 14.641 seconds; artifact `16556741610`). Records the generic Evidence/Analysis/Report repository ports and their static protocol-conformance tests. No DTO schema, production adapter, ADR acceptance, or production capability is implied.


**Revision Note (v2.0):** Refreshes the published audit snapshot to exact `main` commit `9dc3471e395711b8014eb40f7a5cd520c7d5b603`. Confirms successful push-triggered Application CI run `48847581546` (327 tests with Ruff and mypy), Documentation Validation run `48847581465`, and PostgreSQL 18.7 / Python 3.15 disposable PoC run `48847581556` (84 tests). The executable code baseline remains `35682f4ee4ae26fab22bd46039cce3ad2b8216d5`; the intervening changes are documentation-only. Evidence/Analysis/Report repository ports remain generic contracts without field-level DTO schemas or production adapters. All 20 ADRs remain Proposed; production rights, privacy, security, persistence, acquisition, analysis, publication and delivery gates remain open. No capability is enabled by this audit refresh.


**Revision Note (v2.1):** Refreshes the source snapshot to `7b0cf92cdbdf1d260aa171809a57c2750bc41034` and records successful push-triggered Application CI (`48848655827`), Documentation Validation (`48848655670`), and PostgreSQL 18.7 / Python 3.15 disposable PoC (`48848655700`). The executable code baseline remains `35682f4ee4ae26fab22bd46039cce3ad2b8216d5`. No test count is inferred; no ADR acceptance, production qualification, rights authorization, or capability activation is implied.

**Revision Note (v2.2):** Records the post-merge exact-main audit commit `f1194a18c0be7d24362a8f10acccf6a7a5ad3cdf` and successful push-triggered Application CI (`49100428265`), Documentation Validation (`49100428244`), and PostgreSQL 18.7 / Python 3.15 disposable PoC (`49100428229`). The commit is documentation-only; executable source remains `35682f4ee4ae26fab22bd46039cce3ad2b8216d5`. No test count is inferred from these reruns. No ADR acceptance, production qualification, rights authorization, or capability activation is implied.


**Revision Note (v2.3):** Refreshes the exact-main audit to `08c8cca7b7f29876251a9dbba968dd0f22265904` and records successful Application CI run `49101602418` (328 tests, Ruff and mypy), Documentation Validation run `49101602316` (23 validator tests), and PostgreSQL 18.7 / Python 3.15 disposable PoC run `49101602420` (85 tests in 14.584 seconds; artifact `16671350797`, SHA-256 `310323d4c04d08fa94ff37d999e5b72a3da76f50b295576ce7e48da220594aa3`). The new PoC test persists ArticleRevision through the actual service and disposable PostgreSQL adapter, then composes a report from synthetic Evidence/Analysis fixtures. This is partial integration evidence only; it does not persist those aggregates, complete the vertical slice, qualify production persistence, accept ADRs, or enable production capabilities.


**Revision Note (v2.4):** Refreshes exact-main code/test snapshot to `0b2a9ab74c2ea0634f3713c9c50ef3834868eb50` and records successful Application CI run `49103798301` (328 tests, Ruff and mypy), Documentation Validation run `49103798315` (23 validator tests), and PostgreSQL 18.7 / Python 3.15 disposable PoC run `49103798309` (85 tests in 12.293 seconds; artifact `16671957083`, SHA-256 `5069339792ba52292837ceb5a5a292918964754e3a0bb30742f1206e2c52b31a`). The PoC now persists fixture-only Evidence, Analysis, and Report aggregates and their provenance links alongside ArticleRevision, with failure-injection rollback assertions. Event is pre-seeded fixture data and report composition remains test support. No application-level orchestration, production adapters, production qualification, ADR acceptance, rights authorization, or capability activation is implied.


**Revision Note (v2.5):** Refreshes exact-main code/test snapshot to `8768855b5f130b392fbd60dc5e65caabe298383c` and records successful Application CI run `49105833571` (328 tests, Ruff and mypy), Documentation Validation run `49105833634` (23 validator tests), and PostgreSQL 18.7 / Python 3.15 disposable PoC run `49105833619` (87 tests in 19.413 seconds; artifact `16672369178`, SHA-256 `110776488bbc644970e0396c04f211bf807f55df144707e30405213e489b03c1`). The PoC now includes EventMatch/duplicate-decision persistence and gated link lifecycle in addition to ArticleRevision/Evidence/Analysis/Report persistence. Scores and decisions are explicit synthetic inputs; no matching algorithm or production orchestration is implemented. No production qualification, ADR acceptance, rights authorization, or capability activation is implied.


**Revision Note (v2.6):** Corrects the active exact-main verification table and executive finding to the verified `8768855b5f130b392fbd60dc5e65caabe298383c` snapshot. Records successful Application CI (`49105833571`, 328 tests), Documentation Validation (`49105833634`, 23 validator tests), and PostgreSQL 18.7 / Python 3.15 PoC (`49105833619`, 87 tests; artifact `16672369178`). Clarifies the bounded EventMatch and pairwise duplicate persistence proof and preserves the synthetic-fixture-only boundary. No matching algorithm, application-level orchestration, production qualification, ADR acceptance, or production capability activation is implied.


**Revision Note (v2.7):** Refreshes exact-main verification to `048dbe800fc41d4ec86c642b0c6c02ff77788ec9`. Records successful Application CI (`49106496503`, 328 tests), Documentation Validation (`49106496517`, 23 validator tests), and PostgreSQL 18.7 / Python 3.15 PoC (`49106496487`, 88 tests; artifact `16672718109`). Adds failure-injection evidence that EventMatch and duplicate candidate/decision writes roll back atomically within caller-owned UnitOfWork transactions. All evaluation inputs remain synthetic; no production adapter, matching algorithm, application-level orchestration, ADR acceptance, or production capability activation is implied.


**Revision Note (v2.8):** Refreshes exact-main verification to `bc713916ad3f4c387d5a126f75ad8acc5b7355aa`. Records successful Application CI (`49107076619`, 328 tests), Documentation Validation (`49107076544`, 23 validator tests), and PostgreSQL 18.7 / Python 3.15 PoC (`49107076522`, 88 tests in 15.533 seconds; artifact `16673471749`, SHA-256 `f589da9204b0d30f57759e5e6bd9df8455310f5b62dec32c9e9c06a64a54ca92`). Adds application-level authorized/idempotent decision services for EventMatch decisions, ArticleEventLink activation/deactivation, and duplicate decisions. The PoC verifies authorization revocation, exact replay, idempotency key conflict, stale version/predecessor rejection, and append-only records. Candidate creation/evaluation remains PoC-only and synthetic; no production adapter, matching algorithm, rights-aware evaluation service, complete application orchestration, ADR acceptance, or production capability activation is implied.


**Revision Note (v2.9):** Refreshes exact-main verification to `66582dc953e54a69377b20d12313b589b9d7f196`. Superseded by v2.10 below.


**Revision Note (v2.10):** Records exact-main application services for authorized/idempotent EventMatch case creation and candidate evaluation and pairwise duplicate-candidate evaluation. Exact-commit Application CI `49109231286` passed 332 tests with Ruff and strict mypy; Documentation Validation `49109231263` passed 23 validator tests; PostgreSQL 18.7 / Python 3.15 disposable PoC `49109231384` passed 88 tests in 18.275 seconds and uploaded artifact `16674146857` (SHA-256 `da15c6878f9d14d5741680bbd959398d5f28de2903eb11156429e6ea80fc2965`). Audited snapshot: `e02e2971d8bf1e735f22e335d768b38749d96537`. These additions do not implement event matching, duplicate clustering, production source acquisition, or production qualification.


**Revision Note (v2.11):** Refreshes exact-main verification to code snapshot `882f2cd979bbcc720b8876b36a20c5a7e9c9eefa`: Application CI `49110763966` passed 356 tests, Documentation Validation `49110763947` passed 23 validator tests, and PostgreSQL 18.7 / Python 3.15 disposable PoC `49110763950` passed 88 tests in 19.716 seconds (artifact `16674752028`, SHA-256 `be8ea1cfa0f7d451b6e74e994bc299d66b7fe175924b2e7de049d1e993d60bd1`). Records descriptive economic observation arithmetic with explicit unavailable/conflicting states and evidence lineage. No analytical methodology, source rights, production adapter, ADR acceptance, or production qualification is implied.


**Revision Note (v2.12):** Refreshes the exact-main audit to `cbbe860ff6aea13d36aa068b5966a036258629e4`. Adds the local-only geni calculate-metrics command and a synthetic JSON example. Exact-commit Application CI run `49114579246` passed 365 tests with Ruff and strict mypy; Documentation Validation run `49114579250` passed 23 validator tests and repository-wide checks; PostgreSQL 18.7 / Python 3.15 disposable PoC run `49114579273` succeeded and uploaded artifact `16676397458` (SHA-256 `dceaaf943f7428cacf29b843286f9b54c47ddc51dad0c7ae695efb59a340c0e2`). The CLI accepts caller-supplied observations only, preserves decimal strings and evidence references, and performs no source acquisition, evidence verification, persistence, economic assessment, or publication. No ADR acceptance, rights authorization, production qualification, or capability activation is implied.


**Revision Note (v2.13):** Exact-main audit refreshed to `4604e3ae6c5ab90a0df1dbbe8336c13ee1ea2af0`. The strict local economic-metrics JSON boundary now rejects duplicate object keys and non-standard numeric constants; tests cover timezone awareness and period compatibility; versioned JSON Schemas document the input and output interchange. Exact-commit Application CI run `49115270471` passed 371 tests with Ruff and strict mypy; Documentation Validation run `49115270472` succeeded; PostgreSQL 18.7 / Python 3.15 disposable PoC run `49115270527` succeeded and uploaded artifact `16676542463` (SHA-256 `5115740d9926405768d7bb804217488b8d17b8d4070cae41bfb8f52da3ce4bcc`). No source rights, production capability, ADR acceptance, or publication authority is implied.


**Revision Note (v2.14):** Refreshes exact-main verification to code/test snapshot `aae5e09fa7f567b1a046a9e1a92d16a05bb3244b`: Application CI `49115918494` passed 382 tests with Ruff and strict mypy; Documentation Validation `49115918451` succeeded; PostgreSQL 18.7 / Python 3.15 disposable PoC `49115918630` succeeded and uploaded artifact `16676693310` (SHA-256 `c946bc91f1ae8b327be17c2fa5b7d51790c845e6b61af7ab5acddc8b5bb48996`). Records strict decimal lexical and RFC-3339 timestamp validation, stable URN schema identifiers, and a phase-by-phase completion ledger. No production qualification, source rights, ADR acceptance, or publication authority is implied.


**Revision Note (v2.15):** Refreshes the audit to exact `main` commit `4cf10cb027c881e4ad2cb5829a7093b80abe8b5c`, records successful Application CI (`49116878120`, 382 tests), Documentation Validation (`49116878152`), and PostgreSQL 18.7 / Python 3.15 disposable PoC (`49116878064`, 88 tests; artifact `16677098186`, SHA-256 `736238504c0b3e02258fb261bfee048b8327662b6b1d113938cc54d9ee346116`). Records the output-schema metric-cardinality constraints. No ADR acceptance, production qualification, rights authorization, or capability activation is implied.


**Revision Note (v2.16):** Refreshes exact-main verification to `eced3083b5fccd7be57ad92d7ae59f0a8bcf3435`. Records Application CI `49118367798` (383 tests), Documentation Validation `49118367779`, and PostgreSQL 18.7 / Python 3.15 disposable PoC `49118367772` (88 tests in 15.396 seconds; artifact `16678460355`, SHA-256 `99f161a95a55ae1adb49e6584facaec402a0c1be166b3fa8cafce2c3b2da0bd1`). Records the input-schema OBSERVED/value conditional and its regression guard. No ADR acceptance, production qualification, rights authorization, or capability activation is implied.


**Revision Note (v2.17):** Refreshes the repository inspection to exact `main` HEAD `3134010e8829a082b1001def6867752a3c19119b` and distinguishes it from the unchanged executable code/test snapshot `eced3083b5fccd7be57ad92d7ae59f0a8bcf3435`. Records successful HEAD-triggered Application CI (`49118524308`, 383 tests), Documentation Validation (`49118524302`), and PostgreSQL disposable PoC (`49118524367`, 88 tests; artifact `16677877333`, SHA-256 `b9cbb0114eb002fea324d1f7e082ded9e9802f12d82c9052b4a27b2272168a04`). No ADR acceptance, production qualification, rights authorization, or capability activation is implied.


**Revision Note (v2.18):** Refreshes exact-main verification to `39e17d2c3c6d23c31587fe066d99d98898fc176e`; records 392 passing Application CI tests (including complete observed/non-observed economic observation status-value coverage), successful Documentation Validation, and successful PostgreSQL PoC with artifact `16678885534` (SHA-256 `b21769fdc213710efad43408485b24bf9c3928bcf68ee3214512d72210b7b9a0`). No ADR acceptance, rights authorization, production qualification, or capability activation is implied.


**Revision Note (v2.19):** Distinguishes inspected exact-main HEAD `6fcf552f7afd16182623128872739fd13cacad68` from executable code/test commit `39e17d2c3c6d23c31587fe066d99d98898fc176e`; records all three successful exact-HEAD workflows, including 392 Application CI tests and PostgreSQL PoC artifact `16678387630` (SHA-256 `614c7096c273d55bed0dcb2be12ddf8c18d8e41a9fed86a53bbf1a16ea5e2335`). No ADR acceptance, rights authorization, production qualification, or capability activation is implied.


**Revision Note (v2.20):** Records exact-main code/test commit `4d798126aaf1375f891760b6be9789906e4f64a0`, successful 395-test Application CI, Documentation Validation, and 88-test PostgreSQL PoC with artifact `16679140370` (SHA-256 `ea89a946a6021c2753d90ff6221dbbd883baf21492fed4c51f34a117a51943af`). Captures the duplicate-decision actor/authorization parity fix and its PostgreSQL fixture alignment. No ADR acceptance, rights authorization, production qualification, or capability activation is implied.


**Revision Note (v2.21):** Refreshes inspected exact-main HEAD to `92bc721ccded26b188b6feeee9f1486c6a22f105` and records that executable code/tests remain at `4d798126aaf1375f891760b6be9789906e4f64a0` because the intervening change is documentation-only. Exact-HEAD Application CI `49120521909` passed 395 tests; Documentation Validation `49120521939` succeeded; PostgreSQL 18.7 / Python 3.15 disposable PoC `49120521957` passed 88 tests in 15.340 seconds and uploaded artifact `16679300260` (SHA-256 `f0b1caabc26dd4ce1310212ccc72213d74b9a0195952171504a00257984d76e5`). No ADR acceptance, rights authorization, production qualification, or capability activation is implied.


**Revision Note (v2.22):** Refreshes the inspected exact-main HEAD to `c72501bc8c562061232674af4f03815630b35fa7`; executable code/tests remain at `4d798126aaf1375f891760b6be9789906e4f64a0`. Exact-HEAD Application CI `49121127074` passed 395 tests; Documentation Validation `49121127072` succeeded; PostgreSQL 18.7 / Python 3.15 disposable PoC `49121127130` passed 88 tests and uploaded artifact `16678837334` (SHA-256 `775e5bc2a1be318c142a835b55bc5330fb1bb34a723a02b7d8d1271a5be2a7fc`). No ADR acceptance, rights authorization, production qualification, or capability activation is implied.


**Revision Note (v2.23):** Refreshes the exact-main audit to `68de7672962cef8a48f900c030199430ae9067fa`. Application CI (`49121282036`), Documentation Validation (`49121282072`), and PostgreSQL persistence PoC (`49121281959`) all completed successfully on that exact HEAD. The three commits since the prior audit snapshot modify documentation only; the executable code/test snapshot remains `4d798126aaf1375f891760b6be9789906e4f64a0`. No new test count, ADR acceptance, rights authorization, production qualification, or capability activation is inferred.

**Revision Note (v2.24):** Refreshes the inspected exact-main repository HEAD to `9658faad475fe08db57a6c8a93c17b97c3372916`. Application CI (`49123568066`), Documentation Validation (`49123568065`), and PostgreSQL persistence PoC (`49123568097`) all completed successfully on that exact HEAD. The commits since the executable baseline are documentation-only; executable code/tests remain at `4d798126aaf1375f891760b6be9789906e4f64a0`. The documentation-validator failure on the intermediate registry-stale commit was corrected before this verified HEAD. No new test count, ADR acceptance, rights authorization, production qualification, or capability activation is inferred.


**Revision Note (v2.25):** Refreshes the exact-main audit to `b3e2895e83b3b2cb76b30cb7ea145dc2e6995322` (2026-12-27). Exact-HEAD Application CI `49128331194` passed 413 tests with Ruff and strict mypy; Documentation Validation `49128331158` succeeded; PostgreSQL 18.7 / Python 3.15 disposable PoC `49128331191` passed 88 tests and uploaded artifact `16682276331` (SHA-256 `a65a2d7dd85834b2f8c6380b89c3ef7a13eb72f3194173a0bac68098c0badadb`). Records the completed bounded synthetic ArticleRevision-to-Report application orchestration and closure of issue #20. No production capability, ADR acceptance, source/content permission, provider egress, or release qualification is implied.


**Revision Note (v2.26):** Refreshes exact-main audit and verification to `f8ed6d63ef0d1dfeb1ac9f6578460a0db55fe119`. Application CI `52093955791` passed 415 tests with Ruff and strict mypy; Documentation Validation `52093955801` succeeded; PostgreSQL 18.7 / Python 3.15 disposable PoC `52093955906` passed 88 tests in 18.748 seconds and uploaded artifact `17970305384` (SHA-256 `904fc5dcd7f91856738ff153e3e205e7003665b7a2a1de829d2e7137d77aab93`). Records the follow-up replay-input consistency guard and its Evidence/Analysis regression tests. No production capability, ADR acceptance, rights authorization, provider egress, or release qualification is implied.


**Revision Note (v2.27):** Advances the inspected documentation snapshot to exact `main` commit `4659555d057ec31395e3a5812d325b1d6d36af16`, while retaining executable/test baseline `f8ed6d63ef0d1dfeb1ac9f6578460a0db55fe119`. The documentation-only registry synchronization does not change application behavior or the verified 415-test Application CI, 88-test PostgreSQL PoC, or successful Documentation Validation evidence. Records that issue #20 is closed, PR #21 is merged, and no open issues or PRs remain at inspection time. No production approval or capability activation is implied.


**Revision Note (v2.28):** Refreshes the audited repository and executable/test snapshot to exact `main` HEAD `6ea343f5576f4b2df0e30bf8a295c196028ec314`. Application CI `52094859542` passed 415 tests with lockfile verification, Ruff, and strict mypy; Documentation Validation `52094859477` succeeded; PostgreSQL 18.7 / Python 3.15 disposable PoC `52094859544` passed 88 tests and uploaded artifact `17969944206` (SHA-256 `0af2b5c29057dd81c2c7c6d5ff055d361a7807ac2cb607dc73ca7c88d796ca80`). The three successful workflow runs target the same exact commit. The open-issue search returned no open issues; production adapters, legal/source-rights authorization, provider egress, economic methodology, publication, delivery, and production qualification remain gated. No ADR acceptance or capability activation is implied.


**Revision Note (v2.29):** Refreshes the exact-main audit to `8ac8f066c845bbcf613952ece3a502a449d8ce98`. Application CI `52095382841` passed 415 tests in 1.01 seconds with lockfile verification, Ruff, and strict mypy; Documentation Validation `52095382885` succeeded; PostgreSQL 18.7 / Python 3.15 disposable PoC `52095382889` passed 88 tests in 13.298 seconds and uploaded artifact `17970995495` (SHA-256 `4519af4e671f1c34957ac3e4d19af2ba7fa7cc04f2ad535d4bdc21fb903a32db`). All three workflows target this exact commit. The PostgreSQL run remains disposable PoC evidence, not production qualification; all source-rights, production-adapter, provider, economic-methodology, publication, delivery, security, and operational gates remain unchanged.


**Revision Note (v2.30):** Records the UTC-instant retention fix and DST-fold regression coverage at exact-main commit `8511487fa21f4fcb20afaa1bcfbc2c3c43474d95`. Application CI `52095817235` passed 415 tests in 0.96 seconds with lockfile verification, Ruff, and strict mypy; Documentation Validation `52095817161` succeeded; PostgreSQL 18.7 / Python 3.15 disposable PoC `52095817189` passed 90 tests in 14.060 seconds and uploaded artifact `17970592078` (SHA-256 `217f17fb4a8a92ac4f428cd017fb8694d6abc9b88413ad68c915d2eec6c62f10`). All three workflows succeeded on the same commit. The planner remains PoC-only and never deletes backups; no production retention policy, backup qualification, or capability activation is implied.


**Revision Note (v2.31):** Records the process-level crash-recovery regression at exact-main code/test commit `674f8db8eccf131bff69524a7d774c15e920b3e3`. Application CI `52096564552` passed 415 tests with lockfile verification, Ruff, and strict mypy; Documentation Validation `52096564516` succeeded; PostgreSQL 18.7 / Python 3.15 disposable PoC `52096564592` passed 91 tests in 20.432 seconds and uploaded artifact `17971185915`. The new test kills a separate worker process with an open transaction, verifies rollback of both the claim and database effect, retries from the test process, and confirms one effect and exact idempotent replay. This is disposable PostgreSQL PoC evidence only; it does not qualify production crash recovery, external side-effect delivery, backup/restore, or operational RPO/RTO.


**Revision Note (v2.32):** Distinguishes current documentation-only `main` HEAD `662d6aa8f5558d2a2786dc64a6fbd1c5ab15a557` from executable code/test baseline `674f8db8eccf131bff69524a7d774c15e920b3e3`. All three workflows succeeded on exact current HEAD: Application CI `52096824836` passed 415 tests, Documentation Validation `52096824873` succeeded, and PostgreSQL 18.7 / Python 3.15 disposable PoC `52096824882` passed 91 tests in 21.713 seconds and uploaded artifact `17971395460`. The documentation-only commits do not alter executable behavior. Process-kill recovery remains PoC evidence only and does not qualify production crash recovery, external side-effect exactly-once behavior, backup/restore, or operational RPO/RTO.


**Revision Note (v2.33):** Adds three crash-window regressions at exact-main executable commit `579ecc923e0c24ce92b42af30202ca0e0ac4f8e5`. Test 41 kills a worker before commit and verifies rollback/retry; test 42 kills the worker after commit but before acknowledgement and verifies the durable completed result is replayed with no duplicate local effect; test 43 kills a worker after a separate-transaction synthetic external effect but before outcome recording, then requires reconciliation to reach SUCCEEDED without repeating that effect. Application CI `52097749692` passed 415 tests with lockfile verification, Ruff, and strict mypy; Documentation Validation `52097749629` passed 23 tests; PostgreSQL 18.7 / Python 3.15 disposable PoC `52097749660` passed 93 tests in 22.886 seconds and uploaded artifact `17971795353`. The external boundary is simulated within the disposable PostgreSQL test environment; it is not evidence of integration with a real provider or a distributed exactly-once guarantee. Production recovery, external provider reconciliation, backup/restore, and operational RPO/RTO remain unqualified.


**Revision Note (v2.34):** Adds test 44, proving that an ambiguous external operation may be retried only after reconciliation positively records `RECONCILED_NOT_APPLIED`; a subsequent confirmed execution then transitions the operation to SUCCEEDED. The executable crash/recovery tranche at `cca3b82836552a1f333242672074414e59f2288c` now covers pre-commit rollback, post-commit/pre-ack idempotent replay, post-effect/pre-outcome reconciliation without duplicate execution, and safe retry only after a not-applied finding. Application CI `52098055937` passed 415 tests with lockfile verification, Ruff, and strict mypy; Documentation Validation `52098056016` passed 23 tests; PostgreSQL 18.7 / Python 3.15 disposable PoC `52098055923` passed 94 tests in 19.115 seconds and uploaded artifact `17970784746`. The external effect remains simulated in the disposable PostgreSQL test environment. No actual provider integration, production recovery qualification, distributed exactly-once guarantee, backup/restore qualification, or operational RPO/RTO is established.


**Revision Note (v2.35):** Adds PoC test 45 and migration 019, binding external-operation attempts to a database-clock lease and fencing token. The regression takes over an expired operation lease from worker A (token 1) to worker B (token 2), rejects worker A's late success attempt, and permits the current worker to record an unknown outcome and reconcile it without repeating the side effect. Executable code/test baseline: `51946f8a1cc95a36c0b6056f0cb909218aad7b45`. Application CI `52099302695` passed 415 tests with lockfile verification, Ruff, and strict mypy; Documentation Validation `52099302711` passed 23 tests; PostgreSQL 18.7 / Python 3.15 disposable PoC `52099302694` passed 95 tests in 22.814 seconds and uploaded artifact `17971229827`. This is a PoC-level lease/fencing proof only: no production worker, heartbeat, automatic stale-operation scanner, provider reconciliation adapter, or production exactly-once guarantee is implemented.


**Revision Note (v2.36):** Adds PoC migration 020 with atomic external-operation lease claim, renewal, and release functions. Claiming serializes on the operation row, transitions PENDING to IN_PROGRESS, refuses a live lease, and increments the persisted fencing token on takeover; renewal and release require the current owner/token, and release preserves the token row to prevent token reset. Tests 46–49 cover live-lease exclusion, expiry takeover, stale-owner rejection, and reconciliation re-leasing without repeating execution. Exact executable baseline `51946f8a1cc95a36c0b6056f0cb909218aad7b45`: Application CI `52100291132` passed 415 tests; Documentation Validation `52100291118` passed 23 tests; PostgreSQL 18.7 / Python 3.15 disposable PoC `52100291098` passed 99 tests in 16.483 seconds and uploaded artifact `17971893228` (SHA-256 `c414a900a18f4778c06b6a97c25e6d648b505c0dccaab54da41ee207a8f9dfbc`). These are isolated PoC primitives, not a production worker, scheduler, heartbeat loop, provider-specific reconciliation adapter, or external exactly-once guarantee.


**Revision Note (v2.37):** Adds test 50, which starts two independent PostgreSQL connections behind a barrier and concurrently calls `claim_external_operation_lease` for one PENDING operation. The operation-row lock serializes the claims; exactly one worker receives token 1, the other receives no lease, and the operation transitions once to IN_PROGRESS. Exact executable baseline `51946f8a1cc95a36c0b6056f0cb909218aad7b45`: Application CI `52100747643` passed 415 tests; Documentation Validation `52100747567` passed 23 tests; PostgreSQL 18.7 / Python 3.15 disposable PoC `52100747729` passed 100 tests in 20.823 seconds and uploaded artifact `17972990624` (SHA-256 `39f5c35fe6baafb134130bbe573c62c352173ab40721970ecf08c696949afdfa`). This is still an isolated disposable PoC; no production worker, scheduler, heartbeat loop, provider-specific reconciliation, or external exactly-once guarantee is established.


**Revision Note (v2.38):** Records migration 021's safety correction for expired execution leases. An expired `IN_PROGRESS` operation is changed to `RECONCILIATION_REQUIRED` during atomic lease takeover, so the new owner cannot repeat a possibly completed external effect. Test 51 proves retry is gated on `RECONCILED_NOT_APPLIED`, lease release, and a new fencing token. Exact executable baseline `51946f8a1cc95a36c0b6056f0cb909218aad7b45`: Application CI `52101430643` passed 415 tests; Documentation Validation `52101430634` passed 23 tests; PostgreSQL 18.7 / Python 3.15 disposable PoC `52101430666` passed 101 tests in 24.551 seconds and uploaded artifact `17972677745` (SHA-256 `16f62bda098cf7c4c3c2412996ef86c0c347613664e683bdda66689820fbb8b9`). The recovery behavior is still a database-backed PoC primitive, not a production worker or provider reconciliation integration.


**Revision Note (v2.39):** Implements the next PoC recovery tranche: `external_operation_recovery_worker.py` introduces a provider-independent, injected reconciliation Protocol and one-operation recovery loop. It claims expired/unleased `RECONCILIATION_REQUIRED` work with the database lease/fencing function, performs provider lookup outside database locks, and persists outcomes only if its token is still current. Migration 022 fixes the reconciliation state trigger so `OUTCOME_UNKNOWN` from a reconciliation attempt is retained as a non-terminal observation instead of raising a CASE exception. Tests 52–53 cover applied, not-applied, indeterminate, and provider-exception behavior. Exact-main code/test commit: `dfb1ece915d3ecba8b4108dec9d08bfb0bc2a868`. Application CI `52102674280` passed 415 tests; Documentation Validation `52102674251` passed 23 tests; PostgreSQL PoC `52102674210` passed 103 tests in 25.018 seconds (artifact `17973297336`, SHA-256 `42b27c21db9ba7a8f395a49c2247de7a9e4746a2f56c5970ba775c02e87154f5`). This remains an isolated disposable-database PoC. No real provider adapter, scheduler, heartbeat renewal, production recovery deployment, or external exactly-once guarantee is established.


**Revision Note (v2.40):** Corrects the inspected exact-main and audited executable baseline to `dfb1ece915d3ecba8b4108dec9d08bfb0bc2a868`. The recovery worker described in v2.39 is a disposable PostgreSQL PoC component, not a deployed production recovery service. Its provider adapter, scheduler, and lease heartbeat remain outstanding. The verified PoC evidence remains 103 passing tests (run `52102674210`, artifact `17973297336`).


**Revision Note (v2.41):** Separates the inspected documentation snapshot from the executable code/test baseline. The inspected exact-main repository snapshot is `e6e4591a09b18d74a39726fe589d781bbd0bf392`; the executable recovery-worker code/test baseline remains `dfb1ece915d3ecba8b4108dec9d08bfb0bc2a868`. All three workflows passed on the inspected snapshot: Application CI `52103032405`, Documentation Validation `52103032492`, and PostgreSQL PoC `52103032431` (103 tests; artifact `17973078568`).


**Revision Note (v2.42):** Audits the lease-heartbeat improvement in exact-main executable commit `497588a931bdc94182098b84c0664ab5f4f4fe5c`. During provider reconciliation, the PoC worker renews the lease at one-third of the configured lease duration using the current owner and fencing token. If renewal fails, it reports `LEASE_LOST` and does not persist the provider result. New test 54 validates a 1.4-second provider lookup with a one-second lease. Application CI `52104435817` passed 415 tests; Documentation Validation `52104435860` passed 23 tests; PostgreSQL PoC `52104435797` passed 104 tests in 19.066 seconds (artifact `17973682964`, SHA-256 `4909dad5f62fe4d3355f34fe9f29471e14986dd256a6311685784363d5e2fec9`). This is still PoC-only; production scheduling, provider adapters, deployment, and external exactly-once guarantees remain absent.


**Revision Note (v2.43):** Adds the stale-worker takeover test to the current audit. Test 55 forces a lease takeover through a second PostgreSQL connection while provider reconciliation is running; the original worker detects the changed fencing token, returns `LEASE_LOST`, and writes no reconciliation attempt. Exact-main executable commit `5a1cae5d4ded3967f2eb076e2e2622e2a0a2bfa2`. Application CI `52104665134` passed 415 tests; Documentation Validation `52104665146` passed 23 tests; PostgreSQL PoC `52104665141` passed 105 tests in 21.673 seconds (artifact `17974606192`, SHA-256 `793ed0277f731dad5ab3be46cd1562ed6c7361a59045a1af977cdb19201cf0ab`). The recovery worker remains a disposable PoC and is not a production service.


**Revision Note (v2.44):** Refreshes the repository snapshot to exact `main` HEAD `3df2c0629c12d7f82e8e6697a316c6349e066d40` and distinguishes it from the unchanged executable code/test baseline `5a1cae5d4ded3967f2eb076e2e2622e2a0a2bfa2`. All three workflows succeeded on exact HEAD: Application CI `52104820132` passed 415 tests, Documentation Validation `52104820098` passed 23 validator tests and repository-wide checks, and PostgreSQL PoC `52104820102` succeeded with artifact `17974268101`. Tests 54–55 verify recovery lease renewal and stale-worker fencing behavior. No production capability, ADR acceptance, or production qualification is implied.


**Revision Note (v2.45):** Refreshes the exact-main audit to `effc2d44c9432fab839965b0c28158744c3a600b` and records all three successful exact-HEAD workflows: Application CI `52105332327` (415 tests), Documentation Validation `52105332321` (23 validator tests and repository-wide checks), and PostgreSQL PoC `52105332337` (105 tests in 20.771 seconds; artifact `17973779397`, SHA-256 `b9e963abf6a18e57ef7487442af243acf830b81cebbae2eb2a7946b64f890b62`). Distinguishes the current disposable backup/restore, migration and crash-recovery evidence from production qualification, and points to the versioned workload-profile worksheet in GENI-OPS-013 §8.1; all workload and SLO values remain UNSET.


**Revision Note (v2.46):** Refreshes the exact-main audit snapshot to `c990ba7802d7d0441ea0df22da0f6707ee732289` while retaining executable code/test baseline `5a1cae5d4ded3967f2eb076e2e2622e2a0a2bfa2`. Records exact-HEAD Application CI `52106560067` (415 tests), Documentation Validation `52106560113` (23 validator tests and repository-wide checks), and PostgreSQL PoC `52106560083` (105 tests in 25.827 seconds; artifact `17974414397`, SHA-256 `1dae049cea066e97f34ba3a86870510927199a340041837d0e9afcf425323b5e`). All results remain development/PoC evidence; production qualification, workload approval, ADR acceptance, and capability activation remain unchanged.


**Revision Note (v2.47):** Records the executable SourceArticleIdentity domain contract and its unit coverage. The object validates only the documented identifier/version fields and optional URL syntax; it does not invent canonicalization, redirect, collision, or migration policy. Source acquisition and production adapter gates remain closed.


**Revision Note (v2.48):** Refreshes the audited code/test snapshot to `6e5796f3177ca15e0cc69b348baa90c1892bec9b`, records the SourceArticleIdentity implementation and its tests, and explicitly leaves fresh CI validation pending. The previous fully green baseline remains separately recorded in v2.46; no new test success is claimed.


**Revision Note (v2.49):** Refreshes exact-main verification to `8dac4d372285247caa8524c174081a852a84825a` and records 429 passing Application CI tests, 23 passing documentation validator tests, and 105 passing PostgreSQL PoC tests. Adds the SourceArticleIdentity implementation and its 14 test cases to the audited executable snapshot. Production qualification and owner decision gates remain open.


**Revision Note (v2.50):** Removes the duplicate SourceArticleIdentity definition discovered during the post-implementation architecture review and strengthens ArticleRepository tests for normalization-version scoping and canonical-URL independence. Fresh CI validation is pending on this correction commit.


**Revision Note (v2.51):** Records the correction that removes the duplicate SourceArticleIdentity type and makes repository contract tests assert normalization-version scoping and canonical-URL independence. Exact-HEAD validation of this correction is pending; prior green evidence remains pinned to its recorded snapshot.


**Revision Note (v2.52):** Refreshes exact-main audit and verification evidence to `84236539b361e1d4f46fc5bfae58b324d7613792`: 417 passing Application CI tests, 23 passing documentation validator tests, and 105 passing PostgreSQL PoC tests (artifact `17975568799`). Records the canonical SourceArticleIdentity consolidation and repository identity-key tests. Production qualification and owner decision gates remain open.


**Revision Note (v2.53):** Refreshes exact-main verification to `e27f5a068967dda4d19750513d452c5042f79342`: Application CI 417 tests, Documentation Validation 23 validator tests, and PostgreSQL PoC 105 tests (artifact `17975728312`). The executable source/test baseline remains `84236539b361e1d4f46fc5bfae58b324d7613792`; no production approval or capability activation is implied.


**Revision Note (v2.54):** Adds the exploratory PostgreSQL benchmark harness and manual-only workflow to the audit. Exact-HEAD validation on `b2ff0720c0b6962bb6f891c8eb9b7ebc721ac508` passed 417 Application CI tests, 23 documentation validator tests, and 112 PostgreSQL PoC tests. The benchmark has not been dispatched; no throughput, latency, or capacity result is claimed.


**Revision Note (v2.55):** Records the benchmark identity-key correction and exact-main validation on `f11de79964efdbabe90f69020c11692eea0a8bff`: 417 Application CI tests, 23 documentation validator tests, and 113 PostgreSQL PoC tests. The manual benchmark workflow remains unexecuted pending explicit run parameters; no measured performance claim is made.


**Revision Note (v2.56):** Refreshes exact-main verification to `b913b72bd933572b48d7eebcb8ffe02e18d5bc98`: 417 Application CI tests, 23 documentation validator tests, and 113 PostgreSQL PoC tests. Records the benchmark identity tuple and clarifies that the manual benchmark has not been dispatched. No performance or production qualification claim is made.


**Revision Note (v2.57):** Records the Project Owner's explicit approval dated 2026-12-27 for all twenty ADRs and synchronizes the current governance finding. The approval closes the ADR decision-status gate only. It does not change the audited executable baseline, readiness verdict, or production capability state. The latest exact-HEAD validation remains the previously recorded green baseline until this documentation-only approval commit is validated; the manual benchmark remains undispatched and no performance result is claimed.


**Revision Note (v2.58):** Refreshes the exact-main audit snapshot to `76e0f313b2c6809bc831c6f60e2059a00b654799` and records successful exact-HEAD Application CI (`52116033827`, 419 tests), Documentation Validation (`52116033832`, 25 validator tests and repository-wide checks), and PostgreSQL 18.7 / Python 3.15 disposable PoC (`52116033782`, 113 tests in 20.694 seconds; artifact `17978512480`, SHA-256 `0832c03bb02b1a630f6b28e1a33be56282f1160593493550def0eb8bbe36495c`). The executable code/test baseline remains `f11de79964efdbabe90f69020c11692eea0a8bff`; all twenty ADRs remain Accepted while production qualification, DTO closure, grants, rights, privacy, and capability gates remain independent. The manual benchmark remains undispatched; no performance measurement or production qualification is claimed.


**Revision Note (v2.59):** Refreshes the audited executable snapshot to `ce3941cbee2ac8b8edd46acb11357afb367538ca` and records successful Application CI `52120633121` (432 tests), Documentation Validation `52120633077` (25 validator tests and repository-wide checks), and PostgreSQL 18.7 / Python 3.15 disposable PoC `52120633078` (113 tests in 26.312 seconds; artifact `17981030852`, SHA-256 `e5065c5740c6cec583a98e6015d8dbe4d703b65eef9e26290c0dbe218b7ae4a4`). The audit also corrects the accepted PostgreSQL ADR status in the README and ADR body while preserving separate production qualification gates. The PoC remains disposable evidence, not production qualification.


**Revision Note (v2.60):** Reconciles the audit metadata and exact-commit evidence with the inspected `main` snapshot `b6eb2507117e7bba984dccf6c756e7ed54d297ae`. The executable code/test baseline remains `ce3941cbee2ac8b8edd46acb11357afb367538ca`; exact-HEAD Application CI `52121783765` passed 432 tests with lockfile verification, Ruff, and strict mypy; Documentation Validation `52121783783` passed 25 validator tests and repository-wide checks; PostgreSQL 18.7 / Python 3.15 disposable PoC `52121783793` passed 113 tests and uploaded artifact `17981555470` (SHA-256 `28393915b7d0d586db68d661e678a8c61bccc07cca42ed73e6a529ce67ae521a`). Corrects stale audit version/HEAD references and retains all production, rights, privacy, security, and capability gates. No production qualification or capability activation is implied.
