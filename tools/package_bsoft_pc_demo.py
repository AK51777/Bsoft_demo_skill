"""Build a public or internal Windows x64 Bsoft skill ZIP from approved package assets."""

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


REPO = Path(__file__).resolve().parents[1]
SKILL = REPO / "bsoft-pc-demo"
FILES = (
    "assets/pc/business-components.css",
    "assets/pc/business-components.js",
    "assets/examples/layout-gallery.html",
    "references/visual-design.md",
    "references/page-layouts.md",
    "references/business-visualization.md",
    "references/task-containers.md",
    "references/visual-review.md",
    "scripts/review_visual.py",
    "SKILL.md",
    "agents/openai.yaml",
    "scripts/openspec_runner.py",
    "scripts/pack_html.py",
    "references/workflow.md",
    "references/page-spec.md",
    "references/components.md",
    "check.cmd",
    "scripts/check_environment.py",
    "scripts/review_spec.py",
    "references/requirement-analysis.md",
    "references/business-analysis.md",
    "references/business-scenarios.md",
    "references/business-linkage.md",
    "references/demo-scenarios.md",
    "references/spec-review.md",
    "assets/openspec/config.yaml",
    "assets/pc/tokens.css",
    "assets/pc/demo-tokens.css",
    "assets/pc/components.css",
    "assets/pc/components.js",
    "assets/examples/preview.html",
    "assets/examples/app.js",
    "assets/examples/data.js",
    "assets/examples/examples.css",
    "assets/examples/standalone.html",
    "vendor/runtime-lock.json",
)


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def json_bytes(value):
    return (json.dumps(value, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def members(lock, public=False):
    vendor = SKILL / "vendor"
    openspec = lock["openspec"]
    python = lock["python"]
    python_files = json.loads((vendor / python["files"]).read_text(encoding="utf-8"))
    python_dir = Path(python["program"]).parent.as_posix()
    expected = {f"vendor/{python_dir}/{name}": digest for name, digest in python_files.items()}
    expected["vendor/" + openspec["program"]] = openspec["programSha256"]

    expected["vendor/" + openspec["license"]] = openspec["licenseSha256"]

    paths = set(FILES)
    if not public:
        paths.update(("references/pc/source/bsoft-ued-v2.3.0.pdf", "references/pc/index.md",
                      "assets/examples/index.html"))
        paths.update(path.relative_to(SKILL).as_posix() for path in (SKILL / "references/pc").glob("*.md"))
        paths.update(path.relative_to(SKILL).as_posix() for path in (SKILL / "references/pc/figures").glob("*.png"))
    paths.update("vendor/" + name for name in (openspec["license"], python["license"], python["files"]))
    paths.update(expected)
    content = {}
    for name in sorted(paths):
        path = (SKILL / name).resolve()
        if not path.is_relative_to(SKILL) or not path.is_file():
            raise ValueError(f"缺少发布清单文件，或文件超出技能目录 {name}")
        if name.startswith("assets/pc/"):
            actual = hashlib.sha256(path.read_text(encoding="utf-8").encode()).hexdigest()
            if actual != lock["pcAssetSha256LF"][path.name]:
                raise ValueError(f"主题或组件摘要不匹配 {name}")
        digest = sha256(path)
        if name in expected and digest != expected[name]:
            raise ValueError(f"包内运行时摘要与锁定文件不一致 {name}")
        content[name] = {"sha256": digest, "size": path.stat().st_size}
    return content


def zip_info(name, date):
    info = ZipInfo(f"bsoft-pc-demo/{name}", (*date, 0, 0, 0))
    info.compress_type = ZIP_DEFLATED
    info.external_attr = 0o100644 << 16
    return info


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=REPO / "dist")
    parser.add_argument("--public", action="store_true", help="仅收录公开的技能文件与内置工具")
    args = parser.parse_args()
    dist = args.out.resolve()
    dist.mkdir(parents=True, exist_ok=True)

    lock = json.loads((SKILL / "vendor/runtime-lock.json").read_text(encoding="utf-8"))
    content = members(lock, args.public)
    edition = 'public' if args.public else 'internal'
    release = {
        "skill": "bsoft-pc-demo", "version": lock["skillVersion"], "platform": lock["platform"],
        "theme": "PC V2.3.0", "openspec": lock["openspec"]["version"],
        "python": lock["python"]["version"], "distribution": "公开" if args.public else "公司内部",
        "files": content,
    }
    date = tuple(int(part) for part in lock["skillVersion"].split(".")[:3])
    name = f"bsoft-pc-demo-{lock['skillVersion']}-{lock['platform']}-{edition}"
    target = dist / (name + ".zip")
    with tempfile.TemporaryDirectory(dir=dist, prefix=".bsoft-zip-") as directory:
        pending = Path(directory) / target.name
        with ZipFile(pending, "w") as archive:
            for relative in content:
                with (SKILL / relative).open("rb") as source:
                    with archive.open(zip_info(relative, date), "w") as member:
                        shutil.copyfileobj(source, member, length=1024 * 1024)
            archive.writestr(zip_info("RELEASE.json", date), json_bytes(release))
        with ZipFile(pending) as archive:
            for relative, record in content.items():
                with archive.open(f"bsoft-pc-demo/{relative}") as member:
                    if hashlib.file_digest(member, "sha256").hexdigest() != record["sha256"]:
                        raise ValueError(f"ZIP 中的文件与发布清单不一致 {relative}")
        digest = sha256(pending)
        if target.exists():
            if sha256(target) != digest:
                raise ValueError(f"同版发布包已存在，请为变更后的内容设置新的版本号 {target}")
        else:
            pending.replace(target)

    (dist / (name + ".sha256")).write_text(f"{digest}  {target.name}\n", encoding="ascii")
    (dist / (name + "-manifest.json")).write_bytes(json_bytes(release))
    print(json.dumps({"zip": str(target), "size": target.stat().st_size, "sha256": digest,
                      "files": len(content) + 1}, ensure_ascii=False))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    main()
