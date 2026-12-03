# 晓笙同学技术开发团队 · 作品主页

团队官网与产品入口，纯静态站点（HTML + CSS + 原生 JS），无构建步骤。

## 结构

```
index.html            单页官网
assets/style.css      样式
assets/app.js         导航、滚动动效
assets/logo.svg       团队标志（日出）
assets/icon-suixin.svg
assets/icon-filepilot.png
shots/                产品截图与联系二维码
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

- 产品卡片与文案在 `index.html` 内直接修改。
- 新增产品：复制一张 `.work-card`，补充截图到 `shots/`。
- 截图建议 1600×1000 以内、JPEG 质量 85，单张控制在 250 KB 以下。
- 下载链接使用稳定文件名：`releases/latest/download/FilePilot-Setup.exe`。

## 关联

- 智枢 DeskPilot 下载：<https://github.com/liuxiaosheng85/filepilot/releases/latest>
- 随心笔记官网：<https://liuxiaosheng85.github.io/suixin-site/>

© 2026 晓笙同学技术开发团队
