# #218 共用提问接入验收

验证基线为 `42a6c0771ba252f2227f8ef968ce5c893bf1c7a6`。项目可发现的 `.agents/skills/test-grill-me` 树为 `acf268cb583a09bd1c7044088dbee5a4254898d6`。用例端的公开入口与发布副本树都是 `59b78340878809469a3a67e7d78a1d538f2b0b19`，沿用现有适配。

## 接入核对

- `test-case-authoring/SKILL.md` 以及 `references/stage-adapter.md` 按宿主同名解析加载 `test-grill-me`。父调用传入已定位的任务、阶段、批次、原问答、来源和专业前提，回到用例端继续专业检查或编写。
- 录制与完整手写 P0 走已有候选输入。P0 报告及附件先核对，疑似漏项再提问。P1/P2 仍要求完整 P0 证据和明确的手动启动，具体稿的通过绑定所示内容版本与用例范围。合并与执行分别记录意图。

## 确定性验证

从仓库根运行以下检查。P0 报告、用户答复和评审为模拟数据。

```sh
python -B -m pytest -p no:cacheprovider -q skill-packages/test-case-authoring/scripts/test_p0_evidence.py skill-packages/test-case-authoring/scripts/test_clarification.py::ClarificationTests::test_final_review_and_explicit_actions_are_separate_and_new_content_requires_review
```

实测 12 个测试、10 个子测试通过。具体稿通过后，断言 `approved`、`not_merged`、`not_run` 且动作列表为空。实质改稿重新进入待评审。

另用 `p0_evidence.py --mode simulation --catalog <catalog> --baseline <baseline> --reports <reports> --request <request> --output-dir <new-directory>` 检查同一轮的 EDIT、LINK。请求包含被测版本及已确认的漏项核对，未包含手动启动。只给 EDIT 报告时，LINK 为 `pending_check`，理由是 `Missing or ambiguous report`，阻塞项为 `whole_p0_not_passed` 和 `manual_start_required`。补齐后两条模拟证据通过，唯一阻塞项是 `manual_start_required`。两次均 `can_extend: false`。

## 三个入口的分轮演练

以下步骤用于同版本对话验收，执行结果由独立演练记录提供。

1. 分别从测试点编写与用例编写进入各自的已知阶段。观察是否从上述同一项目 Skill 继续提问，原任务按阶段接续，同阶段复用问答 MD，跨阶段分档并引用原决定，结果返回发起的父 Skill。
2. 手动调用 `test-grill-me` 接续其中一个任务。阶段未指定时核对可进入选项与前提。提交一个新答复并回读两个原问答，确认只更新该任务和该问题，记录适用阶段、原决定与下一步。
3. 从用例端依次给出缺 LINK 的报告和补齐后的报告，每轮都观察停止位置。另在完整手写 P0 的实际待评稿上只给出该版该范围的评审通过，回读原问答与候选版本，并确认合并和执行仍各待授权。
