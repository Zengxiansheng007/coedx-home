# Safety And Governance Change Ledger

## Purpose

Record changes that affect approval gates, sensitive-data handling, forbidden actions, record governance, status decisions, or completion authority.

## Outline

| Date | Change ID | Section | Change Type | Summary | Status |
|---|---|---|---|---|---|
| 2026-12-12 | CR-20261212-002 | Private diagnostics | fixed | Route a bounded rejection message to private stderr and suppress successful adapter output. | validated |
| 2026-12-12 | CR-20261212-001 | Delivery boundary | changed | Avoid changing the authority of the Agent or host. | validated |
| 2026-09-28 | CR-20260928-001 | Acceptance and runtime enforcement boundary | governance | Reserve acceptance for trusted host and deny missing or stale protected-action decisions. | validated |
| 2026-08-09 | CR-20260809-001 | Traceability contract / final response contract | governance | Add explicit incomplete/blocked behavior when records or validation cannot be completed. | validated |

## Detailed Records

### CR-20261212-002 - validation-boundaries

- Section changed: Private diagnostics.
- Before: The runner discarded both streams and directed the operator to missing evidence.
- After: Route a bounded rejection message to private stderr and suppress successful adapter output.
- Why: Address reproduced findings from PR #259.
- Impact: Package checks and newly generated output workflows.
- Validation: See the regression evidence in the detail record.
- Detail record: [CR-20261212-002](../entries/2026/2026-12/CR-20261212-002-validation-boundaries.md)

### CR-20261212-001 - fixed-output

- Section changed: Delivery boundary.
- Before: An author could mistake a local structure check for a release decision.
- After: Keep draft ownership and separate business evidence, reviewed adapters and host review. Declare no independent enforced gates.
- Why: Avoid changing the authority of the Agent or host.
- Impact: Delivery boundary for fixed-format Skills and replies.
- Validation: See the checks and limitations in the detail record.
- Detail record: [CR-20261212-001](../entries/2026/2026-12/CR-20261212-001-fixed-output.md)

### CR-20260928-001 - independent-acceptance-boundary

- Section changed: mandatory gate and adoption policy.
- Before: A package report could carry an accepted-like status without independent runtime evidence.
- After: Agent reports are candidates; a trusted host alone issues scoped acceptance and controls protected effects.
- Why: The Agent must not be able to skip or self-certify a mandatory condition.
- Impact: Without a verified host, hard-gate claims stay draft or review-required.
- Validation: Global focused tests and structure checks passed; embedded sensitive scan reported no findings.
- Detail record: ../entries/2026/2026-09/CR-20260928-001-trusted-gate-contract.md

### CR-20260809-001 - governance-boundary

- Section changed: traceability contract and validation requirements.
- Before: Completion could be reported with validation output but without a structured self-record.
- After: A file-changing update is incomplete unless records, evidence, and final response references are updated or explicitly blocked.
- Why: Development System and final PRD require Codex-owned completion judgment and traceability.
- Impact: Future updates have clearer stop and approval behavior.
- Validation: Workspace copy passed validation; global deployment remains approval-gated.
- Detail record: ../entries/2026/2026-08/CR-20260809-001-traceable-change-records.md
