# GENI-GATE-019 — Gate A Owner Decision Packet

**Project:** Global Economic News Intelligence  
**Document ID:** GENI-GATE-019  
**Version:** 1.2  
**Status:** Owner decisions recorded — D1–D7 accepted for bounded synthetic fixture implementation only  
**Owner:** Project Owner  
**Prepared:** 2026-12-13  
**Repository baseline:** `main` at `a071fda684cbed16398dea4ca93ad38b4de03057`  
**Governing implementation contract:** GENI-IMPL-015 v4.43  
**Related governance:** GENI-SEC-008 v1.10; GENI-ADR-002, 005, 008, 011, 013, 016, 019 and 020 (all remain independently governed)

---

## 1. Purpose and authority

This packet converts the remaining Gate A blockers into a small, reviewable set of Project Owner decisions. It is a recommendation and decision aid, not an ADR, runtime authorization, source-rights grant, privacy approval, production qualification, or change to the accepted scope of GENI-IMPL-015.

The Project Owner previously approved GENI-IMPL-015 for bounded synthetic first-slice implementation only. This packet seeks separate, explicit decisions on the seven detailed boundaries below; the prior approval must not be read as approval of D1–D7 or of any production capability. The packet proposes how to finish the minimum field-level contracts needed for an application-level, synthetic ArticleRevision-to-Report vertical slice without silently deciding unrelated production policies.

No item in this packet changes an ADR from Proposed. The Project Owner's explicit instruction in this conversation on 2026-12-13 to approve all contracts is recorded below as acceptance of D1–D7 exactly within the bounded synthetic scope recommended here. This approval authorizes implementation of the synthetic fixture tranche only; governing ADR, rights, privacy, security, and release gates remain independently binding.

## 2. Verified baseline

At the repository baseline above:

- On this packet's inspected baseline, Application CI run `49125045697` passed 395 tests, including Ruff and strict mypy.
- Documentation Validation run `49125045630` passed.
- PostgreSQL 18.7 / Python 3.15 disposable PoC run `49125045695` passed 88 tests; its uploaded artifact is recorded in the workflow run.
- The executable code/test snapshot is still `4d798126aaf1375f891760b6be9789906e4f64a0`; the later commits in this baseline are documentation-only.
- The PoC demonstrates bounded persistence and recovery behavior. It does not demonstrate a production adapter, source acquisition, automated matching/classification, application-level end-to-end orchestration, production analysis, or publication.

Passing CI and a disposable PoC do not accept an ADR or grant content/privacy permissions.

## 3. Recommended minimum vertical-slice boundary

### 3.1 Include in the first application-level synthetic path

1. Load a test-scoped Source reference and a pre-seeded fixture Article identity.
2. Append or reuse one immutable ArticleRevision and update its Article projection atomically.
3. Append one synthetic Evidence aggregate with its permitted fixture provenance/location references.
4. Append one deterministic, fixture-only Analysis with exact ArticleRevision and Evidence lineage.
5. Append one immutable Report version with exact Event, Article, Analysis and Evidence provenance links.
6. Verify idempotent replay, same-key/different-payload conflict, transaction rollback, stale-version rejection, provenance closure and fail-closed authorization preflight.

The Event is pre-seeded fixture data. The analysis is deterministic test data, not a production economic assessment. The report is an internal fixture artifact, not publishable output.

### 3.2 Explicitly exclude from this vertical slice

- Network access, source discovery, scheduled collection, RSS/API scraping, or real publisher content.
- Production SourceArticleIdentity canonicalization, redirect resolution, collision remediation, or source-adapter configuration.
- Automatic duplicate detection, clustering, event candidate retrieval, automatic event creation, or matching algorithms.
- LLM/provider calls, embeddings, external processing, personal-data processing, or provider usage records.
- Production economic importance/relevance/impact scoring or methodology.
- Review actions, publication eligibility, distribution authorization, delivery, notifications, or public endpoints.
- Production persistence adapters, production identity provider, production grant administration, or deployment qualification.

The existing duplicate/event decision services and PostgreSQL PoC may continue to receive isolated synthetic contract/regression tests. They are not pulled into the new vertical-slice orchestration until their policy and ADR gates are closed.

## 4. Decisions requested from the Project Owner

### D1 — Approve the minimum vertical-slice boundary

**Recommendation:** Approve only the sequence in §3.1, with a pre-seeded Event and synthetic fixtures. Keep every exclusion in §3.2 disabled.

**Why:** This demonstrates application orchestration, transaction boundaries and provenance without requiring source rights, production matching policy, an LLM provider, or publication authority.

**Decision required:** Accept, reject, or amend the boundary. An approval here does not accept any ADR.

### D2 — Approve fixture-only identity semantics

**Recommendation:** Use opaque, deterministic identifiers and a test-only source-scoped fixture identity for the synthetic path. Preserve the distinction between source-scoped identity, original URL, canonical URL, content hash and semantic revision fingerprint. Do not define a production canonicalization algorithm, external-ID precedence, redirect policy or migration strategy in this tranche.

**Decision required:** Confirm this test-only boundary. Production identity semantics remain open under GENI-IMPL-015 §10.12.3–10.12.5 and the applicable architecture decisions.

### D3 — Approve a query-minimizing first slice

**Recommendation:** Use exact-ID reads and explicit references for the bounded fixture path. Pre-seed the Event rather than adding EventCandidateQuery. Do not implement generic list/search DTOs unless an enabled operation demonstrably needs them. Defer CandidateListQuery, AnalysisListQuery, EvidenceListQuery, SourceCollectionQuery and their filter/sort/cursor semantics to a separately approved use case.

If a later operation needs pagination, its contract must define stable ordering, bounded limits, filter/sort binding, cursor consistency and authorization re-evaluation on every page before implementation.

**Decision required:** Confirm that unused list/search contracts are deferred rather than populated with arbitrary defaults.

### D4 — Approve the fixture authorization boundary

**Recommendation:** Keep the existing immutable `authorization_reference` and actor provenance requirements. In tests, use a test-only authorization adapter that can return ALLOW, DENY and REQUIRES_REVIEW for exact synthetic resources and operations. It must not be packaged or configured as a production policy decision point and must not issue reusable production grants.

Before production authorization, separately decide the identity/session lifecycle, role-to-permission assignments, grant administration, policy decision point, break-glass controls, separation-of-duties exceptions, validity periods and permission schema identified by GENI-SEC-008 §9.

**Decision required:** Confirm that the test-only adapter is acceptable solely for synthetic tests. No production role or grant is created by this decision.

### D5 — Confirm the content and privacy boundary

**Recommendation:** Use synthetic article text and synthetic evidence only. Keep source-derived content retention, real source acquisition, personal-data processing and provider egress disabled. Where a fixture models a rights reference, it must be visibly test-only and cannot be interpreted as a real RightsAssessment or a source license.

**Decision required:** Confirm synthetic-only fixtures. Any real source or personal data requires separate source-, operation-, purpose-, provider- and jurisdiction-specific review and authorization under GENI-ADR-013 and GENI-ADR-020.

### D6 — Approve deterministic analysis and internal-only report fixtures

**Recommendation:** The vertical slice may persist a deterministic fixture Analysis and immutable Report version only to prove typed persistence, atomic provenance links and replay behavior. Do not assign production assessment scores, economic-impact classifications, report taxonomies, public formats or calibrated confidence. Keep GENI-ADR-019 and publication/review ADRs Proposed and the publication/delivery boundaries disabled.

**Decision required:** Confirm that fixture analysis/report records are test artifacts only. This does not approve an economic methodology or report publication.

### D7 — Defer production representation and infrastructure choices

**Recommendation:** Keep domain identifiers opaque and logical schemas language-neutral. Do not choose UUID/string encoding, database driver, ORM, migration framework, transaction isolation, queue, object store, secret manager, or production topology in this DTO tranche. GENI-ADR-005 and GENI-ADR-016 remain the authority for their respective technology and operational decisions.

**Decision required:** Confirm that this tranche closes only logical fixture DTOs and leaves production technology choices to the governing ADRs.

## 5. Contract work to perform after the decisions

Once the applicable decisions above are recorded, the implementation tranche should define and test only the DTOs used by §3.1:

| Contract area | Minimum deliverable | Explicit non-goal |
|---|---|---|
| Article revision | Complete immutable command schema, ownership, revision fingerprint inputs, content-availability consistency, expected-version and idempotency behavior | Production source identity canonicalization or content rights grant |
| Evidence | Synthetic fixture append schema, exact subject/origin references, location/provenance links and validation outcomes | Real publisher quotation/extract retention or claim verification |
| Analysis | Fixture-only append schema, exact input/evidence links, deterministic output discriminator and schema version | Production economic assessment methodology or LLM execution |
| Report | Fixture-only append schema, immutable version identity, content manifest and exact provenance-link closure | Public report taxonomy, publication eligibility or delivery |
| Authorization | Test-only decision adapter contract and exact resource/action binding | Production identity, grant administration or reusable grants |
| Transaction/orchestration | One application service coordinating the approved write set in one UnitOfWork, with idempotent replay and rollback tests | External effects, async workers, leases or production deployment |

For each enabled DTO, the schema must state exact field names, types, requiredness/null semantics, caller/server ownership, validation, versioning, failure outcomes, idempotency fingerprint inputs, expected aggregate version, data classification and safe logging behavior. No omitted field or limit is to be inferred from a method name.

## 6. Acceptance criteria for the next implementation tranche

The tranche is complete only when all of the following are true:

1. Each enabled DTO has a reviewed, versioned field-level schema and tests for valid, invalid, missing, null and boundary values.
2. Every state-changing command binds authenticated/test actor metadata and an immutable authorization reference to the exact action and resource.
3. A denied or REQUIRES_REVIEW command writes no domain records, advances no aggregate version and triggers no side effect.
4. ArticleRevision, Evidence, Analysis and Report writes preserve their exact provenance and aggregate ownership.
5. The orchestration commits the intended local write set atomically; injected failure leaves no partial parent/child/link records.
6. Identical retries return the same logical result; reuse of an idempotency key with a different request fingerprint conflicts.
7. Stale aggregate versions and stale effective predecessors fail closed.
8. No real network, provider, source content, personal data or publication target is contacted.
9. Application CI, documentation validation and the disposable PostgreSQL PoC pass on the exact resulting commit.
10. The audit explicitly distinguishes fixture-level orchestration evidence from production readiness.

## 7. Decisions that remain outside this packet

The following cannot be closed by this packet or by CI:

- Formal acceptance of Proposed ADRs, including GENI-ADR-002, 005, 008, 011, 013, 016, 019 and 020.
- Source-specific licensing, collection, storage, quotation and republication permissions.
- Privacy legal basis, jurisdiction, processor approval, transfer posture, retention and data-subject workflow.
- Production identity provider, runtime roles/grants, policy administration and break-glass procedures.
- Production persistence, backup/restore, key custody, workload/capacity thresholds, RPO/RTO and operations.
- Economic assessment methodology, uncertainty calibration and publication/review authority.

Each requires its own owner decision, qualified review where applicable, implementation evidence and release gate.

## 8. Decision record

| Decision | Owner response | Date | Evidence/reference |
|---|---|---|---|
| D1 — Minimum vertical-slice boundary | **Accepted** — §3.1 only; §3.2 exclusions remain disabled | 2026-12-13 | Project Owner instruction in ChatGPT conversation: “قرداد ها را همه را تایید کن و لوامه بده” |
| D2 — Fixture-only identity semantics | **Accepted** — deterministic opaque IDs and fixture-scoped identity only | 2026-12-13 | Same explicit Project Owner instruction; bounded to recommendation above |
| D3 — Query-minimizing first slice | **Accepted** — exact-ID reads; defer unused list/search DTOs | 2026-12-13 | Same explicit Project Owner instruction; bounded to recommendation above |
| D4 — Fixture authorization boundary | **Accepted** — test-only ALLOW/DENY/REQUIRES_REVIEW adapter; no production grants | 2026-12-13 | Same explicit Project Owner instruction; bounded to recommendation above |
| D5 — Synthetic-only content/privacy boundary | **Accepted** — synthetic text/evidence only; no real source or personal data | 2026-12-13 | Same explicit Project Owner instruction; bounded to recommendation above |
| D6 — Deterministic analysis/internal report fixtures | **Accepted** — deterministic fixture analysis and internal-only report; no publication | 2026-12-13 | Same explicit Project Owner instruction; bounded to recommendation above |
| D7 — Defer production representation/infrastructure | **Accepted** — logical fixture DTOs only; production technology decisions deferred | 2026-12-13 | Same explicit Project Owner instruction; bounded to recommendation above |

**Approval boundary:** D1–D7 are accepted only for the synthetic fixture tranche described in §3.1. This is not acceptance of any of the twenty Proposed ADRs, source-content licenses, personal-data processing, provider egress, production identity/grants, production infrastructure, economic assessment methodology, human review, publication, delivery, or deployment.

---

**Revision Note (v1.0):** Establishes a bounded Project Owner decision packet for closing the next Gate A tranche. It recommends a synthetic, pre-seeded, query-minimizing ArticleRevision-to-Report orchestration path and explicitly preserves all ADR, rights, privacy, security, production-infrastructure and publication gates. No implementation authority or capability activation is granted.


**Revision Note (v1.1):** Refreshes the inspected repository baseline to `d78b7dd17633aa4b4286b58fe76aecaa5fec2990`, records the completed CI runs on that exact commit, and clarifies that the prior bounded-synthetic approval for GENI-IMPL-015 does not approve the separate D1–D7 recommendations. All seven decision records remain Pending; no new implementation, ADR, rights, privacy, security, production, or publication authority is granted.


**Revision Note (v1.2):** Records the Project Owner's explicit instruction dated 2026-12-13 to approve all contracts as acceptance of D1–D7 within the exact bounded synthetic recommendations in this packet. Corrects the inspected repository baseline to `a071fda684cbed16398dea4ca93ad38b4de03057`. Production, legal, privacy, security, ADR, and publication decisions remain outside this approval. This decision record authorizes only the synthetic fixture implementation tranche.
