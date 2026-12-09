# 晓笙同学技术开发团队 · 官网

Xiaosheng Studio 的官方站点，纯静态 HTML / CSS / JavaScript，部署在 GitHub Pages。

- 线上地址：<https://liuxiaosheng85.github.io/xiaosheng-studio/>
- 当前版本：V3.1（2026-12-09）

## 目录结构

```
index.html                 团队主页（100+ 团队、产品影片轮播、四款产品、交付标准、动态、联系）
products/index.html        产品中心（四款已发布产品 + 共同交付标准）
projects/deskpilot.html    智枢 DeskPilot 详情页
projects/suixin.html       随心笔记 FreeMind 详情页
projects/kexu.html         客序 KeXu 详情页
projects/agenthub.html     AgentHub 详情页（AI 资源管理中心）
ai-lab/index.html          AI Lab（研究方向与阶段，非产品目录）
updates/index.html         版本日志与工作室动态
about/index.html           团队（规模、分工、工作方式、联系）
support/index.html         支持（下载、文档、FAQ、反馈）
assets/style.css           全站样式（设计变量 + 组件 + 响应式）
assets/app.js              导航、移动菜单、进场动画、产品影片轮播
assets/media/              产品影片（横屏 1080p / 720p + 海报，官网用）
assets/media/social/       自媒体竖屏影片（1080×1920 / 720×1280，抖音等）
assets/logo.svg            团队标志
shots/                     产品截图与二维码
docs/                      三款产品的使用手册（AgentHub 见支持页快速上手）
scripts/render_desktop.py  网页横屏产品影片渲染脚本（Pillow + ffmpeg）
scripts/render_video.py    自媒体竖屏产品影片渲染脚本
robots.txt / sitemap.xml   搜索引擎配置
```

没有构建步骤，没有前端框架；改完直接提交即可。

## 本地预览

```bash
cd xiaosheng-studio
python -m http.server 8791
```

打开 <http://127.0.0.1:8791/>。必须用 HTTP 打开，直接双击 `index.html` 时相对路径与菜单脚本可能不完整。

## 产品影片

站内使用两套影片，互不替代：

| 用途 | 脚本 | 画面 | 输出目录 |
| --- | --- | --- | --- |
| 官网轮播 / 产品页 | `scripts/render_desktop.py` | 1920×1080 横屏电脑桌面 | `assets/media/` |
| 抖音 / 视频号 / 小红书 | `scripts/render_video.py` | 1080×1920 竖屏 | `assets/media/social/` |

两套都是「真实截图 + 排版 + 缓慢运镜」，不使用真人讲解。网页版把截图放进一块干净的桌面：
浅色壁纸、系统菜单栏、深色应用窗口、通知式文案卡与鼠标点击，不加录屏杂讯。

```bash
python scripts/render_desktop.py all     # 网页横屏，三款一起渲染，约 3 分钟
python scripts/render_desktop.py kexu    # 只重渲染一款

python scripts/render_video.py all       # 自媒体竖屏，约 2 分钟
python scripts/render_video.py kexu
```

依赖 Pillow 与 ffmpeg；源截图、文案、主色分别写在两个脚本的 `SHOTS` / `CFG` 里。输出：

网页横屏（`assets/media/`）

- `<key>-demo.mp4`：1920×1080、30fps、约 22 秒、无音轨、crf20
- `<key>-web.mp4`：1280×720、crf26，网页实际加载这一份
- `<key>-poster.jpg`：1280×720 首帧海报，`<video poster>` 使用

自媒体竖屏（`assets/media/social/`）

- `<key>-demo.mp4`：1080×1920、约 22 秒、crf20
- `<key>-web.mp4`：720×1280、crf27
- `<key>-poster.jpg`：540×960

横屏截图窗口按 1520×950 裁切，源图被等比放大后**从左侧对齐裁切**，避免把应用左侧导航切掉。
改完视频记得同步更新页面里的时长、体积与截图顺序，避免文案和影片对不上。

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

1. 新建 `projects/<slug>.html`，复用 `projects/deskpilot.html` 的头部、导航、页脚与 `p-hero` / `feature-grid` / `spec-band` / `download-panel` 结构。
2. 在 `products/index.html` 和 `index.html#products` 各加一张卡片（截图、定位、状态、版本、平台、下载）。
3. 在 `index.html#reel` 增加一支影片与一个标签，并在 `projects/<slug>.html` 放入同一支 `video`。
4. 导航下拉（`assets/app.js` 不含产品数据，需改 HTML 的 `.drop-panel`）加入口。
5. 加入 `sitemap.xml`，并检查下载链接使用 `releases/latest/download/<固定文件名>`。
6. 用下面的检查清单跑一遍桌面与手机宽度。

## 版本与校验（单一事实来源）

官网所有版本号、发布日期、安装包大小与 SHA-256 统一记录在 `assets/products.json`。
改版本时先改它，再同步页面，最后运行：

```bash
python scripts/check_releases.py
```

脚本会核对首页、产品中心、三个产品页、支持页、动态页上的版本 / 字节数 / SHA-256，
并检查站内安装包（客序）的实际哈希。输出 `OK` 才允许发布；不一致时列出具体页面并以退出码 1 结束。
产品详情页的「下载」面板与支持页的校验表都由这份数据派生，新增产品时一并补充。

## 新增一条动态

在 `updates/index.html` 的版本列表顶部插入一条 `article.update-item`，写清产品、版本、日期、变更与已知问题；没有真实发布就不要写日期。

## 发布

```bash
git add -A
git commit -m "站点：..."
git push origin main
```

GitHub Pages 会在 1–2 分钟内重建。发布后至少检查：

- 首页、产品中心、三个详情页、AI Lab、动态、团队、支持均可打开；
- 下载链接返回 200，文件名与发布资产一致；
- 1440 / 1280 / 768 / 390 / 360 宽度无横向滚动；
- 控制台无报错、无 404 图片；
- 手机端汉堡菜单可展开/关闭，链接可点击；
- 首页影片可自动轮播，切换标签后只播放当前一支。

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
