# 阶段定位与接续

父入口先核对请求和可读的原问答、实际稿件、来源及版本。按工作内容和真实停点确定候选，不能靠最新文件、关键词或旧阶段数字推断。定位不改变编写阶段或专业准入。

- 测试点依次区分资料核对与整体业务澄清、模块划分与顺序、当前模块澄清与覆盖复核、编写及具体评审与模块收尾、交接范围与用途。
- 用例按实际分支区分 P0 输入与候选转译、批次澄清与覆盖复核、编写及具体评审、P0 报告核对与漏项裁决、P1/P2 编写、反馈及产品结论与上下游影响、已授权合并与交接。
- 手动接续使用原所属 Skill 和阶段。只有独立执行结果复核使用手动入口的单独阶段。

在按名称加载本包后，从本包 scripts 目录导入 stage_records。父入口组织下列信息，用户无需填写接口字段。示例使用隔离公告资料，以下代码只定位。

```python
from stage_records import POINT, locate

overall = dict(task="notice-2026", title="公告", owner=POINT, stage=1, scope="整体",
               version="v1", source="资料/公告.md", resume="核对接收范围", target=POINT)
plan = dict(overall, stage=2, resume="核对模块顺序")
here = locate(workspace, [overall, plan], request={"stage": 1})
```

task 用既有任务身份，title 为展示名。source 和可选的 draft 分别指可读的本地资料与稿件。stage 使用本包 STAGES 中实际工作对应的从 1 开始的序号。request 只传本轮能确定的属性，例外情况通过 pending 保留待处理原话。遇到 ambiguous 只展示 dialogue 中的归属选择，在当前任务恢复材料保留 pending。两个候选都不能写入。blocked 先回到提示位置核对受影响的材料。

ready 时从 record 读取原题和手填答复，按 scope、version、原题身份核对适用范围。实际提问时使用 ask(here, questions)，每题带稳定 id 和用于展示的 body。补答、追问及其他更新留在原题，使用 save(here) 保存。两种操作均用返回值替换 here，先回读再在对话展示 dialogue 和本轮问题。首次记录前无需创建文件。只有“我的答复”留给使用者填写，其他区域有变更先核实。问答旁的同名 JSON 供程序核对版本及恢复，不能由用户手工同步。

同一任务的测试点阶段 1 与阶段 2 各从第 1 题开始。回到阶段 1 时沿原路径和编号补答。阶段 3 的创建和编辑各占一节，跨节连续编号。上游问题按任务、所属 Skill、阶段、范围、版本及原题引用。已有混合问答先按旧入口读取并核对，保留原件，不能把历史未答当作新建空白任务。

## 保存或回读中断

保留同目录的 Markdown、JSON 和未完成的 .pending。报告已核实范围、收到的原话、待保存或待回读部分及具体恢复位置。新对话使用原候选重新定位，先核对实际资料和稿件。程序比对写前与目标内容，仅补写未完成的文件。发现第三种内容时保留双方，核实原话和变更意图前保持未决。来源暂缺时补回原版本，独立记录仍可接续。不要重发上一轮的批量答复。

例如模拟公告第 1 题手填“次日展示”、第 2 题聊天选 B，写入后回读中断。先告知两项已收到，尚待核实，给出原记录链接。补回原资料后，测试点用 point_stages.enter 接回，用例用 reply_merge.merge 接回 locate 返回的记录，核对两项各保存一次，只询问剩余问题。

## 手动接续与独立复核

在本包 scripts 中使用 manual_entry.enter(workspace, candidates, intent, request, pending)。先根据用户目标和实际资料核对候选。intent 由 Skill 判断，不能要求用户提供内部参数。来源、报告或引用链接只提供依据，不能代替工作目标。按以下模拟公告顺序区分。

1. “继续核对本轮 P0 报告能否支持扩写”用 p0-report，接回用例阶段 4 的原批次。读取返回的 case 中的冲突及恢复位置，继续通过 qa_record.advance_record 登记。没有该阶段时返回用例入口核对上游并建档。定位未授予扩写权。
2. “单独复核 P1/P2 现场证据”用 execution-review，候选为 owner=MANUAL、stage=1，source 绑定可读报告。用 topics 传入本轮主题，核对 dialogue 后按 guided.answer 回答。引用上游结论时保留出处。复核意见只进入《执行结果复核》，不修改原报告、执行判定或准入结果。
3. “梳理 APP 接收规则”用 business-rules，进入测试点阶段 1，由 point_stages.enter 处理 topics。即使已复核 9 题，空白的业务澄清仍从第 1 题开始。
4. “回到刚才的 P0 核对”用 continue 和已明确的用例阶段 4 请求，回到第 1 步的路径。一般编写接续使用 continue 和原父阶段，不能自动切到独立复核。多个可选工作先核对归属；只有状态 ready 才消费答复。
