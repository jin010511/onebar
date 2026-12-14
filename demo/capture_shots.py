#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Capture the frames the demo video is built from, from the real built file.

Every picture here is the running app (Chromium, the same dist/onebar.html a
learner downloads), not a mock-up: each shot is one element of the page, so the
video shows exactly the part being talked about. Run before make_video.py:

  python3 demo/capture_shots.py
"""
from __future__ import annotations

import json
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
PROJ = ROOT.parent
DIST = PROJ / "dist" / "onebar.html"
SHOTS = ROOT / "shots"
URL = DIST.as_uri()

DRIVE = """
window.__set = function (name) {
  var u = OneBar.ui();
  u.done = null; u.feedback = null; u.workedStep = 0; u.carryOpen = false; u.firstRight = {};
  var s = OneBar.state();
  s.stage = 0; s.item = 0; s.correct = 0; s.wrong = 0; s.size = 1; s.contrast = 0;
  OneBar.applyCarry(OneBarLogic.encode(s));
  if (name === 'concept1') { }
  if (name === 'concept4') { for (var i = 0; i < 3; i++) { document.querySelector('[data-act="cut"]').click(); } }
  if (name === 'worked') { u.workedStep = 4; s.stage = 1; OneBar.applyCarry(OneBarLogic.encode(s)); }
  if (name === 'wrong') { u.workedStep = 4; s.stage = 1; s.item = 0; OneBar.applyCarry(OneBarLogic.encode(s)); OneBar.choose('b'); }
  if (name === 'right') { s.stage = 2; s.item = 1; OneBar.applyCarry(OneBarLogic.encode(s)); OneBar.choose('a'); }
  if (name === 'carry') { s.stage = 2; s.item = 4; s.correct = 5; s.wrong = 2;
                          OneBar.applyCarry(OneBarLogic.encode(s));
                          document.querySelector('[data-act="carry"]').click(); }
  if (name === 'big') { s.size = 3; s.contrast = 1; s.stage = 1; s.item = 2;
                        OneBar.applyCarry(OneBarLogic.encode(s)); }
  if (name === 'dark') { s.stage = 2; s.item = 0; s.size = 2; OneBar.applyCarry(OneBarLogic.encode(s));
                         OneBar.ui().theme = 'dark'; }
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

# name -> (state, selector to photograph, extra wait)
SHOT_SPECS = [
    ("concept1", "concept1", "#view .card"),
    ("concept4", "concept4", "#view .card"),
    ("worked", "worked", ".worked"),
    ("wrong", "wrong", "#view .card"),
    ("right", "right", "#view .card"),
    ("carry", "carry", ".carry"),
    ("big", "big", "#view .card"),
    ("dark", "dark", "#view .card"),
    ("summary", "summary", "#view"),
]


def main() -> int:
    SHOTS.mkdir(parents=True, exist_ok=True)
    made = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(viewport={"width": 390, "height": 900}, device_scale_factor=2,
                            is_mobile=True, has_touch=True)
        # the theme is applied through CSS, so light/dark need their own contexts
        pg = ctx.new_page()
        pg.add_init_script(DRIVE)
        pg.goto(URL)
        for name, state, sel in SHOT_SPECS:
            if name == "dark":
                continue
            pg.evaluate(f"() => window.__set('{state}')")
            pg.wait_for_timeout(150)
            pg.locator(sel).first.screenshot(path=str(SHOTS / f"{name}.png"))
            made.append(name)
        ctx.close()

        ctx = b.new_context(viewport={"width": 390, "height": 900}, device_scale_factor=2,
                            is_mobile=True, has_touch=True, color_scheme="dark")
        pg = ctx.new_page()
        pg.add_init_script(DRIVE)
        pg.goto(URL)
        pg.evaluate("() => window.__set('dark')")
        pg.evaluate("() => { document.documentElement.setAttribute('data-theme','dark'); }")
        pg.wait_for_timeout(150)
        pg.locator("#view .card").first.screenshot(path=str(SHOTS / "dark.png"))
        made.append("dark")
        ctx.close()

        # the welcome-back banner: the tab was killed mid-lesson
        ctx = b.new_context(viewport={"width": 390, "height": 900}, device_scale_factor=2,
                            is_mobile=True, has_touch=True)
        pg = ctx.new_page()
        pg.goto(URL)
        pg.evaluate("() => { const s = OneBar.state(); s.stage = 2; s.item = 3; s.correct = 5; s.wrong = 2;"
                    " localStorage.setItem('onebar.v1', JSON.stringify(s)); }")
        pg.reload()
        pg.wait_for_timeout(200)
        pg.locator("#resume-card").screenshot(path=str(SHOTS / "resume.png"))
        made.append("resume")
        ctx.close()

        # printed worksheet (print media)
        ctx = b.new_context(viewport={"width": 794, "height": 1123}, device_scale_factor=2)
        pg = ctx.new_page()
        pg.goto(URL)
        pg.emulate_media(media="print")
        pg.wait_for_timeout(200)
        pg.locator(".worksheet").screenshot(path=str(SHOTS / "print.png"))
        made.append("print")
        ctx.close()
        b.close()

    print(json.dumps(sorted(made)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
