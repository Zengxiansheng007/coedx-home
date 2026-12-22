# 计划与业务操作账本

入口脚本接受 UTF-8 JSON。查询、索引和补探的键分别对应 query_history、index_stage 和 collect_facts 的参数。case-verify 的输入为 plan、rows 以及按需提供的 values。每条观察用 case_id、step_id 和 facts 定位。离线读回不会调用执行器，报告生成与浏览器执行仍由所选套件负责。

- case-plan.v1 绑定版本、来源摘要和选区。缺 actions 不允许推断写权限。无 effect 的步骤仅可读回，实际动作须与计划逐项对照。用 case_intake.bind_values 在任务目录只生成一次动态值，恢复时从同一路径读取。缺变量不得另取新值。
- 可信宿主在运行前解析本次授权，将 task、project、environment、role、run、attempt、target、policy、strategy、plan 摘要、approval_ref、allowed 和必要的 model_scope 传入 case_session.Session。该对象接收宿主核过的凭据引用，不能鉴别自行填写的授权。账本路径固定在受控项目的任务目录，不能放在单次尝试目录。账本丢失、损坏或权限不明时冻结写入，先查原件。
- 每次尝试重新检查权限和对象。用 check 记录 readback，在副作用前用 reserve 独占登记。点击前必须由持有登记回执的宿主调用 journal.dispatch 原子复核并取得唯一执行权。失败时不触发。实际触发后立刻经 journal.record 记录 triggered，再记自然反馈 feedback 和核验 verified。若真实出现确认弹窗，先以 confirm 检查目标及范围并占位，按下后记 confirmed。不能确认时记 unknown。进程中断留下的占位同样冻结。只在原进程已停止且只读证据能证明未触发时，才用 resolve 记 not-triggered 并重新核实授权。宿主提供的只读证明必须含 read_only 和 owner_stopped 真值、原 reservation、目标 target、查证结论 outcome 和可回查的 receipt，不能用超时说明替代。发布前用 seal 固定回执，失败后 publish 只重发同一份回执。
- 调用前 enter_call 固定原值和可得的稳定标识。用 journal.events 恢复位置，核实被调对象、剩余权限及当前页面。已知稳定标识时，被调对象和返回结果也要逐项读取相同的 stable_id。被调操作完成核验后方可采集返回结果，禁止复用其他会话在此之前取得的观察。返回时 return_call 提交唯一匹配行并核对返回结果，按 resume 重新定位，已知稳定标识时每项事实附上从对应行读回的 stable_id。未确认、重名、稳定标识冲突都须停止。
- 抽样按 replay_sample 输入已评清单、精确选区和本次只读授权。每项标明 id、step、version、business、written、risk、mode、start、target。宿主提供一次只读核对函数，返回独立 attempt、等价 start、target、wait、actual、各次独立原件 evidence 与 status。易变、异步或共享样本才在可恢复起点独立读取两次。非选区不继承结论。
