#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Make the 3:2 gallery images for the Devpost page, from the built file.

Every image is the running app at a 750×500 CSS viewport, captured at 2× so the
files are 1500×1000 (Devpost's 3:2 gallery size). No mock-ups, no annotations
added on top of the app except the thumbnail, which is a title card.

  python3 tools/make_screens.py
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist" / "onebar.html"
SCREENS = ROOT / "screens"
URL = DIST.as_uri()
W, H = 1500, 1000

DRIVE = """
window.__set = function (name) {
  var u = OneBar.ui();
  u.done = null; u.feedback = null; u.workedStep = 0; u.carryOpen = false; u.firstRight = {};
  var s = OneBar.state();
  s.stage = 0; s.item = 0; s.correct = 0; s.wrong = 0; s.size = 1; s.contrast = 0;
  OneBar.applyCarry(OneBarLogic.encode(s));
  if (name === 'concept') { for (var i = 0; i < 3; i++) { document.querySelector('[data-act="cut"]').click(); } }
  if (name === 'worked') { u.workedStep = 4; s.stage = 1; OneBar.applyCarry(OneBarLogic.encode(s)); }
  if (name === 'wrong') { u.workedStep = 4; s.stage = 1; OneBar.applyCarry(OneBarLogic.encode(s)); OneBar.choose('b'); }
  if (name === 'bars') { s.stage = 2; s.item = 1; OneBar.applyCarry(OneBarLogic.encode(s)); OneBar.choose('a'); }
  if (name === 'carry') { s.stage = 2; s.item = 4; s.correct = 5; s.wrong = 2;
                          OneBar.applyCarry(OneBarLogic.encode(s));
                          document.querySelector('[data-act="carry"]').click(); }
  if (name === 'contrast') { s.size = 3; s.contrast = 1; s.stage = 1; s.item = 2;
                             OneBar.applyCarry(OneBarLogic.encode(s)); }
  if (name === 'summary') { s.stage = 1; s.item = 0; OneBar.applyCarry(OneBarLogic.encode(s));
                            for (var i = 0; i < 8; i++) {
                              var it = OneBarLogic.itemAt(LESSON, OneBar.state().stage, OneBar.state().item);
                              if (!it) break;
                              var key = it.options.filter(function (o) { return o.ok; })[0];
                              OneBar.choose(key.id);
                              var nx = document.querySelector('[data-act="next"]');
                              if (nx) nx.click();
                            } }
};
"""

# file name, state, element to centre, optional scroll offset in px
SHOTS = [
    ("01-concept", "concept", "#view .card", -20),
    ("02-worked", "worked", ".worked", -40),
    ("03-diagnosis", "wrong", "#feedback", -330),
    ("04-two-bars", "bars", "#feedback", -260),
    ("05-carry", "carry", ".carry", -40),
    ("06-contrast", "contrast", "#view .card", -10),
    ("07-summary", "summary", "#view .card", -40),
]


def main() -> int:
    SCREENS.mkdir(exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(viewport={"width": 750, "height": 500}, device_scale_factor=2)
        pg = ctx.new_page()
        pg.add_init_script(DRIVE)
        pg.goto(URL)
        for name, state, sel, off in SHOTS:
            pg.evaluate(f"() => window.__set('{state}')")
            pg.wait_for_timeout(150)
            top = pg.evaluate(
                "([sel, off]) => { const el = document.querySelector(sel);"
                " return el ? el.getBoundingClientRect().top + window.scrollY + off : 0; }",
                [sel, off],
            )
            shot = pg.screenshot(full_page=True)
            from io import BytesIO

            im = Image.open(BytesIO(shot)).convert("RGB")
            y0 = max(0, min(im.height - H, int(top * 2)))
            im.crop((0, y0, W, y0 + H)).save(SCREENS / f"{name}.png")
        ctx.close()

        # print page: the teacher's answer key
        ctx = b.new_context(viewport={"width": 750, "height": 500}, device_scale_factor=2)
        pg = ctx.new_page()
        pg.goto(URL)
        pg.emulate_media(media="print")
        pg.wait_for_timeout(200)
        pg.evaluate("() => { const k = document.querySelector('.ws-key'); if (k) { window.scrollTo(0, k.getBoundingClientRect().top + window.scrollY - 20); } }")
        pg.wait_for_timeout(150)
        pg.screenshot(path=str(SCREENS / "08-answer-key.png"))
        ctx.close()
        b.close()

    # thumbnail: 3:2 title card with the concept screenshot inside
    shot = Image.open(SCREENS / "01-concept.png").convert("RGB")
    im = Image.new("RGB", (W, H), (251, 250, 247))
    d = ImageDraw.Draw(im)
    BOLD = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
    REG = "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"
    d.rectangle([70, 90, 82, 300], fill=(28, 78, 216))
    d.text((110, 90), "OneBar", font=ImageFont.truetype(BOLD, 96), fill=(21, 24, 29))
    d.text((110, 210), "A whole fractions lesson in one 48 KB file", font=ImageFont.truetype(REG, 44), fill=(75, 83, 95))
    d.text((110, 270), "0 accounts · 0 servers · 0 network requests", font=ImageFont.truetype(REG, 36), fill=(75, 83, 95))
    small = shot.crop((0, 90, 1500, 1000)).resize((900, 546), Image.LANCZOS)
    im.paste(small, (W - 900 - 40, H - 546 - 40))
    d.rectangle([W - 900 - 40, H - 546 - 40, W - 40, H - 40], outline=(217, 213, 204), width=3)
    im.save(ROOT / "thumbnail-3x2.png")

    for f in sorted(SCREENS.glob("*.png")):
        print(f.name, Image.open(f).size)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
