---
title: 公网发布
description: 将本地 HTML/Markdown 文件或网页链接一键发布到公网（EdgeOne Pages 免费一键部署），自动把图片上传到免费图床并替换为直链，支持随时调整布局/版式/内容后重新发布。当用户说"公网发布 / 发布到公网 / 部署网页 / 分享网页 / 上线网页 / publish"时使用。
---

# 公网发布（EdgeOne Pages 一键部署）

把网页做成可公网访问的链接，免登录、免备案、免费。用户给本地文件或网页链接，技能处理后发布，并支持反复调整版式内容后重发。

## 适用场景
- 用户有一个 HTML / Markdown 文件，或某个网页 URL，想让别人点链接就能看。
- 用户要随时改布局、配色、字号、增删内容，改完重新发布。
- 用户做海报页、文章页、落地页、活动页等想快速分享的场景。

## 核心约束（务必遵守）
1. **EdgeOne 免费一键部署接口禁止 base64 内联图片**（报错 `policy restrictions`）。所有图片必须先上传到图床拿到 https 直链，再用 `<img src="直链">` 引用。**绝不要**把图片转 base64 塞进 HTML。
2. 图床用 **freeimage.host**（公开 key，返回 `iili.io` 永久直链）。不要用 catbox/litterbox（仅 72h 临时）。
3. 部署接口：`POST https://mcp.edgeone.site/kv/set`，body `{"key":"auto","value":"<完整HTML文档>"}`，返回 `{"url":"https://mcp.edgeone.site/share/xxx"}`。免登录免 Key。
4. 该 share 链接是**临时公开链接，不保证永久有效**，适合分享/预览。长期站点需走正式 EdgeOne Pages 项目（CLI `edgeone` + 登录/API Token）。

## 技能脚本（本目录）
- `publish.py` —— 统一入口：读本地 html/md 或远程 URL → 图片上传图床 → 部署 → 打印公网链接。
- `upload_img.py` —— 图片上传到 freeimage.host，返回直链。被 publish.py 调用。

### 运行环境
需要 Python 3。依赖：`markdown`（转 md 用，可 `pip install markdown`）。图片上传用 curl（系统自带，subprocess 调用），无需额外库。
推荐用 WorkBuddy 内置隔离 venv 运行（已含 markdown），或任意装了 markdown 的 Python 3 环境。

## 标准流程
1. **确定内容来源**
   - 本地 HTML：`python publish.py --file page.html`
   - 本地 Markdown：`python publish.py --file article.md`（自动转公众号风格 HTML）
   - 远程网页：`python publish.py --url https://example.com/page.html`
2. **脚本自动处理图片**：扫描 HTML 里所有 `<img>`，把本地相对路径图、data URI 图上传 freeimage.host 换成直链；已是 https 外链的保留不动。
3. **部署并拿链接**：脚本调 EdgeOne 接口，返回 `https://mcp.edgeone.site/share/xxx`。
4. **调整版式/内容**（用户要求时）：直接编辑 HTML（CSS 布局、配色、字号、增删段落），保存后重跑 `python publish.py --file page.html` 即可重新发布，拿到新链接。

## publish.py 参数
```
--file <path>     本地 HTML 或 Markdown 文件
--url  <http>     远程网页链接
--title <文本>    页面标题（可选）
```
输出：公网链接（也支持 `--json` 输出结构化结果）。

## 示例
```
# 把当前目录的 index.html 发布
python publish.py --file index.html

# 把一篇 md 转成网页发布
python publish.py --file 2026-08-16.md

# 把某个在线页面扒下来发布
python publish.py --url https://xxx.com/demo.html
```

## 已知坑（已踩平）
- EdgeOne 免费接口禁 base64 图片 → 必须外链图床。
- requests 库上传 catbox 报 412，但 **curl 上传正常** → 图床上传统一用 curl（subprocess），别用 requests。
- 国内免登录图床（remit.ee / beeimg / wmimg / imgkr / telegra.ph / sm.ms）实测 API 均不可用或被禁 → 用 freeimage.host（海外但稳定永久）。真正国内极快需用户给腾讯云 COS / 七牛密钥或公众号白名单+素材库。
- 微信读取 API 被 IP 白名单拦截（errcode 40164）→ 取不到公众号文章时，让用户直接给正文或 md 文件。
