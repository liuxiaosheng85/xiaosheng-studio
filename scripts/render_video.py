#!/usr/bin/env python3
"""
晓笙同学技术开发团队 · 产品影片渲染器（竖屏 · 自媒体版）
程序化生成 1080x1920 竖屏产品视频：截图 + 排版 + 运镜，无真人出镜。
输出到 assets/media/social/，供抖音 / 视频号 / 小红书等平台使用。

网页版（横屏桌面演示）见 scripts/render_desktop.py。

用法:
    python scripts/render_video.py deskpilot
    python scripts/render_video.py all
"""
import math
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "media" / "social"
W, H = 1080, 1920
FPS = 30
FADE = 0.5

JADE = (62, 224, 184)
SKY = (99, 168, 255)
VIOLET = (154, 140, 255)
AMBER = (255, 196, 107)
WHITE = (238, 242, 247)
MUTED = (154, 166, 182)
DIM = (104, 117, 138)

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


# ---------------------------------------------------------------- background
def build_background():
    img = Image.new("RGB", (W, H), (6, 7, 11))
    px = img.load()
    for y in range(H):
        for x in range(0, W, 2):
            # vertical falloff + two soft light sources
            g1 = math.exp(-(((x - 140) ** 2) / (2 * 620 ** 2) + ((y - 120) ** 2) / (2 * 760 ** 2)))
            g2 = math.exp(-(((x - 980) ** 2) / (2 * 560 ** 2) + ((y - 260) ** 2) / (2 * 620 ** 2)))
            g3 = math.exp(-(((x - 540) ** 2) / (2 * 700 ** 2) + ((y - 1750) ** 2) / (2 * 500 ** 2)))
            r = 6 + 16 * g1 + 10 * g2 + 12 * g3
            g = 7 + 44 * g1 + 26 * g2 + 18 * g3
            b = 11 + 40 * g1 + 58 * g2 + 34 * g3
            px[x, y] = (int(r), int(g), int(b))
            if x + 1 < W:
                px[x + 1, y] = (int(r), int(g), int(b))

    grid = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grid)
    step = 90
    for x in range(0, W, step):
        gd.line([(x, 0), (x, H)], fill=(255, 255, 255, 9), width=1)
    for y in range(0, H, step):
        gd.line([(0, y), (W, y)], fill=(255, 255, 255, 9), width=1)
    img = Image.alpha_composite(img.convert("RGBA"), grid).convert("RGB")

    # vignette
    vig = Image.new("L", (W, H), 0)
    vd = ImageDraw.Draw(vig)
    vd.ellipse([-W * 0.35, -H * 0.2, W * 1.35, H * 1.15], fill=255)
    vig = vig.filter(ImageFilter.GaussianBlur(180))
    dark = Image.new("RGB", (W, H), (0, 0, 0))
    img = Image.composite(img, dark, vig)
    return img


BASE = None
GRAD_CACHE = {}


def gradient_canvas(colors):
    key = tuple(colors)
    if key in GRAD_CACHE:
        return GRAD_CACHE[key]
    g = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(g)
    for x in range(W):
        p = x / (W - 1)
        if p < 0.55:
            q = p / 0.55
            c = tuple(int(lerp(colors[0][i], colors[1][i], q)) for i in range(3))
        else:
            q = (p - 0.55) / 0.45
            c = tuple(int(lerp(colors[1][i], colors[2][i], q)) for i in range(3))
        d.line([(x, 0), (x, H)], fill=c)
    GRAD_CACHE[key] = g
    return g


def gradient_text(img, xy, text, fnt, colors, anchor="la"):
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).text(xy, text, font=fnt, fill=255, anchor=anchor)
    img.paste(gradient_canvas(colors), (0, 0), mask)


def spaced(draw, xy, text, fnt, fill, tracking=0, anchor_left=True):
    """Draw text with letter spacing. xy is the left baseline-top."""
    x, y = xy
    if not anchor_left:
        widths = [draw.textlength(ch, font=fnt) for ch in text]
        total = sum(widths) + tracking * max(0, len(text) - 1)
        x -= total / 2
    for ch in text:
        draw.text((x, y), ch, font=fnt, fill=fill)
        x += draw.textlength(ch, font=fnt) + tracking
    return x


# --------------------------------------------------------------------- cards
_card_cache = {}
_shadow_cache = {}


def rounded_card(path, width, radius=22):
    key = (path, width, radius)
    if key in _card_cache:
        return _card_cache[key]
    src = Image.open(path).convert("RGB")
    src = ImageEnhance.Brightness(src).enhance(1.08)
    src = ImageEnhance.Contrast(src).enhance(1.03)
    h = int(width * src.height / src.width)
    src = src.resize((width, h), Image.LANCZOS)
    mask = Image.new("L", (width, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, width - 1, h - 1], radius=radius, fill=255)
    card = src.convert("RGBA")
    card.putalpha(mask)
    _card_cache[key] = card
    return card


def card_shadow(w, h, radius=22):
    key = (w, h, radius)
    if key in _shadow_cache:
        return _shadow_cache[key]
    pad = 90
    sh = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(sh)
    d.rounded_rectangle([pad, pad + 26, pad + w, pad + h + 26], radius=radius, fill=(0, 0, 0, 235))
    sh = sh.filter(ImageFilter.GaussianBlur(34))
    _shadow_cache[key] = (sh, pad)
    return _shadow_cache[key]


_glow_cache = {}


def glow(color, size=900, alpha=90):
    key = (color, size, alpha)
    if key in _glow_cache:
        return _glow_cache[key]
    g = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(g)
    steps = 26
    for i in range(steps, 0, -1):
        p = i / steps
        r = size * 0.5 * p
        a = int(alpha * (1 - p) ** 2.1)
        d.ellipse([size / 2 - r, size / 2 - r, size / 2 + r, size / 2 + r], fill=color + (a,))
    g = g.filter(ImageFilter.GaussianBlur(40))
    _glow_cache[key] = g
    return g


def paste_alpha(base, layer, xy):
    base.alpha_composite(layer, (int(xy[0]), int(xy[1])))


def monogram(img, x, y, size, char, accent, alpha=255):
    tile = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(tile)
    d.rounded_rectangle([0, 0, size - 1, size - 1], radius=int(size * 0.24),
                        fill=(14, 18, 26, alpha), outline=accent + (int(alpha * 0.5),), width=2)
    f = font(F_BOLD, int(size * 0.46))
    d.text((size / 2, size / 2 - size * 0.02), char, font=f, fill=accent + (alpha,), anchor="mm")
    img.alpha_composite(tile, (int(x), int(y)))


# -------------------------------------------------------------------- scenes
def draw_intro(img, d, cfg, sc, t, dur):
    p = ease_out(t / 0.9)
    dy = int(lerp(26, 0, p))
    a = int(255 * p)
    accent = cfg["accent"]

    paste_alpha(img, glow(accent, 1100, 80), (W / 2 - 550, 300))

    spaced(d, (90, 292 + dy), "PRODUCT FILM  /  " + cfg["index"], font(F_MONO_B, 20), accent + (a,), 4)
    d.line([(90, 338 + dy), (90 + 84 * ease_out(t / 0.8), 338 + dy)], fill=accent + (a,), width=2)

    monogram(img, 90, 470 + dy, 108, cfg["monogram"], accent, a)

    y = 648 + dy
    for i, line in enumerate(cfg["name_lines"]):
        gradient_text(img, (86, y + i * 112), line, font(F_BOLD, 100),
                      (WHITE, cfg["accent"], cfg["accent2"]))

    en_y = y + len(cfg["name_lines"]) * 112 + 22
    spaced(d, (90, en_y), cfg["en"].upper(), font(F_MONO_B, 26), (200, 210, 222, a), 7)

    ty = en_y + 78
    for i, line in enumerate(cfg["tagline_lines"]):
        d.text((90, ty + i * 58), line, font=font(F_BODY, 40), fill=MUTED + (a,))

    d.text((90, 1596), cfg["version"], font=font(F_MONO, 22), fill=DIM + (a,))
    d.text((90, 1636), cfg["platform"], font=font(F_MONO, 22), fill=DIM + (a,))

    # faint giant index number
    d.text((W - 64, 1720), cfg["index"], font=font(F_BOLD, 360), fill=(255, 255, 255, 10), anchor="rs")


def draw_shot(img, d, cfg, sc, t, dur):
    accent = sc["accent"]
    p = ease_out((t - 0.05) / 0.75)
    a = int(255 * p)
    dy = int(lerp(34, 0, p))

    # top copy
    x = 78
    spaced(d, (x, 224 + dy), sc["kicker"], font(F_MONO_B, 20), accent + (a,), 4)
    d.line([(x, 268 + dy), (x + 64 * ease_out(t / 0.7), 268 + dy)], fill=accent + (a,), width=2)

    y = 306 + dy
    lines = sc["title"].split("\n")
    for i, line in enumerate(lines):
        d.text((x, y + i * 82), line, font=font(F_BOLD, 68), fill=WHITE + (a,))

    sub_y = y + len(lines) * 82 + 18
    for i, line in enumerate(sc["sub"].split("\n")):
        d.text((x, sub_y + i * 42), line, font=font(F_BODY, 27), fill=MUTED + (a,))

    # chapter number, top right
    d.text((W - 74, 224), sc["num"], font=font(F_MONO_B, 22), fill=(255, 255, 255, 40), anchor="ra")

    # ghost chapter numeral, lower right
    d.text((W - 58, 1690), sc["num"][:2], font=font(F_BOLD, 300),
           fill=(255, 255, 255, 9), anchor="rs")

    # card
    card = sc["_card"]
    zoom = 1 + 0.028 * ease_in_out(t / dur)
    base_w = 1000
    base_h = base_w * card.height / card.width
    tw, th = int(base_w * zoom), int(base_h * zoom)
    frame = card.resize((tw, th), Image.LANCZOS)
    cx = (W - tw) // 2
    region_top, region_bottom = 610, 1330
    cy = int(region_top + (region_bottom - region_top - th) / 2 + (1 - p) * 54)

    paste_alpha(img, glow(accent, 900, 70), (W / 2 - 450, cy + th / 2 - 450))
    shadow, pad = card_shadow(int(base_w), int(base_h))
    paste_alpha(img, shadow, (cx - pad, cy - pad + int((th - base_h) / 2)))

    # border + card, fade the whole card
    if a < 255:
        faded = frame.copy()
        faded.putalpha(faded.getchannel("A").point(lambda v: int(v * a / 255)))
        paste_alpha(img, faded, (cx, cy))
    else:
        paste_alpha(img, frame, (cx, cy))

    d2 = ImageDraw.Draw(img)
    d2.rounded_rectangle([cx, cy, cx + tw - 1, cy + th - 1], radius=int(22 * zoom),
                         outline=(255, 255, 255, int(30 * p)), width=2)

    # chips directly under the card
    chip_y = cy + th + 34
    chip_x = 78
    for i, chip in enumerate(sc["chips"]):
        cp = ease_out((t - 0.35 - i * 0.09) / 0.5)
        if cp <= 0:
            continue
        f = font(F_BODY, 22)
        tw_ = d.textlength(chip, font=f)
        box = [chip_x, chip_y + int((1 - cp) * 10), chip_x + tw_ + 38, chip_y + 44 + int((1 - cp) * 10)]
        d.rounded_rectangle(box, radius=999, fill=(255, 255, 255, int(12 * cp)),
                            outline=(255, 255, 255, int(26 * cp)), width=1)
        d.text((chip_x + 19, chip_y + 8 + int((1 - cp) * 10)), chip, font=f,
               fill=(210, 218, 228, int(235 * cp)))
        chip_x += tw_ + 52


def draw_outro(img, d, cfg, sc, t, dur):
    p = ease_out(t / 0.9)
    a = int(255 * p)
    dy = int(lerp(24, 0, p))
    accent = cfg["accent"]

    paste_alpha(img, glow(accent, 1200, 95), (W / 2 - 600, 480))
    monogram(img, W / 2 - 62, 520 + dy, 124, cfg["monogram"], accent, a)

    f = font(F_BOLD, 58)
    d.text((W / 2, 720 + dy), cfg["outro_title"], font=f, fill=WHITE + (a,), anchor="ma")
    spaced(d, (W / 2, 810 + dy), cfg["outro_sub"], font(F_MONO, 22), accent + (a,), 4, anchor_left=False)

    d.line([(W / 2 - 60, 900 + dy), (W / 2 + 60, 900 + dy)], fill=(255, 255, 255, int(40 * p)), width=1)

    d.text((W / 2, 960 + dy), cfg["outro_line"], font=font(F_BODY, 30), fill=MUTED + (a,), anchor="ma")
    d.text((W / 2, 1040 + dy), cfg["url"], font=font(F_MONO_B, 30), fill=WHITE + (a,), anchor="ma")

    # download note
    box_w, box_h = 520, 74
    bx, by = (W - box_w) / 2, 1180 + dy
    d.rounded_rectangle([bx, by, bx + box_w, by + box_h], radius=999,
                        fill=(255, 255, 255, int(10 * p)), outline=accent + (int(90 * p),), width=1)
    d.text((W / 2, by + 37), cfg["outro_cta"], font=font(F_BODY, 25),
           fill=WHITE + (a,), anchor="mm")


# ------------------------------------------------------------------ compose
def render(cfg, frames_dir):
    global BASE
    if BASE is None:
        BASE = build_background()

    timeline = []
    t = 0.0
    for scene in cfg["scenes"]:
        timeline.append((t, scene["dur"], scene))
        t += scene["dur"]
    total = t

    for i in range(int(total * FPS)):
        now = i / FPS
        img = BASE.copy().convert("RGBA")

        # locate scene + crossfade window
        idx = 0
        for n, (start, dur, _) in enumerate(timeline):
            if now >= start:
                idx = n
        start, dur, scene = timeline[idx]
        local = now - start + FADE

        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        scene["draw"](layer, d, cfg, scene, local, dur)

        if idx + 1 < len(timeline) and now > start + dur - FADE:
            nstart, ndur, nscene = timeline[idx + 1]
            nlayer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            nd = ImageDraw.Draw(nlayer)
            nscene["draw"](nlayer, nd, cfg, nscene, now - nstart + FADE, ndur)
            p = ease_in_out(clamp((now - (start + dur - FADE)) / FADE))
            frame = Image.blend(layer, nlayer, p)
        else:
            frame = layer

        img = Image.alpha_composite(img, frame)

        # chrome: progress + brand
        d3 = ImageDraw.Draw(img)
        gap, n_seg, seg_w = 8, len(timeline), 0
        seg_w = (W - 156 - gap * (n_seg - 1)) / n_seg
        for n, (s, du, _) in enumerate(timeline):
            x0 = 78 + n * (seg_w + gap)
            y0 = 1840
            d3.rounded_rectangle([x0, y0, x0 + seg_w, y0 + 3], radius=2, fill=(255, 255, 255, 18))
            filled = clamp((now - s) / du)
            if filled > 0:
                d3.rounded_rectangle([x0, y0, x0 + seg_w * filled, y0 + 3], radius=2,
                                     fill=cfg["accent"] + (210,))
        d3.text((78, 1778), "晓笙同学技术开发团队", font=font(F_BODY, 19),
                fill=(255, 255, 255, 66))
        d3.text((78 + d3.textlength("晓笙同学技术开发团队", font=font(F_BODY, 19)) + 14, 1781),
                "XIAOSHENG STUDIO", font=font(F_MONO, 18),
                fill=(255, 255, 255, 40))
        d3.text((W - 78, 1778), cfg["version"], font=font(F_MONO, 19),
                fill=(255, 255, 255, 58), anchor="ra")

        # global fade in/out
        fade = min(1.0, now / 0.45, max(0.0, (total - now) / 0.45))
        if fade < 1:
            black = Image.new("RGBA", (W, H), (0, 0, 0, 255))
            img = Image.blend(black, img, fade)

        img.convert("RGB").save(frames_dir / f"{i:05d}.jpg", quality=92, subsampling=1)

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
def make_config():
    cfg = {
        "deskpilot": {
            "index": "01",
            "name_lines": ["智枢", "DeskPilot"],
            "en": "Personal AI Desktop",
            "tagline_lines": ["把一百万份文件，", "变成一句话的距离。"],
            "version": "V1.5.2  ·  WINDOWS 10 / 11",
            "platform": "LOCAL FIRST  ·  SHA-256 VERIFIED",
            "monogram": "智",
            "accent": JADE,
            "accent2": SKY,
            "outro_title": "本地优先，云端可选",
            "outro_sub": "LOCAL FIRST  ·  BY DESIGN",
            "outro_line": "1,138,331 份本地索引 · 22 个可调用工具 · 395 项自动化测试",
            "url": "github.com/liuxiaosheng85/filepilot/releases",
            "outro_cta": "前往 GitHub 下载  ·  285 MB",
        },
        "suixin": {
            "index": "02",
            "name_lines": ["随心笔记", "FreeMind"],
            "en": "Local Knowledge Base",
            "tagline_lines": ["想法、计划与人脉，", "都留在自己手里。"],
            "version": "V1.03  ·  WINDOWS 10 / 11",
            "platform": "SQLITE  ·  OFFLINE  ·  AI READY",
            "monogram": "随",
            "accent": AMBER,
            "accent2": VIOLET,
            "outro_title": "第二大脑，不必上云",
            "outro_sub": "YOUR NOTES  ·  YOUR MACHINE",
            "outro_line": "笔记 / 计划 / 人脉 / AI 四模块 · 7 份每日备份 · 5 套主题",
            "url": "github.com/liuxiaosheng85/suixin-site/releases",
            "outro_cta": "前往 GitHub 下载  ·  461 MB",
        },
        "kexu": {
            "index": "03",
            "name_lines": ["客序", "KeXu"],
            "en": "Lightweight CRM",
            "tagline_lines": ["从一条线索，", "到一笔回款。"],
            "version": "V0.1.0  ·  WINDOWS 10 / 11",
            "platform": "4 ROLES  ·  LOCAL SQLITE  ·  AI",
            "monogram": "客",
            "accent": VIOLET,
            "accent2": SKY,
            "outro_title": "小团队的生意，也有秩序",
            "outro_sub": "LIGHTWEIGHT  ·  PRIVATE  ·  FAST",
            "outro_line": "客户 / 线索 / 跟进 / 订单 / 报表 · 四角色数据隔离",
            "url": "liuxiaosheng85.github.io/xiaosheng-studio",
            "outro_cta": "前往官网下载  ·  3.9 MB",
        },
    }
    return cfg


def build_scene_list(key, data, shot_defs):
    scenes = [{"dur": 2.9, "draw": draw_intro}]
    for i, s in enumerate(shot_defs):
        s = dict(s)
        s["dur"] = 3.9
        s["num"] = f"{i + 1:02d} / {len(shot_defs):02d}"
        s["draw"] = draw_shot
        s["_card"] = rounded_card(ROOT / s["image"], 1200, radius=26)
        scenes.append(s)
    scenes.append({"dur": 3.4, "draw": draw_outro})
    return scenes


SHOTS = {
    "deskpilot": [
        {"kicker": "01  /  INSTANT SEARCH", "title": "一百多万份文件\n一秒找到",
         "sub": "文件名、正文、语义三层命中\n全部在本机完成，不联网也能搜",
         "sources": ["FilePilot-v1.5.2/FilePilot/docs/screenshots/content_dark.png"],
         "chips": ["1,138,331 索引", "语义检索", "零上传"], "accent": JADE},
        {"kicker": "02  /  SPACE ANALYSIS", "title": "谁在偷走\n你的硬盘",
         "sub": "大文件、重复文件、空目录一次看清\n删之前先告诉你，能省回多少空间",
         "sources": ["FilePilot-v1.5.2/FilePilot/docs/screenshots/space_dark.png"],
         "chips": ["空间分析", "重复检测", "只读扫描"], "accent": SKY},
        {"kicker": "03  /  AUTOMATION", "title": "说一次，\n之后自动运行",
         "sub": "定时整理、自动备份、变更监听\n规则写清楚，剩下的交给它",
         "sources": ["FilePilot-v1.5.2/FilePilot/docs/screenshots/automation_dark.png"],
         "chips": ["22 个工具", "任务中心", "失败可回滚"], "accent": JADE},
        {"kicker": "04  /  SAFE BY DEFAULT", "title": "先预览，\n再动手",
         "sub": "所有写操作先出方案再执行\nL0–L4 权限分级，随时可撤销",
         "sources": ["FilePilot-v1.5.2/FilePilot/docs/screenshots/organize_dark.png"],
         "chips": ["写入前确认", "L0–L4 权限", "SHA-256"], "accent": AMBER},
    ],
    "suixin": [
        {"kicker": "01  /  NOTES", "title": "笔记，是\n第二大脑",
         "sub": "Markdown 与富文本同屏\n双向链接，把碎片连成体系",
         "sources": ["SuiXinNotes-v1.02/marketing/screenshots/01_notes_preview.png"],
         "chips": ["双向链接", "版本历史 30 天", "回收站"], "accent": AMBER},
        {"kicker": "02  /  LOCAL AI", "title": "AI 读懂\n你的上下文",
         "sub": "接入 Ollama 本地模型\n不上传一行笔记，也能问答与总结",
         "sources": ["SuiXinNotes-v1.02/marketing/screenshots/07_ai_panel.png"],
         "chips": ["Ollama", "OpenAI / DeepSeek", "离线可用"], "accent": VIOLET},
        {"kicker": "03  /  PLANNING", "title": "计划落到\n日历上",
         "sub": "待办、日历、习惯、倒数日\n一页看清这一周要做什么",
         "sources": ["SuiXinNotes-v1.02/marketing/screenshots/03_plan_calendar.png"],
         "chips": ["待办", "日历", "习惯打卡"], "accent": AMBER},
        {"kicker": "04  /  PEOPLE", "title": "人脉与组织，\n一张图",
         "sub": "联系人、组织架构、互动记录\nvCard / CSV 随时带走",
         "sources": ["SuiXinNotes-v1.02/marketing/screenshots/06_contacts_org.png"],
         "chips": ["组织图谱", "vCard / CSV", "本地 SQLite"], "accent": JADE},
    ],
    "kexu": [
        {"kicker": "01  /  DASHBOARD", "title": "今天的生意，\n一屏看懂",
         "sub": "客户、线索、待办、回款\n打开就知道先做哪一件",
         "sources": ["KeXu-v0.1.0/KeXu/docs/marketing/admin/dashboard-dark.jpg"],
         "chips": ["经营看板", "今日待办", "角色首页"], "accent": VIOLET},
        {"kicker": "02  /  LEADS", "title": "线索不再\n躺在微信里",
         "sub": "录入、分配、跟进、转化\n每一步都有记录，换人也不丢",
         "sources": ["KeXu-v0.1.0/KeXu/docs/marketing/sales/leads-dark.jpg"],
         "chips": ["线索池", "自动分配", "跟进提醒"], "accent": SKY},
        {"kicker": "03  /  ORDERS", "title": "订单与回款，\n笔笔清楚",
         "sub": "订单、产品、收款、欠款联动\n月底对账不用再翻表格",
         "sources": ["KeXu-v0.1.0/KeXu/docs/marketing/manager/orders-dark.jpg"],
         "chips": ["订单收款", "欠款追踪", "Excel 导出"], "accent": JADE},
        {"kicker": "04  /  REPORTS", "title": "老板要的报表，\n自己会说话",
         "sub": "客户结构、线索来源、成交趋势\n四角色数据隔离，各看各的",
         "sources": ["KeXu-v0.1.0/KeXu/docs/marketing/boss/reports-dark.jpg"],
         "chips": ["经营报表", "四角色隔离", "本地存储"], "accent": AMBER},
    ],
}


def resolve_image(key, src):
    # prefer the studio copy when present
    local = ROOT / "shots" / src.split("/")[-1]
    if local.exists():
        return str(local)
    return str(ROOT.parent / src)


def run(key):
    cfgs = make_config()
    cfg = cfgs[key]
    shots = []
    for s in SHOTS[key]:
        s = dict(s)
        s["image"] = resolve_image(key, s["sources"][0])
        shots.append(s)
    cfg["scenes"] = build_scene_list(key, cfg, shots)

    OUT.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix=f"reel-{key}-"))
    try:
        total = render(cfg, tmp)
        print(f"  frames: {int(total * FPS)}  ({total:.1f}s)")
        full = OUT / f"{key}-demo.mp4"
        web = OUT / f"{key}-web.mp4"
        encode(tmp, full, crf=20)
        encode(tmp, web, size=(720, 1280), crf=27)
        poster = OUT / f"{key}-poster.jpg"
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                        "-ss", "4.6", "-i", str(full), "-frames:v", "1", "-vf", "scale=540:-1",
                        str(poster)], check=True)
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
