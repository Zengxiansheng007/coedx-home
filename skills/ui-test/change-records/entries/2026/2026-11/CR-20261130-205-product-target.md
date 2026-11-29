# CR-20261130-205 从核验的生效发布生成指定产品总图

| Field | Value |
| --- | --- |
| Status | applied |
| Target Skill | ui-test |
| Change Type | changed |
| Source | #203 / #205 |
| Baseline | 0c683f8fe88528f8b24f8b0c302b9de065b177b7 |
| Implementation commit | `08fe0a1` |
| Author | Codex |

## Summary

从核验的生效发布生成指定产品总图。项目根必须由用户指定。传入的目标必须属于所选项目组与产品。

## Context And Problem

未记录用户指定的目标时，用例侧的原聚合入口可写入任意输出目录。

## Decision And Alternatives

两套编写 Skill 各自包含位置核验程序，回归测试比较两份程序一致。生效发布验证继续使用 ui-test 已有实现。

## Detailed Change

项目组、产品与生效分支 scope 一致时进入产品模式。按完整集合生成产品用例总图并保留原单例入口。

## Impact Analysis

旧聚合调用保留原有总图位置与格式。仅产品模式把用例标题直接链接到正式详情。

## Sections Changed

两个编写入口分别附带独立安装可用的位置校验脚本。用例生成调用已有 ui-test 生效发布读取、分图和原子刷新程序。原聚合接口继续生成其原格式。

## Validation Evidence

用 pytest 运行 skills/ui-test/tests/test_project_map_entry.py 与三个 test_product_case_maps 测试文件。检查两包分别缺根、错误产品路径、位置记录回读、不同产品的生效用例、标题及原详情、发布视图漂移、旧总图及分图恢复。新增入口测试在实现前因程序缺失失败。两套编写 Skill 使用 validate_create_skill.py --require-change-records 核验。

13 项项目位置和用例总图测试通过。create-skill 结构记录校验无新增 P0/P1；用例包的三个负向测试仍命中既有 secret-pattern（#184 已记录）。测试点包保留既有 description 提示。

本运行时在 #203 主线基线 0c683f8 运行 create-skill 的 --require-change-records 检查时有三项 P0。索引和分类补齐后只余基线已有的 skill-md-missing。当前目录是编译与发布依赖，详情见运行时 README。

## Safety And Privacy

测试数据为隔离的虚构发布。目录记录保存在用户项目根，只在本地使用。提交差异检查未包含真实业务附件、用户路径或凭据。

## Risks And Follow-up

调用方需从正式发布资料取得完整生效分支集合。选择文件和局部位置记录不能激活用例。端到端文件上传验证由 #209 承接。
