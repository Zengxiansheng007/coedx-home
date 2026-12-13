# 普通产品写作与分章导航演练

2026-12-13 · [工单 #274](https://github.com/Zengxiansheng007/coedx-home/issues/274) · 入口版本 `5ce2ffe`

## 从相同入口写两种长度的产品稿

本次由 Codex 读取原有 `grill-with-docs/SKILL.md`，按覆盖扩展、记录契约、需求交付参考和审阅清单出稿。两次指定独立演练，实际运行各自的 `workflow_state.py inspect-grill`，S1、S2 均返回 `independent`，没有建立受管运行。该命令只判定归属。汇总答复与批注是模拟输入，两份稿件等待审阅，均无执行附册。没有安装全局技能、执行待办功能测试或取得用户对成稿的确认。

- **项目入口**　从 `.agents/skills` 读取[模拟 S1](project/docs/interviews/later.md)对应的写作规则，形成[单场景 v0.1](project/docs/requirements/later.md)。只读开头能知道负责人没空处理又怕忘记，只有待办显示时机改变。第 2 章给出设置后移出主列表、暂存页保留、计数排除和到点返回四项预期。
- **独立分发包**　在临时目录复制 `skill-packages/grill-with-docs`、同目录的 `develop-system` 和项目已有的 `grilling`、`domain-modeling` 辅助技能。入口与项目副本相同，按[模拟 S2](package/docs/interviews/later.md)修订带批注的 v0.1。[单主题多场景 v0.2](package/docs/requirements/later.md)的 2.1 保留首次设置，2.2 说明推迟后原时刻不返回、新时刻才返回。指定标题、项目的引用行格式和模拟批注保留。原 REQ-001 与 AC-001 未变，已删除的 002 留空，新条款用 003。

## 调序后逐项点击

[排版稿 A](before.md)与[排版稿 B](after.md)是导航节选，依据 [#193](https://github.com/Zengxiansheng007/coedx-home/issues/193) 对应的 2026-11-28 需求 v1.1 核对。开头区分 v1.0 已有大纲校验和 v1.1 新增的成稿写法。两份节选仅验证重排，没有改动原稿或重新交付技能需求。

用 markdown-it-py 4.2.0 渲染本地 Markdown，在 Chrome 159.0.8154.58 中用 Playwright 1.60.0 逐项点击。实测 11 个目录项和 2 个章间链接均命中唯一目标，紧邻的二级标题完整出现在 850 × 420 视口内。以下按点击次序列出落点和稿件 SHA-256 前 12 位。

| 稿件 | 目录实际到达的章 | 第 2 章的正文引用 |
| --- | --- | --- |
| v0.1 · `c21c2a4f1729` | 三章，省略目录 | 无 |
| v0.2 · `ee436308083f` | 1 改动概览 → 2 稍后提醒 → 3 交付记录 | 无 |
| A · `bc74eca16fed` | 1 改动概览 → 2 确认大纲 → 3 接续与修改 → 4 测试点成稿 | 3 接续与修改，首节 3.1 |
| B · `4b22edd51194` | 1 改动概览 → 2 确认大纲 → 3 测试点成稿 → 4 接续与修改 | 4 接续与修改，首节 4.1 |

重排后 3.2 和 3.2.1 随章改为 4.2 和 4.2.1。增删仍须先展示差异、确认后修改，只细化原分支可直接继续。两版段末均为样本 REQ-004、AC-006 和原访谈 Q004。

## 回归

[结构测试](../../../tests/grill-with-docs-coverage/test_chapter_navigation.py)先在原有两个入口发现缺少可复制分章模板。后续用未修订的短稿复现缺目录，再用只移动正文的节选复现目录错序。补齐模板并按规则修订稿件后，`python -B -m unittest discover -s tests/grill-with-docs-coverage` 的 7 项测试均通过。自动测试检查 Markdown 结构和样本引用，浏览器点击和语义复核单独执行。
