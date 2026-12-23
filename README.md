# bsoft-pc-demo

把售前需求整理成可审阅的 PC 页面规格。确认后，使用创业慧康主题与组件制作单文件离线演示，用内置 OpenSpec 记录规格、验收和交付快照。

## 从仓库直接用

Windows x64 版包含 Python 3.14.11、OpenSpec 2.3.0、公司 PC V2.3.0 主题、组件和打包工具。完整克隆或下载仓库 ZIP 后解压，保留整个 [bsoft-pc-demo](bsoft-pc-demo/SKILL.md) 目录。无需另装 Python、Node.js 或 OpenSpec。

在 WorkBuddy 或 Codex 中打开仓库，直接发以下指令并附上需求。

> 请读取当前仓库的 bsoft-pc-demo/SKILL.md，按该目录的技能执行，先检查包内环境。目标是仓库旁的新项目「演示项目」，先给我可确认的页面规格，等我确认后再制作。我的需求是……

在 WorkBuddy 里也可直接指定本次克隆的 SKILL.md 路径。若工作区曾经装过同名技能，请查看 otherInstalls 和 skillRoot，目录联接指向旧克隆时应先更新联接指向的那份仓库，或指定新位置重新读取。检查仅报告目录，不自动切换或修改配置。

不用把示例或技能目录当作项目。若已有同名安装，请明确本次目录并核对检查输出中的 `skillRoot` 和 `skillVersion`。希望用快捷指令时，可把完整的技能目录放入目标项目的 `.agents/skills/`，在支持该目录的客户端中选择「创业慧康 PC 售前原型」或使用 `$bsoft-pc-demo`。

## 先确认一次，再制作

1. 首轮从原始条款出发，识别业务对象、角色、结果和假设。简单查询只展开需要的字段、查找和返回。复杂任务按实际需要补足处理、交接、依据、例外和可复现样本。打开目标项目 `docs/PRODUCT_SPEC.md`，按原始需求 R、适用的关键业务场景 B、页面 P 和验收 A 核对。详见[规格模板](bsoft-pc-demo/references/page-spec.md)。
2. 需要调整时在原对话中说明。看到完整版本后，可回复「确认规格 v1，请按该版制作、验收并归档」。按实际版本替换 v1。成品实测结果、演示步骤和复位办法在 `docs/ACCEPTANCE.md`。
3. 默认交付 `index.html`，可复制到空目录离线打开。行为规格在项目 `openspec/specs/`，历次交付快照在 `openspec/changes/archive/`。

## 主题与离线检查

默认使用[公司主题](bsoft-pc-demo/assets/pc/tokens.css)和[组件](bsoft-pc-demo/references/components.md)。公开版已能使用公司配色与组件。完整内部设计规范、图例和内部示例单独保管，缺少 `references/pc/index.md` 不影响主题识别。公开示例采用通用主题，仅在明确指定时选用。

可从仓库根目录手动复查。正常使用时让技能执行即可。

```powershell
& '.\bsoft-pc-demo\check.cmd' --workspace (Get-Location).Path --expect-version 2026.12.23.1
```

返回 `ok`、实际目录、版本、程序摘要校验结果与所选主题。`optionalInternalGuide` 为 false 表示没有可选内部资料。通用主题检查加 `--theme generic`。若缺件或摘要异常，请恢复同版完整目录。检查和打包均使用本地文件，禁用 OpenSpec 遥测与更新检查。AI 客户端与模型本身的联网需求取决于使用环境。

## 维护与打包

在仓库根目录用内置 Python 执行。公开版仅收录明确列出的技能资源、运行时及许可，不收录客户项目和内部规范。

```powershell
$python = '.\bsoft-pc-demo\vendor\python\windows-x64\python.exe'
& $python -B '.\tools\test_bsoft_pc_demo.py'
& $python -B '.\tools\package_bsoft_pc_demo.py' --public
```

`dist/` 中生成版本 ZIP、SHA-256 和逐文件清单。具有完整内部资料的维护者省略 `--public` 可生成内部分发包。更新版本时同步核对[锁定清单](bsoft-pc-demo/vendor/runtime-lock.json)、Python 文件清单、许可、主题与组件的 LF 摘要，以及 Git 白名单。程序和许可按原始字节保留。

## 视觉与交互

[十种布局示例](bsoft-pc-demo/assets/examples/layout-gallery.html) 请在克隆后本地打开。初稿按[视觉策略](bsoft-pc-demo/references/visual-design.md)逐页注明业务目标、设计意图、信息重点和必选验收。制作任务引用 P 和对应 A，实施指引的 `pageGoals` 会带回该页目标与验收步骤。布局模式和组合组件均可自主选择。制作时先加载主题和基础组件，按需添加 BsoftVisual。优先任务与证据对照可直接用 workbench、review。保留业务样式源文件，统一放在 pc/ 标准资源以外。原有确认稿不要求重写。

```powershell
& $python -B './bsoft-pc-demo/scripts/review_spec.py' --project $demo --requirements $count --visual --business --linkage
& $python -B './bsoft-pc-demo/scripts/review_visual.py' --project $demo --browser
```

第一条命令校验新规格的原文短语、关键场景、联动路径与验收对应关系。历史五列稿省略全部检查开关，六列稿仅加 `--visual`。第二条仅用于自己生成的可信单文件，以本机 Chrome 或 Edge 测量三档首屏。不加 --browser 只检查静态内容，不能据此判定实测通过。最后在浏览器执行 [V01–V18](bsoft-pc-demo/references/visual-review.md)，单独记录功能与视觉结果。新稿按 [V07 示例](bsoft-pc-demo/references/visual-review.md#用本版操作核对目标)逐页记录实际效果并链接本版证据。仅通过自动检查不能证明目标已经实现。

## 关键业务场景

新稿按能力标注深度。查询和单步修改（D1、D2）沿用页面与验收。多环节办理、分析决策（D3、D4）在同一主稿增加[关键业务场景 B](bsoft-pc-demo/references/business-scenarios.md)，用一笔样本把需求、依据、处置结果与可回查的验收关联起来。新稿用 `--linkage`（包含业务和视觉规格检查），旧版 B 稿可继续用 `--business`，历史稿仍可使用原命令。复杂条款逐个反查业务验收对应的 B。工具仅检查声明的结构和引用，业务差异靠反例推演与浏览器实测核对。

有跨模块依赖时，按[业务联动](bsoft-pc-demo/references/business-linkage.md)用 B 编号和业务键说明上游写入、下游读取及原单回查。连续验收从起始样本实际办理，中途不重置。没有依赖的 B 说明理由即可，D1/D2 无需增加联动段。
