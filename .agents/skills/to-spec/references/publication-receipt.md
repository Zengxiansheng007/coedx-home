# GitHub 规格发布的本地交接

在受管流程中沿用 [Codex 统一执行协议](../../develop-system/references/codex-runtime.md) 回流。独立执行时向调用方报告结果。

在项目中保留本地规格草稿及其路径。只有实际获准创建议题的环节或对既有议题的身份回查可以提供远端回执。普通项目不使用技能需求索引时，沿用原有发布流程。

1. 从已确认的需求交接取得主题、版本、所有适用源码技能及其条款。查实本规格确实对应这版需求，以及标题与链接允许随技能分发。仓库、对象类别和编号来自发布结果或已知对象标识。不能按相似标题推测关联。
2. 创建成功时，取实际 GitHub 创建结果。结果不明或复用已有议题时，用 GitHub 只读查询按仓库及编号取得原对象。确认返回的是议题，再取回执。缺编号时先用发布前已保存的唯一关联标识查找候选，按仓库、类型和原规格查实后再进入登记。身份仍不明时在原项目保留待核和本地来源，不重发创建。
3. 将绑定和回执放在可写私有交接目录，远离源码、安装目录和分发包。不保存正文、身份凭据或整个 API 响应。回执仅保留实际返回的 `id`、`issue_number`（REST 为 `number`）、`title`、`state` 和 HTML 地址（连接器为 `url`，REST 为 `html_url`）。先排除响应中的 PR 标识。将精简的 issue 包在 `{"issue": ...}` 中或直接写入 JSON。调用者负责证明观察来源和授权，命令自身没有网络访问。
4. 在 coedx-home 源码根目录运行下列命令，区分来源选用 `--created` 或 `--readback`。本地回执持久化后逐一登记。若已有身份但回查不可用，改用 `--readback-unavailable` 保留待核。若已有真实回执，仅本地写入中断或被拒绝，使用原绑定、源码目标和回执文件，改用 `--resume`。不再创建、关闭或合并远端对象。

```console
python -m tools.spec_publication --repo <source-checkout> --binding <private-binding.json> --journal <private-journal.json> --readback <observed-issue.json>
```

绑定示例中的对象、版本和条款仅为示意。把所有实际适用技能列全。

```json
{"topic_id":"shared-topic","version":"v1","repository":"example/product","kind":"issue","number":9,"skills":{"test-point-discovery":["AC-001"],"test-case-authoring":["AC-001"]}}
```

程序从真实回执的 HTML 地址、类型与编号核对仓库和身份，并检查 GitHub 数据库 ID。每个源码技能都要能定位同一确认版及所列条款。返回 `complete` 时所有目标均为 `indexed`。若返回 `pending`，将原回执和仍为 `pending` 的技能交给有该源码写权限的维护者，权限恢复后补记。若返回 `unverified`，只能继续身份回查。响应不完整、冲突或无法保存私有回执时保留原观察，报告错误。退出码 0 表示命令已处理交接，完成程度以返回状态为准。

同一绑定和对象复用同一私有回执文件。经新回查证实的标题或状态变化可以更新原关联。不同对象使用各自的回执文件。若另一个登记正在修改同一源码索引，保留待补并沿用原回执重试。需要换授权工作树时，保留旧回执，在新目标用其中经查实的对象和新的私有回执路径重新核对，不沿用旧目标的完成标记。
