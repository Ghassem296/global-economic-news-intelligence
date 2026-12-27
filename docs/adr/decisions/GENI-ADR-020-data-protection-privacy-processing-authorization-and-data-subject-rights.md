# GENI-ADR-020 — Data Protection, Privacy Processing Authorization, and Data Subject Rights Architecture

**Project:** Global Economic News Intelligence  
**ADR ID:** GENI-ADR-020  
**Title:** Data Protection, Privacy Processing Authorization, and Data Subject Rights Architecture  
**Status:** Accepted
**Version:** 1.4
**Date:** 2026-11-27  
**Decision Owner:** Project Owner  
**Prepared By:** AI Architecture Assistant  
**Approved By:** Project Owner

---

## 1. Context and Problem Statement

GENI has a content-rights model for source publications and a separate Data Protection and Privacy Specification (Document 14). Content rights govern permissions attached to publisher/source content. They do not establish whether personal data may be processed for a particular purpose, sent to a particular model provider, transferred to a particular region, retained, or disclosed in response to an individual's request.

The current architecture lacks a complete execution model for privacy authorization, data-subject requests, personal-data lineage, processor governance, and deletion propagation. Treating privacy as a keyword or policy-only concern would leave application workflows unable to enforce the specification.

## 2. Decision Question

What logical architecture shall govern personal-data processing and data-subject rights across domain data, derived artifacts, LLM/provider boundaries, operations, and evidence?

## 3. Requirements and Constraints

- Keep Content Rights authorization and Privacy Processing Authorization independent and conjunctive where both apply.
- Deny external processing when either required authorization is missing, unknown, expired, revoked, or out of scope.
- Represent purposes, data categories, processing operations, destinations, regions, retention and provider posture as versioned policy inputs.
- Support verified data-subject request intake, discovery, action, exception review, verification, response and audit.
- Trace personal data into derived artifacts and external processing without conflating personal-data lineage with article provenance or content-rights lineage.
- Support correction, access, restriction, objection, deletion and applicable export workflows, subject to jurisdiction-specific legal review and documented exceptions.
- Avoid assuming a physical table per logical concept or selecting a database, transport, identity provider, legal basis, jurisdiction, or retention duration in this ADR.
- Preserve data minimization in prompts, logs, traces, evaluation artifacts, backups and provider requests.

## 4. Alternatives Considered

### 4.1 Privacy as Content Rights Extension

Rejected. Publisher content permissions and individual privacy rights have different subjects, purposes, legal bases, scopes and enforcement conditions. Combining them creates unsafe authorization ambiguity.

### 4.2 Privacy as Documentation-Only Policy

Rejected. Policy without service, data and workflow contracts cannot reliably enforce processing restrictions or execute rights requests.

### 4.3 Dedicated Privacy Domain and Cross-Cutting Authorization

Recommended. Introduce a logical Privacy domain, a PrivacyManagementService, an independent PrivacyProcessingAuthorization policy, personal-data lineage, processor/transfer governance records and explicit workflow contracts. Physical persistence and public transport remain implementation decisions.

## 5. Evaluation and Comparison

The alternatives are compared against authorization independence, enforceability, auditability, data-subject rights execution, provider/transfer control, and implementation complexity.

| Alternative | Authorization separation | Executable rights workflows | Provider/transfer governance | Assessment |
|---|---|---|---|---|
| Privacy as a Content Rights extension | Fails: publisher permissions and personal-data permissions have different subjects and scopes. | Partial and ambiguous. | Does not provide an independent control plane. | Rejected |
| Documentation-only privacy policy | Conceptually separate but not enforced at runtime. | Not executable. | Cannot reliably block unknown provider posture. | Rejected |
| Dedicated Privacy domain and cross-cutting authorization | Independent and conjunctive with content-rights checks. | Explicit service, lineage, request, and deletion workflows. | Versioned provider/region/purpose authorization. | Recommended |

No legal basis, jurisdiction, processor, retention duration, or provider is selected by this comparison. Those remain subject to qualified review and separate approval.

## 6. Recommended Decision

Adopt the following proposed architecture:

1. **Independent authorization gates.** For an operation involving source content and personal data, ContentRightsService evaluates content permissions and PrivacyProcessingAuthorization evaluates personal-data permissions. Both must independently authorize the exact operation, purpose, recipient/provider, region and policy version. Neither service may grant the other's permission.
2. **PrivacyManagementService.** Owns the data-subject request lifecycle, identity/authority verification coordination, discovery orchestration, legal-hold/exception review, execution coordination, verification evidence and response status. It does not itself decide unresolved legal questions.
3. **Logical privacy records.** Define PersonalDataInventory, ProcessingPurpose, PrivacyProcessingBasis, PrivacyAuthorizationDecision, DataSubjectReference, DataSubjectRequest, DataSubjectRequestAction, PrivacyDeletionRecord, ProcessorRegister, InternationalTransferAssessment and PrivacyImpactAssessment. These are logical records/value objects/aggregates; storage may normalize or combine them according to approved persistence design.
4. **Personal Data Lineage.** Maintain traceable links from personal-data source/reference through processing runs, prompts/requests, provider destinations and derived artifacts/outputs. Use opaque subject linkage tokens with restricted access; do not place direct identifiers in general-purpose telemetry.
5. **Derived-data propagation.** Access, correction, restriction and deletion workflows discover and evaluate dependent derived artifacts, embeddings, reports, evaluation artifacts, caches and provider-side copies. Each target records requested, attempted, completed, unavailable, legally excepted or unverifiable outcomes. A request is not marked complete merely because a source row was deleted.
6. **Processor and transfer register.** Maintain approved processor/subprocessor, service, purpose, data categories, processing region, retention, training-use posture, deletion capability, contract/safeguard references, review date and approval state. Unknown posture blocks the affected external processing.
7. **LLM boundary.** Before any provider call, evaluate content rights and privacy authorization independently; apply minimization/redaction; bind the authorization decision to provider/model, region, purpose, data classification, policy version and request. Re-check on retries or destination/configuration changes.
8. **Operational evidence.** Keep append-only or tamper-evident request/action/authorization/deletion/transfer audit evidence with strict access and minimization. Logs and traces must not become an uncontrolled copy of personal data.
9. **API neutrality.** Define internal command/query contracts first. A public endpoint, UI, support channel or identity mechanism is not selected by this ADR; the authorized intake channel must be specified before production.
10. **Legal review boundary.** Controller/processor roles, lawful bases, applicable rights, deadlines, exceptions, transfer mechanisms, notice obligations and retention periods remain jurisdiction- and fact-dependent open decisions requiring qualified legal/privacy review.

### 6.1 Rationale

This separation prevents publisher licensing from being mistaken for permission to process personal data. A dedicated workflow makes rights requests actionable and auditable. Personal-data lineage is necessary to find derived and externally processed data. Fail-closed provider controls reduce accidental disclosure when provider terms or transfer posture are unknown.

## 7. Final Decision

**Selected Alternative:** The recommended alternative in Section 6, accepted by the Project Owner on 2026-12-27; unselected configuration and operational parameters remain open.
**Decision Status:** Accepted
**Decision Owner:** Project Owner  
**Approved By:** Project Owner
**Approval Date:** 2026-12-27

**Decision Rationale:** Section 6 contains the recommendation. No production personal-data processing is authorized by this proposal.

**Conditions or Restrictions:**
- This ADR is Accepted; production personal-data processing remains disabled until the separate legal, privacy, authorization, and release gates are satisfied.
- Do not infer legal basis, jurisdiction, processor approval, transfer permission, retention duration, or rights-request deadlines.
- Keep affected production processing disabled until the required legal/privacy review, implementation controls, and verification evidence are complete.

## 8. Consequences and Trade-Offs

### 8.1 Positive Consequences

- Explicit, independently testable privacy authorization.
- Discoverable relationships between subjects, processing and derived artifacts.
- Repeatable rights-request execution and evidence.
- Provider and transfer posture becomes reviewable and enforceable.
- Clear separation between content rights, privacy rights and article provenance.

### 8.2 Negative Consequences

- Additional domain records, policy evaluation and workflow complexity.
- Data lineage increases write volume and retention considerations.
- Provider deletion and backup reconciliation may be technically unavailable or asynchronous.
- Identity verification and legal exceptions require human governance and jurisdiction-specific procedures.

### 8.3 Technical Trade-Offs

The proposal deliberately keeps content-rights authorization and privacy-processing authorization as separate, conjunctive controls. This adds policy and audit complexity but prevents one permission from being mistaken for the other.

Personal-data lineage and opaque subject-linkage tokens improve discoverability while requiring additional access-control, minimization, and retention discipline. Derived-data deletion may be asynchronous or unverifiable when a provider does not expose a reliable deletion capability.

### 8.4 Operational Consequences

The design requires an operational workflow for identity/authority verification, request triage, legal-hold and exception review, execution, verification, and response evidence. Provider deletion, backup restoration, and transfer posture require explicit runbooks, reconciliation, monitoring, and escalation rather than assuming a single synchronous delete operation.

### 8.5 Product and Business Consequences

The proposal enables auditable handling of data-subject requests and more defensible provider/transfer decisions, but it does not select a public API, user interface, support channel, identity mechanism, or jurisdiction-specific legal policy. Affected production personal-data processing remains disabled until qualified legal/privacy review and implementation evidence satisfy the applicable gates.

### 8.6 Risks and Mitigations

| Risk | Mitigation |
|---|---|
| Content rights incorrectly treated as privacy permission | Separate services and conjunctive checks; negative tests |
| Incomplete discovery of derived data | Lineage completeness gates, reconciliation and exception reporting |
| Personal data leaks through telemetry | Allowlisted fields, redaction, canary-secret tests and access controls |
| Provider retains data after local deletion | Provider register, deletion capability evidence, follow-up and explicit unverifiable state |
| Legal deadlines or exceptions are guessed | Do not hard-code legal rules before legal review; configurable approved policy |
| Restore reintroduces deleted data | Deletion tombstones/ledger and post-restore reconciliation before serving traffic |

## 9. Impact on Architecture and Documentation

### 9.1 Affected Components

- PrivacyManagementService for data-subject request lifecycle and execution coordination.
- PrivacyProcessingAuthorization and its policy-evaluation boundary.
- ContentRightsService as the independent content-rights authorization gate.
- Personal Data Lineage and the restricted subject-linkage mechanism.
- Processor and international-transfer register.
- Provider egress controls, deletion orchestration, audit evidence, and post-restore reconciliation.

### 9.2 Affected Data Models and Interfaces

The proposed logical records and contracts include:

- PersonalDataInventory and ProcessingPurpose.
- PrivacyProcessingBasis and PrivacyAuthorizationDecision.
- DataSubjectReference, DataSubjectRequest, and DataSubjectRequestAction.
- PrivacyDeletionRecord and Personal Data Lineage relationships.
- ProcessorRegister, InternationalTransferAssessment, and PrivacyImpactAssessment.
- Internal privacy commands, queries, authorization decisions, and idempotent workflow contracts.

These remain logical proposals; physical persistence and exact field-level contracts are governed by the relevant data and API specifications.

### 9.3 Affected Documents

- `docs/02-component-architecture-and-interfaces.md`: PrivacyManagementService, authorization policy interface, workflows, and repository ownership.
- `docs/03-data-model-and-storage-design.md`: logical privacy records, Personal Data Lineage, retention/deletion, and persistence boundaries.
- `docs/04-implementation-plan-and-roadmap.md`: privacy implementation stages and production gates.
- `docs/08-security-architecture-and-threat-model.md`: privacy threat controls and independent provider authorization.
- `docs/09-api-and-integration-contracts.md`: internal privacy commands, queries, authorization, and idempotency contracts.
- `docs/12-testing-and-evaluation-strategy.md`: privacy unit, integration, security, provider, and restore tests.
- `docs/13-deployment-operations-and-observability.md`: data-subject request, provider deletion, transfer, and restore runbooks.
- `docs/14-data-protection-and-privacy-specification.md`: authoritative privacy policy requirements and unresolved legal decisions.
- `docs/07-documentation-registry.md` and `docs/adr/README.md`: inventory and dependency updates.

### 9.4 Related ADRs

| ADR ID | Relationship | Explanation |
|---|---|---|
| GENI-ADR-013 | Related to | Defines the separate content-rights boundary for source access, retention, external processing, and republication. Privacy authorization remains independent and must also authorize applicable personal-data processing. |

A cross-reference does not accept GENI-ADR-013 or this ADR, and does not authorize production processing.

## 10. Implementation Implications

Implementation must proceed in dependency order: inventory/classification and purpose register; privacy records and lineage; authorization policy and provider register; request workflow and internal contracts; derived-data and provider deletion orchestration; audit/telemetry controls; tests and operational exercises.

No production personal-data processing is authorized merely by publishing or accepting this ADR. Production gates require implemented controls and evidence.

## 11. Acceptance Criteria

- Content Rights and Privacy Processing Authorization have separate interfaces, decisions and negative tests.
- Every external LLM/provider request involving personal data is bound to a current, immutable, purpose/operation/category/provider/model/region-scoped PrivacyAuthorizationDecision and applicable content-rights decision.
- Personal-data lineage can discover source and derived records for a test subject without broad direct-identifier exposure.
- Rights-request state transitions, idempotency, exception handling and completion evidence are tested.
- Processor/transfer records are required for relevant external processing; unknown posture fails closed.
- Backup restore cannot reintroduce data marked for deletion without reconciliation.
- Logs, traces, prompts and evaluation artifacts pass privacy minimization tests.
- Legal/privacy open decisions are resolved by qualified review before the affected production processing begins.

## 12. Review and Reconsideration

Reconsider if legal review changes the applicable roles/rights, provider capabilities materially change, lineage costs are disproportionate, or implementation evidence shows that the proposed boundaries cannot be reliably enforced.

## 13. References and Supporting Evidence

- GENI-PRIV-014 — Data Protection and Privacy Specification.
- GENI-ARCH-002 — Component Architecture and Interface Contracts.
- GENI-DATA-003 — Data Model and Storage Design.
- GENI-SEC-008 — Security Architecture and Threat Model.
- GENI-API-009 — API and Integration Contracts.
- GENI-EVAL-012 — Testing and Evaluation Strategy.
- GENI-OPS-013 — Deployment, Operations, and Observability.
- GENI-ADR-013 — News Content Access, Full-Text Retention, Licensing, and Republishing.

## 14. Decision History

| Version | Date | Status | Change Summary | Author or Reviewer |
|---|---|---|---|---|
| 1.0 | 2026-11-18 | Proposed | Initial privacy execution architecture proposal | AI Architecture Assistant |
| 1.1 | 2026-11-18 | Proposed | Added immutable scoped privacy authorization decision and repository contract | AI Architecture Assistant |
| 1.2 | 2026-11-24 | Proposed | Aligned section structure with the standard ADR template; added explicit alternative evaluation and a separate pending Final Decision gate without authorizing production processing. | AI Architecture Assistant |
| 1.3 | 2026-11-27 | Proposed | Completes the standard consequences and impact subsections, separates related ADRs from affected documents, and records explicit component/data-contract impacts without authorizing production processing. | AI Architecture Assistant |
| 1.4 | 2026-12-27 | Accepted | Records the Project Owner's acceptance of this architectural direction; production and capability gates remain separate. | Project Owner |

**End of ADR**


### Approval Record

**Approval Record — 2026-12-27**

- **Decision:** Accepted.
- **Decision authority:** Project Owner.
- **Approval basis:** Explicit Project Owner instruction in this conversation: approve the ADRs and proceed without further approval prompts.
- **Scope:** Acceptance applies to the architectural direction and constraints recorded in this ADR, including its explicit fail-closed boundaries and non-goals. It does not constitute implementation completion, production readiness, legal advice or legal compliance certification, a third-party licence or authorization, a provider contract, an operational SLO/workload selection, or activation of gated capabilities.
- **Open inputs:** Any explicitly unresolved provider, jurisdiction, retention, workload, threshold, authorization, cost, or operational parameter remains unset and must be resolved through its stated gate before the dependent capability is enabled.
