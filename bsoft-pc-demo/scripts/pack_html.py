"""Build a portable HTML file from a local demo entry and its static resources."""

import argparse
import base64
from html import escape
from html.parser import HTMLParser
import mimetypes
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit


CSS_URL = re.compile(r"""url\(\s*(?:"([^"]*)"|'([^']*)'|([^'")]*))\s*\)""", re.I)


def local_path(reference, directory):
    target = urlsplit(reference)
    if target.scheme or target.netloc or not target.path or target.path.startswith(("/", "\\")):
        raise ValueError(f"请使用相对路径的本地资源：{reference}")
    return directory / unquote(target.path)


def embed_resource(reference, directory):
    if reference.lower().startswith("data:") or reference.startswith("#"):
        return reference
    path = local_path(reference, directory)
    content_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    encoded = base64.b64encode(path.read_bytes()).decode("ascii")
    fragment = urlsplit(reference).fragment
    return f"data:{content_type};base64,{encoded}" + (f"#{fragment}" if fragment else "")


def embed_css(css, directory):
    if re.search(r"@import\b|</style\b", css, re.I):
        raise ValueError("请合并 CSS @import，并处理 CSS 中的 </style 后再打包。")

    def replace_url(match):
        reference = next(group for group in match.groups() if group is not None).strip()
        return f'url("{embed_resource(reference, directory)}")'

    return CSS_URL.sub(replace_url, css)


class DemoPacker(HTMLParser):
    def __init__(self, directory):
        super().__init__(convert_charrefs=False)
        self.directory = directory
        self.parts = []
        self.deferred = []
        self.in_external_script = False
        self.in_style = False
        self.closed_body = False

    def handle_starttag(self, tag, attrs):
        self.write_starttag(tag, attrs, "")

    def handle_startendtag(self, tag, attrs):
        self.write_starttag(tag, attrs, " /")

    def trim_indentation(self):
        if self.parts and self.parts[-1].isspace():
            self.parts[-1] = re.sub(r"(?<=\n)[ \t]+$", "", self.parts[-1])

    def write_starttag(self, tag, attrs, ending):
        values = dict(attrs)
        if tag == "base" or "srcset" in values or (tag == "iframe" and "src" in values):
            raise ValueError(f"请先把 {tag} 的地址依赖改为单文件可用的形式。")
        if tag == "link":
            rel = (values.get("rel") or "").lower().split()
            if "stylesheet" in rel:
                path = local_path(values.get("href") or "", self.directory)
                css = embed_css(path.read_text(encoding="utf-8-sig"), path.parent)
                media = f' media="{escape(values["media"], quote=True)}"' if values.get("media") else ""
                self.parts.append(f"<style{media}>\n{css}\n</style>")
                return
            if "icon" not in rel:
                raise ValueError(f"请移除或手动处理 link 资源：{values.get('href', '')}")
        script_type = (values.get("type") or "").lower()
        if tag == "script" and script_type == "module":
            raise ValueError("请先将模块打包成普通脚本。")
        if tag == "script" and "src" in values:
            if ending or "async" in values or script_type not in {"", "text/javascript", "application/javascript"}:
                raise ValueError("请使用可按顺序内联的普通脚本。")
            path = local_path(values["src"] or "", self.directory)
            js = path.read_text(encoding="utf-8-sig")
            if re.search(r"</script\b", js, re.I):
                raise ValueError(f"请先转义脚本中的结束标签：{path.name}")
            if "defer" in values:
                self.trim_indentation()
                target = self.deferred
            else:
                target = self.parts
            target.append(f"\n<script>\n{js}\n</script>\n")
            self.in_external_script = True
            return

        sources = {"src", "poster"}
        if tag == "link":
            sources.add("href")
        if tag == "object":
            sources.add("data")
        if tag in {"image", "use"}:
            sources.update(("href", "xlink:href"))
        embedded = []
        for name, value in attrs:
            if value and name in sources:
                value = embed_resource(value, self.directory)
            if value and name == "style":
                value = embed_css(value, self.directory)
            embedded.append((name, value))
        if embedded == attrs:
            self.parts.append(self.get_starttag_text())
        else:
            attributes = "".join(
                f' {name}="{escape(value, quote=True)}"' if value is not None else f" {name}"
                for name, value in embedded
            )
            self.parts.append(f"<{tag}{attributes}{ending}>")
        if tag == "style":
            self.in_style = True

    def handle_endtag(self, tag):
        if tag == "script" and self.in_external_script:
            self.in_external_script = False
            return
        if tag == "style":
            self.in_style = False
        if tag == "body":
            self.closed_body = True
            if self.deferred:
                self.trim_indentation()
                self.parts.extend(self.deferred)
        self.parts.append(f"</{tag}>")

    def handle_data(self, data):
        if self.in_external_script:
            return
        self.parts.append(embed_css(data, self.directory) if self.in_style else data)

    def handle_decl(self, declaration):
        self.parts.append(f"<!{declaration}>")

    def handle_comment(self, data):
        self.parts.append(f"<!--{data}-->")

    def handle_entityref(self, name):
        self.parts.append(f"&{name};")

    def handle_charref(self, name):
        self.parts.append(f"&#{name};")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path, help="本地 HTML 开发入口")
    cli.add_argument("output", type=Path, help="打包后的单文件 HTML")
    args = cli.parse_args()
    if args.source.resolve() == args.output.resolve():
        cli.error("输入和输出应为不同文件。")
    try:
        packer = DemoPacker(args.source.resolve().parent)
        packer.feed(args.source.read_text(encoding="utf-8-sig"))
        packer.close()
        if packer.in_external_script or not packer.closed_body:
            raise ValueError("HTML 需要完整的 script 和 body 结束标签。")
        args.output.write_bytes("".join(packer.parts).encode("utf-8"))
    except (OSError, ValueError) as error:
        cli.error(str(error))


if __name__ == "__main__":
    main()
