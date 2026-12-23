"""PC asset checks and optional first-screen measurements. No business verdict."""
from html import escape, unescape
import os
import subprocess
import tempfile
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys


# Run only for a locally generated demo that the operator intends to open.
# Temporary sandboxed frames force exact CSS viewports independent of screen size.
SIZES = ((1366, 768), (1440, 900), (1920, 1080))
PROBE = """<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:; font-src data:">
<script>
(()=>{
  const errors=[];
  addEventListener('error',e=>errors.push(String(e.message||'load error')));
  addEventListener('unhandledrejection',()=>errors.push('unhandled promise'));
  addEventListener('securitypolicyviolation',e=>errors.push('CSP '+e.violatedDirective));
  addEventListener('load',()=>{
    const visible=s=>[...document.querySelectorAll(s)].filter(x=>{
      const r=x.getBoundingClientRect();
      return r.width>0&&r.height>0&&x.checkVisibility({opacityProperty:true,visibilityProperty:true});
    });
    const text=document.body.innerText.trim();
    const priorities=visible('[data-priority]').map(x=>Math.ceil(x.getBoundingClientRect().bottom));
    const actions=visible('[data-actions]').map(x=>visible('[data-primary]:not(:disabled)').filter(b=>b.closest('[data-actions]')===x).length);
    const overflow=document.documentElement.scrollWidth>innerWidth+1;
    const controls=visible('button,input,select,textarea,[role=button],a[href]').length;
    if(!text || !visible('body *').length)errors.push('blank');
    if(overflow)errors.push('overflow');
    if(priorities.some(y=>y>720))errors.push('priority below 720');
    if(actions.some(n=>n>1))errors.push('multiple primary actions');
    parent.postMessage({width:innerWidth,height:innerHeight,chars:text.length,controls,priorities,actions,overflow,errors},'*');
  });
})();
</script>"""


def browser_check(root, source):
    engines = [Path(os.environ[key]) / rel for key in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA")
               if key in os.environ for rel in ("Google/Chrome/Application/chrome.exe",
                                               "Microsoft/Edge/Application/msedge.exe")]
    exe = next((p for p in engines if p.is_file()), None)
    if not exe:
        raise ValueError("未找到 Chrome 或 Edge，浏览器实测待执行")
    body, count = re.subn(r"(?i)<head(?:\s[^>]*)?>", lambda m:m[0]+PROBE, source, count=1)
    if not count:
        body = "<!doctype html>"+PROBE+re.sub(r"(?i)<!doctype[^>]*>", "", source)
    # A separate profile and a local copy keep prior session data out of the run.
    page = """<!doctype html><meta charset=utf-8><body><script>
    addEventListener("message",e=>{
      const frame=Array.from(document.querySelectorAll('iframe')).find(f=>f.contentWindow===e.source);
      if(!frame || frame.dataset.done)return;
      frame.dataset.done='1';
      const out=document.createElement("pre");
      out.textContent=JSON.stringify(e.data);document.body.append(out);
    })</script>"""
    page += ''.join(f'<iframe sandbox="allow-scripts" width="{w}" height="{h}"></iframe>'
                    for w,h in SIZES)
    page += f"""<textarea hidden id="src">{escape(body,quote=True)}</textarea><script>
      for(const f of document.querySelectorAll('iframe')){{
        f.getBoundingClientRect();
        f.srcdoc=document.getElementById('src').value;
      }}
    </script>"""
    with tempfile.TemporaryDirectory(prefix="bsoft-preview-",ignore_cleanup_errors=True) as tmp:
        target=Path(tmp)/"probe.html"
        target.write_text(page,encoding="utf8")
        proc=subprocess.run([str(exe),"--headless","--disable-gpu","--no-first-run","--disable-background-networking",
                             "--user-data-dir="+str(Path(tmp)/"profile"),"--dump-dom",
                             "--window-size=2000,3000","--virtual-time-budget=2500",target.as_uri()], capture_output=True,
                            timeout=35,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        rows=[json.loads(unescape(x)) for x in re.findall(r'<pre>(.*?)</pre>',proc.stdout.decode('utf8','replace'),re.S)]
    if proc.returncode or not all(isinstance(r,dict) and isinstance(r.get('errors'),list) for r in rows) or sorted(
            (r.get('width',0),r.get('height',0)) for r in rows)!=list(SIZES):
        raise ValueError(f"{exe.name} 退出码 {proc.returncode}，已返回 {len(rows)} 档 {[(r.get('width'),r.get('height')) for r in rows if isinstance(r, dict)]}。未获得全部三档首屏测量，需在浏览器复核。")
    return sorted(rows,key=lambda x:x['width'])


def inspect(root, theme, browser=False):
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
    # Ignore vendor code and non-visible markup. Dynamic entry points are verified in the browser.
    rest = html
    for name in positions:
        rest = rest.replace((root/'pc'/name).read_text(encoding='utf8').strip(), '')
    scripts = re.findall(r'<script\b[^>]*>(.*?)</script\s*>', rest, re.I|re.S)
    content = re.sub(r'<!--.*?-->|<(script|style|head|template)\b[^>]*>.*?</\1\s*>','',rest,flags=re.I|re.S)
    if not re.sub(r'<[^>]+>', '', content).strip() and not any(s.strip() for s in scripts):
        errors.append("页面缺少业务内容和启动脚本")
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
    screens = []
    if browser and not errors:
        screens = browser_check(root, html)
        for row in screens:
            errors.extend(f"{row['width']}px {msg}" for msg in row['errors'])
    unmeasured = [] if screens else ["没有浏览器首屏测量"]
    for row in screens:
        if not row["priorities"]:
            unmeasured.append(f"{row['width']}px 未测到标注的首屏重点")
        if not row["actions"]:
            unmeasured.append(f"{row['width']}px 未测到标注的操作组")
    return dict(ok=not errors, errors=errors, styles=audited, assets=positions,
                sha256=hashlib.sha256((root/'index.html').read_bytes()).hexdigest(),
                screens=screens, scope="三档首屏" if screens else "静态检查",
                unmeasured=unmeasured,
                manual="ok 仅代表上述范围。按 V01–V18 逐页实测，V07 对照页面目标与 A，缺测项补测或说明不适用原因。")


if __name__=="__main__":
    sys.stdout.reconfigure(encoding="utf8")
    parser=argparse.ArgumentParser()
    parser.add_argument("--project",type=Path,required=True)
    parser.add_argument("--theme",choices=['company','generic'],default='company')
    parser.add_argument("--browser",action="store_true",help="用本机 Chrome 或 Edge 实测三档首屏，仅打开可信的本次成品")
    args=parser.parse_args()
    try:
        result=inspect(args.project.resolve(),'tokens.css' if args.theme=='company' else 'demo-tokens.css', args.browser)
    except (ValueError,OSError,KeyError,subprocess.SubprocessError) as ex:
        result=dict(ok=False, errors=[str(ex)], screens=[], unmeasured=["未获得完整首屏测量"])
    print(json.dumps(result,ensure_ascii=False,indent=2))
    sys.exit(int(not result['ok']))
