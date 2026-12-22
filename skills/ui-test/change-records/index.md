# UI-Test 编译与发布运行时变更

## Latest Changes

- [CR-20261222-251 核对项目报告和冻结执行计划](entries/2026/2026-12/CR-20261222-251-evidence-query.md) · applied

- 2026-12-13 [CR-20261213-003 · 保持录制与失败引用的负例覆盖](entries/2026/2026-12/CR-20261213-003-recording-negative-fixtures.md) · validated

- [CR-20261212-249 功能用例接收、恢复和执行证据](entries/2026/2026-12/CR-20261212-249-case-execution.md) · applied

- [CR-20261130-210 用例总图写入前检查共享锁下的中断发布](entries/2026/2026-11/CR-20261130-210-publication-recovery.md)

- [CR-20261130-207 撤回后保留模块入口](entries/2026/2026-11/CR-20261130-207-withdrawn-points.md)
- [CR-20261130-208 - 产品模块链接](entries/2026/2026-11/CR-20261130-208-module-links.md)
- [CR-20261130-205 从核验的生效发布生成指定产品总图](entries/2026/2026-11/CR-20261130-205-product-target.md)
- [CR-20261120-001 - XMind 总图索引外置](entries/2026/2026-11/CR-20261120-001-xmind-refresh-index.md)
- [CR-20261119-153 Verify the same case across authoring, release and maps](entries/2026/2026-11/CR-20261119-153-tca-map-release-integration.md)
- [CR-20261119-152 Human View release recovery](entries/2026/2026-11/CR-20261119-152-human-view-release-recovery.md)
- [CR-20261119-151 Selected legacy Human View takeover](entries/2026/2026-11/CR-20261119-151-legacy-view-takeover.md)
- [CR-20261119-150 Branch-specific Human View data](entries/2026/2026-11/CR-20261119-150-branch-data-human-view.md)
- [CR-20261119-149 Bind authored Human View during release](entries/2026/2026-11/CR-20261119-149-human-view-release-binding.md)
- [CR-20261119-148 Refresh affected maps and retain the previous directory](entries/2026/2026-11/CR-20261119-148-map-refresh.md)
- [CR-20261119-147 Independent page ownership and linked dependencies](entries/2026/2026-11/CR-20261119-147-module-ownership.md)
- [CR-20261119-146 Product directory and module maps](entries/2026/2026-11/CR-20261119-146-active-product-maps.md)

## Category Index

- [产品地图生成与固定回归](categories/scripts-and-validation.md)
- [编写 Skill 与运行时之间的产品、版本和链接交接](categories/downstream-and-handoff.md)
- [产品归属边界和同名分图拒写](categories/safety-and-governance.md)

## Open Risks

本仓库提供供编写入口调用的运行时依赖，包形态见[运行时说明](../README.md)。以独立 Skill 检查时仍会报告运行时目录缺少 SKILL.md。
