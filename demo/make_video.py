#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build the 1080p demo video for OneBar from real screenshots of the live app.

No narration and no stock footage: every frame is the running app, held long
enough to read, with a caption naming what is on screen. Encoded with libx264.
"""
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
PROJ = ROOT.parent
SCREENS = PROJ / "screens"
OUT = ROOT / "onebar-demo.mp4"

W, H, FPS = 1920, 1080, 30
INK = (21, 24, 29)
PAPER = (251, 250, 247)
ACCENT = (28, 78, 216)
GREY = (181, 188, 199)
BOLD = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
REG = "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"


def font(path: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, size)


def caption(draw: ImageDraw.ImageDraw, text: str, y: int = H - 150) -> None:
    f = font(REG, 40)
    w = draw.textlength(text, font=f)
    draw.rounded_rectangle([(W - w) / 2 - 36, y - 18, (W + w) / 2 + 36, y + 62], 14, fill=(0, 0, 0, 200))
    draw.text(((W - w) / 2, y), text, font=f, fill=(255, 255, 255))


def title_card(title: str, sub: str, foot: str = "") -> Image.Image:
    im = Image.new("RGB", (W, H), INK)
    d = ImageDraw.Draw(im)
    d.rectangle([120, 300, 132, 560], fill=ACCENT)
    d.text((180, 300), title, font=font(BOLD, 108), fill=(255, 255, 255))
    d.text((180, 430), sub, font=font(REG, 52), fill=(205, 212, 222))
    if foot:
        d.text((180, 540), foot, font=font(REG, 40), fill=GREY)
    return im


def app_frame(path: Path, zoom: float, cap: str) -> Image.Image:
    shot = Image.open(path).convert("RGB")
    # the screenshots were taken from the viewport; drop the strip of app header
    # at the top so the frame starts at the lesson itself
    shot = shot.crop((0, int(shot.height * 0.09), shot.width, shot.height))
    im = Image.new("RGB", (W, H), PAPER)
    # fit the 3:2 screenshot inside the frame with a margin, then zoom slightly
    target_w = int(1560 * zoom)
    target_h = int(target_w * shot.height / shot.width)
    s = shot.resize((target_w, target_h), Image.LANCZOS)
    im.paste(s, ((W - target_w) // 2, (H - target_h) // 2 - 20))
    d = ImageDraw.Draw(im)
    caption(d, cap)
    return im


def fade(a: Image.Image, b: Image.Image, t: float) -> Image.Image:
    return Image.blend(a, b, t)


def main() -> int:
    segs = [
        (title_card("OneBar", "a whole fractions lesson in one 32 KB file",
                    "no signal  ·  no account  ·  zero requests after it opens"), 6.0, None),
        (SCREENS / "01-concept.png", 7.5,
         "Cut one half into 4, then 8, then 16 pieces — the amount never changes"),
        (SCREENS / "02-diagnosis.png", 8.5,
         "A wrong answer names the misconception, not just the correct option"),
        (SCREENS / "03-practice.png", 6.0,
         "Three guided questions, then five practice questions — keyboard or touch"),
        (SCREENS / "04-summary.png", 7.0,
         "Progress, score and reading settings pack into a five-character carry code"),
        (SCREENS / "05-contrast.png", 6.0,
         "Four text sizes and high contrast, from the same 32 KB file"),
        (title_card("Before / after", "video lesson: ~7.5 MB, many requests, progress lost",
                    "OneBar: 32,289 bytes once, 0 requests, resumes where you stopped"), 6.5, None),
        (title_card("Try it", "jin010511.github.io/onebar",
                    "source and 14 tests: github.com/jin010511/onebar"), 5.0, None),
    ]

    out = subprocess.Popen(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
         "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
         "-an", "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p", str(OUT)],
        stdin=subprocess.PIPE)

    for item, secs, cap in segs:
        n = int(secs * FPS)
        for i in range(n):
            t = i / max(1, n - 1)
            frame = item if cap is None else app_frame(item, 1.0 + 0.035 * t, cap)
            out.stdin.write(np.asarray(frame, dtype=np.uint8).tobytes())
    out.stdin.close()
    out.wait()
    print("wrote", OUT, f"{OUT.stat().st_size/1e6:.1f} MB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
