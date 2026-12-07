# 在隔离项目升级原访谈命令

从仓库根目录执行以下命令。目标是一个尚不存在的项目路径，或本工具以前建立的项目。选择完整的 Matt Pocock 官方提交号。工具只读获取该提交中的三个技能，不使用任何分支名作为版本。

```powershell
python tools/upgrade_grill.py --revision 3e16bfae7f8810fc16e49adce5e7fe0773c79762 --isolation ../interview-upgrade
```

首次创建项目时，工具把仓库内的包外扩展部署到项目的 `.agents/skill-extensions/grill-with-docs-coverage/`。以后在同一位置运行同一条命令，会核对现有包的摘要，沿用已有包外规则，更新原入口及其两项上游依赖。同版内容已一致时直接返回 `unchanged`。既有项目里的访谈文档与其他技能都留在原处。该命令不会安装到用户的全局技能目录。已有可信的官方 Git 对象库时可以加 `--objects <目录>` 进行离线重放。使用离线模式前请从官方记录独立核对提交身份。

打开这个新项目，在全新会话中使用原命令 `$grill-with-docs` 并提供已有访谈的主题或路径。核对实际读到的位置是项目中的 `.agents/skills/grill-with-docs/SKILL.md`，尤其是在宿主同时安装了同名全局技能时。若宿主读取其他路径，本次会话不能用来验收升级。需要验证受管回流时，从原受管调用方进入，并提供同一项目的真实待恢复运行。

## 本次比对

[实测官方提交](https://github.com/mattpocock/skills/commit/3e16bfae7f8810fc16e49adce5e7fe0773c79762)的[原入口](https://github.com/mattpocock/skills/blob/3e16bfae7f8810fc16e49adce5e7fe0773c79762/skills/engineering/grill-with-docs/SKILL.md)只要求调用两个辅助技能。入口元数据控制显式调用。实际核对入口及辅助包的八个文件后，没有发现指向本地扩展的声明或从这条原调用链发现包外规则的机制。隔离项目没有额外的宿主加载规则。替换这三个官方包后，原调用链因而读不到仍留在项目里的扩展。

工具在同一次升级中，从[扩展维护说明](../../skill-extensions/grill-with-docs-coverage/reintegrate.md)恢复已存在的唯一接入块。它位于原入口的 frontmatter 之后。模板、记录和校验仍位于包外。若以后官方入口在访谈动作之前已经提供了同一个有效引用，工具优先保留原始内容。未知的调用结构或重复引用会停在入口检查阶段，留待核实。

[隔离回执](../../evidence/spec-232/grill-upgrade.json)记录了从较早的固定提交 `7739eaed7f8f3915437a8def198a6d0d7206dbc7` 创建项目，再采用实测提交并再次应用同版的结果。两个提交之间有四个依赖文件发生变化。相对目标提交，安装后的八个文件只有原入口存在字节差异。去除这一处已有接入块，可恢复官方入口的完整原始字节。其余七个文件保留官方字节。没有额外的上游维护副本。项目根目录的 `.grill-upgrade.json` 附有本次采用版本及逐文件摘要。

## 失败与恢复

- 源提交或依赖缺失时查看 `source` 或 `dependency` 错误，补齐同一官方提交后重试。上游改变了访谈阶段时查看 `interview stage`，核对新入口和阶段后再更新适配。
- 出现 `extension` 错误时，按消息里的缺失文件恢复包外模块后重试。现存项目有未经核对的已安装包改动时，保留它，在新路径核验。预检失败均发生在替换前。
- 需要退回已知版本时，在相同隔离项目向工具传入原来的固定提交号。操作中断后若已安装文件与回执不一致，保留原访谈，从已知提交建立新的隔离项目，再从保存的访谈记录继续。

离线回归命令为 `python -B -m unittest discover -s tests/grill-upgrade`。回归覆盖优先原样接入、同次恢复、同版重放、扩展缺件、上游入口或依赖不兼容及旧记录保留。合成反例与官方文件比对不能证明真实会话已完成两次确认、同版交付或受管回流。这些行为由 [#239](https://github.com/Zengxiansheng007/coedx-home/issues/239) 独立核对。
