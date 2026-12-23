"""Run the OpenSpec included with the Windows x64 Bsoft PC Demo skill."""

import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
import msvcrt
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile


SKILL = Path(__file__).resolve().parents[1]
# The embedded Python uses an isolated ._pth without the script directory.
sys.path.insert(0, str(SKILL / "scripts"))
from review_spec import page_goals, required_cases, task_refs

VENDOR = SKILL / "vendor"
LOCK = json.loads((VENDOR / "runtime-lock.json").read_text(encoding="utf-8"))
EXE = VENDOR / LOCK["openspec"]["program"]
SPEC = Path("docs/PRODUCT_SPEC.md")
REPORT = Path("docs/ACCEPTANCE.md")
DEMO = Path("index.html")
SPEC_COMPANIONS = (
    Path("docs/DATA_DICTIONARY.md"),
    Path("docs/ACCEPTANCE_CHECKLIST.md"),
    Path("PLAN.md"),
)


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def json_text(value):
    return json.dumps(value, ensure_ascii=False, indent=2) + "\n"


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def local(root, relative):
    path = (root / relative).resolve()
    if not path.is_relative_to(root):
        raise ValueError(f"路径超出所选目录 {relative}")
    return path


def cli(project, *args, as_json=True):
    if not EXE.is_file():
        raise ValueError(f"缺少包内 OpenSpec 程序 {EXE}")
    command = [str(EXE), "--no-color", *args]
    if as_json:
        command.append("--json")
    environment = dict(os.environ, OPENSPEC_TELEMETRY="0", OPENSPEC_NO_UPDATE_CHECK="1")
    result = subprocess.run(
        command, cwd=project, env=environment, stdin=subprocess.DEVNULL,
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    if result.returncode:
        details = "\n".join(text.strip() for text in (result.stderr, result.stdout) if text.strip())
        raise ValueError(f"OpenSpec {args[0]} 返回 {result.returncode}\n{details}")
    return json.loads(result.stdout.lstrip("\ufeff")) if as_json else result.stdout.strip()


@contextmanager
def mutation_lock(project):
    key = hashlib.sha256(os.path.normcase(str(project)).encode()).hexdigest()
    directory = Path(tempfile.gettempdir()) / "bsoft-pc-demo-locks"
    directory.mkdir(exist_ok=True)
    with (directory / (key + ".lock")).open("a+b") as stream:
        if not stream.tell():
            stream.write(b"0")
            stream.flush()
        stream.seek(0)
        try:
            msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError as exc:
            raise ValueError("本项目已有一项 Bsoft 写操作，请稍后重试。") from exc
        try:
            yield
        finally:
            stream.seek(0)
            msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)


def check_root(project):
    if not local(project, "openspec").is_dir():
        raise ValueError("请先初始化这个 Demo 项目。")
    context = cli(project, "context")
    actual = (context.get("root") or {}).get("path")
    if not actual or Path(actual).resolve() != project:
        raise ValueError(f"OpenSpec 解析到 {actual!r}，请核对所选的本地 Demo 项目。")


def initialize(project):
    target = local(project, "openspec")
    created = not target.exists()
    if created:
        with tempfile.TemporaryDirectory(dir=project, prefix=".bsoft-init-") as directory:
            stage = Path(directory)
            cli(stage, "init", "--tools", "none", "--no-animation", as_json=False)
            source = stage / "openspec"
            shutil.copyfile(SKILL / "assets/openspec/config.yaml", source / "config.yaml")
            source.rename(target)
    check_root(project)
    return {"project": str(project), "created": created, "skill": "bsoft-pc-demo"}


def change_slug(value):
    if not re.fullmatch(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*", value):
        raise argparse.ArgumentTypeError("变更编号以小写字母开头，使用小写英文、数字和单连字符。")
    return value


def change_folder(project, name):
    return local(project, Path("openspec/changes") / name)


def validate(project, name):
    return cli(project, "validate", name, "--type", "change", "--strict")


def field(text, label):
    matches = re.findall(r"^" + re.escape(label) + r"[：:][ \t]*(.+?)[ \t]*$", text, re.M)
    if len(matches) != 1:
        raise ValueError(f"请填写唯一的“{label}”字段。")
    return matches[0]


def spec_fingerprint(project, name):
    path = local(project, SPEC)
    contents = path.read_bytes()
    text = contents.decode("utf-8-sig").replace("\r\n", "\n")
    title = re.search(r"(?m)^#\s+PC Demo 页面开发规格[ \t]+(v\d+(?:\.\d+)*)[ \t]*$", text)
    if not title:
        raise ValueError("请采用页面规格模板的标题格式，例如 # PC Demo 页面开发规格 v1。")
    if field(text, "变更编号") != name:
        raise ValueError("页面规格的变更编号与当前变更不符。")
    return title[1], hashlib.sha256(contents).hexdigest()


def companion_digests(project):
    return {path.as_posix(): sha256(local(project, path))
            for path in SPEC_COMPANIONS if local(project, path).is_file()}


def approval(project, name):
    receipt = local(change_folder(project, name), "bsoft-approval.json")
    if not receipt.is_file():
        raise ValueError("缺少本版页面规格的确认记录，请先展示完整规格并取得确认。")
    recorded = read_json(receipt)
    version, digest = spec_fingerprint(project, name)
    if (recorded.get("change"), recorded.get("version"), recorded.get("specSha256")) != (name, version, digest):
        raise ValueError("页面规格已变更，请展示当前完整版本并确认。")
    if "companionSha256" in recorded and recorded["companionSha256"] != companion_digests(project):
        raise ValueError("已确认的规格附件发生变化，请核对数据字典、验收清单和实施计划后再确认。")
    return recorded


def project_goals(project, name):
    """Only read project data. Never import code from the demo."""
    checklist = local(project, "docs/ACCEPTANCE_CHECKLIST.md")
    tasks = local(project, Path("openspec/changes") / name / "tasks.md")
    errors = []
    spec = local(project, SPEC).read_text("utf-8-sig")
    cases = required_cases(spec, checklist.read_text("utf-8-sig") if checklist.is_file() else "")
    goals = page_goals(
        spec, cases,
        re.findall(r"(?m)^[ \t]*-[ \t]+\[[ xX]\][ \t]+(.+)$", tasks.read_text("utf-8-sig")), errors)
    if errors:
        raise ValueError("\n".join(errors))
    return goals, cases


def approve(project, name, version, kind):
    status = cli(project, "status", "--change", name)
    if not status.get("isPlanningComplete"):
        raise ValueError("请先完成本次规划材料，再记录规格确认。")
    validate(project, name)
    actual, digest = spec_fingerprint(project, name)
    if version != actual:
        raise ValueError(f"请求确认 {version}，当前页面规格为 {actual}。")
    receipt = local(change_folder(project, name), "bsoft-approval.json")
    if receipt.exists():
        previous = read_json(receipt)
        if (previous.get("specSha256") == digest and previous.get("kind") == kind
                and previous.get("companionSha256") == companion_digests(project)):
            return approval(project, name)
    project_goals(project, name)
    data = {
        "change": name, "version": version, "specSha256": digest, "kind": kind,
        "companionSha256": companion_digests(project),
        "confirmedAt": datetime.now(timezone.utc).isoformat(), "document": SPEC.as_posix(),
    }
    # Publish a complete receipt even if a write is interrupted.
    with tempfile.TemporaryDirectory(dir=receipt.parent, prefix=".bsoft-approval-") as directory:
        pending = Path(directory) / receipt.name
        pending.write_text(json_text(data), encoding="utf-8")
        pending.replace(receipt)
    return data


def check_goal_evidence(project, report, goals):
    """Check traceability only. Reviewers judge the observed business result."""
    if not goals:
        return
    root = local(project, "docs/evidence")
    link = re.compile(r"\[[^\]]+\]\((evidence/[^)]+)\)")
    seen = set()
    for line in report.splitlines():
        cells = [s.strip() for s in line.strip().strip("|").split("|")]
        if len(cells) != 4 or cells[0] != "V07":
            continue
        _, refs, observed, result = cells
        ids = task_refs(refs)
        pages = {i for i in ids if i.startswith("P")}
        for page in pages & goals.keys():
            aids = ids - pages
            if pages != {page} or not aids or not aids <= goals[page]["验收"].keys():
                raise ValueError(f"V07 {page} 请单列该页及其关联的必选 A。")
            if page in seen or result != "通过":
                raise ValueError(f"V07 {page} 需唯一且已通过的本版复核结果。")
            links = link.findall(observed)
            note = link.sub("", observed).strip()
            if not links or note in {"", "-", "通过", "正常", "待核", "待测", "符合预期"}:
                raise ValueError(f"V07 {page} 请填写实际观察并链接本版 evidence/ 文件。")
            for href in links:
                proof = (project / "docs" / href.split("#", 1)[0]).resolve()
                if not proof.is_relative_to(root) or not proof.is_file() or not proof.stat().st_size:
                    raise ValueError(f"V07 {page} 证据不存在、为空或越界 {href}")
            seen.add(page)
    missing = goals.keys() - seen
    if missing:
        raise ValueError("V07 缺少页面目标复核与实测证据 " + "、".join(sorted(missing)))


def delivery_files(project, name, confirmed):
    text = local(project, REPORT).read_text(encoding="utf-8-sig")
    expected = {
        "变更编号": name, "规格版本": confirmed["version"], "必选验收": "通过",
        "成品 SHA-256": sha256(local(project, DEMO)),
    }
    for label, value in expected.items():
        found = field(text, label)
        if (found.lower() if label == "成品 SHA-256" else found) != value:
            raise ValueError(f"验收记录的“{label}”与本次归档不符。")
    goals, _ = project_goals(project, name)
    check_goal_evidence(project, text, goals)
    paths = [SPEC, REPORT, DEMO]
    paths.extend(path for path in SPEC_COMPANIONS if local(project, path).is_file())
    evidence = local(project, "docs/evidence")
    if evidence.is_dir():
        paths.extend(path.relative_to(project) for path in sorted(evidence.rglob("*")) if path.is_file())
    return {rel.as_posix(): local(project, rel) for rel in paths}


def verify_snapshot(folder, hashes):
    return all(local(folder, key).is_file() and sha256(local(folder, key)) == value
               for key, value in hashes.items())


def freeze(project, folder, name, confirmed):
    files = delivery_files(project, name, confirmed)
    hashes = {key: sha256(path) for key, path in files.items()}
    if hashes[SPEC.as_posix()] != confirmed["specSha256"]:
        raise ValueError("生成快照时页面规格与确认记录不一致。")
    manifest = {
        "change": name, "specVersion": confirmed["version"], "approval": confirmed,
        "skillVersion": LOCK["skillVersion"], "openSpecVersion": LOCK["openspec"]["version"],
        "files": hashes,
    }
    target = local(folder, "delivery")
    if target.exists():
        if read_json(local(target, "manifest.json")) == manifest and verify_snapshot(target, hashes):
            return
        raise ValueError("已有交付快照与当前内容不符，请核对快照和验收记录。")
    with tempfile.TemporaryDirectory(dir=folder, prefix=".bsoft-delivery-") as directory:
        stage = Path(directory) / "delivery"
        stage.mkdir()
        for key, source in files.items():
            destination = stage / key
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, destination)
        if not verify_snapshot(stage, hashes):
            raise ValueError("复制过程中交付材料发生变动，请重新核对验收记录。")
        (stage / "manifest.json").write_text(json_text(manifest), encoding="utf-8")
        stage.rename(target)


def archived_folder(project, name):
    root = local(project, "openspec/changes/archive")
    if not root.is_dir():
        return None
    pattern = re.compile(r"\d{4}-\d\d-\d\d-" + re.escape(name))
    return next((local(root, path.name) for path in sorted(root.iterdir(), reverse=True)
                 if path.is_dir() and pattern.fullmatch(path.name)), None)


def archive(project, name):
    folder = change_folder(project, name)
    if not folder.exists():
        archived = archived_folder(project, name)
        if archived:
            snapshot = local(archived, "delivery")
            manifest = read_json(local(snapshot, "manifest.json"))
            if manifest.get("change") == name and verify_snapshot(snapshot, manifest["files"]):
                return {"alreadyArchived": True, "archive": str(archived)}
        raise ValueError(f"找不到有效的活动或归档变更 {name}。")
    confirmed = approval(project, name)
    plan = cli(project, "instructions", "apply", "--change", name)
    progress = plan.get("progress", {})
    if plan.get("state") != "all_done" or not progress.get("total") or progress.get("remaining") != 0:
        raise ValueError(f"仍有待完成的实施或验收任务 {progress}")
    guidance = cli(project, "instructions", "archive", "--change", name)
    if guidance.get("lifecycleError"):
        raise ValueError(f"项目归档配置需要处理 {guidance['lifecycleError']}")
    validate(project, name)
    freeze(project, folder, name, confirmed)
    result = cli(project, "archive", name, "--yes")
    destination = archived_folder(project, name)
    if not destination or not local(destination, "delivery/manifest.json").is_file():
        raise ValueError(f"请核对 OpenSpec 归档结果 {result}")
    return {"alreadyArchived": False, "archive": str(destination), "openSpec": result}


def execute(project, args):
    operation = args.command
    if operation == "init":
        return initialize(project)
    check_root(project)
    if operation == "list":
        return cli(project, "list", *(["--specs"] if args.specs else []))
    if operation == "create-instructions":
        return cli(project, "instructions", "create")
    name = args.name
    if operation == "start":
        if not change_folder(project, name).exists():
            if archived_folder(project, name):
                raise ValueError(f"变更 {name} 已归档，请用新编号发起后续调整。")
            cli(project, "new", "change", name, as_json=False)
        return cli(project, "status", "--change", name)
    if operation == "status":
        return cli(project, "status", "--change", name)
    if operation == "approve":
        return approve(project, name, args.version, args.kind)
    if operation == "instructions":
        if args.artifact != "apply":
            return cli(project, "instructions", args.artifact, "--change", name)
        approval(project, name)
        goals, cases = project_goals(project, name)
        plan = cli(project, "instructions", "apply", "--change", name)
        for task in plan.get("tasks", []):
            ids = task_refs(task["description"])
            linked = {p: goal for p, goal in goals.items() if p in ids}
            if linked:
                # A page can span several tasks. Expand only the current task's checks.
                checks = {a: cases[a] for a in sorted(ids) if cases.get(a)}
                if len(linked) == 1 and checks:
                    page, goal = next(iter(linked.items()))
                    linked[page] = {**goal, "验收": checks}
                task["pageGoals"] = linked
        return plan
    if operation == "validate":
        return validate(project, name)
    return archive(project, name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, help="本次演示项目目录")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("info")
    sub.add_parser("init")
    sub.add_parser("create-instructions")
    sub.add_parser("list").add_argument("--specs", action="store_true")
    for operation in ("start", "status", "instructions", "approve", "validate", "archive"):
        command = sub.add_parser(operation)
        command.add_argument("name", type=change_slug)
        if operation == "instructions":
            command.add_argument("artifact", help="如 proposal、specs、design、tasks、apply、archive")
        if operation == "approve":
            command.add_argument("--version", required=True)
            command.add_argument("--kind", choices=("consultant", "test"), default="consultant")
    args = parser.parse_args()
    if args.command == "info":
        return {
            "skill": "bsoft-pc-demo", "skillVersion": LOCK["skillVersion"],
            "executable": str(EXE), "openSpecVersion": cli(SKILL, "--version", as_json=False),
            "interpreter": sys.executable, "pythonVersion": sys.version.split()[0],
        }
    if args.project is None:
        parser.error("请使用 --project 指定实际 Demo 项目。")
    project = args.project.resolve()
    if project.is_relative_to(SKILL):
        raise ValueError("请选择 Skill 安装目录以外的 Demo 项目。")
    if args.command == "init":
        project.mkdir(parents=True, exist_ok=True)
    if args.command in ("init", "start", "approve", "archive"):
        with mutation_lock(project):
            return execute(project, args)
    return execute(project, args)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    try:
        print(json_text(main()), end="")
    except (OSError, ValueError, KeyError) as error:
        print(str(error), file=sys.stderr)
        sys.exit(1)
