# CR-20261212-002 - Validation boundaries

| Field | Value |
|---|---|
| Status | validated |
| Target Skill | create-skill |
| Change Type | fixed |
| Scope | scripts-and-validation, references-and-assets, safety-and-governance |
| Source | PR #259 review of #252 |
| Baseline | 8b9788c39bd707b0f42b4f4fd6a65674079529c1 |
| Author | Codex |
| Related Records | CR-20261212-001 |

## Summary

Reject empty metadata, check unfinished examples in Markdown and report the
first diagnostic from a reviewed validator when it rejects a delivery.

## Context And Problem

An empty mapping bypassed required fields. Removing comments from a whole
section hid visible examples. A custom validator could reject a value while
the caller lost the location and correction.

## Sections Changed

| File | Section | Change Summary |
|---|---|---|
| scripts/validate_create_skill.py | Frontmatter | Distinguish parse failure from a mapping with missing fields. |
| scripts/fixed_output.py | Markdown and adapter calls | Use parsed HTML boundaries and private diagnostics. |
| scripts/test_create_skill.py | Package regressions | Check blank metadata and empty mappings. |
| scripts/test_fixed_output.py | Output regressions | Exercise a generated Skill with code examples and a stricter validator. |
| references/fixed-output.md | Markdown and existing programs | Document comment handling and diagnostic limits. |

## Decision And Alternatives

Use the existing CommonMark parser to recognize actual comments. Keep the
same exit codes. The adapter supplies a concise location rather than requiring
the caller to run it again on a potentially different file.

## Impact Analysis

Package checks can reject previously accepted empty metadata. New Skills
copy the corrected checker. Existing standalone copies remain unchanged.
No new dependencies or host configuration are required.

## Validation Evidence

| Check | Command or Method | Result | Evidence |
|---|---|---|---|
| Reproduction | Public CLI with synthetic inputs | Confirmed | Empty mapping passed, fenced placeholders passed and both error streams were discarded. |
| Required fields | python -B scripts/test_create_skill.py | Passed | Blank, comment-only and empty mapping cases report both missing fields. |
| Output regressions | test_markdown_comment_boundaries and test_reviewed_validator_diagnostics | Passed | Real comments, visible code, unclosed examples and both diagnostic streams tested through a generated Skill. |
| Repository | python -B tools/checks.py --output-dir .scratch/pr259-review-ci | Passed | All 11 groups passed, including the fixed output suite and distribution copy comparison. |
| Package and privacy | Required records, gate declaration and sensitive pattern scan | Passed | No P0, P1, P2 or private path findings. Both package trees match. |

## Safety And Privacy

Only run an explicitly reviewed adapter with matching bytes. Its diagnostic
must omit sensitive values. A rejection stays on the private error stream.
The program truncates the message and does not guarantee secret redaction.

## Risks And Follow-up

Format validation does not verify business facts. An adapter that supplies no
location still requires direct investigation. No automatic migration of
previously generated Skills was attempted.

Refs #252, #259
