# 来源与测试专用适配

目标版移植依据为 [#122](https://github.com/Zengxiansheng007/coedx-home/issues/122) 的本地候选提交 `6a56e310f04d28f32e471ed3520c34cb74eee584`，原包树为 `6cb12fbe107e800e2ca1c0f2cd340084011b05c7`。目标基线 `acc2287eeaae464a5b7b2a4b5d3c5f75f7185dd8` 缺少该入口。[#212](https://github.com/Zengxiansheng007/coedx-home/issues/212) 复用原包、适配手动接续和确认语义，并将项目发现入口与分发副本纳入已有仓库检查。

核对日期：2026-11-16。行为来源是已核读的 grill-with-docs 安装版及覆盖扩展 1.0.0；安装位置只用于本地开发取证，不是本包运行依赖。以下 SHA-256 绑定原文件实际字节，无上游提交身份的文件不臆造提交号。

| 来源角色 | SHA-256 |
| --- | --- |
| skills/grill-with-docs/SKILL.md | a63c1bd91df959015408a19dbd023e3e3a8fe7dc956e8ef76e9bea8f0fa743ee |
| skills/grill-with-docs/references/interview-record.md | cd0912ddea7958b09c41dff88ea1bd77ba58479d3f5d3a59d7f710feda0478c5 |
| skill-extensions/grill-with-docs-coverage/extension.md | de63bb63e8e2f6e384bd1dc4ff4514b35efdbf8a2d752c0eb17a40a9836b586e |
| skill-extensions/grill-with-docs-coverage/record.md | 2a45f57c8e125e16d727d2aa1fd6ba6deb8995efb964535129131cff8eda9871 |

继承先读后问、独立问题同轮/依赖后置、逐轮真实答复与历史、覆盖回读发现未问主题、汇总与具体版本确认分离、保存回读机制。自 #283 起唯一性限定在任务、所属入口和工作阶段内。本包以测试任务重写操作指引，不复制上游需求文档模板或运行脚本。

测试专用差异：模块/批次替代整份需求访谈范围；实际编写和专业前提归父 Skill；只确认后推荐并等待，明确确认并继续才承接；收尾按范围，保留其他范围与父 Skill 事件依赖。上游通用文档编写和 develop-system 自动下一路线不直接移植。唯一规则源为本包，父 Skill 只作上下文适配。

更新来源或发现行为冲突时重新读取这四项、核对版本和差异，更新来源绑定并运行包检查及实际双入口演练。缺失本包引用时修复分发，不能动态退回用户安装目录。历史来源哈希是审阅证据，不宣称上游永不变化。

上游 grill-with-docs 为 MIT，保留其[许可证与署名](../LICENSE)，作为行为适配来源说明。覆盖扩展按本任务授权核读并独立表述，没有复制其整份模板。
