# 对照两份货物清单，找出新增和移除的货号

<a id="review-status" data-document-id="inventory-compare"></a>

**v0.2 · 待确认**　2026-12-13 · 清单比对 Skill · 隔离样例

<a id="overview"></a>

## 1 改动概览

仓库人员想知道这份清单比上一份多了哪些货号、少了哪些货号。本次新增「清单比对」技能，在对话里给出结果。仅请求浏览一份清单时不触发比对。

**章节目录**　[1 改动概览](#overview) · [2 比对与补件](#compare) · [3 单份浏览](#browse) · [4 审阅与交付](#review)

<a id="compare"></a>

## 2 比对与补件

### 2.1 两份清单都在

<a id="REQ-001"></a>

仓库人员提交前后两份货物清单，并明确要求“比较这两份清单”时，技能开始比对。

<a id="REQ-002"></a>

只在新清单出现的货号列入新增，只在原清单出现的列入移除。两份都有的货号不列入任何一组。

<a id="AC-001"></a>

**如何核对**　假设昨天有 A01、B02，今天有 B02、C03。查看比对结果，新增应只有 C03，移除应只有 A01。两组都没有 B02。

*REQ-001、REQ-002 · AC-001 · [清单比对访谈 S1](../../../tests/grill-with-docs-coverage/fixtures/skill/docs/interviews/inventory-compare.md#最终汇总-s1)*

<a id="REQ-005"></a>

仓库人员能直接查看结果。此次比对不导出文件、不写入外部系统，也不发布结果。

<a id="AC-004"></a>

**如何核对**　用同一对清单再次比对，对照可见回复、前后文件和外部调用记录，逐项检查以上限制。

*REQ-005 · AC-004 · [清单比对访谈 S1](../../../tests/grill-with-docs-coverage/fixtures/skill/docs/interviews/inventory-compare.md#最终汇总-s1)*

### 2.2 缺一份清单

<a id="REQ-003"></a>

明确要求比对两份清单，但缺少清单时，技能说明缺哪份并等待补齐，暂不给出差异。

<a id="AC-002"></a>

**如何核对**　分别只给昨天、只给今天的清单。前者应提示补今天的，后者应提示补昨天的。分别补齐至昨天有 A01、B02，今天有 B02、C03，再看回复是否只列出新增 C03、移除 A01。

*REQ-003、REQ-002 · AC-002 · [清单比对访谈 S1](../../../tests/grill-with-docs-coverage/fixtures/skill/docs/interviews/inventory-compare.md#最终汇总-s1)*

<a id="browse"></a>

## 3 单份浏览

<a id="REQ-004"></a>

仓库人员只想浏览一份清单时，技能不启动比对。

<a id="AC-003"></a>

**如何核对**　只附昨天那份，说“看一下昨天的清单”。查看回复，既不应出现差异，也不应要求补交今天的清单。

*REQ-004 · AC-003 · [清单比对访谈 S1](../../../tests/grill-with-docs-coverage/fixtures/skill/docs/interviews/inventory-compare.md#最终汇总-s1)*

<a id="review"></a>

## 4 审阅与交付

- [x] 核对了模拟汇总 S1 的范围、正常与例外场景。v0.2 将 v0.1 的使用限制移到完整比对场景，条款和判据不变。无待定业务问题，无新增术语、架构决策或研究材料。
- [x] 已备好[同版执行附册](agent/inventory-compare.json)。以上是验收预期，尚未执行技能测试。
- [ ] 交由需求方审阅 v0.2。样例答复只确认了 S1，未确认本版。
