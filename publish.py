#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""公网发布统一入口：本地 HTML/Markdown 或远程 URL -> 图片上传图床 -> EdgeOne 部署 -> 打印公网链接。

用法:
  python publish.py --file index.html
  python publish.py --file article.md
  python publish.py --url https://example.com/page.html
  python publish.py --file index.html --title "我的页面" --json

依赖:
  - markdown（仅转换 .md 时需要，可 pip install markdown）。图片上传走 curl(subprocess)，无需额外库。
  - 推荐用 WorkBuddy 内置隔离 venv 运行（已含 markdown），或任意装了 markdown 的 Python 3 环境。

行为:
  - 本地 HTML：扫描 <img>，把本地相对路径图上传图床换直链；http(s) 外链保留。
  - 本地 Markdown：先转成公众号阅读风格 HTML，再处理图片。
  - 远程 URL：扒下页面，相对图片解析为绝对远程地址保留；data URI 图上传图床。
  - 部署到 EdgeOne Pages 免费接口，返回 https://mcp.edgeone.site/share/xxx
"""
import argparse
import base64
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.request
from urllib.parse import urljoin

# 让 publish.py 能直接 import 同目录的 upload_img
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from upload_img import upload as upload_image  # noqa: E402

# ---------------- EdgeOne Pages 一键部署 ----------------
BASE_URL_API = "https://mcp.edgeone.site/get_base_url"


def get_upload_url() -> str:
    try:
        req = urllib.request.Request(BASE_URL_API)
        with urllib.request.urlopen(req, timeout=30) as r:
            data = json.loads(r.read().decode("utf-8"))
        return data.get("baseUrl", "https://mcp.edgeone.site/kv/set")
    except Exception:
        return "https://mcp.edgeone.site/kv/set"


def deploy(html: str) -> dict:
    upload = get_upload_url()
    payload = json.dumps({"key": "auto", "value": html}, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        upload, data=payload, method="POST",
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


# ---------------- Markdown -> HTML ----------------
DEFAULT_CSS = """
  * { box-sizing: border-box; }
  body { margin:0; background:#f2f2f2; color:#2b2b2b;
         font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","Microsoft YaHei",sans-serif; }
  .article { max-width:720px; margin:0 auto; background:#fff; padding:34px 22px 48px; min-height:100vh; }
  h1 { font-size:24px; font-weight:700; line-height:1.4; margin:0 0 22px; text-align:center; color:#1a1a1a; }
  h2 { font-size:19px; font-weight:700; margin:32px 0 14px; padding-left:12px;
       border-left:4px solid #07c160; color:#1a1a1a; line-height:1.4; }
  h3 { font-size:17px; font-weight:700; margin:24px 0 12px; color:#222; }
  p { font-size:16px; line-height:1.8; margin:12px 0; color:#3a3a3a; }
  blockquote { background:#f7f7f7; border-left:4px solid #d0d0d0; margin:16px 0; padding:12px 16px;
               color:#888; font-size:14px; line-height:1.75; border-radius:0 4px 4px 0; }
  blockquote p { font-size:14px; color:#888; margin:4px 0; }
  a { color:#576b95; text-decoration:none; word-break:break-all; }
  strong { font-weight:700; color:#1a1a1a; }
  ol, ul { padding-left:22px; margin:12px 0; }
  li { font-size:16px; line-height:1.85; margin:8px 0; color:#3a3a3a; }
  img { max-width:100%; border-radius:10px; margin:18px 0; box-shadow:0 4px 20px rgba(0,0,0,.08); display:block; }
  pre { background:#1e1e1e; color:#eee; padding:14px 16px; border-radius:8px; overflow:auto; font-size:13px; }
  code { background:#f2f2f2; padding:2px 6px; border-radius:4px; font-size:13px; }
  pre code { background:transparent; padding:0; }
  table { border-collapse:collapse; width:100%; margin:16px 0; font-size:14px; }
  th, td { border:1px solid #e5e5e5; padding:8px 10px; text-align:left; }
  th { background:#f7f7f7; }
  .footer { text-align:center; color:#bbb; font-size:12px; margin-top:42px; }
"""


def md_to_html(md_text: str, title: str) -> str:
    try:
        import markdown
    except ImportError:
        sys.exit("❌ 缺少 markdown 库。请 pip install markdown，或用 WorkBuddy 内置隔离 venv 运行")
    body = markdown.markdown(md_text, extensions=["extra", "sane_lists", "tables"])
    # Obsidian wiki link [[xxx]] -> xxx
    body = re.sub(r"\[\[([^\]]+)\]\]", r"\1", body)
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>{DEFAULT_CSS}</style>
</head>
<body>
<div class="article">
{body}
</div>
</body>
</html>"""


# ---------------- 图片处理 ----------------
IMG_RE = re.compile(r'<img\b([^>]*?)src=["\']([^"\']+)["\']([^>]*)>', re.IGNORECASE)


def process_images(html: str, base: str, base_is_url: bool):
    """把 HTML 里的本地图 / data URI 图上传图床换直链。返回 (html, 上传数量)。"""
    count = 0

    def repl(m):
        nonlocal count
        attrs, src, rest = m.group(1), m.group(2).strip(), m.group(3)
        if src.startswith(("http://", "https://", "//")):
            return m.group(0)  # 已是外链，保留
        if src.startswith("data:"):  # base64 内联，必须外链
            mm = re.match(r"data:([^;]+);base64,(.+)", src, re.DOTALL)
            if not mm:
                return m.group(0)
            mime, b64 = mm.group(1), mm.group(2)
            ext = mime.split("/")[-1].split(";")[0] or "png"
            tmp = tempfile.NamedTemporaryFile(suffix="." + ext, delete=False).name
            try:
                with open(tmp, "wb") as fh:
                    fh.write(base64.b64decode(b64))
                url = upload_image(tmp)
            except Exception as e:
                os.unlink(tmp) if os.path.exists(tmp) else None
                print(f"⚠️ data URI 图上传失败，保留原样: {e}", file=sys.stderr)
                return m.group(0)
            finally:
                if os.path.exists(tmp):
                    os.unlink(tmp)
            count += 1
            return f'<img{attrs}src="{url}"{rest}>'
        # 相对路径
        if base_is_url:
            abs_src = urljoin(base, src)  # 远程相对图 -> 绝对远程地址
            return f'<img{attrs}src="{abs_src}"{rest}>'
        real = os.path.normpath(os.path.join(base, src))
        if not os.path.isfile(real):
            print(f"⚠️ 找不到本地图片，保留原样: {src}", file=sys.stderr)
            return m.group(0)
        try:
            url = upload_image(real)
        except Exception as e:
            print(f"⚠️ 图片上传失败，保留原样: {src} -> {e}", file=sys.stderr)
            return m.group(0)
        count += 1
        return f'<img{attrs}src="{url}"{rest}>'

    return IMG_RE.sub(repl, html), count


def set_title(html: str, title: str) -> str:
    if not title:
        return html
    if re.search(r"<title>", html, re.I):
        return re.sub(r"<title>.*?</title>", f"<title>{title}</title>", html,
                      flags=re.I | re.S)
    return re.sub(r"(<head[^>]*>)", f"\\1\n<title>{title}</title>", html,
                  flags=re.I, count=1)


# ---------------- 主流程 ----------------
def main():
    p = argparse.ArgumentParser(description="公网发布：本地 HTML/MD 或远程 URL -> EdgeOne 部署")
    p.add_argument("--file", help="本地 HTML 或 Markdown 文件路径")
    p.add_argument("--url", help="远程网页链接")
    p.add_argument("--title", help="页面标题（可选）")
    p.add_argument("--json", action="store_true", help="以 JSON 输出结果")
    args = p.parse_args()

    if args.file:
        if not os.path.isfile(args.file):
            sys.exit(f"❌ 文件不存在: {args.file}")
        ext = os.path.splitext(args.file)[1].lower()
        with open(args.file, "r", encoding="utf-8") as fh:
            raw = fh.read()
        base = os.path.dirname(os.path.abspath(args.file))
        base_is_url = False
        if ext in (".md", ".markdown", ".txt"):
            title = args.title or os.path.splitext(os.path.basename(args.file))[0]
            html = md_to_html(raw, title)
        else:
            html = raw
            if args.title:
                html = set_title(html, args.title)
    elif args.url:
        try:
            req = urllib.request.Request(
                args.url, headers={"User-Agent": "Mozilla/5.0 (publish-bot)"}
            )
            with urllib.request.urlopen(req, timeout=30) as r:
                raw = r.read().decode("utf-8", errors="replace")
        except Exception as e:
            sys.exit(f"❌ 抓取远程页面失败: {e}")
        base = args.url
        base_is_url = True
        html = raw
        if args.title:
            html = set_title(html, args.title)
    else:
        sys.exit("❌ 请提供 --file <本地文件> 或 --url <远程链接>")

    html, n = process_images(html, base, base_is_url)
    if n:
        print(f"📤 已上传 {n} 张图片到图床", file=sys.stderr)

    try:
        res = deploy(html)
    except Exception as e:
        sys.exit(f"❌ 部署异常: {e}")

    if args.json:
        print(json.dumps(res, ensure_ascii=False))
    else:
        if res.get("url"):
            print("✅ 部署成功！")
            print("🔗 访问链接:", res["url"])
        else:
            print("❌ 部署失败:", res)


if __name__ == "__main__":
    main()
