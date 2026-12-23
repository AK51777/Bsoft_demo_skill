# 首批 PC 组件

直接在浏览器打开[单文件双场景用例](../assets/examples/standalone.html)。左侧菜单可打开「质控问题台账」和「设备维修工单」。两种页面共用下列组件，字段、状态和筛选逻辑由各业务传入。

## 引用方式

默认先引用[公司主题](../assets/pc/tokens.css)，再加载组件。把 `assets/pc/tokens.css`、`components.css` 和 `components.js` 一起从已核对的技能目录复制到项目 `pc/`。完整规范与图例可按权限补充，缺少 `references/pc/index.md` 时公司主题仍可用。上方的独立用例和 `preview.html` 使用通用主题，仅用于学习交互。仅在明确选用通用主题时改用 `demo-tokens.css`。不要同时加载两套主题。合作项目自带主题时核对组件变量。

```html
<link rel="stylesheet" href="pc/tokens.css">
<link rel="stylesheet" href="pc/components.css">
<script defer src="pc/components.js"></script>
<script defer src="app.js"></script>
<div id="app"></div>
```

下面的调用可放入 `app.js`，共用入口 `const app = document.getElementById("app")`、`const pc = window.BsoftPC`。表格字段或弹窗值可传文本、数字和 DOM 节点。组件使用文本节点写入普通数据。业务样式可重用 [主题变量](../assets/pc/tokens.css)。计算、筛选和数据变更由调用方提供。

## 生成单文件 HTML

用 [`scripts/pack_html.py`](../scripts/pack_html.py) 将开发入口的本地样式、普通脚本和引用的媒体打包到交付文件。脚本使用 Python 标准库。在 PowerShell 中用工作流已定位的内置 Python。`$entry` 为目标项目开发入口。

```powershell
& $python -B (Join-Path $skill 'scripts/pack_html.py') $entry (Join-Path $demo 'index.html')
```

按依赖顺序用 `defer` 从开发入口引用各本地脚本。样式表及其中常规的 `url(...)` 资源、HTML 中的图片等静态资源会被内嵌。演示数据用普通脚本或内联 JSON 装载。已有模块、CSS 导入或动态资源读取的项目先合并或调整引用。构建后用移到空目录的成品离线实测。

## 工作台外框规则

- 带侧栏的工作台首开默认展开。顶栏保留收展入口。窄栏默认为 60px，以可点击的菜单图标和悬停、键盘聚焦名称提示提供入口。收展时主区随之伸缩，保留当前页及其状态。
- 有业务导航的工作台使用顶栏左侧的工作页签。菜单打开业务页，点击已打开的同一项时激活已有页签。多个业务页可以并存，切换保留各页已应用的筛选及页码。关闭当前页后优先选右邻，然后选左邻。关闭最后一页后显示空工作区，允许从菜单重开。超出可用宽度时给出横向滚动或「更多」入口。
- 页签使用业务页名。顶栏省略重复的静态模块名，正文省略与页签重复的大标题。面包屑可用于显示层级，右侧可放场景需要的角色信息或切换控件。
- 业务界面默认省略「演示模式」及附带的刷新说明，复位方法随交付说明提供。独立单页可以采用简洁布局。带工作台外框的单入口页面也支持打开、关闭和重开；可打开的业务入口由场景范围决定。

## 页面外框

```js
const shell = pc.createShell({
  systemName: "设备管理",
  items: [{key: "repair", label: "维修工单", icon: "▤"}],
  operator: "设备科调度员",
  workspaceTabs: {
    renderPage(key, panel) {
      renderBusinessView(key, panel);
    }
  }
});
app.append(shell.element);
shell.openPage("repair");
```

`layout` 为 `side`（侧栏、伸缩主区）或 `top`（顶部导航、居中固定主区）。侧栏有菜单时默认可折叠。菜单支持 `key/label/href/icon`。工作台通过 `workspaceTabs.renderPage(key, panel)` 将当前业务视图挂入提供的面板，每次打开一份，切换时保留该面板。通过 `shell.openPage(key)` 指定首开入口。在 `workspaceTabs.onChange(key)` 中可更新可选面包屑和操作人，关闭最后一页时收到 `undefined`。操作人 `operator` 支持文本和 DOM 控件。

简洁布局可向 `shell.content` 挂入内容。菜单用 `href` 导航，或用 `onNavigate(key)` 切换本地视图。面包屑项为字符串或 `{label, href}`。可传顶栏 `context`、操作人 `operator`、底部 `footer`，调用 `update({current, breadcrumbs, operator})` 同步选中项、层级及操作人。

## 筛选栏

```js
const filters = pc.createFilterBar({
  fields: [
    {name: "department", label: "科室", type: "select", options: [
      {value: "", label: "全部科室"},
      {value: "resp", label: "呼吸内科"}
    ]},
    {name: "keyword", label: "关键词", type: "search", placeholder: "问题编号"}
  ],
  onSubmit: (values) => console.log(values)
});
app.append(filters.element);
```

`fields` 传 `name/label/type`，类型可为 `text/search/select/date/number`。可传 `placeholder`、默认 `value`、`width`（CSS 长度）、`required`、`disabled`。下拉 `options` 传 `value/label/disabled`，数字型控件可给 `min/max/step`，文本可给 `maxLength`。尺寸 `size` 为 `lg/md/sm/xs`，查询、重置文案可设。提交（含 Enter）调用 `onSubmit(values)`，重置恢复初始值后调用 `onReset(values)`，省略则沿用提交回调。`getValues()` 取字符串值，含已配置的禁用字段，`setValues({...})` 更新字段值。业务回调通常重置页码并更新表格、统计和分页。

## 按钮

```js
const submit = pc.createButton({label: "提交整改", onClick: () => console.log("提交")});
app.append(submit);
// 在提交开始及结束时由调用方切换。
pc.setButtonState(submit, {loading: true});
pc.setButtonState(submit, {loading: false});
```

`variant` 支持 `primary`（填充）、`outline`（主题描边）、`secondary`（中性描边）、`text` 和 `icon`。接收 `label`、`size`、`tone`（`theme/success/warning/error`）、`shape`（`rounded/square/pill`）、原生 `type`、`icon`（文字或 DOM）、`onClick` 和可选 `ariaLabel`。图标按钮用 `label` 提供可访问名称，用 `icon` 指定图形。CSS 处理常态、悬停、按下和键盘焦点。禁用与加载可独立更新，加载时阻止点击。

## 表格

```js
const table = pc.createTable({
  label: "维修工单",
  columns: [
    {key: "id", label: "工单编号", width: "150px"},
    {key: "asset", label: "设备"},
    {key: "effort", label: "预计分钟", align: "right"}
  ],
  striped: true,
  onDetail: (row) => openDetails(row)
});
app.append(table.element);
table.render([{id: "WX-202611-014", asset: "自助指引终端", effort: 50}]);
```

列配置含 `key/label/width/align` 和 `render(value, row, index)`。可选斑马纹 `striped`、列边框 `bordered`、中/小 `size: "md" | "sm"`，空态文案 `emptyText`。有 `onDetail(row, trigger)` 才加操作列。缺省读取 `row.id`，可传 `getRowKey(row)`。调用 `render(当页记录, {loading, selectedKey, highlightedKeys})`，展示相应状态。调用方控制选中、排序与翻页。

## 分页

```js
const rows = [
  {id: "WX-202611-014", asset: "自助指引终端", effort: 50},
  {id: "WX-202611-013", asset: "候诊叫号屏", effort: 85}
];
const pager = pc.createPagination({pageSizes: [1, 2], allowJump: true, onChange: draw});
app.append(pager.element);
function draw({page, pageSize}) {
  const start = (page - 1) * pageSize;
  table.render(rows.slice(start, start + pageSize));
  pager.render({page, pageSize, total: rows.length});
}
draw({page: 1, pageSize: 1});
```

用 `render({page, pageSize, total, disabled})` 更新页码及总数。总数取筛选后的全部匹配记录。支持当前页、前后页、页数过多时省略、无结果及禁用、可选条数 `pageSizes`、`showTotal`、`allowJump`。页码输入可按 Enter 提交，改变条数时 `onChange` 给出第 1 页。页数据和状态由业务渲染回调提供。

## 详情弹窗

```js
const detail = pc.createDetailDialog({width: 640});
app.append(detail.element);
function openDetails(row) {
  detail.open({
    title: "维修工单详情",
    fields: [
      {label: "工单编号", value: row.id},
      {label: "设备名称", value: row.asset},
      {label: "预计工时", value: row.effort + " 分钟"}
    ]
  });
}
```

`open` 接收标题、字段 `{label, value, wide}`（`wide` 跨两列）、附加 DOM `content` 和底部 `actions`（按钮配置或节点，省略则提供关闭）。可追加表单或历史区。支持 `close()`、Esc、打开后 `update({title, fields, content, actions})`。关闭时默认返回触发元素，动态列表可传 `returnFocus` 节点或求值函数。传 `beforeClose` 并返回 `false` 可暂缓关闭。通过 `width` 配置弹窗宽度。

## 用例数据口径

- 质控台账 18 条，呼吸内科 6 条。提交 `QC-202611-018` 整改后进入「待复核」。状态由最后一条处理记录派生。列表总数受科室、关键词和状态三个查询条件影响。上方状态统计先按科室和关键词汇总，显示各状态的数量。
- 维修工单 14 条，门诊楼 6 条，以工单号/设备、楼栋和工单状态查询，预计工时以分钟显示。此视图演示查看。
- 用例以北京时间显示，整改第一次提交采用示例时钟 `2026-11-27 10:30`，后续至少间隔一分钟且晚于最新处理记录。状态留在本页内存，刷新恢复初始数据。

## 复合组件

在基础文件之后另加载 `pc/business-components.css` 和 `pc/business-components.js`。`BsoftVisual` 返回 HTML 字符串。metrics 接收多行 [名称, 值, 单位, 色义]，fields 接收 [名称, 值]，bars 接收 [名称, 值, 总数, 色义]，timeline 接收 [时刻, 事件, 说明, 色义] 和可选纵向布尔值，steps 接收名称数组和从零起的当前索引。色义可选 theme/success/warning/error。alert 和 tag 接收文字、色义。

card(标题, 内容)、grid(左, 右) 及 task(挂载节点,{title,body,tools,actions,kind,dismiss}) 的内容插槽只传受信模板，用户值先转义。task 返回 dialog，kind 取 drawer、modal 或 full。dismiss 处理 Esc。invalid(控件,错误) 提示字段错误。见[可运行示例](../assets/examples/layout-gallery.html)。

给 task 单独准备空节点（例如和主应用平级的 `<div id="task-host"></div>`），用 `document.getElementById("task-host")` 精确选取。首次打开会替换宿主的所有子节点，禁止复用侧栏、内容区或应用根节点。再次调用会更新已打开的同一对话框，未保存数据先妥善处理。打开、关闭、再次打开后都要确认菜单、页签与焦点仍正常。

## 可选的组合组件

可自行组织业务区。以下两种组合便于复用，不要求页面匹配某种结构。

需要突出下一笔时可用 `BsoftVisual.workbench({title, detail, actions, summary, body})`。title、detail 传纯文本，包含优先对象编号、异常值、依据和下一步。actions 放带 data-primary 的处理按钮，summary 放同源计算的指标或分类，body 放可筛选的队列。业务要求优先办理时，处理后按最新数据重选，没有待办时不再提供该处理动作。

需要并排核对或对照编辑时可用 `BsoftVisual.review({flow, evidence, decision, history})`，依次放时间轴或步骤、原始证据、办理区及可选历史。作为 `task` 的 body 并选 kind 为 modal 时使用 960px 宽弹窗。除 title、detail 外均是受信 HTML 插槽，用户输入必须转义。主按钮标 data-primary，独立操作组标 data-actions，首屏目标标 data-priority。参考布局示例 L02、L05。
