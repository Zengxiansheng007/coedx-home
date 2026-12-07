# CR-20261207-233 同版人工稿和附册

| Field | Value |
|---|---|
| Status | validated |
| Target Skill | grill-with-docs 的包外覆盖扩展 |
| Change Type | changed / validation |
| Scope | references-and-assets / scripts-and-validation / downstream-and-handoff |
| Source | [实施工单 #233](https://github.com/Zengxiansheng007/coedx-home/issues/233) |
| Baseline | 仓库 8a3a150c8595，包外模块 1.1.0 的 skill-prd.md 原始字节 SHA-256 为 54e8ff2b6e902c8a9415f62871144c34fe4dfdd66f54b578e7e82f48a076f0ce |
| Author | Codex |

## Summary

原命令根据要改变的对象选择项目写法或技能写法。汇总确认后交付待审稿，审阅者对具体版本的答复另行记录。附册从人工稿取回预期，保留一项检查的全部需求和验收定位。

## Context And Problem

三类隔离样例已从现有入口产生。历史读取程序全篇搜索版本字符串，无法区分状态行中的当前版本与历史提法，也未核对独立输入的主题或状态。

## Sections Changed

| File | Section | Change Summary |
|---|---|---|
| extension.md、record.md | 原有入口、记录及收尾 | 移入可移植的包外模块，版本确认后衔接需求登记 |
| skill-prd.md、validate_appendix.py | 格式 1.0 | 给出状态段声明、主题核对与逐项原文定位 |
| reintegrate.md | 路径与升级边界 | 采用相对布局，保留原有一处短引用 |
| tests/grill-with-docs-coverage | 三类历史样例及反例 | 保留隔离样例原字节，单个读取器检查各类附册 |

## Decision And Alternatives

人工稿继续承载业务判断。可选的主题属性适用于新文档。旧版没有该属性时，可使用独立访谈中的主题标识核对。未提供依据时显式标明主题未核实。

## Detailed Change

脚本只读 UTF-8 JSON 和它所指的人工稿。精确检查正文内容摘要和状态锚点，输出每项检查所引用的原位置，保留原有多对多关系。程序不记录用户确认，不写索引。

## Impact Analysis

技能和混合主题可以共用读取程序。普通产品沿用其格式，混合附册只引用技能及所依赖的共用规则。实际部署需要可达的包外扩展目录。没有增设上游分支或另一个独立技能。

## Validation Evidence

| Check | Command or Method | Result | Evidence |
|---|---|---|---|
| 入口和三类样例 | 在设置 GRILL_PRD_ENTRY 后运行 `python -X utf8 tests/grill-with-docs-coverage/test_reader.py` | 通过 | 实际入口逐字节隔离副本通过已有链接加载包外规则。固定样例分别为两个同版双稿和一个普通产品单稿 |
| 引用及反例 | 同一测试的变更场景 | 通过 | 标题和段落移动仍保留两条关联需求。字段误改、断锚、摘要、主题、状态和正文版号错误各有诊断 |
| 原有确认版 | 将实际主题、v0.4 和已确认状态传入读取器 | 通过 | 9 项检查、22 个引用。已回查原访谈先确认汇总后确认具体文档的两次答复 |
| 变更记录与隐私 | create-skill 的 validate_change_records 及可移植性和敏感模式扫描 | 通过 | 包外模块有索引、三类台账和本条记录，交付文件没有本机账号路径或凭据模式 |

## Safety And Privacy

样例中的答复和数据均为隔离演练。确认主题的真实访谈及其私有材料未随源码发布。上游技能和已安装扩展均未写入。

## Risks And Follow-up

这是包外参考资料，不另立 SKILL.md。完整技能包及宿主准入检查不适用于单个参考模块。本次结构测试复用已生成的三类样例，未把它们当成本轮新的用户会话。首次盲读、指定上游升级与新会话续接分别由相应工单验证。本次没有执行新安装或真实索引写入。
