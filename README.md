# bsoft-pc-demo

用中文将 PC 售前演示需求整理成可确认、可验收的页面开发规格。确认后制作和实测离线 HTML，并用包内 OpenSpec 在演示项目中归档规格、变更和验收证据。

## 项目中使用

本仓库提供技能源码、配置模板和运行时校验清单。公司内部另行分发 Windows x64 ZIP，内含 OpenSpec、Python 和公司 PC 原型资料。

将内部分发包中的 `bsoft-pc-demo` 目录解压到目标项目的 `.agents/skills/`，在 Codex 打开该项目并选择「创业慧康 PC 售前原型」。 [Skill 入口](bsoft-pc-demo/SKILL.md)

1. 在目标 Demo 项目用 `$bsoft-pc-demo` 提供业务描述、招标条款或参考截图。打开项目中的 `docs/PRODUCT_SPEC.md`，审阅页面、字段、操作、数据口径和验收项。 [规格模板](bsoft-pc-demo/references/page-spec.md)
2. 确认最新版本，例如「确认规格 v1，请按该版制作、验收并归档」。用同一个对话查看交付 HTML、演示步骤和验收证据。
3. 在目标项目的 `openspec/specs/` 查当前行为规格，在 `openspec/changes/archive/` 查历次已交付版本和快照。

公司版默认采用 PC V2.3.0。仓库随附公司主题 `bsoft-pc-demo/assets/pc/tokens.css`。布局与控件规则从有权访问的项目资料中取得，完整公司规范的本地索引位于 `bsoft-pc-demo/references/pc/index.md`。使用公开用例的通用主题时，在需求中写「本次使用通用主题」。

组件参数、最小调用及主题引用见 [组件指南](bsoft-pc-demo/references/components.md)。

## 构建内部分发包

维护者先按 [运行时清单](bsoft-pc-demo/vendor/runtime-lock.json) 中的来源和 SHA-256 校验下载的发行文件，将程序及许可放到清单指定的 `bsoft-pc-demo/vendor/` 相对路径。准备好已获授权的公司规范、图例及公司版示例入口后，在仓库根目录运行以下命令。

```powershell
& '.\bsoft-pc-demo\vendor\python\windows-x64\python.exe' -B '.\tools\package_bsoft_pc_demo.py'
```

`dist/` 会生成带版本的 ZIP、SHA-256 文件和发布清单。
