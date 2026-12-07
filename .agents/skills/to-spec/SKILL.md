---
name: to-spec
description: "Use when turning the current conversation into a spec for the project issue tracker, including registering an observed GitHub spec issue for confirmed Skill requirements."
---

## Codex执行约定

按 [develop-system](../develop-system/SKILL.md) 所链接的 Codex 统一执行协议（`codex-runtime.md`） 解析真实文件与使用实际工具。处于显式启动的 develop-system 流程内时，所有结果先回流总路由，辅助结果经检查后恢复父任务；流程外按本技能正文独立执行并交还调用方。

This skill takes the current conversation context and codebase understanding and produces a spec. Do NOT interview the user; just synthesize what you already know.

The issue tracker and triage label vocabulary should have been provided to you. If missing, explain the configuration gap and recommend `setup-matt-pocock-skills`. Do not assume GitHub or create a remote tracker without authorization.

## Process

1. Explore the repo to understand the current state of the codebase, if you haven't already. Use the project's domain glossary vocabulary throughout the spec, and respect any ADRs in the area you're touching.

2. Sketch out the seams at which you're going to test the feature. Existing seams should be preferred to new ones. Use the highest seam possible. If new seams are needed, propose them at the highest point you can. The fewer seams across the codebase, the better - the ideal number is one.

Check with the user that these seams match their expectations.

3. Write the spec using the template below, keep its local source and publish to the project issue tracker only within the current authorization. Apply the `ready-for-agent` triage label when authorized.

4. For a confirmed Skill requirement, after an actual GitHub issue creation or identity-specific readback, execute [规格发布回执交接](references/publication-receipt.md) before returning. Report the remote object and each source index result separately. A local draft keeps its local path. An unknown remote result requires readback before any registration or retry.

## Validation

For a local draft, return the project source path. After authorized publication, open the observed issue and verify that each indexed skill entry resolves to its title and URL. Report any pending reader separately.

## Safety

Use read-only identity checks when the outcome of a publish attempt is unknown. Never retry remote creation to repair a local index. Keep private responses outside distributed sources.

<spec-template>

## Problem Statement

The problem that the user is facing, from the user's perspective.

## Solution

The solution to the problem, from the user's perspective.

## User Stories

A LONG, numbered list of user stories. Each user story should be in the format of:

1. As an <actor>, I want a <feature>, so that <benefit>

<user-story-example>
1. As a mobile bank customer, I want to see balance on my accounts, so that I can make better informed decisions about my spending
</user-story-example>

This list of user stories should be extremely extensive and cover all aspects of the feature.

## Implementation Decisions

A list of implementation decisions that were made. This can include:

- The modules that will be built/modified
- The interfaces of those modules that will be modified
- Technical clarifications from the developer
- Architectural decisions
- Schema changes
- API contracts
- Specific interactions

Do NOT include specific file paths or code snippets. They may end up being outdated very quickly.

Exception: if a prototype produced a snippet that encodes a decision more precisely than prose can (state machine, reducer, schema, type shape), inline it within the relevant decision and note briefly that it came from a prototype. Trim to the decision-rich parts, not a working demo, just the important bits.

## Testing Decisions

A list of testing decisions that were made. Include:

- A description of what makes a good test (only test external behavior, not implementation details)
- Which modules will be tested
- Prior art for the tests (i.e. similar types of tests in the codebase)

## Out of Scope

A description of the things that are out of scope for this spec.

## Further Notes

Any further notes about the feature.

</spec-template>
