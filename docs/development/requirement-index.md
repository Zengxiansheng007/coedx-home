# 从具体成稿确认登记需求

访谈交付者收到用户对所示版本的明确答复后，在所属项目保留真实答复、所示原稿和固定版本。有独立适用范围的每个源码技能都应登记。没有具体版本、仍待审、用户仅确认访谈汇总或未明确技能时，继续原流程并保留待办。版本确认只登记需求，交接者不借此启动实现、生成变更记录或创建远端对象。

在已授权的 coedx-home 源码工作树运行：

```console
python tools/requirement_index.py confirm --repo <source-checkout> --packet <private-confirmation.json>
```

下例中的标识和答复均为虚构示例。各路径相对交接文件解析。私有交接留在原项目，不提交到分发仓库。交接者负责核对答复实际来自用户、确认的是所示整版、受限资料确有可按标识和摘要找回的冻结原件，以及哪些标识或链接获准公开。程序核对原件字节摘要、所指答复章节的唯一性、答复原文、版本和原稿锚点。程序不认证聊天消息作者，也不授予公开权限。

```json
{
  "event": "document_version_confirmed",
  "topic_id": "shared-topic",
  "version": "v1",
  "human_path": "history/v1.md",
  "source": {"id": "shared-topic-edition-one", "visibility": "restricted"},
  "confirmation": {
    "stage": "document_review", "version": "v1", "sha256": "<原稿字节的64位小写十六进制摘要>",
    "evidence_path": "interview.md", "anchor": "reply-one", "quote": "确认需求文档 v1"
  },
  "skills": {
    "test-point-discovery": {"clauses": {"REQ-001": "scope", "AC-001": "acceptance"}},
    "test-case-authoring": {"clauses": {"AC-001": "acceptance"}}
  }
}
```

- `human_path` 指已经冻结的确认版原件。有的旧流程会在确认后单独更新状态栏。此时保留送审摘要，查实正文条款未改，再使用已确认原件的摘要。不能将两个摘要写成相同。
- `source.id` 是资料所有者给本次固定归档的可披露标识。受限资料向该项目维护者申请，索引显示版本、标识、摘要、条款和文件内锚点。公开原稿可以使用 `{"visibility":"public","id":"...","url":"https://github.com/OWNER/REPO/blob/完整40位提交号/PATH"}`。先查实地址可公开且指向该原件。
- `clauses` 把稳定的需求或验收编号映射到原稿 HTML 锚点。旧稿的章节表可为多条共用锚点，此时按编号在当时的表内查找。
- 每个技能可附 `change_records`，如 `["CR-20260101-001"]`。先核实记录与该需求直接相关，工具只引用本技能实际已有的详细记录。不从主题相似、文件改动时间、PR 状态推断对应关系。
- 新确认版只替代旧版一条时，给相应技能加 `"replaces":[{"version":"v1","id":"REQ-001","with":"REQ-002"}]`。其余旧条款继续有效。原版本、来源、锚点和变更依据保留。
- 已知来源位置或权限不足时保留缺口。只能写已获准的源码工作树；安装目录不作为重试目的地。相同确认可重放，发生源码保存中断后，修复原因并重放原交接。不会创建远端对象。
- 各技能以 `references/requirements-index.json` 为登记数据，`references/requirements-index.md` 为生成的读者入口。只在正常源码交付时同步包镜像。不要手工分别写两份结论。

首次确认的 `deliveries` 为空。远端回执适配器使用 `tools.delivery_receipt.reconcile` 登记。它先在私有位置保存回执，再按技能串行化源码索引更新，并在中断后补记。规格发布者按 [to-spec 的回执交接](../../.agents/skills/to-spec/references/publication-receipt.md) 从实际创建结果或只读回查进入登记。需求确认状态、适用条款和原件仍与交付证据分列。
