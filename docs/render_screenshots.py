#!/usr/bin/env python3
"""Render README screenshots from *real* command output.

This is not part of the tool. It exists only so the images in README.md are
reproducible: every pixel of text comes from `assets/audit-fail.txt` and
`assets/audit-pass.txt`, which are raw captures of `memory_audit.py`.

Usage:
    python docs/render_screenshots.py
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"

MONO = "C:/Windows/Fonts/consola.ttf"
MONO_BOLD = "C:/Windows/Fonts/consolab.ttf"
CJK = "C:/Windows/Fonts/msyh.ttc"

BG = (22, 24, 29)
BAR = (33, 36, 43)
STROKE = (48, 52, 61)
FG = (230, 232, 236)
DIM = (139, 147, 161)
RED = (248, 113, 113)
GREEN = (74, 222, 128)
YELLOW = (250, 204, 21)
CYAN = (125, 211, 252)

FS = 15
LH = 24
PAD = 26
TOP = 46

_is_cjk_cache: dict[str, bool] = {}


def is_cjk(ch: str) -> bool:
    if ch not in _is_cjk_cache:
        o = ord(ch)
        _is_cjk_cache[ch] = (
            0x2E80 <= o <= 0x9FFF
            or 0xF900 <= o <= 0xFAFF
            or 0xFF00 <= o <= 0xFF60
            or 0x3000 <= o <= 0x303F
        )
    return _is_cjk_cache[ch]


def line_color(line: str) -> tuple:
    if "ERROR" in line or line.strip() == "FAIL":
        return RED
    if line.strip() == "PASS":
        return GREEN
    if "[warn]" in line:
        return YELLOW
    if line.startswith("=") or line.startswith("-"):
        return DIM
    if "记忆审计" in line:
        return CYAN
    return FG


def render(lines: list[str], out_name: str, title: str) -> Path:
    f_mono = ImageFont.truetype(MONO, FS)
    f_mono_b = ImageFont.truetype(MONO_BOLD, FS)
    f_cjk = ImageFont.truetype(CJK, FS)

    probe = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    char_w = probe.textlength("M", font=f_mono)

    max_w = 0
    for ln in lines:
        w = 0.0
        for ch in ln:
            w += char_w * 2 if is_cjk(ch) else char_w
        max_w = max(max_w, w)

    width = int(max_w + PAD * 2)
    height = int(TOP + LH * len(lines) + PAD)

    img = Image.new("RGB", (width, height), BG)
    d = ImageDraw.Draw(img)

    d.rectangle([0, 0, width, 36], fill=BAR)
    for i, c in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
        d.ellipse([16 + i * 22, 13, 26 + i * 22, 23], fill=c)
    d.text((width // 2 - len(title) * 4, 10), title, font=f_mono, fill=DIM)
    d.line([0, 36, width, 36], fill=STROKE)

    y = TOP
    for ln in lines:
        x = float(PAD)
        color = line_color(ln)
        bold = ln.strip() in ("PASS", "FAIL") or "ERROR" in ln
        for ch in ln:
            font = f_cjk if is_cjk(ch) else (f_mono_b if bold else f_mono)
            d.text((x, y), ch, font=font, fill=color)
            x += char_w * 2 if is_cjk(ch) else char_w
        y += LH

    d.rectangle([0, 0, width - 1, height - 1], outline=STROKE)
    path = ASSETS / out_name
    img.save(path)
    print(f"{path}  {width}x{height}")
    return path


def render_og(out_name: str = "og-image.png") -> Path:
    """1280x640 social preview. Chinese labels use the CJK font, Latin uses mono."""
    W, H = 1280, 640
    img = Image.new("RGB", (W, H), (16, 18, 23))
    d = ImageDraw.Draw(img)

    for i in range(H):
        t = i / H
        d.line([0, i, W, i], fill=(int(16 + 8 * t), int(18 + 10 * t), int(23 + 14 * t)))

    f_big = ImageFont.truetype(MONO_BOLD, 54)
    f_mid = ImageFont.truetype(MONO_BOLD, 26)
    f_sm = ImageFont.truetype(MONO, 22)
    f_num = ImageFont.truetype(MONO_BOLD, 76)
    f_zh = ImageFont.truetype(CJK, 20)
    f_zh_sm = ImageFont.truetype(CJK, 21)

    d.text((72, 74), "memory-governance", font=f_big, fill=(240, 242, 246))
    d.text((74, 148), "File-based memory governance for AI coding assistants",
           font=f_sm, fill=(150, 158, 172))
    d.text((74, 178), "给 AI 编程助手用的文件式记忆治理：能测量、能验证、能复现",
           font=f_zh, fill=(120, 128, 142))
    d.line([72, 226, 1208, 226], fill=(52, 57, 68))

    cols = [
        ("-40.5%", "first-read bytes", "接手首读", (125, 211, 252)),
        ("-80.2%", "peak file size", "单文件峰值", (74, 222, 128)),
        ("0", "stale conventions", "旧约定残留", (250, 204, 21)),
    ]
    for i, (num, en, zh, color) in enumerate(cols):
        x = 72 + i * 392
        d.text((x, 268), num, font=f_num, fill=color)
        d.text((x, 372), en, font=f_sm, fill=(200, 206, 218))
        d.text((x + 1, 400), zh, font=f_zh_sm, fill=(132, 140, 155))

    d.line([72, 476, 1208, 476], fill=(52, 57, 68))
    d.text((72, 504), "7 automated metrics  ·  exit codes 0/1/2  ·  zero dependencies",
           font=f_sm, fill=(200, 206, 218))
    d.text((72, 546), "python scripts/memory_audit.py --path .",
           font=f_mid, fill=(125, 211, 252))

    path = ASSETS / out_name
    img.save(path)
    print(f"{path}  {W}x{H}")
    return path


def main() -> None:
    ASSETS.mkdir(exist_ok=True)
    for name, title in (("audit-fail.txt", "memory_audit.py  ->  FAIL"),
                        ("audit-pass.txt", "memory_audit.py  ->  PASS")):
        src = ASSETS / name
        lines = src.read_text(encoding="utf-8").splitlines()
        lines = [ln for ln in lines if "Could not find platform independent libraries" not in ln]
        render(lines, name.replace(".txt", ".png"), title)
    render_og()


if __name__ == "__main__":
    main()
