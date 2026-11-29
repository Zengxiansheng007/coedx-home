# CR-20261130-206 - 具体评审后按模块合入产品测试点

| Field | Value |
| --- | --- |
| Status | validated |
| Target Skill | test-point-discovery |
| Change Type | changed |
| Scope | core-skill-md / references-and-assets / scripts-and-validation / safety-and-governance / downstream-and-handoff |
| Source | #206，父规格 #203 |
| Baseline | 38c5865 |
| Author | Codex |
| Related Records | CR-20261130-204，CR-20261130-205 |

## Summary

阶段 7 的公开命令根据实际展示版本和评审者原文，只合入经核实可独立成立的条目，并提供产品内稳定的模块和规则入口。

## Context And Problem

既有位置检查与双读者目录能够核对产品目标和待评版本；读者还需要找到已获准的范围及其正式预期。

## Sections Changed

| File | Section | Change Summary |
| --- | --- | --- |
| SKILL.md、references/review-and-progress.md | 阶段 7 | 接入固定程序 |
| references/publish-points.md | 具体评审 | 展示、引用、状态、合入与回读 |
| scripts/publish_points.py | show / apply | 核对两份消息及已展示规则，保留模块归属和其他范围 |
| tests/test-point-discovery/test_point_publish.py | CLI 行为 | 局部通过、稳定链接、目标隔离和拒写 |

## Decision And Alternatives

按产品保存模块归属与规则 ID。总图保留旧导航，为本模块刷新受管段。模块仅使用一层文件名，规则锚点由稳定编号确定，预期修订不会改变原有入口。

## Detailed Change

评审资料将本版每项状态、两条可回查的消息、实际展示范围与有效规则来源保存在产品本地。受影响的未知仍可在模块内定位。无法核实既有文件归属时停止写入。

## Impact Analysis

项目位置与双读者校验沿用现有程序。功能用例继续按自身条件独立生效。

## Validation Evidence

| Check | Command or Method | Result | Evidence |
| --- | --- | --- | --- |
| TDD | python -m unittest discover -s tests/test-point-discovery -p test_point_publish.py | 缺少公开入口时失败，接入后通过 | 从实际命令回读模块、总图链接、退回状态、跨产品隔离及无写入 |
| 全目录 | python -m unittest discover -s tests/test-point-discovery | 41 项通过 | 含新增 4 项命令级测试 |
| 结构 | validate_create_skill.py skills/test-point-discovery --require-change-records | P0=0，P1=0，P2=1（既有中文触发词检查） | 入口、引用和变更记录 |
| 集成 | #209 使用业务原件 | 单独验收 | 本票为脱敏合成样例 |

## Safety And Privacy

仅提交虚构借阅样例。真实用户回复、会话、原件定位和产品状态均留在项目本地。公开差异检查未引入凭据或本机业务路径。

## Risks And Follow-up

脚本可核对消息身份、版本、展示内容和出处；自然语言意见的准确归属与独立性须对照实际业务上下文判断。普通 Agent 的本地程序未构成宿主权限控制。
