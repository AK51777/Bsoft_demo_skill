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
            self.assertEqual(json.loads(status)["ok"], expected)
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
