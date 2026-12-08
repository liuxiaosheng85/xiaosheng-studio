#!/usr/bin/env python3
"""
晓笙同学技术开发团队 · 产品影片渲染器（横屏 · 网页桌面版）

程序化生成 1920x1080 横屏产品视频：一块干净的电脑桌面 + 真实软件窗口 +
轻微运镜 + 系统通知式文案。无真人出镜，无录屏杂讯。

输出到 assets/media/：
    {key}-demo.mp4    1920x1080 母版
    {key}-web.mp4     1280x720  网页用
    {key}-poster.jpg  1280x720  首屏海报

用法:
    python scripts/render_desktop.py kexu
    python scripts/render_desktop.py all
"""
import math
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "media"

W, H = 1920, 1080
FPS = 30
FADE = 0.5

WIN_W, WIN_H = 1520, 950          # 窗口内容区（WIN_H 会按截图比例自动收紧）
WIN_H_MAX = 950
BAR_H = 44                         # 标题栏
WIN_X = (W - WIN_W) // 2
WIN_Y = 58
WIN_R = 14

INK = (14, 21, 32)
INK_2 = (30, 39, 54)
MUT = (92, 105, 124)
DIM = (139, 150, 166)
WHITE = (255, 255, 255)

JADE = (62, 224, 184)
SKY = (99, 168, 255)
VIOLET = (154, 140, 255)
AMBER = (255, 196, 107)

FONT_DIR = Path("C:/Windows/Fonts")
F_BOLD = str(FONT_DIR / "msyhbd.ttc")
F_BODY = str(FONT_DIR / "msyh.ttc")
F_MONO = str(FONT_DIR / "consola.ttf")
F_MONO_B = str(FONT_DIR / "consolab.ttf")

_font_cache = {}


def font(path, size):
    key = (path, size)
    if key not in _font_cache:
        _font_cache[key] = ImageFont.truetype(path, size)
    return _font_cache[key]


def clamp(v, lo=0.0, hi=1.0):
    return max(lo, min(hi, v))


def ease_out(p):
    p = clamp(p)
    return 1 - (1 - p) ** 3


def ease_in_out(p):
    p = clamp(p)
    return 3 * p * p - 2 * p * p * p


def lerp(a, b, p):
    return a + (b - a) * p


def mix(c1, c2, p):
    return tuple(int(lerp(c1[i], c2[i], p)) for i in range(3))


def darken(c, amount=0.42):
    return mix(c, (0, 0, 0), amount)


def spaced(draw, xy, text, fnt, fill, tracking=0, anchor="lm"):
    x, y = xy
    if anchor == "mm":
        widths = [draw.textlength(ch, font=fnt) for ch in text]
        total = sum(widths) + tracking * max(0, len(text) - 1)
        x -= total / 2
    for ch in text:
        draw.text((x, y), ch, font=fnt, fill=fill, anchor="lm")
        x += draw.textlength(ch, font=fnt) + tracking
    return x


# ----------------------------------------------------------------- background
def build_wallpaper():
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(H):
        p = y / (H - 1)
        c = mix((248, 250, 253), (226, 232, 242), p ** 1.1)
        d.line([(0, y), (W, y)], fill=c)

    blobs = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bd = ImageDraw.Draw(blobs)
    for cx, cy, r, color, alpha in [
        (250, 120, 520, JADE, 52),
        (1680, 80, 480, SKY, 48),
        (1500, 980, 560, VIOLET, 40),
        (300, 950, 480, SKY, 30),
    ]:
        bd.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color + (alpha,))
    blobs = blobs.filter(ImageFilter.GaussianBlur(190))
    img = Image.alpha_composite(img.convert("RGBA"), blobs)

    # very light top sheen + bottom shade so the window sits in a room
    shade = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shade)
    for y in range(H):
        a = int(18 * (y / H) ** 2)
        sd.line([(0, y), (W, y)], fill=(10, 18, 32, a))
    img = Image.alpha_composite(img, shade)
    return img.convert("RGB")


WALL = None


def cover(im, w, h, anchor="center"):
    scale = max(w / im.width, h / im.height)
    tw, th = int(math.ceil(im.width * scale)), int(math.ceil(im.height * scale))
    im = im.resize((tw, th), Image.LANCZOS)
    x = 0 if anchor == "left" else (tw - w) // 2
    y = (th - h) // 2
    return im.crop((x, y, x + w, y + h))


# -------------------------------------------------------------------- window
_shadow_cache = {}


def soft_shadow(w, h, radius, blur=48, spread=0, alpha=120, dy=22):
    key = (w, h, radius, blur, spread, alpha, dy)
    if key in _shadow_cache:
        return _shadow_cache[key]
    pad = blur * 2 + spread
    sh = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(sh)
    d.rounded_rectangle(
        [pad - spread, pad - spread + dy, pad + w + spread, pad + h + spread + dy],
        radius=radius + spread, fill=(12, 20, 34, alpha),
    )
    sh = sh.filter(ImageFilter.GaussianBlur(blur))
    _shadow_cache[key] = (sh, pad)
    return _shadow_cache[key]


def build_window(key, cfg, shot):
    src = Image.open(shot["image"]).convert("RGB")
    src = ImageEnhance.Brightness(src).enhance(1.05)
    src = ImageEnhance.Contrast(src).enhance(1.02)
    src = cover(src, WIN_W, WIN_H, anchor="left")

    win = Image.new("RGBA", (WIN_W, BAR_H + WIN_H), (0, 0, 0, 0))
    bar = Image.new("RGB", (WIN_W, BAR_H), (12, 16, 23))
    win.paste(bar, (0, 0))
    win.paste(src, (0, BAR_H))

    d = ImageDraw.Draw(win)

    # traffic lights
    for i, color in enumerate([(255, 95, 87), (254, 188, 46), (40, 200, 64)]):
        cx = 22 + i * 20
        d.ellipse([cx - 5.5, BAR_H / 2 - 5.5, cx + 5.5, BAR_H / 2 + 5.5], fill=color)

    d.text((WIN_W / 2, BAR_H / 2 - 1), shot["page"], font=font(F_BODY, 13),
           fill=(168, 180, 196), anchor="mm")
    d.text((WIN_W - 20, BAR_H / 2 - 1), cfg["version"], font=font(F_MONO, 11),
           fill=(120, 132, 150), anchor="rm")

    d.line([(0, BAR_H - 1), (WIN_W, BAR_H - 1)], fill=(255, 255, 255, 20), width=1)

    mask = Image.new("L", win.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, win.width - 1, win.height - 1],
                                           radius=WIN_R, fill=255)
    win.putalpha(mask)

    sh, pad = soft_shadow(WIN_W, BAR_H + WIN_H, WIN_R, blur=54, spread=-6, alpha=110, dy=26)
    return win, sh, pad


def draw_menu_bar(img, cfg):
    d = ImageDraw.Draw(img)
    bar = Image.new("RGBA", (W, 34), (255, 255, 255, 176))
    img.alpha_composite(bar, (0, 0))
    d.line([(0, 33), (W, 33)], fill=(15, 23, 36, 26), width=1)

    # brand mark
    tile = 16
    tx, ty = 24, 9
    d.rounded_rectangle([tx, ty, tx + tile, ty + tile], radius=5, fill=INK)
    d.text((tx + tile / 2, ty + tile / 2 - 1), cfg["monogram"], font=font(F_BOLD, 10),
           fill=cfg["accent"], anchor="mm")
    d.text((tx + tile + 8, 17), "晓笙同学技术开发团队", font=font(F_BOLD, 13), fill=INK, anchor="lm")
    x = tx + tile + 8 + d.textlength("晓笙同学技术开发团队", font=font(F_BOLD, 13)) + 22
    for item in ["产品", "文档", "支持"]:
        d.text((x, 17), item, font=font(F_BODY, 12), fill=(70, 84, 102), anchor="lm")
        x += d.textlength(item, font=font(F_BODY, 12)) + 18

    # right status
    cn, en = "本地优先", "  ·  LOCAL FIRST"
    f_cn, f_en = font(F_BODY, 11), font(F_MONO, 10)
    en_w = d.textlength(en, font=f_en)
    d.text((W - 28, 17), en, font=f_en, fill=(96, 110, 128), anchor="rm")
    d.text((W - 28 - en_w, 17), cn, font=f_cn, fill=(96, 110, 128), anchor="rm")


def build_desktop(cfg, shot):
    img = (WALL or build_wallpaper()).copy().convert("RGBA")
    win, sh, pad = build_window("x", cfg, shot)
    img.alpha_composite(sh, (WIN_X - pad, WIN_Y - pad))
    img.alpha_composite(win, (WIN_X, WIN_Y))
    draw_menu_bar(img, cfg)
    return img


# --------------------------------------------------------------------- toast
def build_toast(cfg, shot):
    tw, th = 470, 118
    pad = 40
    card = Image.new("RGBA", (tw + pad * 2, th + pad * 2), (0, 0, 0, 0))
    sh = Image.new("RGBA", card.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    sd.rounded_rectangle([pad - 2, pad + 8, pad + tw + 2, pad + th + 14], radius=18,
                         fill=(12, 20, 34, 96))
    sh = sh.filter(ImageFilter.GaussianBlur(26))
    card.alpha_composite(sh, (0, 0))

    d = ImageDraw.Draw(card)
    d.rounded_rectangle([pad, pad, pad + tw, pad + th], radius=16, fill=(255, 255, 255, 246),
                        outline=(18, 28, 44, 26), width=1)

    icon = 38
    ix, iy = pad + 20, pad + 22
    d.rounded_rectangle([ix, iy, ix + icon, iy + icon], radius=11, fill=cfg["accent"])
    d.text((ix + icon / 2, iy + icon / 2 - 1), cfg["monogram"], font=font(F_BOLD, 19),
           fill=(8, 14, 20), anchor="mm")

    tx = ix + icon + 16
    spaced(d, (tx, pad + 22), shot["kicker"], font(F_MONO_B, 10), darken(cfg["accent"], .28), 2)
    d.text((tx, pad + 46), shot["title"], font=font(F_BOLD, 22), fill=INK, anchor="lm")
    d.text((tx, pad + 78), shot["sub"], font=font(F_BODY, 13), fill=MUT, anchor="lm")

    # accent hairline on the left edge
    d.rounded_rectangle([pad + 1, pad + 16, pad + 4, pad + th - 16], radius=2,
                        fill=cfg["accent"] + (255,))
    return card, pad, tw, th


# -------------------------------------------------------------------- cursor
ARROW = [(0, 0), (0, 24), (5.8, 18.8), (9.4, 27), (12.6, 25.4), (9.1, 17.3), (15.8, 16.8)]


def draw_cursor(img, x, y, scale=1.0):
    pts = [(int(x + px * scale), int(y + py * scale)) for px, py in ARROW]
    d = ImageDraw.Draw(img)
    d.polygon(pts, fill=(255, 255, 255, 255), outline=(20, 28, 40, 255), width=2)
    d.line([pts[0], (pts[0][0], pts[0][1] + int(24 * scale))], fill=(20, 28, 40, 255), width=2)


def draw_click(img, x, y, p):
    if p <= 0 or p >= 1:
        return
    r = 10 + 26 * ease_out(p)
    a = int(150 * (1 - p))
    d = ImageDraw.Draw(img)
    d.ellipse([x - r, y - r, x + r, y + r], outline=(99, 168, 255, a), width=3)


# -------------------------------------------------------------------- scenes
def draw_intro(img, d, cfg, scene, t, dur):
    p = ease_out(t / 0.85)
    a = int(255 * p)
    dy = int(lerp(22, 0, p))

    cx, cy = W / 2, 452
    tile = 96
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    ld.rounded_rectangle([cx - tile / 2, cy - tile / 2 + dy, cx + tile / 2, cy + tile / 2 + dy],
                         radius=26, fill=cfg["accent"] + (a,))
    ld.text((cx, cy + dy - 3), cfg["monogram"], font=font(F_BOLD, 48),
            fill=(8, 14, 20, a), anchor="mm")
    img.alpha_composite(layer)

    d.text((cx, cy + 92 + dy), cfg["name"], font=font(F_BOLD, 74), fill=INK + (a,), anchor="mm")
    spaced(d, (cx, cy + 154 + dy), cfg["en"], font(F_MONO_B, 17),
           darken(cfg["accent"], .3) + (a,), 5, anchor="mm")
    d.text((cx, cy + 216 + dy), cfg["tagline"], font=font(F_BODY, 26), fill=MUT + (a,), anchor="mm")

    d.text((cx, 858), cfg["version"], font=font(F_MONO, 13), fill=DIM + (a,), anchor="mm")


def draw_outro(img, d, cfg, scene, t, dur):
    p = ease_out(t / 0.85)
    a = int(255 * p)
    dy = int(lerp(20, 0, p))

    cx = W / 2
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    tile = 74
    ld.rounded_rectangle([cx - tile / 2, 268 - tile / 2 + dy, cx + tile / 2, 268 + tile / 2 + dy],
                         radius=20, fill=cfg["accent"] + (a,))
    ld.text((cx, 265 + dy), cfg["monogram"], font=font(F_BOLD, 36),
            fill=(8, 14, 20, a), anchor="mm")
    img.alpha_composite(layer)

    d.text((cx, 356 + dy), cfg["outro_title"], font=font(F_BOLD, 54), fill=INK + (a,), anchor="mm")
    spaced(d, (cx, 408 + dy), cfg["outro_sub"], font(F_MONO, 13),
           darken(cfg["accent"], .25) + (a,), 4, anchor="mm")

    d.text((cx, 488 + dy), cfg["outro_line"], font=font(F_BODY, 20), fill=MUT + (a,), anchor="mm")
    d.text((cx, 536 + dy), cfg["url"], font=font(F_MONO_B, 20), fill=INK_2 + (a,), anchor="mm")

    pill_w, pill_h = 320, 52
    px, py = cx - pill_w / 2, 594 + dy
    d.rounded_rectangle([px, py, px + pill_w, py + pill_h], radius=999, fill=INK + (a,))
    d.text((cx, py + pill_h / 2 - 1), cfg["outro_cta"], font=font(F_BODY, 15),
           fill=(245, 249, 253, a), anchor="mm")


def build_shot_scene(cfg, shot):
    base = build_desktop(cfg, shot)
    toast, tpad, tw, th = build_toast(cfg, shot)
    shot["_toast"] = toast
    shot["_toast_pos"] = (W - 64 - tw - tpad, H - 60 - th - tpad)
    return base


# ------------------------------------------------------------------ compose
def frame_for(scene, cfg, now, local, dur):
    img = scene["_base"].copy()

    if scene["kind"] in ("intro", "outro"):
        scene["draw"](img, ImageDraw.Draw(img), cfg, scene, local, dur)
        return img

    # toast slides in
    tp = ease_out((local - 0.35) / 0.5)
    if tp > 0:
        toast = scene["_toast"]
        tx, ty = scene["_toast_pos"]
        layer = toast.copy()
        if tp < 1:
            layer.putalpha(layer.getchannel("A").point(lambda v: int(v * tp)))
            ty += int((1 - tp) * 18)
        img.alpha_composite(layer, (tx, ty))

    # cursor travels then clicks
    cp = ease_in_out((local - 0.6) / 1.15)
    if cp > 0:
        wx, wy = scene["_target"]
        sx, sy = wx - 300, wy + 190
        cx = lerp(sx, wx, cp)
        cy = lerp(sy, wy, cp)
        draw_cursor(img, cx, cy)
        draw_click(img, wx, wy, (local - 1.72) / 0.55)
    return img


def render(cfg, frames_dir):
    global WALL
    if WALL is None:
        WALL = build_wallpaper()

    timeline = []
    t = 0.0
    for scene in cfg["scenes"]:
        timeline.append((t, scene["dur"], scene))
        t += scene["dur"]
    total = t

    for i in range(int(round(total * FPS))):
        now = i / FPS

        idx = 0
        for n, (start, dur, _) in enumerate(timeline):
            if now >= start:
                idx = n
        start, dur, scene = timeline[idx]
        local = now - start + FADE

        img = frame_for(scene, cfg, now, local, dur)
        if idx + 1 < len(timeline) and now > start + dur - FADE:
            nstart, ndur, nscene = timeline[idx + 1]
            nimg = frame_for(nscene, cfg, now, now - nstart + FADE, ndur)
            img = Image.blend(img, nimg, ease_in_out((now - (start + dur - FADE)) / FADE))

        # slow push-in on the whole desktop
        s = 1 + 0.02 * (now / total)
        cw, ch = int(W / s), int(H / s)
        x0, y0 = (W - cw) // 2, (H - ch) // 2
        img = img.crop((x0, y0, x0 + cw, y0 + ch)).resize((W, H), Image.LANCZOS)

        d = ImageDraw.Draw(img)

        # progress: bottom segmented hairline
        n_seg = len(timeline)
        gap = 6
        seg = (W - gap * (n_seg - 1)) / n_seg
        for n, (s0, du, _) in enumerate(timeline):
            x0 = n * (seg + gap)
            d.rectangle([x0, H - 3, x0 + seg, H], fill=(15, 24, 40, 22))
            filled = clamp((now - s0) / du)
            if filled > 0:
                d.rectangle([x0, H - 3, x0 + seg * filled, H], fill=cfg["accent"] + (190,))

        fade = min(1.0, now / 0.2, max(0.0, (total - now) / 0.45))
        if fade < 1:
            # 与站点深色背景一致，避免网页里自动播放时闪一帧纯白
            edge = Image.new("RGBA", (W, H), (6, 7, 11, 255))
            img = Image.blend(edge, img, fade)

        img.convert("RGB").save(frames_dir / f"{i:05d}.jpg", quality=93, subsampling=1)

    return total


def encode(frames_dir, out_path, size=None, crf=20):
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
           "-framerate", str(FPS), "-i", str(frames_dir / "%05d.jpg")]
    if size:
        cmd += ["-vf", f"scale={size[0]}:{size[1]}:flags=lanczos"]
    cmd += ["-c:v", "libx264", "-preset", "slow", "-crf", str(crf),
            "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out_path)]
    subprocess.run(cmd, check=True)


# -------------------------------------------------------------------- config
CFG = {
    "deskpilot": {
        "name": "智枢 DeskPilot",
        "en": "PERSONAL AI DESKTOP",
        "tagline": "把一百万份文件，变成一句话的距离。",
        "version": "V1.5.2",
        "monogram": "智",
        "accent": JADE,
        "outro_title": "本地优先，云端可选",
        "outro_sub": "LOCAL FIRST  ·  BY DESIGN",
        "outro_line": "1,138,331 份本地索引  ·  22 个可调用工具  ·  395 项自动化测试",
        "url": "github.com/liuxiaosheng85/filepilot/releases",
        "outro_cta": "下载  ·  285 MB",
    },
    "suixin": {
        "name": "随心笔记 FreeMind",
        "en": "LOCAL KNOWLEDGE BASE",
        "tagline": "想法、计划与人脉，都留在自己手里。",
        "version": "V1.03",
        "monogram": "随",
        "accent": AMBER,
        "outro_title": "第二大脑，不必上云",
        "outro_sub": "YOUR NOTES  ·  YOUR MACHINE",
        "outro_line": "笔记 / 计划 / 人脉 / AI 四模块  ·  7 份每日备份  ·  5 套主题",
        "url": "github.com/liuxiaosheng85/suixin-site/releases",
        "outro_cta": "下载  ·  461 MB",
    },
    "kexu": {
        "name": "客序 KeXu",
        "en": "LIGHTWEIGHT CRM",
        "tagline": "从一条线索，到一笔回款。",
        "version": "V0.1.0",
        "monogram": "客",
        "accent": VIOLET,
        "outro_title": "小团队的生意，也有秩序",
        "outro_sub": "LIGHTWEIGHT  ·  PRIVATE  ·  FAST",
        "outro_line": "客户 / 线索 / 跟进 / 订单 / 报表  ·  四角色数据隔离",
        "url": "liuxiaosheng85.github.io/xiaosheng-studio",
        "outro_cta": "下载  ·  3.9 MB",
    },
}

SHOTS = {
    "deskpilot": [
        {"kicker": "01  /  INSTANT SEARCH", "title": "文件、正文、语义，一秒命中",
         "sub": "输入一句话，79 条结果 0.00 秒返回，全程不联网",
         "sources": ["shots/filepilot-search.jpg"],
         "page": "全局搜索", "target": (0.34, 0.22)},
        {"kicker": "02  /  SPACE ANALYSIS", "title": "谁在占着你的硬盘",
         "sub": "大文件、重复文件、空目录，一次看清",
         "sources": ["FilePilot-v1.5.2/FilePilot/docs/screenshots/space_dark.png"],
         "page": "空间分析", "target": (0.55, 0.33)},
        {"kicker": "03  /  AUTOMATION", "title": "说一次，之后自动运行",
         "sub": "定时整理、自动备份、变更监听，规则写清楚就行",
         "sources": ["FilePilot-v1.5.2/FilePilot/docs/screenshots/automation_dark.png"],
         "page": "自动化", "target": (0.30, 0.58)},
        {"kicker": "04  /  SAFE BY DEFAULT", "title": "先预览，再动手",
         "sub": "所有写操作先出方案，L0–L4 权限随时可撤销",
         "sources": ["FilePilot-v1.5.2/FilePilot/docs/screenshots/organize_dark.png"],
         "page": "整理与备份", "target": (0.62, 0.68)},
    ],
    "suixin": [
        {"kicker": "01  /  NOTES", "title": "笔记，是第二大脑",
         "sub": "Markdown 与富文本同屏，双向链接把碎片连成体系",
         "sources": ["SuiXinNotes-v1.02/marketing/screenshots/01_notes_preview.png"],
         "page": "笔记", "target": (0.30, 0.26)},
        {"kicker": "02  /  LOCAL AI", "title": "AI 读得懂你的上下文",
         "sub": "接入 Ollama 本地模型，不上传一行笔记",
         "sources": ["SuiXinNotes-v1.02/marketing/screenshots/07_ai_panel.png"],
         "page": "AI 助手", "target": (0.62, 0.42)},
        {"kicker": "03  /  PLANNING", "title": "计划落到日历上",
         "sub": "待办、日历、习惯、倒数日，一页看清这一周",
         "sources": ["SuiXinNotes-v1.02/marketing/screenshots/03_plan_calendar.png"],
         "page": "计划", "target": (0.45, 0.36)},
        {"kicker": "04  /  PEOPLE", "title": "人脉与组织，一张图",
         "sub": "联系人、组织架构、互动记录，vCard / CSV 随时带走",
         "sources": ["SuiXinNotes-v1.02/marketing/screenshots/06_contacts_org.png"],
         "page": "人脉", "target": (0.34, 0.52)},
    ],
    "kexu": [
        {"kicker": "01  /  DASHBOARD", "title": "今天的生意，一屏看懂",
         "sub": "客户、线索、待办、回款，打开就知道先做哪件",
         "sources": ["KeXu-v0.1.0/KeXu/docs/marketing/admin/dashboard-dark.jpg"],
         "page": "经营看板", "target": (0.52, 0.30)},
        {"kicker": "02  /  LEADS", "title": "线索不再躺在微信里",
         "sub": "录入、分配、跟进、转化，每一步都有记录",
         "sources": ["KeXu-v0.1.0/KeXu/docs/marketing/sales/leads-dark.jpg"],
         "page": "线索", "target": (0.34, 0.60)},
        {"kicker": "03  /  ORDERS", "title": "订单与回款，笔笔清楚",
         "sub": "订单、产品、收款、欠款联动，月底不用翻表格",
         "sources": ["KeXu-v0.1.0/KeXu/docs/marketing/manager/orders-dark.jpg"],
         "page": "订单", "target": (0.58, 0.48)},
        {"kicker": "04  /  REPORTS", "title": "老板要的报表，自己会说话",
         "sub": "客户结构、线索来源、成交趋势，四角色各看各的",
         "sources": ["KeXu-v0.1.0/KeXu/docs/marketing/boss/reports-dark.jpg"],
         "page": "报表", "target": (0.62, 0.62)},
    ],
}


def resolve_image(key, src):
    local = ROOT / "shots" / src.split("/")[-1]
    if local.exists():
        return str(local)
    return str(ROOT.parent / src)


def run(key):
    global WALL, WIN_H, WIN_Y
    if WALL is None:
        WALL = build_wallpaper()

    cfg = CFG[key]
    # 窗口高度贴合源图比例：16:10 用满 950，16:9 收到 855，左右不裁切
    first = Image.open(resolve_image(key, SHOTS[key][0]["sources"][0]))
    WIN_H = min(WIN_H_MAX, int(round(WIN_W * first.height / first.width)))
    WIN_Y = (H - (BAR_H + WIN_H)) // 2
    scenes = [{"kind": "intro", "dur": 2.6, "draw": draw_intro}]
    for i, s in enumerate(SHOTS[key]):
        s = dict(s)
        s["dur"] = 4.0
        s["kind"] = "shot"
        s["image"] = resolve_image(key, s["sources"][0])
        # title bar page label + absolute click target inside the window
        s["_target"] = (WIN_X + s["target"][0] * WIN_W,
                        WIN_Y + BAR_H + s["target"][1] * WIN_H)
        s["_base"] = build_shot_scene(cfg, s)
        scenes.append(s)
    scenes.append({"kind": "outro", "dur": 3.4, "draw": draw_outro, "_base": None})
    cfg = dict(cfg)
    cfg["scenes"] = scenes

    # intro / outro share the same clean desktop
    wallpaper_scene = (WALL or build_wallpaper()).copy().convert("RGBA")
    draw_menu_bar(wallpaper_scene, cfg)
    scenes[0]["_base"] = wallpaper_scene
    scenes[-1]["_base"] = wallpaper_scene.copy()

    OUT.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix=f"desk-{key}-"))
    try:
        total = render(cfg, tmp)
        print(f"  frames: {int(round(total * FPS))}  ({total:.1f}s)")
        full = OUT / f"{key}-demo.mp4"
        web = OUT / f"{key}-web.mp4"
        encode(tmp, full, crf=20)
        encode(tmp, web, size=(1280, 720), crf=26)
        poster = OUT / f"{key}-poster.jpg"
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                        "-ss", "3.2", "-i", str(full), "-frames:v", "1",
                        "-vf", "scale=1280:-1", str(poster)], check=True)
        for p in (full, web, poster):
            print(f"  {p.name}: {p.stat().st_size / 1e6:.2f} MB")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    keys = list(SHOTS) if which == "all" else [which]
    for k in keys:
        print(f"rendering {k} ...")
        run(k)
