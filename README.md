# 晓笙同学技术开发团队 · 官网

Xiaosheng Studio 的官方站点，纯静态 HTML / CSS / JavaScript，部署在 GitHub Pages。

- 线上地址：<https://liuxiaosheng85.github.io/xiaosheng-studio/>
- 当前版本：V2.0（2026-12-03）

## 目录结构

```
index.html                 团队主页（定位、代表产品、研发方向、动态、理念、团队）
products/index.html        产品中心（已发布产品 + 状态说明）
projects/deskpilot.html    智枢 DeskPilot 详情页
projects/suixin.html       随心笔记 FreeMind 详情页
ai-lab/index.html          AI Lab（研究方向与阶段，非产品目录）
updates/index.html         版本日志与工作室动态
about/index.html           关于工作室（理念、原则、方向、联系）
support/index.html         支持（下载、文档、FAQ、反馈）
assets/style.css           全站样式（设计变量 + 组件 + 响应式）
assets/app.js              导航、移动菜单、进场动画
assets/logo.svg            团队标志
shots/                     产品截图与二维码
docs/deskpilot-manual.html DeskPilot 完整使用手册
robots.txt / sitemap.xml   搜索引擎配置
```

没有构建步骤，没有前端框架；改完直接提交即可。

## 本地预览

```bash
cd xiaosheng-studio
python -m http.server 8791
```

打开 <http://127.0.0.1:8791/>。必须用 HTTP 打开，直接双击 `index.html` 时相对路径与菜单脚本可能不完整。

## 产品状态约定

| 状态 | class | 含义 |
| --- | --- | --- |
| 已发布 | `status released` | 可下载、可使用，页面必须给真实下载地址与版本 |
| 研究中 | `status research` | 有明确技术探索，无可用版本 |
| 原型 | `status prototype` | 有内部可运行原型，不承诺交付 |
| 构想 | `status concept` | 只有方向，不写具体能力 |

规则：

1. 未发布的版本不得标成「已发布」，也不写虚构的版本号、日期、测试数据或用户评价。
2. 测试数量、索引规模必须注明产品、版本与测试环境，例如「DeskPilot V1.5.2 开发机实测」。
3. 隐私表述统一使用「Local First · 本地优先，云端可选」；涉及云端 AI 时说明会发送必要内容。
4. 不展示未发布产品的实现细节与界面，避免被仿制；研究方向放在 AI Lab，用状态标签区分。

## 新增一款产品

1. 新建 `projects/<slug>.html`，复用 `projects/deskpilot.html` 的头部、导航、页脚与 `p-hero` / `why-grid` / `feature-row` / `spec-band` / `download-panel` 结构。
2. 在 `products/index.html` 和 `index.html#projects` 各加一张卡片（截图、定位、状态、版本、平台、下载）。
3. 导航下拉（`assets/app.js` 不含产品数据，需改 HTML 的 `.drop-panel`）加入口。
4. 加入 `sitemap.xml`，并检查下载链接使用 `releases/latest/download/<固定文件名>`。
5. 用下面的检查清单跑一遍桌面与手机宽度。

## 新增一条动态

在 `updates/index.html` 的版本列表顶部插入一条 `article.update-item`，写清产品、版本、日期、变更与已知问题；没有真实发布就不要写日期。

## 发布

```bash
git add -A
git commit -m "站点：..."
git push origin main
```

GitHub Pages 会在 1–2 分钟内重建。发布后至少检查：

- 首页、产品中心、两个详情页、AI Lab、动态、关于、支持均可打开；
- 下载链接返回 200，文件名与发布资产一致；
- 1440 / 1280 / 768 / 390 / 360 宽度无横向滚动；
- 控制台无报错、无 404 图片；
- 手机端汉堡菜单可展开/关闭，链接可点击。

## 已知限制

- 安装包未做代码签名，Windows SmartScreen 首次运行会提示。
- 站点无访问统计、评论、搜索与自定义域名。
- 随心笔记暂无独立在线文档，支持页只提供快速上手。


## 回滚

升级前的完整备份：`D:\个人智能文件管理系统\xiaosheng-studio_backup_v2pre_20261203.zip`。

Git 回滚（发布前版本 `179d04d`）：

```bash
git revert --no-edit db44fcc
git push origin main
```

或在确认不影响他人后强制回到升级前：

```bash
git reset --hard 179d04d
git push --force-with-lease origin main
```
