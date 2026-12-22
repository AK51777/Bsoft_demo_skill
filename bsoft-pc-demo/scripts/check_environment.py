"""Check the selected Windows x64 skill in place. No install or network access."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
VENDOR = ROOT / "vendor"


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def other_installs(workspace):
    """Only read version metadata. Never execute another installation."""
    seen = {ROOT}
    results = []
    for folder in (workspace, workspace / ".workbuddy/skills", workspace / ".agents/skills",
                   workspace / "Bsoft_demo_skill"):
        candidate = folder / "bsoft-pc-demo"
        if not candidate.exists() and not candidate.is_symlink():
            continue
        try:
            actual = candidate.resolve()
            if actual in seen:
                continue
            seen.add(actual)
            data = json.loads((actual / "vendor/runtime-lock.json").read_text(encoding="utf-8-sig"))
            version = data.get("skillVersion") if isinstance(data, dict) else None
        except (ValueError, RuntimeError, OSError):
            version = None
        results.append({"path": str(candidate), "version": version or "未知"})
    return results


def check(theme, workspace=None, expected=None):
    lock = json.loads((VENDOR / "runtime-lock.json").read_text(encoding="utf-8"))
    py, spec = lock["python"], lock["openspec"]
    python, cli = VENDOR / py["program"], VENDOR / spec["program"]
    theme_file = "tokens.css" if theme == "company" else "demo-tokens.css"
    errors = []
    if expected and expected != lock["skillVersion"]:
        errors.append(f"技能版本不匹配，期望 {expected}，请核对本次 SKILL.md 路径")

    def verify(path, expected=None, *, normalize=False):
        if not path.is_file() or not path.stat().st_size:
            errors.append(f"缺少文件或为空 {path}")
            return False
        if expected:
            actual = (hashlib.sha256(path.read_text(encoding="utf-8").encode()).hexdigest()
                      if normalize else digest(path))
            if actual != expected:
                errors.append(f"文件摘要不符 {path}")
                return False
        return True

    if Path(sys.executable).resolve() != python.resolve() or sys.version.split()[0] != py["version"]:
        errors.append(f"请用当前技能根目录的 check.cmd，预期为 {python} {py['version']}")
    manifest = json.loads((VENDOR / py["files"]).read_text(encoding="utf-8"))
    if python.name not in manifest or Path(py["license"]).name not in manifest:
        errors.append("Python 清单缺少程序或许可")
    verified = sum(verify(python.parent / name, value) for name, value in manifest.items())

    actual = None
    verify(VENDOR / spec["license"], spec["licenseSha256"])
    if verify(cli, spec["programSha256"]):
        proc = subprocess.run(
            [str(cli), "--no-color", "--version"], cwd=ROOT, stdin=subprocess.DEVNULL,
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=25,
            env=dict(os.environ, OPENSPEC_TELEMETRY="0", OPENSPEC_NO_UPDATE_CHECK="1"),
        )
        actual = proc.stdout.strip()
        if proc.returncode or actual != spec["version"]:
            errors.append(f"OpenSpec 版本异常，预期 {spec['version']}，实际 {actual} {proc.stderr.strip()}")

    for name in (theme_file, "components.css", "components.js", "business-components.css", "business-components.js"):
        verify(ROOT / "assets/pc" / name, lock["pcAssetSha256LF"][name], normalize=True)
    for name in ("assets/examples/layout-gallery.html",
                 "references/visual-design.md",
                 "references/page-layouts.md",
                 "references/business-visualization.md",
                 "references/task-containers.md",
                 "references/visual-review.md",
                 "scripts/review_visual.py",
                 "SKILL.md", "assets/openspec/config.yaml", "scripts/pack_html.py",
                 "scripts/openspec_runner.py", "scripts/review_spec.py", "references/workflow.md",
                 "references/requirement-analysis.md", "references/business-analysis.md",
                 "references/business-scenarios.md",
                 "references/business-linkage.md",
                 "references/demo-scenarios.md", "references/page-spec.md",
                 "references/spec-review.md", "references/components.md"):
        verify(ROOT / name)

    return {
        "ok": not errors, "skillVersion": lock["skillVersion"], "skillRoot": str(ROOT),
        "otherInstalls": other_installs(workspace or Path.cwd()),
        "python": {"path": str(python), "version": sys.version.split()[0],
                   "verified": verified, "expected": len(manifest)},
        "openspec": {"path": str(cli), "version": actual},
        "theme": "PC V2.3.0" if theme == "company" else "generic",
        "themeFile": str(ROOT / "assets/pc" / theme_file),
        "optionalInternalGuide": (ROOT / "references/pc/index.md").is_file(),
        "errors": errors,
    }


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--theme", choices=("company", "generic"), default="company")
    parser.add_argument("--workspace", type=Path, help="扫描工作区的同名入口，只读取版本号")
    parser.add_argument("--expect-version", help="核对用户指定的版本")
    try:
        args = parser.parse_args()
        result = check(args.theme, args.workspace, args.expect_version)
    except (OSError, KeyError, ValueError, subprocess.SubprocessError) as exc:
        result = {"ok": False, "skillRoot": str(ROOT), "errors": [str(exc)]}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    sys.exit(0 if result["ok"] else 1)
