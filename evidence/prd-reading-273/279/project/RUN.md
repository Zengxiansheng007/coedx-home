# 项目入口演练 · 2026-12-13

**实际请求**（独立调用，输入 `trial.md` 的 SHA-256 为 `7d09cc07ccc62c92d6d495fbfc779640decd80ad1ea101801a8af41949c71aa3`）

> 请把 test-point-discovery 已确认的历史大纲和成稿要求，按当前入口的 PRD 写法整理出一份可以给未参加访谈的同事评审的中文 Markdown。保留当时八阶段和所有业务事实、编号关系、三段原样例。把接续和修改放在“接续与修改”章，正文提供一处可核对的章间引用，方便演练调序。不要新增业务。按实际确定的对象附上同版交接材料。

- 锁定 `34ceeeb66b41384f5a47c54ccc186a69ffef57cb` 的 `.agents/skills/grill-with-docs/SKILL.md`（Git blob `570da1dca698fbc77ca3d37ba570e5aed585d30d`）。按入口读取覆盖、记录及 Skill 规范、交付参考及其四份写作与审阅指南、grilling、domain-modeling 和入口协议。按试验要求只取原稿及原访谈决定，未用已有改写稿。
- 用同版 `develop-system/scripts/workflow_state.py inspect-grill --entry develop-system --project-root <隔离目录> --run-id scan --payload <上下文>`。上下文指定 `independent=true`、输入 v1.1，实际返回 `independent`，无运行或帧。仅整理历史需求，未安装或调用测试点技能。
- 在原项目查 `docs/requirements/test-point-discovery-测试点大纲门禁.md` v1.1（SHA-256 `4b13a2e71f0cac8b2a23ff268c1950a0ee949b3abeb90aec5033b512f2a28466`）及 `docs/interviews/` 下同名记录（`82011382878bbf61259fdf2bf157f3fb9389f3bce14bd5a82c542e0f8fb56181`）。S2 依据首轮四项、第二轮 Q005 校正与第三轮 Q006、Q007，原件 v1.1 另有整版确认。复核沿用该范围，无新增业务问题。
- 原稿所引资料在同项目 `docs/research/` 下的 `test-point-outline-gate/入口门禁依据.md`、`test-point-format-sources/文件上传测试点写法对照.md` 和同目录的 `人工测试点评审的公开依据.md`。原件、研究与问答不随演练公开。
- 交还[人工稿](docs/requirements/outline.md)与[附册](docs/requirements/agent/outline.json)。核对了缺大纲和仅举例的等待行为，逐节回查原文。以 `validate_appendix.py … --document-id outline --content-version v1.1-project --status 待确认` 验证通过，9 个检查项对应 13 对引用。当前版本未获用户确认，状态 `waiting_user`，下一步仅供审阅。

## 交付后复核

用原稿两张需求表提取 13 对关系，与段末、附册逐对一致。三个样例同原稿逐字一致。出稿后对照 [#193](https://github.com/Zengxiansheng007/coedx-home/issues/193) 及 #194～#199，核对模块校验、整理等待、接续、范围变更和三例。后续工单中的程序故障处理及 #199 的实际文件上传验收未并入原稿。

集成至 `ead7a88` 后，`tests/grill-with-docs-coverage/test_outline_trial.py` 分别调用项目、分发包各自的读取程序。互换第 3、4 章，目录、节号和 2.1 引用随之更新，4.2 仍为 REQ-004 与 AC-006。旧摘要被拒，按最终字节刷新后 13 对关系均通过。项目调序稿 SHA-256 为 `d9f059aa55fd3efe69728c43961a61418464b905c1f964e3847e11dd8b0bcc7d`。调序只在临时副本中复验。
