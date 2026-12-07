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

后续实施产生已核实相关的详细变更记录时，维护者可运行 `python -B tools/requirement_index.py bind-change --repo <源码> --skill <技能> --topic <主题> --version <确认版本> --record <CR编号>`。命令只关联该技能已有的唯一详细记录，同一关联可重试。它保留确认版、适用条款和其他技能的记录。原确认的重放也保留后来关联的依据。

确认、补记、远端回执、链接检查和刷新共用各技能源码索引的写锁。锁被占用时保留输入，重试未完成操作。源码身份依据本仓库提交历史和 Git 树中跟踪的维护程序与对应技能入口核对，可使用独立克隆或关联工作树。仅把技能安装进其他 Git 项目不能更改源索引。

首次确认的 `deliveries` 为空。远端回执适配器使用 `tools.delivery_receipt.reconcile` 登记。它先在私有位置保存回执，再按技能串行化源码索引更新，并在中断后补记。规格发布者按 [to-spec 的回执交接](../../.agents/skills/to-spec/references/publication-receipt.md) 从实际创建结果或只读回查进入登记。需求确认状态、适用条款和原件仍与交付证据分列。

## 单个安装包如何回查

安装者可单独复制完整的 `skills/test-point-discovery` 或 `skill-packages/test-case-authoring` 到隔离项目的 `.agents/skills/`，从包内技能说明打开需求索引。页首显示本包内容的 SHA-256 和可公开浏览的源码目录。源码入口指向主分支，不能证明当前包已经推送或发布。固定需求原稿及适用条款另有其所在版本。受限原件及答复留在资料所属项目。

技能包内容包括索引数据、脚本和变更记录。版本计算按相对路径排序并分别摘要，文本文件统一换行，忽略生成的索引页和 Python 字节码缓存。正常交付前运行 `python -B tools/requirement_index.py refresh --repo . --skill <技能名>`，同步测试用例技能的变动到已有包镜像，再运行 `python -B -m unittest discover -s tests -p test_installed_requirement_index.py`。安装时不需要运行脚本或连接网络。仅有安装副本时无需试图更新源码记录。

每个版本单列 PR、合并、发布、安装依据。没有登记只说明缺少相应证据。草稿 PR 不能作为合并、发布或安装的依据。发布或安装已有可披露回执时，源码维护者可在该确认版的 `milestones` 数组登记 `{"stage":"release","id":"版本或回执标识","url":"公开固定回执地址"}`。安装使用 `install`，标识使用 ASCII 字母、数字、点、横线或下划线。先核实回执确实覆盖本需求、相应版本与阶段，再按资料归属确认可以披露。允许的地址为公开 GitHub 固定提交文件、发布标签或记录回执的议题和 PR。单独复制包不会写入安装依据。

已登记的公开地址需要复查时，在源码工作树显式运行 `python -B tools/requirement_links.py --repo . --skill <技能名> --url <原记录地址>`。只对已出现的 GitHub 地址尝试匿名 HEAD，不跟随重定向，不读取响应正文，不使用凭据。返回 0 表示当次可打开，2 表示已记为未核实，1 表示未能登记。本地重定向、权限不足、404 或连接故障都不能证明记录从未发生。原记录保持原样，仅保存时间、结果和 HTTP 状态。页面打开、包生成和常规检查不访问外网。
