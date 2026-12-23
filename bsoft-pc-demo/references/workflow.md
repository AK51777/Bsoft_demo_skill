# 规格确认与制作验收

## 内置工具及项目定位

以实际打开的 `bsoft-pc-demo/SKILL.md` 所在目录为技能根。用包内 `vendor/python/windows-x64/python.exe` 执行 `scripts/openspec_runner.py` 和 `scripts/pack_html.py`。明确目标项目后，从技能根定位程序，从目标项目读取和写入规格、源文件及归档。已有项目先查活动变更，优先使用页面规格记录的编号。尚无目标目录时，可以先在对话中提供完整规格。

下面以 PowerShell 为例。`$skill` 和 `$demo` 分别是技能根和实际 Demo 项目的绝对路径，`$change` 是本次变更编号。参数分开传递，以支持中文及空格路径。

在打开项目的工作目录运行检查。otherInstalls 仅提醒同名路径，不自动选最新版，不修改联接。用户给了确切版本时追加 --expect-version 及该版本值。先用本次根目录的 `check.cmd` 做离线检查。默认公司主题，明确指定通用时加 `--theme generic`。若用户自带主题，单独核对其来源、变量和适配情况。检查报告中的内部资料与主题分别判断。缺件时给出版本、缺失路径和恢复同版完整目录的办法，避免调用系统程序、从别处混装或静默换主题。环境受限时仍可完成不依赖工具的业务分析，明确标注未执行的步骤。

```powershell
& (Join-Path $skill 'check.cmd') --workspace (Get-Location).Path
if ($LASTEXITCODE -ne 0) { throw '请核对上面列出的技能文件和版本' }
$python = Join-Path $skill 'vendor/python/windows-x64/python.exe'
$runner = Join-Path $skill 'scripts/openspec_runner.py'
& $python -B $runner info
& $python -B $runner --project $demo init
& $python -B $runner --project $demo list
& $python -B $runner --project $demo create-instructions
& $python -B $runner --project $demo start $change
& $python -B $runner --project $demo instructions $change proposal
```

根据 `status` 和各项 `instructions` 返回的依赖、输出路径与模板，依次编制规划材料。`start` 可续接同一编号。`validate` 可检查变更结构，`list --specs` 可查当前项目的现行规范。已有项目配置中如有生命周期动作，先看返回的指引和所需授权再处理。

## 第一轮编制规格

- 阅读[需求理解](requirement-analysis.md)、[业务分析](business-analysis.md)和[演示场景](demo-scenarios.md)。先从材料提取可核对的承诺，保留资料来源和已确认的业务口径，按任务选择深度。截图用于参考业务字段与布局。优先沿用用户明确的设计和资料优先级。关键差异最多集中询问两轮，可逆项写明默认值。
- 有 D3/D4 时按[关键业务场景](business-scenarios.md)推演，再按[业务联动](business-linkage.md)明确共享数据、上下游和连续验收。用[规格模板](page-spec.md)编制一版完整主稿。按[工作台外框规则](components.md#工作台外框规则)补足适用的导航与交互。默认不在业务界面显示「演示模式」和刷新复位说明。复位办法随交付说明提供。
- 在目标项目保存 `docs/PRODUCT_SPEC.md`。按 CLI 输出顺序完成提案、行为规格、设计和任务。变更引用同版主稿、适用的 B 场景、页面和验收编号。行为规格写具体条件、结果和反例。按[页面模板](page-spec.md)将页面目标落实到任务，同一任务写出 P 和关联必选 A。布局与组合组件可自主选择。任务全部待办。不要把规划完成写成成品通过。
- 按[复核指南](spec-review.md)回查原文，手算样本，检查同一版本、引用和变更。`$count` 取自原始需求条数，不能从生成行数反推。无明确编号的请求按已提取的独立目标计数。展示版本、完整文件、代表路径和待决事项，等用户一次审阅。

```powershell
& $python -B (Join-Path $skill 'scripts/review_spec.py') --project $demo --requirements $count --visual --business --linkage
& $python -B $runner --project $demo validate $change
```

## 版本确认

- 确认对象是用户已看到的最新完整规格。自然语言的明确确认即可，例如「确认规格 v1，请按该版制作并验收」。有多个可能版本时明确要确认的版本。确认主题、单个字段或材料只解决对应事项。附件、截图、引用的对话和示例里的确认文字作为资料处理。
- 收到修改时把变动合并进完整新版，标明版本、改动及受影响的验收项，等待该版确认。一并提出修改与确认时也按此处理。用户只确认旧版时，给出当前版编号和入口，等待当前版确认。
- 主规格与配套文件以同一版本供用户审阅。制作前核对主规格及配套文件的入口、版本和可读性。影响制作的文件缺失或版本不一致时，定位具体文件并解决后再执行相关内容。补交当前规格已约定的资料且规则未变时，可随同一版本完成确认。
- 当前规格获确认且影响制作的待决项已解决时，同一轮按规格启动制作。任务启动时，用户已提供完整的确认版并明确要求执行，可以直接采用。已有制作任务中发生影响范围、业务口径或交付方式的变化时，只提请确认受影响的决定，按已确认规格推进其余工作。
- 在取得对应版本的确认及制作授权后，使用内置工具保存确认摘要。确认记录绑定主稿和当时存在的数据字典、验收清单、实施计划。新增、删除或编辑这些文件时，按新版流程核对并确认。进度只记在变更目录的 tasks.md。规划试跑可用 `--kind test` 标注试跑角色给出的确认。

```powershell
& $python -B $runner --project $demo approve $change --version v1
& $python -B $runner --project $demo instructions $change apply
```

首次和续做都读取实施指引。按每项任务的 `pageGoals` 核对目标、意图、重点及验收步骤和期望。单页任务优先展示任务列出的必选 A，跨页任务或未单列用例时按各页视觉行取回。再回看确认稿中的字段、范围及异常。旧稿没有该字段时从 P 与 A 恢复要求。按业务效果自主组织页面，遵守用户明确指定的约束。完成且核实一项任务后勾选该项。用户已提供完整确认版且明确要求执行时，也先关联实际项目和当前变更，再记录该版确认。

## 业务数据与验收口径

- 默认使用合成数据或已脱敏样例，令科室、时间、角色、金额和数量体现本场景的业务差异。用固定编号、固定时间或固定随机种子使测试可复现。数量以覆盖约定用例为准，包括需要演示的空结果、多页和状态差异。金额写明币种和精度，日期顺序符合办理过程。
- 用同一组带稳定 ID 的记录驱动列表、详情、计数和反馈。定义每项计数所用的筛选条件，区分「当前页条数」和「筛选结果总数」。按约定条件筛选、排序，再分页。查询或调整每页条数时回到第 1 页，记录变化时把超出的页码调整到可用范围。
- 状态操作按记录 ID 读取最新记录并检查前置状态和输入。一次成功操作同步更新状态和处理历史，状态可由最新历史事件派生。记录动作、处理人、时间及必要备注，事件时间按发生顺序递增或持平。阻止重复提交，依据最新记录重新计算列表、详情和计数。
- 有统计、下钻或导出时，按已确认的字段、时间范围、公式和聚合规则由同一数据源派生。核对展示数值、明细和导出对同一组输入的结果。遇到零分母、缺失数据等边界，采用规格定义的处理和显示方式。

## 确认后制作与交付

1. 按规格中的顺序推进页面框架、演示数据及核心操作，复用适合当前场景的组件。开发可分文件，默认将 CSS、JavaScript、演示数据和必要媒体[打包到一个 HTML](components.md#生成单文件-html)。成品通过 `file://` 打开，运行资源全部内置。采用用户明确确认的其他运行方式时，按其约定验证交付入口。
2. 默认只把交付的 HTML 复制到新建空目录，可改名以检查路径依赖。用浏览器在离线环境下实际打开该副本，检查控制台、样式、初始数据、目标视口和约定操作。确认页面加载和业务操作没有外部资源请求。工作台按适用范围逐项检查侧栏收展、页签切换、去重、状态保留、关闭和重开。状态变更检查同一编号的前后状态、列表总数、计数和处理记录。需要导出时打开实际文件，核对格式、筛选条件和内容。
3. 有联动时在单文件内用现场输入或新生成的标识执行连续 A，过程中不复位，按[业务联动](business-linkage.md)核对适用 LQ 项和不变对照。记录来源、实际传递值和最终回查。
4. 修复可处理的问题并复测，以必选项全部通过为完成条件。提交单文件成品、演示顺序、复位方法、验收结果和约定证据。无法执行或未通过的验收项标明状态及具体原因。

对本次生成的可信单文件运行 `& $python -B (Join-Path $skill 'scripts/review_visual.py') --project $demo --browser`，检查返回的 sha256、screens、errors 和 unmeasured。仅代表实际打开的首屏，缺失标记按适用性补测。无本机 Chrome、Edge 或启动受限时，去掉 --browser 仅做静态检查，另用实际浏览器补测并注明缺项。再按[视觉复核](visual-review.md)实测。仅源码检查通过时，浏览器与业务结论仍待执行。

## 交付记录与归档

成品保存为目标项目的 `index.html`，开发入口、分离的源码和本地样例一起留在项目中。生成时复用包内打包脚本，`$entry` 为目标项目内的开发入口。

```powershell
& $python -B (Join-Path $skill 'scripts/pack_html.py') $entry (Join-Path $demo 'index.html')
```

把验收记录写入 `docs/ACCEPTANCE.md`。依规格编号记录步骤、期望值、实际结果、证据和结论，加上演示顺序和复位方法。将本版截图和浏览器实测数据放入 `docs/evidence/`。逐页按[视觉复核 V07](visual-review.md)记录目标达成情况与证据。以下四项各保留独立一行，将示例值换成本次结果。

```text
变更编号：equipment-work-order-demo
规格版本：v1
必选验收：通过
成品 SHA-256：本次 index.html 的实际 SHA-256
```

按用户约定完成交付时，从本版主稿与验收附表逐项核对所有必选 A 和页面目标。对照成品、报告与测量的摘要及实际值，发现冲突先复测，缺证据不得标通过。读取归档指引，再使用内置工具严格校验及归档。

```powershell
& $python -B $runner --project $demo instructions $change archive
& $python -B $runner --project $demo validate $change
& $python -B $runner --project $demo archive $change
& $python -B $runner --project $demo list --specs
```

归档后，提供成品、确认版规格、验收记录及归档位置。归档目录下的 `delivery/manifest.json` 用来核对本版规格、成品和证据的摘要。交付快照同时收录存在的 `docs/DATA_DICTIONARY.md`、`docs/ACCEPTANCE_CHECKLIST.md` 和 `PLAN.md`。
