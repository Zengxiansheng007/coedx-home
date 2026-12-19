# coedx-home
家用电脑编写的skills

## Codex 开发流程技能

这里保存当前定制版本：develop-system 调度器、21 个注册执行技能，以及 ask-matt、writing-for-agents、wait-what、handoff，合计 26 个技能目录。相关引用、脚本、调用策略和许可证随目录保存。

另外提供独立的 [test-case-authoring](.agents/skills/test-case-authoring/README.md)，用于录制或完整手写 P0 的编写、按批澄清、评审和用户启动的 P1/P2 隔离增量合并。这项技能与下列 Writer 都可独立使用。使用 `$test-case-authoring` 直接进入，详见包内使用说明。正式 ui-test 接收、同步、P0 合并与真实联合验收仍待后续接入。

独立技能 [jmeter-tps-writer](.agents/skills/jmeter-tps-writer/SKILL.md) 将浏览器 cURL 转为可编辑的中文 JMX，在 Windows JMeter 5.6.3 分轮验证访客或登录请求，并交付最终轮原生 Dashboard。[回环测试](tests/jmeter-tps-writer/README.md) · [脱敏验收](evidence/jmeter-tps-writer/README.md)

独立技能 [xmind-native](.agents/skills/xmind-native/SKILL.md) 提取原生导图的层级文本，支持离线新建、按主题 ID 预演改名和局部另存。读取和结构检查只需 Python 3.10+。写入前需[准备 xmind-cli-lite](.agents/skills/xmind-native/references/engine.md)。

- 导航：ask-matt。只推荐流程与技能。
- 准备：setup-matt-pocock-skills。
- 需求与设计：triage、grill-with-docs、grilling、matt-research、research、domain-modeling、wayfinder、prototype、codebase-design、improve-codebase-architecture、to-spec、to-tickets。
- 开发与测试：implement、implement-spec、tdd、diagnosing-bugs、code-review。
- 交付与复盘：pr、wizard、retro。
- 配套辅助：writing-for-agents、wait-what、handoff。

### 固定格式输出

[create-skill](.agents/skills/create-skill/SKILL.md) 支持为新 Skill 配齐模板生成和校验程序。
普通对话要求固定栏目时也可直接使用同一入口，只检查约定的业务区块。
参见[约定与运行示例](.agents/skills/create-skill/references/fixed-output.md)。
源包和 skill-packages 中的分发副本同步维护。文件与回复各自校验，格式通过不能证明业务结论。

### 安装与调用

本仓库克隆后，`.agents/skills/` 是项目技能目录，其中包含 [test-case-authoring](.agents/skills/test-case-authoring/SKILL.md) 和 [test-grill-me](.agents/skills/test-grill-me/SKILL.md)。[test-point-discovery 的仓库源包](skills/test-point-discovery/SKILL.md) 位于 `skills/test-point-discovery/`。两个编写 Skill 都需要宿主按名称解析同一个 `test-grill-me`。

联验三个入口时，可将三份同一待验版本的完整源包暂存到隔离测试项目的 `.agents/skills/`，并从该项目验证实际发现和调用。全局交付使用 `$CODEX_HOME/skills`（默认 `~/.codex/skills`）；更新前先备份已有定制目录。

使用 `$ask-matt` 获取导航建议；使用 `$develop-system` 启动/恢复流程。它只调度，专业技能执行实现、测试与评审，完成后回流调度器。没有后台唤醒或宿主完成钩子。

直接复制完整的 `skill-packages/grill-with-docs` 时，入口能从包内读取访谈规则。使用同级的 develop-system、grilling 和 domain-modeling。需要核实事实时使用 [matt-research](skill-packages/matt-research/SKILL.md)。部署时使用含该登记项的 develop-system。缺少依赖或调研失败时保留未决事实，不自动切换；其他技能原有的 research 路由保持不变。

- 普通产品、Skill 和混合主题沿用同一个入口。共用的[分章模板](.agents/skills/grill-with-docs/references/requirements-delivery.md)和[审阅清单](.agents/skills/grill-with-docs/references/review-checklist.md)随项目入口维护，同步到分发包的相同位置。长文用章目录导航，需求和验收编号留在对应场景附近。
- 覆盖扩展和 Skill 执行附册规则只在 [包外原件](skill-extensions/grill-with-docs-coverage/extension.md) 中维护。运行 `python -B tools/sync_grill_extension.py` 更新两个入口的 `references/coverage/`。用 `python -B tools/checks.py --stage copies` 和 `python -B -m unittest discover -s tests/grill-with-docs-coverage` 分别检查包间差异和实际接入。

独立访谈逐轮保存问答，汇总确认后统一更新需求、术语及必要的 ADR。用户确认成稿后，清理临时区并回读，交付清单后展示 to-spec / implement，等待用户选择。受管根访谈回流后，由 develop-system 按明确条件自动选路。

在具体开发项目首次使用时，调用 `$setup-matt-pocock-skills` 配置该项目；GitHub 凭据保留在用户本机或连接器中。

### 检查

```shell
python -m pip install -r requirements-checks.txt
python -B tools/checks.py
```

也可 `npm run check`；额外检查全局副本用 `npm run check:local`。统一入口包含 67 项状态/路由测试及 8 项检查工具回归、核心技能格式、注册表和副本一致性，所有命令产生实际退出码与原始输出记录。Windows/Linux GitHub Actions 使用同一入口；使用细节见 [验证说明](docs/development/verification.md)。

### 来源与许可

工程技能基于 Matt Pocock 的技能，保留各目录原始 LICENSE 与已有 source.json。develop-system、ask-matt 和 grill-with-docs 包含当前定制；调用策略以各技能 agents/openai.yaml 为准。不是 Matt 官方原仓库的完整镜像；导航地图提及的其他未安装技能不包含在这次发布中。
