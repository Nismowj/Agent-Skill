# 公网发布 · WorkBuddy Skill

把本地 HTML / Markdown 文件，或任意网页链接，一键部署成可公网访问的链接（基于 EdgeOne Pages 免费一键部署接口），并自动把图片上传到免费图床、替换为永久直链。

> 免登录、免备案、免费。适合做海报页、文章页、落地页、活动页的快速分享与预览。

## ✨ 功能
- 本地 HTML / Markdown → 公网链接
- 远程网页 URL → 扒取并发布
- 自动图片外链化（规避 EdgeOne 禁止 base64 内联的限制）
- 支持反复调整版式 / 内容后重新发布，拿到新链接

## 📦 安装（作为 WorkBuddy Skill）
把本仓库克隆 / 下载到 WorkBuddy 的 skills 目录即可被识别：

```bash
# Windows 示例
git clone https://github.com/Nismowj/Agent-Skill.git "%USERPROFILE%\.workbuddy\skills\公网发布"

# macOS / Linux 示例
git clone https://github.com/Nismowj/Agent-Skill.git ~/.workbuddy/skills/公网发布
```

放好后，在 WorkBuddy 里说「公网发布 / 发布到公网 / 部署网页 / 分享网页 / publish」即可触发。

## 🚀 使用
```bash
# 发布本地 HTML
python publish.py --file index.html

# 把一篇 Markdown 转成网页发布
python publish.py --file article.md

# 扒取某个在线页面并发布
python publish.py --url https://example.com/page.html

# 指定标题 + 结构化输出
python publish.py --file index.html --title "我的页面" --json
```

## 🔧 依赖
- Python 3
- `markdown` 库（仅转换 `.md` 时需要）：`pip install markdown`
- 图片上传走系统自带 `curl`，无需额外库
- 图床使用 [freeimage.host](https://freeimage.host) 公开 API，返回 `iili.io` 永久直链

## ⚙️ 原理
1. 扫描 HTML 内所有 `<img>`，把本地相对路径图 / data URI 图上传图床换成直链；已是 `https` 外链的保留不动。
2. `POST https://mcp.edgeone.site/kv/set`，body `{"key":"auto","value":"<完整HTML文档>"}`，返回 `https://mcp.edgeone.site/share/xxx`。

## ⚠️ 注意
- 该 `share` 链接为**临时公开链接，不保证永久有效**，仅适合分享 / 预览。长期站点请走正式 EdgeOne Pages 项目（CLI `edgeone` + 登录 / API Token）。
- EdgeOne 免费接口**禁止 base64 内联图片**，脚本已自动外链化处理。

## 📄 License
[MIT](./LICENSE)
