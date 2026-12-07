# 从真实 PR 回执登记需求索引

PR 作者手上应有已确认需求的主题、版本、适用技能和条款，以及这个 PR 与它们的关联。只为实际观察到、且允许随技能公开的标题、链接和状态办理登记。普通项目继续原有 PR 流程。

1. 仅形成 PR 正文或推送分支时不运行登记。实际负责发布的宿主、连接器或 CLI 在获准创建成功后使用 `--created`。如果只返回一个 URL、编号或分支，先核对仓库并按具体 PR 编号做只读查询，随后用 `--readback`。结果不明时不能再次创建。没有编号时按已知仓库、base、head 及来源查找并核实候选。无法唯一识别时在原交接中保留待核，不猜测编号。
2. 以获准的源码工作树、私有回执文件和以下 JSON 绑定调用命令。每个不同 PR 单独保管回执，不把远端正文、凭据、读者无权查看的标题或私有路径写入索引。命令只处理本地交接，没有网络客户端。宿主负责实际远端操作和观察来源。

```json
{"topic_id":"shared-topic","version":"v1","skills":{"test-point-discovery":["AC-001"],"test-case-authoring":["AC-001"]},"repository":"example/product","kind":"pull","number":17}
```

3. 在 coedx-home 源码根目录运行以下命令，把实际 GitHub PR 对象的必要字段以 UTF-8 JSON 从标准输入传入。REST 的字段为 `id`（数据库整数 ID）、`number`、`html_url`、`title`、`state`、`draft`，以及已返回的 `merged` 或 `merged_at`。若连接器只返回 HTML `url`，可用它替代 `html_url`。连接器缺数据库 ID 或关闭原因时，以同仓同号 PR 的 REST 详情补齐。不要改用仓库 ID、节点 ID、标题或议题返回值。

```console
python -B -m tools.pr_publication --repo <source-checkout> --binding <private-binding.json> --journal <private-journal.json> --readback
```

4. 有身份但仍查不到对象时改用 `--readback-unavailable`，不提供标准输入。检查输出状态。无实际回执的 `unverified` 需要继续回查。`pending` 表示已知对象的部分或全部源码索引待补，将原私有回执、绑定和待补位置交给有源码权限的维护者。在同一目标使用 `--resume`，不需重查或创建。`complete` 表示本次绑定的各个源码索引已登记。私有回执文件应位于源码和安装包之外的可写目录。

同一对象后续变更用新的真实回查更新原链接。草稿只表示 GitHub 的草稿 PR，关闭与合并按返回值分别记录。发布和安装另取证。若换用另一源码工作树，以原观察及独立的私有回执文件重新核对该目标。
