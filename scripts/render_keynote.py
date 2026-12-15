#!/usr/bin/env python3
"""晓笙同学 · 随心笔记发布会风格 16:9 介绍片（带发布会 BGM）。

复用 scripts/render_desktop.py 的全部视觉组件，新增：
  - 一张深色发布会标题卡（V1.07）
  - 会议转写场景
  - 与 BGM（assets/media/audio/suixin-launch.wav）合成的音轨

用法:
    python scripts/render_keynote.py suixin
"""
from __future__ import annotations

import importlib.util
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent

_spec = importlib.util.spec_from_file_location("rd", HERE / "render_desktop.py")
rd = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rd)

W, H = rd.W, rd.H
AMBER = rd.AMBER
WHITE = rd.WHITE
INK = rd.INK
font = rd.font
ease_out = rd.ease_out
ease_in_out = rd.ease_in_out
spaced = rd.spaced
F_BOLD, F_BODY, F_MONO, F_MONO_B = rd.F_BOLD, rd.F_BODY, rd.F_MONO, rd.F_MONO_B
SHOT_DIR = ROOT.parent / "SuiXinNotes-v1.02" / "marketing" / "screenshots"

AUDIO = ROOT / "assets" / "media" / "audio" / "suixin-launch.wav"
PET_DIR = ROOT.parent / "SuiXinNotes-v1.02" / "src" / "web" / "assets" / "pet"
_PETS = None


def pets():
    """Three plush sprites scaled for the keynote stage."""
    global _PETS
    if _PETS is None:
        out = []
        for name in ("panda", "cat", "shiba"):
            p = PET_DIR / f"{name}_idle.png"
            if not p.exists():
                continue
            im = Image.open(p).convert("RGBA")
            h = 430
            w = max(1, round(im.width * h / im.height))
            out.append(im.resize((w, h), Image.LANCZOS))
        _PETS = out
    return _PETS
# ------------------------------------------------------------------ title card
_GRAD = None
_GLOW = None


def _backdrop():
    """Dark keynote gradient + warm glow, built once."""
    global _GRAD, _GLOW
    if _GRAD is not None:
        return _GRAD, _GLOW
    base = Image.new("RGB", (W, H))
    px = base.load()
    top, bot = (7, 8, 12), (18, 26, 40)
    for y in range(H):
        t = y / (H - 1)
        c = tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3))
        for x in range(W):
            px[x, y] = c
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    g = ImageDraw.Draw(glow)
    g.ellipse((W * 0.42, -220, W * 1.02, 520), fill=(255, 196, 107, 40))
    g.ellipse((-260, H - 520, W * 0.45, H + 220), fill=(99, 168, 255, 26))
    glow = glow.filter(ImageFilter.GaussianBlur(190))
    base = Image.alpha_composite(base.convert("RGBA"), glow)
    _GRAD, _GLOW = base, glow
    return _GRAD, _GLOW


def draw_card(img, d, cfg, scene, t, dur):
    """发布会标题卡：V1.07 + 三条主线。"""
    base, _ = _backdrop()
    img.paste(base, (0, 0))
    p = ease_out(min(1.0, t / 1.0))
    fade = min(1.0, t / 0.6)
    dy = int((1 - p) * 26)

    accent = AMBER
    d = ImageDraw.Draw(img)
    spaced(d, (140, 250 + dy), "随心笔记 FreeMind  ·  V1.07", font(F_BODY, 21),
           fill=accent, tracking=2, anchor="lm")
    d.line([(140, 300 + dy), (140 + int(660 * p), 300 + dy)], fill=accent, width=3)

    # 主标题
    d.text((138, 330 + dy), "第二大脑", font=font(F_BOLD, 104), fill=(240, 244, 250, int(255 * fade)))
    d.text((138, 452 + dy), "不必上云", font=font(F_BOLD, 104), fill=(240, 244, 250, int(255 * fade)))

    # 三条主线
    items = [("会议转写", "开完会，纪要已经写好"),
             ("毛绒桌宠", "熊猫 · 橘猫 · 柴犬"),
             ("一个工作台", "笔记 / 计划 / 人脉 / AI")]
    y = 650 + dy
    for i, (k, v) in enumerate(items):
        a = ease_out(max(0.0, min(1.0, (t - 0.55 - i * 0.16) / 0.7)))
        yy = y + i * 62 + int((1 - a) * 16)
        d.ellipse((140, yy + 12, 152, yy + 24), fill=accent + (int(230 * a),))
        d.text((172, yy), k, font=font(F_BOLD, 28), fill=(232, 238, 246, int(245 * a)))
        d.text((372, yy + 4), v, font=font(F_BODY, 23), fill=(150, 163, 182, int(230 * a)))

    # 右下角小字
    a = ease_out(max(0.0, min(1.0, (t - 1.1) / 0.7)))
    if a > 0:
        d.text((W - 140, H - 150), "晓笙同学技术开发团队  ·  2026",
               font=font(F_BODY, 19), fill=(150, 163, 182), anchor="rs")


def draw_pet_scene(img, d, cfg, scene, t, dur):
    """深色舞台上的三只毛绒桌宠。"""
    base, _ = _backdrop()
    img.paste(base, (0, 0))
    d = ImageDraw.Draw(img)
    accent = AMBER

    p = ease_out(min(1.0, t / 0.9))
    dy = int((1 - p) * 24)
    spaced(d, (140, 322 + dy), "06  /  DESKTOP PET", font(F_MONO, 18),
           fill=accent, tracking=5, anchor="lm")
    d.line([(140, 358 + dy), (140 + int(430 * p), 358 + dy)], fill=accent, width=2)

    d.text((138, 392 + dy), "毛绒桌宠", font=font(F_BOLD, 92), fill=(240, 244, 250))
    d.text((138, 516 + dy), "待办到点，它会冒泡提醒你", font=font(F_BODY, 30), fill=(203, 212, 226))

    items = [("三款形象", "熊猫 · 橘猫 · 柴犬"),
             ("逐像素透明", "真毛边，不是硬抠图"),
             ("可静音", "点击与提醒声音随时关")]
    y = 606 + dy
    for i, (k, v) in enumerate(items):
        a = ease_out(max(0.0, min(1.0, (t - 0.45 - i * 0.14) / 0.7)))
        yy = y + i * 60 + int((1 - a) * 14)
        d.ellipse((140, yy + 12, 152, yy + 24), fill=accent)
        d.text((172, yy), k, font=font(F_BOLD, 27), fill=(232, 238, 246))
        d.text((392, yy + 4), v, font=font(F_BODY, 22), fill=(150, 163, 182))

    # 三只宠物从下往上浮入
    sprites = pets()
    n = len(sprites)
    if n:
        gap = 46
        total = sum(s.width for s in sprites) + gap * (n - 1)
        x = W - 120 - total
        for i, sp in enumerate(sprites):
            a = ease_out(max(0.0, min(1.0, (t - 0.30 - i * 0.13) / 0.85)))
            if a <= 0:
                continue
            yy = int(H - 150 - sp.height + (1 - a) * 46)
            layer = sp.copy()
            if a < 1:
                alpha = layer.getchannel("A").point(lambda v, k=a: int(v * k))
                layer.putalpha(alpha)
            # 地面阴影
            sh = Image.new("RGBA", layer.size, (0, 0, 0, 0))
            ImageDraw.Draw(sh).ellipse((layer.width * 0.16, layer.height - 26,
                                        layer.width * 0.84, layer.height + 6),
                                       fill=(0, 0, 0, 90))
            sh = sh.filter(ImageFilter.GaussianBlur(9))
            img.alpha_composite(sh, (x, yy))
            img.alpha_composite(layer, (x, yy))
            x += sp.width + gap


def draw_intro_big(img, d, cfg, scene, t, dur):
    """比 rd.draw_intro 更长的入场：品牌砖 + 名称 + 标语。"""
    p = ease_out(min(1.0, t / 1.1))
    fade = min(1.0, t / 0.7)
    dy = int((1 - p) * 22)
    cx = W // 2
    accent = cfg["accent"]

    size = 104
    box = (cx - size // 2, 430 - size // 2 + dy, cx + size // 2, 430 + size // 2 + dy)
    d.rounded_rectangle(box, 26, fill=INK + (int(255 * fade),))
    d.text((cx, 430 + dy), cfg["monogram"], font=font(F_BOLD, 52),
           fill=accent + (int(255 * fade),), anchor="mm")

    a2 = ease_out(max(0.0, min(1.0, (t - 0.35) / 0.9)))
    d.text((cx, 540 + dy), cfg["name"], font=font(F_BOLD, 78),
           fill=(240, 244, 250, int(255 * a2)), anchor="mm")
    a3 = ease_out(max(0.0, min(1.0, (t - 0.60) / 0.9)))
    spaced(d, (cx, 600 + dy), cfg["en"], font(F_MONO, 18),
           fill=(160, 172, 190, int(235 * a3)), tracking=6, anchor="mm")
    a4 = ease_out(max(0.0, min(1.0, (t - 0.85) / 0.9)))
    d.text((cx, 668 + dy), cfg["tagline"], font=font(F_BODY, 27),
           fill=(203, 212, 226, int(240 * a4)), anchor="mm")
    a5 = ease_out(max(0.0, min(1.0, (t - 1.15) / 0.8)))
    d.line([(cx - 60, 736 + dy), (cx + 60, 736 + dy)], fill=accent + (int(150 * a5),), width=2)
    d.text((cx, 768 + dy), cfg["version"], font=font(F_MONO, 17),
           fill=(140, 152, 170, int(220 * a5)), anchor="mm")


# ------------------------------------------------------------------ scenes
KEYNOTE_SHOTS = [
    {"kicker": "01  /  NOTES", "title": "笔记，是第二大脑",
     "sub": "Markdown 与富文本同屏\n双向链接把碎片连成体系",
     "file": "107_notes.png", "page": "笔记", "target": (0.30, 0.26)},
    {"kicker": "02  /  LOCAL AI", "title": "AI 读得懂你的上下文",
     "sub": "接入 Ollama 本地模型\n不上传一行笔记，也能问答与总结",
     "file": "107_ai.png", "page": "AI 助手", "target": (0.62, 0.42)},
    {"kicker": "03  /  MEETING", "title": "开完会，纪要已写好",
     "sub": "系统声音直接转写\n自动生成结论、决议、待办与风险",
     "file": "107_meeting.png", "page": "会议录制", "target": (0.74, 0.34)},
    {"kicker": "04  /  PLANNING", "title": "计划落在日历上",
     "sub": "待办、日历、习惯、倒数日\n一页看清这一周",
     "file": "107_plan.png", "page": "计划", "target": (0.45, 0.36)},
    {"kicker": "05  /  PEOPLE", "title": "人脉与组织，一张图",
     "sub": "联系人、组织架构、互动记录\nvCard / CSV 随时带走",
     "file": "107_contacts.png", "page": "通讯录", "target": (0.34, 0.52)},
]


def build_scenes(cfg):
    scenes = [
        {"kind": "intro", "dur": 3.2, "draw": draw_intro_big},
        {"kind": "intro", "dur": 3.8, "draw": draw_card},
    ]
    for s in KEYNOTE_SHOTS:
        s = dict(s)
        s["dur"] = 5.0
        s["kind"] = "shot"
        s["image"] = str(SHOT_DIR / s["file"])
        s["sources"] = [str(SHOT_DIR / s["file"])]
        s["_target"] = (rd.WIN_X + s["target"][0] * rd.WIN_W,
                        rd.WIN_Y + rd.BAR_H + s["target"][1] * rd.WIN_H)
        s["_base"] = rd.build_shot_scene(cfg, s)
        scenes.append(s)
    scenes.append({"kind": "intro", "dur": 5.0, "draw": draw_pet_scene})
    scenes.append({"kind": "outro", "dur": 5.4, "draw": rd.draw_outro, "_base": None})
    return scenes


def mux(video: Path, audio: Path, out: Path, af="loudnorm=I=-16:TP=-1.5:LRA=11"):
    tmp = out.with_suffix(".muxing.mp4")
    cmd = ["ffmpeg", "-y", "-i", str(video), "-i", str(audio),
           "-map", "0:v:0", "-map", "1:a:0",
           "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
           "-af", af, "-shortest", "-movflags", "+faststart", str(tmp)]
    subprocess.run(cmd, check=True)
    tmp.replace(out)
    print("  muxed", out.name, f"{out.stat().st_size/1e6:.2f} MB")


def run(key: str):
    cfg = dict(rd.CFG[key])
    rd.WALL = rd.build_wallpaper() if rd.WALL is None else rd.WALL

    first = Image.open(SHOT_DIR / KEYNOTE_SHOTS[0]["file"])
    rd.WIN_H = min(rd.WIN_H_MAX, int(round(rd.WIN_W * first.height / first.width)))
    rd.WIN_Y = (H - (rd.BAR_H + rd.WIN_H)) // 2

    scenes = build_scenes(cfg)
    cfg["scenes"] = scenes

    wallpaper_scene = (rd.WALL or rd.build_wallpaper()).copy().convert("RGBA")
    rd.draw_menu_bar(wallpaper_scene, cfg)
    scenes[0]["_base"] = wallpaper_scene
    scenes[1]["_base"] = wallpaper_scene.copy()
    scenes[-2]["_base"] = wallpaper_scene.copy()
    scenes[-1]["_base"] = wallpaper_scene.copy()

    out = ROOT / "assets" / "media"
    out.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix="keynote-"))
    try:
        total = rd.render(cfg, tmp)
        print(f"{key}: {total:.1f}s / {round(total*rd.FPS)} frames")
        full = out / f"{key}-keynote-silent.mp4"
        web = out / f"{key}-keynote-web-silent.mp4"
        rd.encode(tmp, full, crf=19)
        rd.encode(tmp, web, size=(1280, 720), crf=25)
        print("  video encoded")

        if AUDIO.exists():
            mux(full, AUDIO, out / f"{key}-keynote.mp4")
            mux(web, AUDIO, out / f"{key}-keynote-web.mp4")
        full.unlink(missing_ok=True)
        web.unlink(missing_ok=True)

        poster = out / f"{key}-keynote-poster.jpg"
        subprocess.run(["ffmpeg", "-y", "-ss", "9.0", "-i", str(out / f"{key}-keynote.mp4"),
                        "-frames:v", "1", "-vf", "scale=1600:-1", str(poster)], check=True)
        print("  poster", poster.name, f"{poster.stat().st_size/1024:.0f} KB")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "suixin")
