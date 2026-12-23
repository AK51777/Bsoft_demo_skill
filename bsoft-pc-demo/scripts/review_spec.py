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


def check_coverage(rows, cases, errors, linkage=False):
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
        if aid not in linked and not action.startswith("【通用】") and not (linkage and action.startswith("【连续业务】")):
            errors.append(f"{aid} 未关联需求")
        if re.fullmatch(r"(?:正常|成功|通过|正确|完成|有数据|展示数据|符合预期|显示正常|操作成功|查询成功|正常显示|功能正常)[。.!！]?", expected):
            errors.append(f"{aid} 请写明实际可核对的对象、数值或状态变化")
        signature = re.sub(r"\s+", "", action+"｜"+expected)
        if signature in seen:
            errors.append(f"{aid} 和 {seen[signature]} 操作与期望相同，请共用编号或补足差异")
        seen[signature] = aid
    return capabilities


SCENE_FIELDS = {
    "办理": ("BQ05", "前态 后态"), "决策": ("BQ04", "依据 判定 反证"),
    "交接": ("BQ06", "接手 接收入口"), "异常": ("BQ07", "异常 恢复"),
    "批量": ("BQ08", "范围 分项结果"), "产物": ("BQ09", "产物 查看入口"),
    "数值": ("BQ10", "数值变化 核算"),
}


def check_business(spec, rows, cases, errors):
    """Check declared links and observable witnesses. Domain reasoning stays with the reviewer."""
    needs, seen, uncovered = {}, set(), {}
    for rid, row in rows.items():
        level = row[6] if len(row) > 6 else ""
        if level not in {"D1", "D2", "D3", "D4", "D3+D4"}:
            errors.append(f"BQ01 {rid} 第七列须声明 D1、D2、D3、D4 或 D3+D4")
        needs[rid] = {kind for depth, kind in (("D3", "办理"), ("D4", "决策")) if depth in level}
        # Reuse the R-to-A matrix to catch a dropped branch of a multi-scene requirement.
        if needs[rid]:
            uncovered[rid] = {aid for aid in re.findall(r"A\d{2,}", row[2])
                              if aid in cases and not cases[aid][0].startswith(("【通用】", "【轻量】"))}

    for section in re.split(r"(?m)(?=^#{1,6}[ \t]+)", spec):
        if not re.match(r"^#+[ \t]+B\d", section):
            continue
        title = re.fullmatch(r"###[ \t]+(B\d{2,})[ \t]+\S.*", section.splitlines()[0])
        if not title or title[1] in seen:
            errors.append(f"BQ11 场景编号重复或标题格式错误 {section.splitlines()[0]}")
            continue
        bid = title[1]
        seen.add(bid)
        fields = {}
        for key, val in re.findall(r"(?m)^([\u4e00-\u9fff]+)[：:](.*)$", section):
            if key in fields:
                errors.append(f"BQ11 {bid} 重复字段 {key}")
            fields[key] = val.strip()
        def require(code, keys):
            missing = [k for k in keys.split() if fields.get(k, "") in {"", "-", "无", "待定", "待补", "同上", "略"}]
            if missing:
                errors.append(f"{code} {bid} 请补充 {'、'.join(missing)}")

        require("BQ01", "来源 对象 触发 动作 结果 回查")
        require("BQ12", "样本")
        kinds = set(re.split(r"[、,， ]+", fields.get("类型", "")))
        if not kinds <= SCENE_FIELDS.keys():
            errors.append(f"BQ11 {bid} 请核对类型")
        for kind in sorted(kinds & SCENE_FIELDS.keys()):
            require(*SCENE_FIELDS[kind])
        for a, b, code in (("前态", "后态", "BQ05"), ("判定", "反证", "BQ04")):
            if fields.get(a) and fields[a] == fields.get(b):
                errors.append(f"{code} {bid} {a}与{b}相同")
        groups = fields.get("关联", "").split("｜")
        if len(groups) != 3 or any(not re.fullmatch(k+r"\d{2,}(?:[、,， ]+"+k+r"\d{2,})*", g.strip())
                                   for k, g in zip("RPA", groups)):
            errors.append(f"BQ11 {bid} 应写 关联：R01｜P01｜A01")
            continue
        rs, ps, aids = [set(re.findall(ID, g)) for g in groups]
        if rs - rows.keys():
            errors.append(f"BQ02 {bid} 未定义需求 {sorted(rs - rows.keys())}")
        valid = rs & rows.keys()
        for i, refs in enumerate((ps, aids), 1):
            allowed = {rid: set(re.findall(ID, rows[rid][i])) for rid in valid if len(rows[rid]) > i}
            if refs - set().union(*allowed.values()) or any(not refs & ids for ids in allowed.values()):
                errors.append(f"BQ03 {bid} 页面或验收与所列需求不匹配 {sorted(refs)}")
        for rid in valid:
            needs[rid] -= kinds
            if rid in uncovered:
                uncovered[rid] -= aids
        sample = fields.get("样本", "")
        if sample and not any(re.search(r"(?<![A-Za-z0-9_-])"+re.escape(sample)+r"(?![A-Za-z0-9_-])", col)
                              for aid in aids for col in cases.get(aid, ())):
            errors.append(f"BQ12 {bid} 关联验收中缺少样本 {sample}")
    for rid, missing in needs.items():
        if missing:
            errors.append(f"BQ01 {rid} 缺少关键场景 {'、'.join(sorted(missing))}")
    for rid, orphaned in uncovered.items():
        if orphaned:
            errors.append(f"BQ03 {rid} 存在没有关联 B 场景的业务验收 {'、'.join(sorted(orphaned))}")
    return len(seen)


def check_linkage(spec, cases, errors):
    """Cross-check declared handoffs against the consecutive hops of acceptance paths."""
    samples = {}
    for block in re.split(r"(?m)(?=^#{1,6}[ \t]+)", spec):
        title = re.match(r"^###\s+(B\d{2,})\s", block)
        if title:
            sample = re.search(r"(?m)^样本[：:](.*)$", block)
            samples[title[1]] = sample[1].strip() if sample else ""
    links, tested, paths, waived = set(), set(), 0, 0
    for line in re.findall(r"(?m)^联动[：:](.*)$", spec):
        if re.fullmatch(r"无｜原因=\s*\S.*", line.strip()):
            waived += 1
            continue
        match = re.fullmatch(r"(B\d{2,})\s*→\s*(B\d{2,})｜关联键=([^｜]+)｜传递=([^｜]+)｜回查=([^｜]+)", line.strip())
        if not match or any(x.strip() in {"", "无", "待定", "略", "同上", "-"} for x in match.groups()[2:]):
            errors.append("LQ03 请按 联动：B01→B02｜关联键=…｜传递=…｜回查=… 说明真实依赖")
            continue
        edge = match[1], match[2]
        if set(edge) - samples.keys():
            errors.append("LQ04 联动引用未定义场景 " + "→".join(edge))
        links.add(edge)
    if samples and not links and not waived:
        errors.append("LQ04 请声明业务联动，独立场景说明无联动的原因")
    for aid, (action, expected) in cases.items():
        if not action.startswith("【连续业务】"):
            continue
        paths += 1
        match = re.fullmatch(r"【连续业务】\s*(B\d{2,}(?:\s*→\s*B\d{2,})+)\s+(\S.*)", action)
        if not match:
            errors.append(f"LQ16 {aid} 请在连续业务路径后空一格，填写起始样本和办理步骤")
            continue
        route = re.findall(r"B\d{2,}", match[1])
        sample = samples.get(route[0])
        if not sample or not re.search(r"(?<![A-Za-z0-9_-])"+re.escape(sample)+r"(?![A-Za-z0-9_-])", match[2]):
            errors.append(f"LQ01 {aid} 步骤缺少起始场景 {route[0]} 的样本 {sample}")
        for edge in zip(route, route[1:]):
            if edge not in links:
                errors.append(f"LQ04 {aid} 缺少联动 " + "→".join(edge))
            tested.add(edge)
    if waived > 1 or (waived and (links or paths)):
        errors.append("LQ04 无联动声明重复或与实际路径冲突")
    for edge in sorted(links - tested):
        errors.append("LQ16 缺少连续业务验收 " + "→".join(edge))
    return {"links": len(links), "paths": paths}


def table_rows(body):
    for line in body.splitlines():
        if line.lstrip().startswith("|"):
            yield [c.strip().strip("*`").strip() for c in line.strip().strip("|").split("|")]


def task_refs(line):
    """An ID must be a whole token, including when surrounded by Chinese text."""
    return set(re.findall(r"(?<![A-Za-z0-9_])[PA]\d{2,}(?![A-Za-z0-9_])", line))


def required_cases(spec, checklist):
    cases = {}
    for cells in table_rows(spec + "\n" + checklist):
        if len(cells) >= 4 and re.fullmatch(r"A\d{2,}", cells[0]):
            aid, level, action, expected = cells[:4]
            if aid in cases or level != "必选" or not action or not expected:
                cases[aid] = None
            else:
                cases[aid] = {"步骤": action, "期望": expected}

    return cases


def page_goals(spec, cases, tasks, errors, *, visual=False):
    """Read confirmed intent once per page. Keep legacy drafts on their original path."""
    current = re.search(r"(?m)^视觉[：:](?:[^｜\n]*｜)*[ \t]*(?:目标|意图|重点|验收)[ \t]*=", spec)
    if not current and not visual:
        return {}
    goals = {}
    refs = [task_refs(line) for line in tasks]
    for section in re.split(r"(?m)(?=^#{2,6}[ \t]+P\d{2,})", spec)[1:]:
        page = re.match(r"^#+[ \t]+(P\d+)", section)[1]
        rows = re.findall(r"(?m)^视觉[：:](.*)$", section)
        row = rows[0].strip() if len(rows) == 1 else ""
        if not current and re.fullmatch(
            r"L(?:0[1-9]|10)(?:\+L(?:0[1-9]|10))*" +
            "".join("｜" + k + r"=[^｜\n]*[^\s｜]" for k in ("首屏", "动作", "表达", "容器")), row
        ):
            continue
        parts = row.split("｜")
        if re.fullmatch(r"L\d+(?:\+L\d+)*", parts[0]):
            parts.pop(0)  # Optional reference, never used in acceptance.
        fields = {k.strip(): v.strip() for k, _, v in (s.partition("=") for s in parts)}
        missing = [k for k in ("目标", "意图", "重点", "验收")
                   if fields.get(k, "") in {"", "待定", "待补", "无", "略", "-", "同上"}]
        if missing or len(parts) != 4:
            errors.append(f"{page} 请按视觉模板补齐或核对 {'、'.join(missing) or '目标、意图、重点、验收'}")
            continue
        aids = re.split("[、,， ]+", fields["验收"])
        if any(not cases.get(a) for a in aids):
            errors.append(f"{page} 验收须引用已定义且有步骤和期望的必选 A，收到 {fields['验收']}")
            continue
        if not any(page in ids and ids.intersection(aids) for ids in refs):
            errors.append(f"{page} 制作任务须在同一项关联该页和对应必选验收 {fields['验收']}")
        fields["验收"] = {a: cases[a] for a in aids}
        goals[page] = fields
    if current and not goals and not errors:
        errors.append("视觉目标必须写在对应的 P 页面内")
    return goals


def check(project, count, visual=False, business=False, linkage=False):
    business = business or linkage
    visual = visual or business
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
    for path, body in files.items():
        if TICK.search(body):
            errors.append(f"{path.name} 规划阶段出现已勾选项")
        for cols in table_rows(body):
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
                if linkage and len(cols) >= 3 and cols[2].startswith("【连续业务】") and cols[1] != "必选":
                    errors.append(f"LQ16 {key} 连续业务须为必选")
                if len(cols) >= 4:
                    examples[key] = (cols[2], cols[3])
                if len(cols) < 4 or not all(cols[:4]):
                    errors.append(f"{key} 缺少级别、步骤或期望")
                if any(re.fullmatch(r"(?:已)?(?:通过|完成|合格)|pass(?:ed)?|[✅✓√]", c, re.I) for c in cols):
                    errors.append(f"{key} 未制作前不得预填实测结论")

    capabilities = check_coverage(source_rows, examples, errors, linkage) if visual else None

    scenes = check_business(spec, source_rows, examples, errors) if business else None

    linked_cases = check_linkage(spec, examples, errors) if linkage else None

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
    pending_tasks = re.findall(r"(?m)^[ \t]*-[ \t]+\[ \][ \t]+(.+)$", task_text)
    pending = len(pending_tasks)
    required = required_cases(spec, files.get(project / "docs/ACCEPTANCE_CHECKLIST.md", ""))
    goals = page_goals(spec, required, pending_tasks, errors, visual=visual)
    if TICK.search(task_text) or not pending:
        errors.append("规划阶段实施任务应为未勾选的待办")
    return {"ok": not errors, "pageGoals": goals, "scope": "规格结构和任务引用，设计效果待实测",
            "version": version, "change": change, "requirements": len(requirements),
            "capabilityLinks": capabilities, "scenes": scenes, "linkage": linked_cases, "pages": len(pages), "cases": len(cases), "pendingTasks": pending, "errors": errors}


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", required=True, type=Path)
    parser.add_argument("--requirements", required=True, type=int)
    parser.add_argument("--visual", action="store_true")
    parser.add_argument("--business", action="store_true", help="Check D/B scene links and visual draft")
    parser.add_argument("--linkage", action="store_true", help="Check handoffs, business and visual draft")
    args = parser.parse_args()
    try:
        if args.requirements < 1:
            raise ValueError("请输入原始需求数量")
        result = check(args.project.resolve(), args.requirements, args.visual, args.business, args.linkage)
    except (OSError, ValueError) as exc:
        result = {"ok": False, "errors": [str(exc)]}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    sys.exit(0 if result["ok"] else 1)
