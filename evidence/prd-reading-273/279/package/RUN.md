# 独立试写记录

2026-12-13 · 独立分发包 · 主题 `test-point-discovery-测试点大纲门禁` · 改写版 v1.2.1 · 待确认

## 任务和输入

按演练单 `trial.md` 独立调用隔离项目内的分发副本 `grill-with-docs`。收到的试写请求原文如下。

> 请把 test-point-discovery 已确认的历史大纲和成稿要求，按当前入口的 PRD 写法整理出一份可以给未参加访谈的同事评审的中文 Markdown。保留当时八阶段和所有业务事实、编号关系、三段原样例。把接续和修改放在“接续与修改”章，正文提供一处可核对的章间引用，方便演练调序。不要新增业务。按实际确定的对象附上同版交接材料。

只在隔离目录写作。原始证据以下列相对 UI_TEST 的位置和 SHA-256 定位。只读原件，未带出问答或历史文档副本。

- 原稿 v1.1（2026-11-28）为 `docs/requirements/test-point-discovery-测试点大纲门禁.md`，`4b13a2e71f0cac8b2a23ff268c1950a0ee949b3abeb90aec5033b512f2a28466`，与指定摘要一致。
- 原访谈为 `docs/interviews/test-point-discovery-测试点大纲门禁.md`，`82011382878bbf61259fdf2bf157f3fb9389f3bce14bd5a82c542e0f8fb56181`。沿用原件保留的提问、实际答复历史及版本审阅，原有分支至 B012。
- 原稿和原访谈所引研究、业务材料仅按原有出处保留，没有另行调阅。八阶段沿用演练指定的历史范围，原访谈第 1 轮提及阶段 1、4～6 和指定阶段接续，未据此推演其他阶段细节。

## 入口和版本

BASE 为 `34ceeeb66b41384f5a47c54ccc186a69ffef57cb`。以下文件路径相对分发时的隔离项目，摘要算法为 SHA-256。归档只保留交付稿与本记录。

| 相对项目根的文件 | 摘要 |
| --- | --- |
| `.agents/skills/grill-with-docs/SKILL.md` | `4efa44269ad4d68c9eef8365cc5780ccdb9ee537b0f4c76fc37f4654be7a412b` |
| `.agents/skills/grilling/SKILL.md` | `66f84ae1f5df5df86455854529c8e0dc6c52e6b60a81b54171cda06effe7d1bb` |
| `.agents/skills/domain-modeling/SKILL.md` | `f85690c3b192ebb65518ea6b94f2270626ddc3ffef650da596f234528a815fbd` |
| `.agents/skills/develop-system/scripts/workflow_state.py` | `b71242ad0e2afa54a8c6fc53f9be1ac895fe427e10813f3587136a9c522fbf9b` |

依次应用同级 develop-system 的 codex-runtime、grill-routing，以及入口下 coverage 的 extension（1.1.0）、record、skill-prd 和通用 requirements-delivery、scenario-writing、examples-and-figures、clause-tracing、review-checklist。需求改变的是技能自身行为，故按 Skill PRD 交付。按 grilling 复核分支，按 domain-modeling 统一“大纲、测试点正文、执行用例”，无新领域决定或 ADR。无新增事实调查。

在临时 UTF-8 输入中指定当前项目、目标、两项范围、`input_version=v1.1` 和 `independent=true`。执行的命令如下，变量均相对当前项目生成。

```powershell
$project = (Get-Location).Path
$payload = Join-Path $project '.grill-entry.json'
$context = @{project_root=$project; goal='整理 test-point-discovery 大纲和成稿的历史需求为可评审的中文技能需求文档'; scope=@('仅转写原稿 v1.1 和原访谈 S2 同一范围的已确认决定','保留原八阶段与例子并附同版交接材料'); input_version='v1.1'; independent=$true}
$context | ConvertTo-Json | Set-Content -LiteralPath $payload -Encoding utf8NoBOM
python -B .agents/skills/develop-system/scripts/workflow_state.py inspect-grill --entry develop-system --project-root $project --run-id pack-scan --payload $payload
```

沙箱两次返回 WinError 5。获准后在同一项目执行只读判定，返回 `action=independent`、`reason=Explicit independent instruction`、`source=entry-context`、`input_version=v1.1`，run_id 和 frame_id 均为空。临时输入已清除，无受管运行。

## 决定与审阅

原访谈第 1 轮 Q001～Q004 分别解决采纳、逐模块放行、结构和语义检查、范围调整。第 2 轮 Q005 沿用用户校正后的数量示例。Q006、Q007 以第 3 轮对合写和执行材料的选择为准。原访谈“最终汇总”S2 的真实确认仅复用于相同内容。原访谈“文档更新与审阅”保存的是 v1.1 整版确认。

本次核对覆盖入口、范围、接续、格式和执行回查。没有新业务问题、排除或延期。仅重组既有要求，目标为 [v1.2.1 人工稿](docs/requirements/outline.md) 与[同版附册](docs/requirements/agent/outline.json)。当前版本未获实际答复，无新增访谈轮次。恢复时先核 v1.2.1 的具体审阅结果。保留本地临时表，分支最大编号 B016，不做确认登记。

<!-- grill-coverage:temporary:start -->
## 临时覆盖与分支表

| 分支 | 主题 | 来源 | 前置依赖 | 状态 | 问题或决定依据 | 下一步 |
| --- | --- | --- | --- | --- | --- | --- |
| B013 | 入口与范围 | v1.1 使用流程 | 原始要求 | 已解决 | S2、Q001～Q003 | 核对 AC-001～004 |
| B014 | 接续与变动 | v1.1 使用流程 | B013 | 已解决 | S2、Q002、Q004 | 核对 AC-005～006 |
| B015 | 规则与执行回查 | v1.1 测试点编写格式 | B013 | 已解决 | S2、Q005～Q007 | 核对 AC-007～009 |
| B016 | 改写稿审阅 | 演练输入 | B013～B015 | 等待前提 | 现有确认止于 v1.1 | 仅在收到具体版本答复后处理 |

<!-- grill-coverage:temporary:end -->

## 初稿 v1.2 · 分发包作者核验

初稿及附册在隔离项目生成。正文 v1.2 的 SHA-256 为 `cf9a28f3fdaf7404ec4307258d6b8359c12dfcbaa5df960f5ef818d33967b25e`，附册格式 1.0 的 SHA-256 为 `2e3c116f492056972ec4c32b443d7b41ceada1017aec8eeeba80e4c91c77a09f`。初稿交还状态为 `waiting_user`。没有发起功能实现、功能验收、登记、选路或发布。

1. 先读人工稿。第 2.2 节可区分同一合格树被明确指定与仅作示例的两种情况。第 3.1 节可判断阶段 6 待确认时仍能做什么、聊天和文件各自不能新增什么，以及已采纳后须核查哪些前提。第 4.2 节可判断仅回参报错而已发起上传仍不符合方式 0 的预期。以上为作者试读，未进行独立真人评审。
2. 用原件逐段回查。原稿 3 个 text 代码块逐一相同。按原稿表格提取需求与验收，再与段末标注、附册引用双向核对，7 条需求和 9 项验收共 13 对关系完全一致。逐一读取实际锚点后的判据与来源。交付文件采用 UTF-8 无 BOM、LF，无本机绝对路径。
3. 以 MarkdownIt CommonMark 加表格扩展渲染，核对五章目录和一处正文链接。沙箱中 Edge 启动失败，获准后使用临时离线 Edge 实际依次点击六次，分别到达 `#overview`、`#start`、`#changes`、`#review`、`#delivery`、`#changes`，目标标题与显示位置均匹配。其余本地文件链接均能定位文件。
4. 用分发包内的读取程序按初稿原始字节核对同版附册，以下命令退出码 0。结果为 `topic_verified=true`、`content_version=v1.2`、`status=待确认`，返回全部 9 项检查的原文引用。结果仅覆盖本次文档与附册。

```powershell
python -B .agents/skills/grill-with-docs/references/coverage/validate_appendix.py docs/requirements/agent/outline.json --document-id test-point-discovery-测试点大纲门禁 --content-version v1.2 --status 待确认
```

## 修订 v1.2.1 · #279 复核

初稿第 1 章未点明历史两版的差异，须查 5.2。第 2.2 节只提醒查看是否出稿，第 3.2 节未直说移除前保留什么。隔离初稿不变。复核者按同版审阅清单在归档副本中修订，概览补明 v1.0 已校验、v1.1 增加写法。两处场景补明确认前聊天和文件均不新增正文、原录音测试点保留。原访谈第 2 轮提到鸿蒙省略 `maxSelectNum` 时回参报错，第 3 轮 Q007 举例的原编号是 HM-UP-001～010。这两条线索只在此备查，未加入共同验收基线。

只查概览和对应小节的回归测试在初稿失败，修订后通过。复核者用原分发包读取程序对归档稿重跑上面的命令，版号改为 `v1.2.1`，附册路径相对本目录。识别主题、版号和待确认状态，9 项检查的 13 对引用仍与原件一致。初稿的点击结果只覆盖 v1.2。当前版本无用户答复，仍为 `waiting_user`。

- [人工稿](docs/requirements/outline.md) SHA-256 为 `ddde6859a847b7e178bd20dd17fb1e6bf39ba192ea0be3b2b60da6b8489b6810`。
- [附册](docs/requirements/agent/outline.json) SHA-256 为 `186e3a69f48ed42c0a1271eb213e23075dad83c0bb7f0a05993c7508d786c3b0`。

分发修订稿互换第 3、4 章后，2.1 引用改指第 4 章。调序副本的 SHA-256 为 `a1a5bf81cc72adb7b8b6b11db1fc8712355e39ae3535377d85361c51e94bf90c`。同一阅读程序拒绝旧摘要，更新后全部 13 对引用通过。调序副本可用 `tests/grill-with-docs-coverage/test_outline_trial.py` 中的编辑步骤复现。
