---
name: bsoft-pc-demo
description: 将中文售前需求、招标条款或截图转成可确认的 PC Demo 页面规格。适用于单页查询、业务流程、分析决策和多角色工作台。确认后用创业慧康组件制作离线 HTML，实测并归档。
---

# 创业慧康 PC 售前原型

在同一对话用中文完成需求理解、业务分析和页面规格。用户审阅一份完整规格。只有用户已确认对应版本并要求制作时才进入实施。用户只要规格、评审或试跑时止于相应阶段。

## 先定位本次使用的技能

以用户指定或实际打开的本文件所在目录为根。先按[工作流](references/workflow.md)运行根目录 `check.cmd`，核对版本、目录、主题和内置运行环境。默认使用 `assets/pc/tokens.css` 公司 PC V2.3.0 主题。`references/pc/index.md` 是可选内部资料，缺少该索引不影响主题。示例的通用配色仅在用户明确选择时启用。遇到同名旧安装时始终使用本次选定的同一根目录。

## 第一阶段 · 从原始材料到待确认规格

依次阅读并执行以下步骤，分析结果合并到页面规格。不要让用户另填表或逐阶段审批。

1. [理解需求](references/requirement-analysis.md)。保留原始条目和来源，逐个分解动词、范围和结果。区分用户明确、资料依据、演示假设和待确认。信息够用直接出稿，关键缺口集中询问，最多两轮。
2. [分析业务](references/business-analysis.md)。用角色、触发、对象、依据、动作、结果、例外还原一笔业务。按实际复杂度选择查询、流程、分析或协同规则。避免按每条需求机械建一个菜单。
3. 按[视觉设计](references/visual-design.md)和[布局选择](references/page-layouts.md)逐页写视觉行。根据[业务关系](references/business-visualization.md)及[任务容器](references/task-containers.md)安排重点、操作、数据和返回。简单查询保持简洁。
4. [设计演示路径](references/demo-scenarios.md)。用固定样本串联页面，通过成功、失败与恢复推导数据和操作。只读查询保持精简。
5. 按[规格模板](references/page-spec.md)写出 R 需求 → P 页面 → A 验收的完整版本，工作台和交付约束见[组件指南](references/components.md)。有目标目录时用内置工具初始化或续接**该 Demo 项目**，将主稿写入 `docs/PRODUCT_SPEC.md`。依工作流生成对应的 OpenSpec 规划材料，实施任务全部待办。尚无目标路径时在对话出稿。
6. 按[出稿复核](references/spec-review.md)逐条反查、推演样本，并做结构检查和严格校验。提供当前版本、完整入口、关键演示路径、待决事项和验收条件。收到修改就合并为新版，等待该版确认。

## 第二阶段 · 按确认版制作并实测

按[工作流](references/workflow.md)核对完整确认版、记录确认并读取实施指引。按[组件指南](references/components.md)复用选定主题与组件，用内置工具打包可单独双击运行的 `index.html`。将副本放入空目录，离线实测全部必选项，按编号记录观察值和证据，据实更新任务。提交成品、演示顺序、复位方法和验收记录。按用户约定完成交付时再校验、归档。

复用 BsoftPC 和 BsoftVisual，按[视觉复核](references/visual-review.md)实测三档视口。业务与视觉验收分别记录，未解决项不得标为通过。
