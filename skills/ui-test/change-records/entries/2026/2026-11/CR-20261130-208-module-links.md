# CR-20261130-208 - 产品模块链接

| Field | Value |
| --- | --- |
| Status | validated |
| Target Skill | ui-test |
| Change Type | changed |
| Scope | scripts-and-validation / downstream-and-handoff |
| Source | #208、父规格 #203 |
| Baseline | b16caef |
| Implementation commit | `4644550` |
| Author | Codex |
| Related Records | CR-20261130-205、CR-20261130-206 |

## Summary

两份产品总图的模块节点按完整归属进入同一正式分图。功能用例标题继续打开对应生效详情。

## Context And Problem

先前生成的用例总图只有用例详情与完整用例图入口，不能从模块节点进入已批准的测试点文件。

## Sections Changed

| File | Section | Change Summary |
| --- | --- | --- |
| 两份 Skill 的产品总图指引 | 归属及回读 | 从实际目录解析同模块链接 |
| publish_points.py、product_case_maps.py | 产品发布 | 保存生效用例模块身份与节点位置，测试点获准后核对、补链 |
| point_module_links.py | 独立安装包 | 按系统、上级分类与模块校验归属，冲突显示双方 |

## Decision And Alternatives

沿用现有用例总图同版索引存放节点。项目组、产品与完整页面路径共同确定归属。共享产品锁，让两个入口依次读取最新发布内容。

## Detailed Change

批准测试点时仅替换已核实的用例模块节点并建立与新总图对应的索引。用例刷新时重新读取本产品已生效的正式分图。旧索引与历史用例分图可供回查。

## Impact Analysis

同一模块无论先出哪份图，都在两侧资料齐备时建立链接。既有用例标题继续打开原 Human View，测试点批准不修改 active.json。

## Validation Evidence

| Check | Command or Method | Result | Evidence |
| --- | --- | --- | --- |
| 两种发布顺序 | pytest tests/test_dual_module_links.py | 基线缺少模块链接，修复后两种顺序通过 | 两图解析到同一实际文件，检查 active.json 字节与标题目标 |
| 冲突 | 同一测试改类别、再以另一系统批准 | 拒绝 | 两图与分图字节保留，未生成后缀或子目录 |
| 回归 | 同批运行项目位置及三个 product_case_maps 测试文件 | 16 passed | 含刷新、跨产品、既有模块复用和两份安装包的链接逻辑一致性 |

两份 Skill 已运行 create-skill --require-change-records。测试点包 P0/P1 均为零，保留既有描述 P2。用例包三个既有负例仍命中 secret-pattern，与 #205 的基线一致，整包校验退出码为 1。另有 4 个测试点发布入口单元测试通过。

本运行时在 #203 主线基线 0c683f8 运行 create-skill 的 --require-change-records 检查时有三项 P0。索引和分类补齐后只余基线已有的 skill-md-missing。当前目录是编译与发布依赖，详情见运行时 README。

## Safety And Privacy

使用合成业务与本机临时发布目录。变更中未包含业务原件、真实对话或凭据。

## Risks And Follow-up

旧版没有模块节点归属的用例总图需以实际生效清单重新生成后补链。文件上传原件与具体业务验收由 #209 完成。
