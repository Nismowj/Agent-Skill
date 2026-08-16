#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""上传图片到 freeimage.host，返回永久直链 (iili.io)。

用法:
  python upload_img.py img1.jpg
  python upload_img.py img1.jpg img2.png --json
  python upload_img.py "带空格的路径.jpg" --json

说明:
  - 用 curl(subprocess) 上传。requests 库上传这类图床会 412 Precondition Failed，curl 正常。
  - 公开 API key，返回 image.url 即永久直链。
"""
import argparse
import json
import os
import subprocess
import sys

FIH_KEY = "6d207e02198a847aa98d0a2a901485a5"
UPLOAD_URL = f"https://freeimage.host/api/1/upload?key={FIH_KEY}"


def upload(path: str) -> str:
    """上传单张图片，返回直链。失败抛异常。"""
    if not os.path.isfile(path):
        raise FileNotFoundError(f"文件不存在: {path}")
    out = subprocess.run(
        ["curl", "-s", "--max-time", "120", "-F", f"source=@{path}", UPLOAD_URL],
        capture_output=True, text=True,
    )
    if out.returncode != 0:
        raise RuntimeError(f"curl 退出码 {out.returncode}: {out.stderr[:300]}")
    try:
        data = json.loads(out.stdout)
    except json.JSONDecodeError:
        raise RuntimeError(f"返回非 JSON: {out.stdout[:300]}")
    if "image" not in data or not data.get("image", {}).get("url"):
        raise RuntimeError(f"上传失败: {out.stdout[:300]}")
    return data["image"]["url"]


def main():
    p = argparse.ArgumentParser(description="上传图片到 freeimage.host (返回 iili.io 永久直链)")
    p.add_argument("images", nargs="+", help="图片路径（可多个）")
    p.add_argument("--json", action="store_true", help="以 JSON 输出结果")
    args = p.parse_args()

    results = []
    for img in args.images:
        try:
            url = upload(img)
            results.append({"file": img, "url": url, "ok": True})
            if not args.json:
                print(url)
        except Exception as e:
            results.append({"file": img, "url": None, "ok": False, "error": str(e)})
            if not args.json:
                print(f"❌ {img}: {e}", file=sys.stderr)

    if args.json:
        print(json.dumps(results, ensure_ascii=False))
    if any(not r["ok"] for r in results):
        sys.exit(1)


if __name__ == "__main__":
    main()
