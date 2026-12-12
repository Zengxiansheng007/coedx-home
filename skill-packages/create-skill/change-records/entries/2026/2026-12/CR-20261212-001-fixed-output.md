# CR-20261212-001 - Fixed-format files and reply blocks

| Field | Value |
|---|---|
| Status | validated |
| Target Skill | create-skill |
| Change Type | added, changed, validation |
| Scope | core-skill-md, references-and-assets, scripts-and-validation, safety-and-governance, downstream-and-handoff |
| Source | #252 v0.1, #253 through #257 |
| Baseline | coedx-home 82c982aadda0f8ebffcca32602dcb19c931ed63a plus the portable 17-file create-skill package at 7ef6211285123e4da35ec51aa4b0d26995597037, entry SHA-256 a078f665db913fb455552e7ee3ddb328413fcf6854207953253ce27a850dc2c5 |
| Author | Codex |
| Related Records | CR-20260928-001 |

## Summary

Prepare reusable generators and checks during authoring. Check what will actually
be delivered, including a final business block in an ordinary conversation.

## Context And Problem

The source baseline checked package structure. It could not determine whether
a run left a field unfilled or a reply dropped a required column.

## Sections Changed

| File | Section | Change Summary |
|---|---|---|
| SKILL.md | Trigger, workflow and validation | Add direct conversation routing and the authoring procedure. |
| references/fixed-output.md | All | Supported formats, reuse, draft lifecycle and scope. |
| references/skill-brief-template.md, references/skill-artifact-contract.md, references/skill-quality-gates.md | Inputs and checks | Document per-output requirements and evidence. |
| scripts/prepare_output.py | CLI | Qualify selected adapters, copy the runner and add instructions. |
| scripts/fixed_output.py | CLI | Generate, validate, show and compare individual results. |
| scripts/validate_create_skill.py | Resource paths | Separate adjacent script and contract arguments. |
| scripts/test_fixed_output.py | Regression suite | Exercise the emitted Skill and direct reply entry. |
| gate-contract.json | Declaration | No claim of host enforcement. |

## Decision And Alternatives

Use a shared program that can be bundled with a new Skill or called directly.
Limit built-in layouts to those explicitly supported. Use a purpose-built
checker for richer schemas or layouts. Keep validation local and separate
from installation and publication.

## Detailed Change

- #253 and #254 cover Markdown files, JSON types, portable scripts and reuse.
- #255 checks the rendered text, including comparison with working data.
- #256 preserves incomplete drafts and distinguishes missing evidence from
  invalid content. #257 compares versions independently per object.
- Preserve source history using the existing portable, path-redacted records.

## Impact Analysis

Existing free-form Skills have no new output requirement. New Markdown workflows
need markdown-it-py. Generated packages run independently of the creator.
The repository checks both copies and runs the existing and new regression suites.
Existing installed copies and the requirement index are outside this update.

## Validation Evidence

| Check | Command or Method | Result | Evidence |
|---|---|---|---|
| Baseline | Compare source inventory and installed code | Matched | Only two historical records differ by path redaction. |
| Candidate | validate_create_skill.py with default, change-records and gate-contract modes | Passed | P0, P1 and P2 counts were all zero. The declaration grants no host acceptance. |
| Regression | test_create_skill.py and unittest discovery of test_fixed_output.py | Passed | Existing validator checks plus 9 fixed-output cases. The first integrated run exposed adjacent resource arguments. Negative tests also caught a prefilled generator and a comment-only section. |
| Generated Skill | Export report request with synthetic observations | Passed | Opened the Markdown report and checked the rendered reply. Both rejected missing evidence and retained corrections. |
| Independent runtime | 10 real CLI checks for AC-001 through AC-009 | Passed | Tested generation, value types, display, missing input, stale content and missing sections with independent expected values. |
| Independent conversation | Direct fixed-format request, without invoking a business Skill | Passed | A missing evidence column failed. All three corrected lines matched the actual reply exactly. A link remained outside the checked block. |
| Data and links | Candidate scanner, Markdown links and copy comparison | Passed | No private path or credential findings. Source and distribution files agree. |

## Safety And Privacy

Only explicitly chosen, reviewed local programs may run. Use authorized
synthetic inputs and keep drafts and reports outside shared packages.
No automatic installation or service credential is needed.

## Risks And Follow-up

These are cooperative checks. A format pass does not establish business facts,
authorize publishing or control every possible host write. A new environment
must verify its own runtime, dependencies and selected adapters before use.

Refs: #252, #253, #254, #255, #256, #257
