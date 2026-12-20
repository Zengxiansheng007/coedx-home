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
