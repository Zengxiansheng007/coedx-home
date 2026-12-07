# CR-20261207-232 原访谈入口与独立交付

| Field | Value |
|---|---|
| Status | validated |
| Target Skill | grill-with-docs |
| Baseline | bf30b5de |

## Summary

用户从仓库已有命令或独立复制的技能包进入时，可以打开覆盖规则、同版文档格式和确认后交接说明。

## Context And Problem

隔离升级器已经支持包外模块，项目入口和分发包当时没有接入。旧测试依赖另行指定的本机入口，常规运行会跳过该检查。

## Sections Changed

原 SKILL.md 增加一条包内引用。维护工具从包外原件收集被引用的运行资产与变更记录，同步项目目录和分发镜像。项目说明记载了同步命令。

## Decision And Alternatives

普通文件夹安装没有维护者可依赖的安装后回调。将必要资料随包交付可使安装者离线使用；规则统一在 skill-extensions 中维护。隔离升级继续采用上游原有的包外布局。

## Impact Analysis

作用域包括项目命令和单独分发的本技能。从原入口仍按用户确认和已有调度规则推进，不修改全局安装或上游仓库。

## Validation Evidence

tests/grill-with-docs-coverage/test_reader.py 的入口测试在修复前分别复现三个入口缺少覆盖引用。修复后从项目目录、包镜像及新临时项目中独立复制的包读取同一组资产，逐文件比对实际字节。tests/grill-upgrade 验证助手无法加载时保留旧版。未进行外部发布。

## Safety And Privacy

只复制固定入口引用的同目录资料及变更记录，不读取或分发访谈项目的私有原稿、账号或令牌。

## Risks And Follow-up

包内指纹与可读性检查无法代替完整宿主会话验收。隔离升级器和项目本地技能依赖仍分别适用各自的宿主配置。
