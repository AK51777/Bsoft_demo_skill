# 首批 PC 组件

直接在浏览器打开[双场景用例](../assets/examples/preview.html)。左侧菜单切换「质控问题台账」和「设备维修工单」。两种页面共用下列组件，字段、状态和筛选逻辑由各业务传入。

## 引用方式

将 [`assets/pc/`](../assets/pc/) 的 `components.css`、`components.js` 和本次采用的主题文件复制到原型的 `pc/`。示例使用通用主题 `demo-tokens.css`。合作项目可提供自己的主题，沿用组件所需的变量名。采用公司规范时使用本地的 `tokens.css`，在 `references/pc/index.md` 查相应规则和图例。本地双击 HTML 即可打开。

```html
<link rel="stylesheet" href="pc/demo-tokens.css">
<link rel="stylesheet" href="pc/components.css">
<script defer src="pc/components.js"></script>
<script defer src="app.js"></script>
<div id="app"></div>
```

下面的调用可放入 `app.js`，共用入口 `const app = document.getElementById("app")`、`const pc = window.BsoftPC`。表格字段或弹窗值可传文本、数字和 DOM 节点。组件使用文本节点写入普通数据。业务样式可重用 [主题变量](../assets/pc/demo-tokens.css)。计算、筛选和数据变更由调用方提供。

## 页面外框

```js
const shell = pc.createShell({
  systemName: "设备管理",
  items: [{key: "repair", label: "维修工单", href: "#repair"}],
  current: "repair",
  breadcrumbs: ["设备管理", "维修工单"],
  operator: "设备科调度员"
});
const heading = document.createElement("h1");
heading.id = "repair";
heading.textContent = "维修工单";
shell.content.append(heading);
app.append(shell.element);
```

`layout` 为 `side`（固定侧栏、伸缩主区）或 `top`（顶部导航、居中固定主区）。菜单支持 `key/label/href/icon`。用 `onNavigate(key)` 时，省略 `href` 即可处理本地视图切换。面包屑项为字符串或 `{label, href}`，可传顶栏 `context`、操作人 `operator`、底部 `footer`。调用 `update({current, breadcrumbs, operator})` 同步选中项、层级及操作人。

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
