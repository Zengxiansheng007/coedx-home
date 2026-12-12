# Downstream And Handoff Change Ledger

## Purpose

Record changes to the contract passed from `create-skill` candidates to a controlled runtime or delivery host.

## Outline

| Date | Change ID | Section | Change Type | Summary | Status |
|---|---|---|---|---|---|
| 2026-12-12 | CR-20261212-001 | Generated Skills and conversations | changed | Ensure the final delivered content matches the inspected version. | validated |
| 2026-09-28 | CR-20260928-001 | Candidate-to-host handoff | governance | Require independent gate coverage and host-owned acceptance receipt. | validated |

## Detailed Records

### CR-20261212-001 - fixed-output

- Section changed: Generated Skills and conversations.
- Before: Replies could omit a column after an internal draft had passed.
- After: Validate the actual business block and bind a separate check to each output.
- Why: Ensure the final delivered content matches the inspected version.
- Impact: Generated Skills and conversations for fixed-format Skills and replies.
- Validation: See the checks and limitations in the detail record.
- Detail record: [CR-20261212-001](../entries/2026/2026-12/CR-20261212-001-fixed-output.md)

### CR-20260928-001 - controlled-host-handoff

- Section changed: `gate-contract.json` declaration and host acceptance requirements.
- Before: Candidate validation and report status could be treated as delivery authority.
- After: The host must independently verify package bytes, effects, alternate paths, action freshness, and permissions before a scoped receipt.
- Why: The handoff needs an enforceable boundary outside Agent-writable files.
- Impact: Other runtimes must qualify their own effects and cannot inherit the first isolated-file-write result.
- Validation: Focused tests passed on workspace copy; host acceptance tests remain downstream work.
- Detail record: ../entries/2026/2026-09/CR-20260928-001-trusted-gate-contract.md
