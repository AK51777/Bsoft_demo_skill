"""Local regression tests for a Windows x64 checkout. Uses only the bundled runtime."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest


SKILL = Path(__file__).resolve().parents[1] / "bsoft-pc-demo"
PYTHON = SKILL / "vendor/python/windows-x64/python.exe"
ENV = dict(os.environ, PATH=str(Path(os.environ["SystemRoot"]) / "System32"),
           OPENSPEC_TELEMETRY="0", OPENSPEC_NO_UPDATE_CHECK="1")
SPEC = """# PC Demo 页面开发规格 v1

变更编号：stock-lookup

| 需求 | 页面 | 验收 | 来源与原话 | 行为 |
| --- | --- | --- | --- | --- |
| R01 | P01 | A01、A02 | 原文第 1 条 | 库管查物料 M02 |

## P01 查询

| 验收 | 级别 | 操作 | 期望 |
| --- | --- | --- | --- |
| A01 | 必选 | 查 M02 | 16 件 |
| A02 | 必选 | 查 M99 | 0 行 |
"""


class LocalChecks(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="本地 复测 ")
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)

    def call(self, script, *args, success=True):
        proc = subprocess.run([PYTHON, "-B", SKILL / "scripts" / script, *args],
                              cwd=self.folder, env=ENV, capture_output=True, timeout=60,
                              text=True, encoding="utf-8", errors="replace")
        self.assertEqual(proc.returncode == 0, success, proc.stdout + proc.stderr)
        return proc.stdout if success or proc.stdout else proc.stderr

    def test_visual_guard(self):
        pc = self.folder / "pc"
        pc.mkdir()
        tags = []
        for name in ("tokens.css", "components.css", "business-components.css",
                     "components.js", "business-components.js"):
            content = (SKILL / "assets/pc" / name).read_bytes()
            (pc / name).write_bytes(content)
            tag = "style" if name.endswith(".css") else "script"
            # Match pack_html's universal-newline read before writing HTML on Windows.
            markup = (pc / name).read_text(encoding="utf8")
            tags.append(f"<{tag}>" + markup + f"</{tag}>")
        def probe(parts, expected):
            (self.folder / "index.html").write_text("".join(parts), encoding="utf8")
            status = self.call("review_visual.py", "--project", self.folder, success=expected)
            result = json.loads(status)
            self.assertEqual(result["ok"], expected)
            self.assertEqual(result["screens"], [])
            self.assertTrue(result["unmeasured"])
        probe(tags + ["<body></body>"], False)
        tags.append("<body><main>库存查询</main></body>")
        probe(tags + ["<style>p{color:var(--bf-theme-7)}</style>"], True)
        probe(tags + ["<style>p{color:var(--bf-unknown)}</style>"], False)
        probe(tags + ["<style>p{color:#abc}</style>"], False)
        probe([tags[1], tags[0], *tags[2:]], False)
        probe([tags[0], tags[2], tags[1], *tags[3:]], False)

    def test_workspace(self):
        root = self.folder / ".workbuddy/skills/bsoft-pc-demo/vendor"
        root.mkdir(parents=True)
        (root/"runtime-lock.json").write_text('{"skillVersion":"old"}',encoding="utf8")
        args = ("check_environment.py","--workspace",self.folder)
        r = json.loads(self.call(*args))
        self.assertTrue(r['ok'])
        self.assertEqual(r['otherInstalls'][0]['version'],'old')
        self.assertEqual(Path(r['skillRoot']).resolve(),SKILL.resolve())
        self.assertFalse(json.loads(self.call(*args,"--expect-version","old",success=False))['ok'])

    def test_coverage(self):
        main = self.folder / "docs/PRODUCT_SPEC.md"
        tasks = self.folder / "openspec/changes/stock-lookup/tasks.md"
        main.parent.mkdir()
        tasks.parent.mkdir(parents=True)
        tasks.write_text("- [ ] 1.1 Build", encoding="utf-8")
        case = SPEC.replace('## P01 查询','## P01 查询\n视觉：L01｜首屏=库存｜动作=查物料｜表达=表格｜容器=单页')
        case = case.replace('原文第 1 条 | 库管查物料 M02 |','原文查物料 | 库管核对数量 | 查物料→A01、A02 |').replace('查 M','查物料 M')
        def verify(doc, success=False, count=1):
            main.write_text(doc,encoding='utf8')
            data=json.loads(self.call("review_spec.py","--project",self.folder,"--visual",
                                      "--requirements",str(count),success=success))
            self.assertEqual(data['ok'], success)
            return str(data)
        verify(case, True)
        verify(case + "\n| A03 | 必选 | 【通用】离线打开 | 控制台错误 0 条 |", True)
        self.assertIn("未关联需求",verify(case + "\n| A03 | 必选 | 离线打开 | 控制台错误 0 条 |"))
        self.assertIn("未提及",verify(case.replace("查物料 M99","查询 M99")))
        self.assertIn("未解释",verify(case.replace("→A01、A02","→A01")))
        self.assertIn("不在第三列",verify(case.replace("→A01","→A03、A01")))
        self.assertIn("可核对",verify(case.replace('16 件','有数据')))
        rows='\n'.join(f'| R{i:02} | P01 | A01 | 原文第{i}条 | 查看 |' for i in range(1,9))
        bad=case.replace(next(x for x in case.splitlines() if x.startswith('| R01')),rows).replace('16 件','有数据')
        self.assertIn('第六列',verify(bad,False,8))

    def test_business_scenarios(self):
        main = self.folder / "docs/PRODUCT_SPEC.md"
        tasks = self.folder / "openspec/changes/lookup-stock/tasks.md"
        main.parent.mkdir()
        tasks.parent.mkdir(parents=True)
        tasks.write_text("- [ ] 1.1 P01 查库存 A01、A02", encoding="utf-8")

        def verify(doc, code=None):
            with self.subTest(code=code, size=len(doc)):
                main.write_text(doc, encoding="utf8")
                data = json.loads(self.call("review_spec.py", "--project", self.folder, "--business",
                                            "--requirements", "1", success=code is None))
                if code:
                    self.assertIn(code, str(data["errors"]))
                else:
                    self.assertEqual(data["scenes"], doc.count("### B"))
                self.assertEqual(main.read_text(encoding="utf8"), doc)

        # Exercise the actual published short example and the conditional scene example.
        template = (SKILL / "references/page-spec.md").read_text("utf8").split("```markdown")[1].split("```")[0]
        verify(template)
        verify(template.replace("D1", "D2"))
        verify(template.replace("D1", "D3"), "BQ01")
        scene = (SKILL / "references/business-scenarios.md").read_text("utf8").split("\n### B01 ")[1].split("\n\n")[0]
        draft = """# PC Demo 页面开发规格 v1
变更编号：lookup-stock

| R01 | P01、P02 | A01、A02 | 部分收货，差额退回采购处理 | 入库核对差额 | 收货→A01、A02 | D3+D4 |

### B01 """ + scene + """
## P01 收货
视觉：L01｜首屏=订单｜动作=收货｜表达=表格｜容器=单页
## P02 待补
视觉：L01｜首屏=待补｜动作=查订单｜表达=表格｜容器=单页
| A01 | 必选 | PO-03 收货 95 件 | 待补 5 件 |
| A02 | 必选 | 复位后 PO-03 收货 100 件 | 待补清单为空 |
"""
        verify(draft)
        partial = draft.replace("｜A01、A02", "｜A01")
        verify(partial, "BQ03")
        mixed = partial.replace("复位后 PO-03 收货 100 件 | 待补清单为空",
                                "【轻量】查 PO-03 收货记录 | 显示第 1 行")
        verify(mixed)
        verify(mixed.replace("【轻量】", "【通用】"))
        extra = draft.replace("交接、数值", "交接、数值、异常、批量、产物").replace("## P01", """异常：重复入账被阻止
恢复：保留原单，刷新后按明细重查
范围：本次选中两行
分项结果：新增一行，重复一行跳过
产物：实收入库明细
查看入口：收货历史
## P01""")
        verify(extra)
        for old, new, code in [
            ("R01｜", "R02｜", "BQ02"), ("｜P01、P02", "｜P03", "BQ03"),
            ("｜A01、A02", "｜A09", "BQ03"), ("反证：", "缺：", "BQ04"),
            ("后态：", "缺：", "BQ05"), ("接收入口：", "缺：", "BQ06"),
            ("恢复：", "缺：", "BQ07"), ("分项结果：", "缺：", "BQ08"),
            ("查看入口：", "缺：", "BQ09"), ("核算：", "缺：", "BQ10"),
            ("### B01", "### B1", "BQ11"), ("样本：PO-03", "样本：PO-0", "BQ12"),
            ("办理、决策", "办理", "BQ01"), ("### B01", "### B01 重复\n### B01", "BQ11")
        ]:
            verify(extra.replace(old, new), code)

    def test_linkage(self):
        main = self.folder / "docs/PRODUCT_SPEC.md"
        tasks = self.folder / "openspec/changes/lookup-stock/tasks.md"
        main.parent.mkdir()
        tasks.parent.mkdir(parents=True)
        tasks.write_text("- [ ] 1.1 P01 查库存 A01、A02", encoding="utf8")

        def review(doc, code=None, total=0):
            with self.subTest(code=code, tail=doc[-90:]):
                main.write_text(doc, encoding="utf8")
                data = json.loads(self.call("review_spec.py", "--project", self.folder, "--linkage",
                                            "--requirements", "1", success=code is None))
                if code:
                    self.assertIn(code, str(data["errors"]))
                else:
                    self.assertEqual(data["linkage"]["links"], total)
                self.assertEqual(main.read_text("utf8"), doc)

        short = (SKILL / "references/page-spec.md").read_text("utf8").split("```markdown")[1].split("```")[0]
        review(short)
        review(short.replace("D1", "D2"))
        example = (SKILL / "references/business-linkage.md").read_text("utf8").split("```markdown")[1].split("```")[0]
        base = """# PC Demo 页面开发规格 v1
变更编号：lookup-stock
| R01 | P01 | A01、A02 | 工单派工与工单处理 | 派工后回查 | 工单→A01、A02 | D3 |

### B01 派工
关联：R01｜P01｜A01
类型：办理
样本：REQ-17
来源：原文派工
对象：申请
触发：设备员确认
动作：派工
结果：创建工单
回查：申请详情
前态：待派工
后态：已派工

### B02 处理
关联：R01｜P01｜A02
类型：办理
样本：WO-07
来源：原文处理
对象：工单
触发：工程师接单
动作：填写处理结果
结果：关闭工单
回查：申请历史
前态：待处理
后态：已处理

## P01 服务台
视觉：L01｜首屏=待办｜动作=办理｜表达=明细｜容器=单页
| A01 | 必选 | REQ-17 派工 | 生成工单 |
| A02 | 必选 | 办理 WO-07 工单 | 申请历史新增处理意见 |
"""
        full = base + example
        review(full, total=1)
        review(full.replace("B01→B02", "B01→B01"), total=1)
        review(base, "LQ04")
        review(base + "联动：无｜原因=两项独立办理")
        review(full + "\n联动：无｜原因=两项独立办理", "LQ04")
        review(full.replace("B01→B02", "B01→B09"), "LQ04")
        review(full.replace("B01→B02", "B02→B01", 1), "LQ04")
        review(full.replace("关联键=", "遗漏="), "LQ03")
        review(full.replace("传递=", "遗漏="), "LQ03")
        review(full.replace("回查=", "遗漏="), "LQ03")
        review(full.replace("在 REQ-17", "在 REQ-170"), "LQ01")
        review(full.split("| A12")[0], "LQ16")
        review(full.replace("A12 | 必选", "A12 | 可选"), "LQ16")
        cycle = full.replace("【连续业务】B01→B02", "【连续业务】B01→B02→B01")
        review(cycle, "LQ04")
        review(cycle + "\n联动：B02→B01｜关联键=原申请号｜传递=回写处理意见｜回查=申请历史", total=2)

    def test_page_goals(self):
        main = self.folder / "docs/PRODUCT_SPEC.md"
        tasks = self.folder / "openspec/changes/lookup-stock/tasks.md"
        main.parent.mkdir()
        tasks.parent.mkdir(parents=True)
        example = (SKILL / "references/page-spec.md").read_text("utf8").split("\x60\x60\x60markdown")[1].split("\x60\x60\x60")[0]

        def check(body, task="P01 验证 A01、A02", problem=None):
            main.write_text(body, encoding="utf8")
            tasks.write_text("- [ ] 1.1 " + task, encoding="utf8")
            result = json.loads(self.call("review_spec.py", "--project", self.folder, "--requirements", "1",
                                          "--linkage", success=not problem))
            if problem:
                self.assertIn(problem, str(result["errors"]))
            return result["pageGoals"]

        goals = check(example)
        self.assertEqual(goals, check(example.replace("视觉：", "视觉：L10+L02｜")))
        self.assertIn("标签 16 件", goals["P01"]["验收"]["A01"]["期望"])
        for field in ("目标", "意图", "重点", "验收"):
            check(example.replace(field + "=", "缺项="), problem=field)
        for task in ("Build", "P010 A01", "P01 A010", "P01\n- [ ] 1.2 P02 A01"):
            check(example, task, "制作任务")
        check(example.replace("验收=A01", "验收=A09"), problem="A09")
        check(example.replace("A01 | 必选", "A01 | 可选"), problem="必选")
        # Exercise two pages with a shared acceptance without prescribing presentation.
        more = example.replace("| P01 |", "| P01、P02 |") + """
## P02 复查
视觉：目标=查找缺货｜意图=区分未命中和缺货｜重点=搜索条件｜验收=A02
"""
        check(more, problem="P02")
        self.assertEqual(len(check(more, "P01 A01\n- [ ] 1.2 P02 A02")), 2)

    def demo_change(self, legacy=False):
        name = "lookup-stock"
        def runner(command, *args, success=True):
            params = [] if command == "init" else [name]
            return self.call("openspec_runner.py", "--project", self.folder, command, *params, *args, success=success)

        runner("init")
        runner("start")
        folder = self.folder / "openspec/changes" / name
        spec = folder / "specs/stock/spec.md"
        spec.parent.mkdir(parents=True)
        spec.write_text("""# Spec Delta
## Purpose
让库管根据物料号精确查库存并核对可用量和计量单位，区分没有匹配记录与可用数量为零的不同情况，在输入有误时可清空条件并重新检索。
## ADDED Requirements
### Requirement: 精确查询
系统 MUST 按物料号查库存。
#### Scenario: 命中
- **WHEN** 查询 M02
- **THEN** 只显示标签 16 件
""", encoding="utf8")
        (folder / "proposal.md").write_text("# Proposal\n## Why\n查询库存\n", encoding="utf8")
        (folder / "design.md").write_text("# Design\n## Context\n按物料号精确查找\n", encoding="utf8")
        docs = self.folder / "docs"
        docs.mkdir(exist_ok=True)
        main = (SKILL / "references/page-spec.md").read_text("utf8").split("\x60\x60\x60markdown")[1].split("\x60\x60\x60")[0]
        if legacy:
            main = SPEC.replace("stock-lookup", name)
        else:
            main, cases = main.split("\n| 验收 |", 1)
            main += "\ndocs/ACCEPTANCE_CHECKLIST.md\n"
            (docs / "ACCEPTANCE_CHECKLIST.md").write_text("# 测试 v1\n| 验收 |" + cases, encoding="utf8")
        (docs / "PRODUCT_SPEC.md").write_text(main, encoding="utf8")
        tasks = folder / "tasks.md"
        tasks.write_text("# Tasks\n- [ ] 1.1 查库存\n- [ ] 1.2 打包\n", encoding="utf8")
        return runner, tasks

    def test_resume_goals(self):
        runner, tasks = self.demo_change()
        args = ("approve", "--version", "v1", "--kind", "test")
        self.assertIn("P01", runner(*args, success=False))
        self.assertFalse((tasks.parent / "bsoft-approval.json").exists())
        split = tasks.read_text("utf8").replace("查库存", "P01 查库存 A01") + "- [ ] 1.3 P01 重置 A02\n"
        tasks.write_text(split, encoding="utf8")
        runner(*args)
        first = json.loads(runner("instructions", "apply"))["tasks"]
        self.assertNotIn("pageGoals", first[1])
        goal = first[0]["pageGoals"]["P01"]
        self.assertEqual(set(goal), {"目标", "意图", "重点", "验收"})
        self.assertEqual(list(goal["验收"]), ["A01"])
        self.assertIn("M02", goal["验收"]["A01"]["步骤"])
        reset = first[2]["pageGoals"]["P01"]
        self.assertEqual(list(reset["验收"]), ["A02"])
        self.assertEqual(reset["意图"], goal["意图"])
        tasks.write_text(tasks.read_text("utf8").replace("[ ]", "[x]", 1), encoding="utf8")
        resumed = json.loads(runner("instructions", "apply"))["tasks"][0]
        self.assertTrue(resumed["done"])
        self.assertEqual(goal, resumed["pageGoals"]["P01"])
        checklist = self.folder / "docs/ACCEPTANCE_CHECKLIST.md"
        checklist.write_text(checklist.read_text("utf8").replace("16 件", "20 件"), encoding="utf8")
        self.assertIn("附件", runner("instructions", "apply", success=False))

    def test_goal_evidence(self):
        self.archive_demo(legacy=False)

    def test_legacy_archive(self):
        self.archive_demo(legacy=True)

    def archive_demo(self, legacy):
        import hashlib
        runner, tasks = self.demo_change(legacy)
        tasks.write_text(tasks.read_text("utf8").replace("查库存", "P01 查库存 A01、A02"), encoding="utf8")
        runner("approve", "--version", "v1", "--kind", "test")
        tasks.write_text(tasks.read_text("utf8").replace("[ ]", "[x]"), encoding="utf8")
        demo = self.folder / "index.html"
        demo.write_text("<h1>M02 标签 16 件</h1>", encoding="utf8")
        report = self.folder / "docs/ACCEPTANCE.md"
        header = ("变更编号：lookup-stock\n规格版本：v1\n必选验收：通过\n成品 SHA-256："
                  + hashlib.sha256(demo.read_bytes()).hexdigest() + "\n")
        report.write_text(header, encoding="utf8")
        if not legacy:
            proof = self.folder / "docs/evidence/result.json"
            proof.parent.mkdir()
            proof.touch()
            row = "| V07 | P01 A01 | M02 标签 16 件 [观察](evidence/result.json) | 通过 |"
            for bad in ("", row, row.replace("P01", "P010"), row.replace("A01", "A09"),
                        row.replace("通过", "待核"), row.replace("result.json", "../PRODUCT_SPEC.md"),
                        row.replace("result.json", "missing.json"), row.replace("M02 标签 16 件 ", "")):
                with self.subTest(row=bad):
                    report.write_text(header + bad, encoding="utf8")
                    self.assertIn("V07", runner("archive", success=False))
                    self.assertTrue(tasks.is_file())
                    self.assertFalse((tasks.parent / "delivery").exists())
            report.write_text(header + row, encoding="utf8")
            proof.write_text('{"P01": "M02 标签 16 件"}', encoding="utf8")
        archived = Path(json.loads(runner("archive"))["archive"]) / "delivery"
        self.assertEqual((archived / "docs/ACCEPTANCE.md").read_bytes(), report.read_bytes())
        if not legacy:
            self.assertEqual((archived / "docs/evidence/result.json").read_bytes(), proof.read_bytes())
        self.assertTrue(json.loads(runner("archive"))["alreadyArchived"])

    def test_theme(self):
        actual = json.loads(self.call("check_environment.py"))
        self.assertTrue(actual["ok"])
        self.assertEqual(Path(actual["themeFile"]).name, "tokens.css")
        other = json.loads(self.call("check_environment.py", "--theme", "generic"))
        self.assertEqual(Path(other["themeFile"]).name, "demo-tokens.css")
        self.call("check_environment.py", "--theme", "unknown", success=False)

    def test_offline_pack(self):
        target = self.folder / "预览 副本.html"
        self.call("pack_html.py", SKILL / "assets/examples/preview.html", target)
        result = target.read_text(encoding="utf-8")
        self.assertIn("window.BsoftPC", result)
        self.assertNotIn('<link rel="stylesheet"', result)
        self.assertNotIn("<script defer src=", result)

    def test_openspec_isolated(self):
        def runner(*args, **kwargs):
            return self.call("openspec_runner.py", "--project", self.folder, *args, **kwargs)

        self.assertTrue(json.loads(runner("init"))["created"])
        config = self.folder / "openspec/config.yaml"
        config.write_bytes(config.read_bytes() + b"\n# existing project\n")
        self.assertFalse(json.loads(runner("init"))["created"])
        self.assertIn("# existing project", config.read_text(encoding="utf-8"))
        runner("start", "stock-lookup")
        runner("instructions", "stock-lookup", "proposal")
        result = runner("instructions", "stock-lookup", "apply", success=False)
        self.assertIn("确认记录", result)

    def test_review(self):
        main = self.folder / "docs/PRODUCT_SPEC.md"
        tasks = self.folder / "openspec/changes/stock-lookup/tasks.md"
        main.parent.mkdir()
        tasks.parent.mkdir(parents=True)
        tasks.write_text("- [ ] 1.1 Build", encoding="utf-8")

        def review(draft=SPEC, count=1, success=False):
            main.write_text(draft, encoding="utf-8")
            result = json.loads(self.call("review_spec.py", "--project", self.folder,
                                          "--requirements", str(count), success=success))
            self.assertEqual(result["ok"], success)
            self.assertEqual(main.read_text(encoding="utf-8"), draft)
            return result

        self.assertEqual(review(success=True)["cases"], 2)
        self.assertIn("R02", str(review(count=2)))
        self.assertIn("P09", str(review(SPEC.replace("| P01 |", "| P09 |"))))
        self.assertIn("A09", str(review(SPEC.replace("A01、A02", "A01、A09"))))
        self.assertIn("重复定义", str(review(SPEC + "\n## P01 查询\n")))
        self.assertIn("预填", str(review(SPEC.replace("16 件 |", "16 件 | 通过 |"))))
        tasks.write_text("- [x] 1.1 Build", encoding="utf-8")
        self.assertIn("勾选", str(review()))
        tasks.write_text("- [ ] 1.1 Build", encoding="utf-8")
        (main.parent / "DATA_DICTIONARY.md").write_text("# 样本 v2", encoding="utf-8")
        self.assertIn("首标题", str(review(SPEC + "\nDATA_DICTIONARY.md")))


if __name__ == "__main__":
    unittest.main(verbosity=2)
