# 晓笙同学技术开发团队 · 团队官网

团队主页与产品介绍，纯静态站点（HTML + CSS + 原生 JS），无构建步骤。

## 结构

```
index.html                 团队主页：项目 / 愿景 / 文化 / 团队
projects/deskpilot.html    智枢 DeskPilot 项目页
projects/suixin.html       随心笔记 FreeMind 项目页
assets/style.css           设计系统与响应式
assets/app.js              导航、入场动效、锚点
assets/logo.svg            团队标志（日出）
assets/icon-filepilot.png
assets/icon-suixin.svg
shots/                     产品截图与联系二维码
sitemap.xml
```

## 本地预览

```bash
python -m http.server 8080
```

打开 <http://localhost:8080/>。

## 部署

推送到 `main` 分支后，GitHub Pages 自动发布：

<https://liuxiaosheng85.github.io/xiaosheng-studio/>

## 内容维护

- 团队信息、项目卡片在 `index.html`；产品细节在 `projects/*.html`。
- 新增项目：复制一个 `projects/*.html`，改标题、截图、下载信息；在 `index.html` 的 `#projects` 加一张项目卡；把 URL 加进 `sitemap.xml`。
- 截图建议宽 1600px、JPEG 质量 85，单张控制在 250 KB 以下。
- 下载链接使用稳定文件名：
  - `releases/latest/download/FilePilot-Setup.exe`
  - `releases/latest/download/SuiXinNotes-Setup-1.02.msi`
- 二维码图片统一 600×600 白底，居中放置。
- 不展示未发布项目与内部研发计划。

## 关联

- 智枢 DeskPilot 下载：<https://github.com/liuxiaosheng85/filepilot/releases/latest>
- 随心笔记官网：<https://liuxiaosheng85.github.io/suixin-site/>

© 2026 晓笙同学技术开发团队
