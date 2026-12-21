"""Static checks for a PC project. Actual screenshots and workflow checks are separate."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys


def inspect(root, theme):
    errors = []
    skill = Path(__file__).resolve().parents[1]
    assets = json.loads((skill/'vendor/runtime-lock.json').read_text(encoding='utf8'))['pcAssetSha256LF']
    html = (root/'index.html').read_text(encoding='utf-8-sig')
    if re.search(r'<(?:script|img|link)\b[^>]*\b(?:src|href)\s*=\s*["\'](?!data:|#)', html, re.I):
        errors.append("成品仍引用外部资源")
    positions = {}
    for name in (theme,'components.css','components.js','business-components.css','business-components.js'):
        path = root/'pc'/name
        if name.startswith("business-") and not path.exists():
            continue
        text = path.read_text(encoding='utf8')
        if hashlib.sha256(text.encode()).hexdigest()!=assets[name]:
            errors.append("组件或主题偏离发布版 "+name)
        positions[name] = html.find(text.strip())
        if positions[name]<0:
            errors.append("成品缺少完整资源 "+name)
    if positions[theme]>=positions['components.css']:
        errors.append("主题应在组件之前加载")
    if 'business-components.css' in positions and not (
        positions['components.css'] < positions['business-components.css']
        and positions['components.js'] < positions.get('business-components.js', -1)
    ):
        errors.append("复合组件应成对复制，且在对应基础组件之后载入")
    if 'business-components.js' in positions and 'business-components.css' not in positions:
        errors.append("缺少复合组件样式")
    styles = re.findall(r'<style\b[^>]*>(.*?)</style\s*>', html, re.I | re.S)
    standard = [(root/'pc'/n).read_text(encoding='utf8').strip() for n in positions if n.endswith('.css')]
    definitions = set(re.findall(r'(--bf-[\w-]+)\s*:', '\n'.join(standard)))
    def check(source, label):
        source = re.sub(r"/\*.*?\*/","",source,flags=re.S)
        if re.search(r"#[a-f0-9]{3,8}\b|(?:rgb|hsl)a?\(",source,re.I):
            errors.append("业务样式存在直接色值 "+label)
        for name in sorted(set(re.findall(r'var\(\s*(--bf-[\w-]+)',source))-definitions):
            errors.append("未定义主题变量 "+name+" "+label)
    for block in styles:
        for ref in standard:
            block = block.replace(ref, '')
        if block.strip():
            check(block,'index.html')
    audited = []
    for css in root.rglob("*.css"):
        if css.parent==root/'pc' and css.name in assets:
            continue
        audited.append(css.relative_to(root).as_posix())
        check(css.read_text(encoding='utf8'),str(css))
    return dict(ok=not errors, errors=errors, styles=audited, assets=positions,
                manual="按 V01–V18 在浏览器实测，静态检查不能判定视觉效果")


if __name__=="__main__":
    sys.stdout.reconfigure(encoding="utf8")
    parser=argparse.ArgumentParser()
    parser.add_argument("--project",type=Path,required=True)
    parser.add_argument("--theme",choices=['company','generic'],default='company')
    args=parser.parse_args()
    try:
        result=inspect(args.project.resolve(),'tokens.css' if args.theme=='company' else 'demo-tokens.css')
    except (ValueError,OSError,KeyError) as ex:
        result=dict(ok=False,errors=[str(ex)])
    print(json.dumps(result,ensure_ascii=False,indent=2))
    sys.exit(int(not result['ok']))
