# bsoft-pc-demo

用中文将 PC 售前演示需求整理成可确认、可验收的页面开发规格，确认后交付可单独复制并双击离线打开的 HTML 原型。

## 运行用例

单独下载 [双场景用例 HTML](bsoft-pc-demo/assets/examples/standalone.html)，双击即可离线运行。左侧菜单可以收起与展开，「质控问题台账」和「设备维修工单」可在顶部页签中并存、切换和关闭。数据为本地合成样例。

在质控台账选择「呼吸内科」并查询，打开 `QC-202611-018`，填写整改说明后提交。列表状态、统计和详情处理记录会同步更新。刷新页面可恢复初始样例。

## 项目中使用

复制 `bsoft-pc-demo` 目录，让 AI 读取 [Skill 入口](bsoft-pc-demo/SKILL.md)。

1. 提供业务描述、招标条款或参考截图，要求「用 $bsoft-pc-demo 输出 PC Demo 页面开发规格」。按 [规格模板](bsoft-pc-demo/references/page-spec.md)审阅页面、字段、操作、数据口径和验收项。
2. 确认最新版本，例如「确认规格 v1，请按该版制作并验收」。拿到入口后，按交付的顺序操作并核对验收结果。

公司版默认采用 PC V2.3.0。仓库随附公司主题 `bsoft-pc-demo/assets/pc/tokens.css`。布局与控件规则从有权访问的项目资料中取得，完整公司规范的本地索引位于 `bsoft-pc-demo/references/pc/index.md`。使用公开用例的通用主题时，在需求中写「本次使用通用主题」。

组件参数、最小调用及主题引用见 [组件指南](bsoft-pc-demo/references/components.md)。
