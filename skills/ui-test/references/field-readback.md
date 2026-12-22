# 两路字段回读

从当前已选套件的 `scripts/field_readback.cjs` 导入 `withFieldReadback` 和 `factsFromReadback`。仅在本轮已获准进入对应执行器后使用。选择器由主持人按本步已核实页面提供，字段检查从已绑定参数的执行计划读取。不要从截图猜标签，不能把定位器中的文字当作观察事实。

```js
const observer = withFieldReadback(observeStep, strategy, spec => bySpec.get(spec));
// Midscene 沿原有调用，实际动作由原执行器持有。
const observed = await observer(page, step.verify, action);
// Chrome 单独走原页面绑定，实际动作仍由获准的 MCP 工具执行。
const bound = await bindChromePage(browser, selected, observer);
const row = await runChromeStep({...options, bound, step});
```

两种调用按本轮 strategy 二选一。bySpec 用同一个 step.verify 对象登记本步检查，保留原 control、visible、response 断言。旧步无附加检查时沿用原行为。每项如下，实际从本步 checks 取得 id、area、target、wait、expected、compare，继承步骤级等待与目标，绑定实际运行值后再调用。不得用只给评审员的答案补数据。

```js
[{id:'title', area:'新建', target:'标题', wait:'标题栏可用',
  areaSelector:'form', selector:'input[name="title"]', state:'enabled',
  read:'value', expected:'样例', compare:'equal', timeoutMs:1000}]
```

- areaSelector 为当前文档 CSS 区域，核对显式语义名称或 fieldset 的 legend。selector 为原 Playwright 控件定位。要求唯一可见目标，先核区域，再核显式 label 或同一可见表行的字段名与唯一控件。同行证据保留真实行路径和字段路径，label 仍可为空。显式标签冲突、通用占位、跨行和未证实的自定义布局不放行。
- 字段等待条件用 state（enabled 默认、disabled 或 visible）及区域内可选的 readySelector 表达，满足前不读值。read 支持 value、text、checked 和整数 number，正文不归一化换行。一个步骤存在多个独立结果时全部提供，分别观察。真实发送等动作不可为补采证据重放。
- Chrome 由原 bindChromePage 校验文档，Playwright 独立读取前后真实 targetId。回读仅在目标不变时成立。历史报告无同行关系或标签页绑定时保留缺口。业务值符合且旧入口仅因缺标签而阻断时，必须有同一控件原值和同行证据才能解除该阻断，保留原 gap。原计划明确要求的 label 断言不改。
- 将 `factsFromReadback(observed)` 或 `factsFromReadback(row.readback)` 交给 UI-Test 本步 Session.check，按 result_checks.verify_step 的逐项结果判定业务。Chrome 原准备和发布仍照常运行。field_facts 也存于 control 或 page_result 内，可从已发布步骤读取。旧原件可传第二参数 `{id, strategy}` 保留已读值和缺口，无独立字段证据的旧停点不能据此转通过。
- 未执行不回填记录。已执行但无法定位、无法读值、未就绪和实测不符分别保留事实与逐项判定。脚本不负责启动执行器、发起动作、生成截图或代替运行许可。

## 离线验证

EX02_PLAYWRIGHT 指向现成 Playwright 包，EX02_OBSERVER 指向所选 explore 的 step_observation.cjs，EX02_CHROME 指向 explore-chrome 的 scripts 目录。可按本机情况用 EX02_BROWSER 指定本地 Chromium，EX02_OUT 指向已授权的测试输出目录。在 UI-Test 根执行 `python -B -m pytest tests/test_field_readback.py`。隔离页禁用网络。Chrome 动作使用合成只读传输，标签页绑定、字段取证和记录转换调用现有实现。没有业务系统访问或真实 MCP、模型操作。
