# 脚本与验证

## Purpose

记录访谈技能涉及脚本与验证的更改。

## Outline

| Date | Change ID | Section | Change Type | Summary | Status |
|---|---|---|---|---|---|
| 2026-12-13 | CR-20261213-273 | 阅读与引用回归 | validation | 验证目录、场景、条款关系及同版引用。 | validated |

## Detailed Records

### CR-20261213-273 阅读与引用回归

- 补充源码仓库 `tests/grill-with-docs-coverage/` 下的阅读与引用回归。
- 原测试覆盖既有附册和入口，尚未验证新目录、段末来源及历史案例的每一对关联。
- 现在按实际渲染核对落点，按已确认样本核对 REQ 与 AC，并在副本中调序和变造引用。
- 能定位缺失、重复和错配，业务含义及真实确认仍须人工复核。
- 集成复核 31 项通过。项目与分发包 28 个文件一致。
- [完整记录](../entries/2026/2026-12/CR-20261213-273-chapter-review.md)
