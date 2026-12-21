"""Check a new planning draft's trace matrix. Never approves work or edits the project."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys

VERSION = r"v\d+(?:\.\d+)*"
ID = r"[RPA]\d{2,}"
TICK = re.compile(r"(?m)^\s*[-*+]\s+\[[xX✓√]\]")


def check_coverage(rows, cases, errors):
    """Verify declared capability links, not the meaning of the original request."""
    linked, seen = set(), {}
    capabilities = 0
    for rid, row in rows.items():
        if len(row) < 6:
            errors.append(f"{rid} 缺少第六列，列出原文短语→验收编号")
            continue
        allowed = set(re.findall(r"A\d{2,}", row[2]))
        mapped = set()
        for item in re.split("[；;]", row[5].strip("；; ")):
            phrase, _, ids = item.partition("→")
            phrase = phrase.strip()
            if (len(phrase) < 2 or phrase not in row[3]
                    or phrase in {"支持", "具备", "实现", "能够", "可以", "功能", "要求", "原文"}
                    or not re.fullmatch(r"A\d{2,}(?:[、,， ]+A\d{2,})*", ids.strip())):
                errors.append(f"{rid} 请按原文中的具体短语→A01、A02 填写 {item}")
                continue
            capabilities += 1
            anchors = set(re.findall(r"A\d{2,}", ids))
            if not anchors <= allowed:
                errors.append(f"{rid} {phrase} 的验收不在第三列")
            for aid in sorted(anchors):
                if aid in cases and not any(phrase in col for col in cases[aid]):
                    errors.append(f"{rid} {aid} 步骤或期望未提及 {phrase}")
            mapped.update(anchors)
        if allowed - mapped:
            errors.append(f"{rid} 未解释验收 {sorted(allowed - mapped)} 对应的能力")
        linked.update(allowed)
    for aid, (action, expected) in cases.items():
        if aid not in linked and not action.startswith("【通用】"):
            errors.append(f"{aid} 未关联需求")
        if re.fullmatch(r"(?:正常|成功|通过|正确|完成|有数据|展示数据|符合预期|显示正常|操作成功|查询成功|正常显示|功能正常)[。.!！]?", expected):
            errors.append(f"{aid} 请写明实际可核对的对象、数值或状态变化")
        signature = re.sub(r"\s+", "", action+"｜"+expected)
        if signature in seen:
            errors.append(f"{aid} 和 {seen[signature]} 操作与期望相同，请共用编号或补足差异")
        seen[signature] = aid
    return capabilities


def check(project, count, visual=False):
    errors = []
    main = project / "docs/PRODUCT_SPEC.md"
    spec = main.read_text(encoding="utf-8-sig")
    versions = re.findall(r"^# PC Demo 页面开发规格 (" + VERSION + r")[ \t]*$", spec, re.M)
    changes = re.findall(r"^变更编号[：:]\s*([a-z][a-z0-9]*(?:-[a-z0-9]+)*)[ \t]*$", spec, re.M)
    if len(versions) != 1 or len(changes) != 1:
        raise ValueError("请核对主稿标题版本及唯一变更编号")
    version, change = versions[0], changes[0]
    files = {main: spec}
    for name in ("docs/ACCEPTANCE_CHECKLIST.md", "docs/DATA_DICTIONARY.md", "PLAN.md"):
        path = project / name
        if path.is_file():
            body = path.read_text(encoding="utf-8-sig")
            heading = re.search(r"^# (.+)$", body, re.M)
            if not heading or not re.search(r"(?<![\w.])" + re.escape(version) + r"(?![\d.])", heading[1]):
                errors.append(f"{name} 首标题应含版本 {version}")
            if path.name not in spec:
                errors.append(f"主稿未引用 {name}")
            files[path] = body

    requirements, cases = {}, []
    source_rows, examples = {}, {}
    pages = re.findall(r"^#{2,6}\s+(P\d{2,})(?!\d)", spec, re.M)
    if visual:
        for section in re.split(r"(?m)(?=^#{2,6}\s+P\d{2,})", spec)[1:]:
            page = re.match(r"^#{2,6}\s+(P\d+)", section)[1]
            lines = re.findall(r"(?m)^视觉[：:](.*)$", section)
            if len(lines) != 1 or not re.fullmatch(
                r"L(?:0[1-9]|10)(?:\+L(?:0[1-9]|10))*" +
                "".join("｜" + k + r"=[^｜\n]*[^\s｜]" for k in ("首屏","动作","表达","容器")), lines[0].strip()
            ):
                errors.append(f"{page} 请按视觉设计模板明确布局、首屏、动作、表达、容器")
    for path, body in files.items():
        if TICK.search(body):
            errors.append(f"{path.name} 规划阶段出现已勾选项")
        for line in body.splitlines():
            if not line.lstrip().startswith("|"):
                continue
            cols = [c.strip().strip("*`").strip() for c in line.strip().strip("|").split("|")]
            key = cols[0]
            if re.fullmatch(r"R\d{2,}", key) and path == main:
                if key in requirements:
                    errors.append(f"重复需求 {key}")
                if len(cols) < 5 or not all(cols[:5]):
                    errors.append(f"{key} 需填写页面、验收、来源和行为")
                requirements[key] = cols[1:3]
                source_rows[key] = cols
            if re.fullmatch(r"A\d{2,}", key):
                cases.append(key)
                if len(cols) >= 4:
                    examples[key] = (cols[2], cols[3])
                if len(cols) < 4 or not all(cols[:4]):
                    errors.append(f"{key} 缺少级别、步骤或期望")
                if any(re.fullmatch(r"(?:已)?(?:通过|完成|合格)|pass(?:ed)?|[✅✓√]", c, re.I) for c in cols):
                    errors.append(f"{key} 未制作前不得预填实测结论")

    capabilities = check_coverage(source_rows, examples, errors) if visual else None

    def names(items):
        return "、".join(sorted(items))

    expected = {f"R{n:02}" for n in range(1, count + 1)}
    if expected != requirements.keys():
        errors.append(f"需求编号不符，缺少 {names(expected - requirements.keys()) or '无'}，多出 {names(requirements.keys() - expected) or '无'}")
    for key, n in Counter(pages + cases).items():
        if n > 1:
            errors.append(f"重复定义 {key}")
    linked = set()
    for key, cols in requirements.items():
        for val, kind, valid in zip(cols, "PA", (pages, cases)):
            ids = re.findall(ID, val)
            if not ids or not re.fullmatch(kind + r"\d{2,}(?:[、 ,，]+" + kind + r"\d{2,})*", val):
                errors.append(f"{key} 的 {kind} 列须逐个列出编号")
            if set(ids) - set(valid):
                errors.append(f"{key} 引用了未定义的 {names(set(ids) - set(valid))}")
            linked.update(ids)
    if set(pages) - linked:
        errors.append("页面未关联任何需求 " + names(set(pages) - linked))
    tasks = project / "openspec/changes" / change / "tasks.md"
    task_text = tasks.read_text(encoding="utf-8-sig")
    pending = len(re.findall(r"(?m)^\s*-\s+\[ \]", task_text))
    if TICK.search(task_text) or not pending:
        errors.append("规划阶段实施任务应为未勾选的待办")
    return {"ok": not errors, "version": version, "change": change, "requirements": len(requirements),
            "capabilityLinks": capabilities, "pages": len(pages), "cases": len(cases), "pendingTasks": pending, "errors": errors}


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", required=True, type=Path)
    parser.add_argument("--requirements", required=True, type=int)
    parser.add_argument("--visual", action="store_true")
    args = parser.parse_args()
    try:
        if args.requirements < 1:
            raise ValueError("请输入原始需求数量")
        result = check(args.project.resolve(), args.requirements, args.visual)
    except (OSError, ValueError) as exc:
        result = {"ok": False, "errors": [str(exc)]}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    sys.exit(0 if result["ok"] else 1)
