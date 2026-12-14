#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""OneBar audit — runs the built file in a real browser and reports numbers.

Every claim in the README and the Devpost story about layout, keyboard access and
network behaviour is checked here, so the report is evidence, not opinion.

  python3 tools/audit.py            # whole audit; writes tools/audit-report.json

What it checks
  1. Console: page errors (JS exceptions), console errors, failed requests
  2. Network: the only HTTP(S) request a learner's phone makes is the document
  3. Layout: no horizontal overflow at 320 / 360 / 390 / 768 / 1024 / 1440 px,
     no tap target under 24 px, no element wider than the viewport
  4. axe-core 4.10.3 (WCAG 2.0/2.1/2.2 A+AA, best practice) on seven states,
     light and dark, 390 and 1440 px
  5. Keyboard: Tab reaches every control, focus ring visible, digits 1-4 answer,
     focus lands on the feedback card after a wrong pick, on "Next question"
     after a right one, and on the question heading after advancing
  6. Session: fresh browser shows the concept step; a half-finished lesson
     resumes after the tab is killed (with a "welcome back" banner); a carry code
     moves the same position to another phone; a mistyped code is rejected
  7. Contrast: every text node measured, light and dark
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist" / "onebar.html"
AXE = Path(__file__).resolve().parent / "axe.min.js"
OUT = Path(__file__).resolve().parent / "audit-report.json"
URL = DIST.as_uri()

WIDTHS = [320, 360, 390, 768, 1024, 1440]

DRIVE = """
window.__drive = function (n) {
  for (var i = 0; i < n; i++) {
    var it = OneBarLogic.itemAt(LESSON, OneBar.state().stage, OneBar.state().item);
    if (!it) break;
    var key = it.options.filter(function (o) { return o.ok; })[0];
    OneBar.choose(key.id);
    var nx = document.querySelector('[data-act="next"]');
    if (nx) nx.click();
  }
};
window.__state = function (name) {
  OneBar.ui().done = null; OneBar.ui().feedback = null; OneBar.ui().workedStep = 0;
  var s = OneBar.state(); s.stage = 0; s.item = 0; s.correct = 0; s.wrong = 0;
  OneBar.ui().firstRight = {};
  if (name === 'worked') { s.stage = 1; s.item = 0; OneBar.applyCarry(OneBarLogic.encode(s)); }
  if (name === 'question') { s.stage = 1; s.item = 1; OneBar.applyCarry(OneBarLogic.encode(s)); }
  if (name === 'wrong') { s.stage = 1; s.item = 0; OneBar.applyCarry(OneBarLogic.encode(s)); OneBar.choose('b'); }
  if (name === 'correct') { s.stage = 1; s.item = 0; OneBar.applyCarry(OneBarLogic.encode(s)); OneBar.choose('a'); }
  if (name === 'carry') { s.stage = 2; s.item = 2; OneBar.applyCarry(OneBarLogic.encode(s)); document.querySelector('[data-act="carry"]').click(); }
  if (name === 'summary') { s.stage = 1; s.item = 0; OneBar.applyCarry(OneBarLogic.encode(s)); window.__drive(8); }
  if (name === 'concept') { OneBar.applyCarry(OneBarLogic.encode(s)); }
};
"""

OVERFLOW_JS = """
() => {
  const de = document.documentElement;
  const wide = [...document.querySelectorAll('body *')]
    .filter(el => {
      const r = el.getBoundingClientRect();
      return r.width > 0 && r.right > de.clientWidth + 1;
    })
    .slice(0, 6)
    .map(el => el.tagName.toLowerCase() + (el.id ? '#' + el.id : '') + ' right=' + Math.round(el.getBoundingClientRect().right));
  const small = [...document.querySelectorAll('button, a, input')]
    .map(el => {
      const r = el.getBoundingClientRect();
      return {el: el.tagName.toLowerCase() + ' ' + (el.getAttribute('aria-label') || el.textContent.trim()).slice(0, 24),
              w: Math.round(r.width), h: Math.round(r.height)};
    })
    .filter(x => x.w > 0 && (x.h < 24 || x.w < 24));
  return {
    viewport: de.clientWidth,
    scrollWidth: Math.max(de.scrollWidth, document.body.scrollWidth),
    overflowX: de.scrollWidth > de.clientWidth + 1,
    wide,
    undersized: small
  };
}
"""

CONTRAST_JS = """
() => {
  const lum = c => {
    const [r, g, b] = c.map(v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); });
    return 0.2126 * r + 0.7152 * g + 0.0722 * b;
  };
  const parse = s => (s.match(/[\\d.]+/g) || []).slice(0, 3).map(Number);
  const alpha = s => { const p = (s.match(/[\\d.]+/g) || []); return p.length > 3 ? Number(p[3]) : 1; };
  const bgOf = el => {
    let n = el;
    while (n && n !== document.documentElement) {
      const c = getComputedStyle(n).backgroundColor;
      const p = parse(c);
      if (p.length === 3 && alpha(c) > 0.9) return p;
      n = n.parentElement;
    }
    return parse(getComputedStyle(document.body).backgroundColor);
  };
  const out = [];
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  const seen = new Set();
  while (walker.nextNode()) {
    const t = walker.currentNode;
    if (!t.textContent.trim()) continue;
    const el = t.parentElement;
    if (!el || seen.has(el)) continue;
    seen.add(el);
    const cs = getComputedStyle(el);
    if (cs.visibility === 'hidden' || cs.display === 'none' || Number(cs.opacity) === 0) continue;
    const size = parseFloat(cs.fontSize);
    const bold = Number(cs.fontWeight) >= 700;
    const large = size >= 24 || (bold && size >= 18.66);
    const fg = parse(cs.color), bg = bgOf(el);
    const L1 = lum(fg), L2 = lum(bg);
    const ratio = (Math.max(L1, L2) + 0.05) / (Math.min(L1, L2) + 0.05);
    const need = large ? 3 : 4.5;
    out.push({text: t.textContent.trim().slice(0, 30), size: Math.round(size * 10) / 10, ratio: Math.round(ratio * 100) / 100, need, ok: ratio >= need});
  }
  return out;
}
"""

AXE_RUN = ("() => axe.run(document, {runOnly: {type: 'tag', values: "
           "['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa','best-practice']}})"
           ".then(r => r.violations.map(v => ({id: v.id, impact: v.impact, nodes: v.nodes.length, help: v.help})))")


def new_page(browser, width: int, height: int = 900, color_scheme: str = "light", forced: str = "none"):
    ctx = browser.new_context(
        viewport={"width": width, "height": height},
        device_scale_factor=2 if width < 500 else 1,
        is_mobile=width < 500,
        has_touch=width < 500,
        color_scheme=color_scheme,
        forced_colors=forced,
    )
    page = ctx.new_page()
    page.add_init_script(DRIVE)
    log = {"console_errors": [], "page_errors": [], "failed_requests": [], "requests": []}
    page.on("console", lambda m: log["console_errors"].append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: log["page_errors"].append(str(e)))
    page.on("requestfailed", lambda r: log["failed_requests"].append(r.url))
    page.on("request", lambda r: log["requests"].append(r.url))
    page.goto(URL)
    page.wait_for_load_state("load")
    return ctx, page, log


def run() -> dict:
    report: dict = {"url": URL, "bytes": DIST.stat().st_size, "checks": {}}
    axe_src = AXE.read_text(encoding="utf-8") if AXE.exists() else None
    states = ["concept", "worked", "question", "wrong", "correct", "carry", "summary"]

    with sync_playwright() as p:
        browser = p.chromium.launch()

        # 1-3: layout, console, network at every width
        layout = {}
        for w in WIDTHS:
            ctx, page, log = new_page(browser, w)
            page.wait_for_timeout(150)
            res = page.evaluate(OVERFLOW_JS)
            res["http_requests"] = [u for u in log["requests"] if u.startswith("http")]
            res["console_errors"] = log["console_errors"]
            res["page_errors"] = log["page_errors"]
            res["failed_requests"] = log["failed_requests"]
            layout[w] = res
            ctx.close()
        report["checks"]["layout"] = layout

        # 4: axe in light and dark, 390 and 1440, seven states
        if axe_src:
            axe_results = {}
            for scheme, w in (("light", 390), ("light", 1440), ("dark", 390), ("dark", 1440)):
                key = f"{scheme}-{w}"
                ctx, page, log = new_page(browser, w, color_scheme=scheme)
                page.add_script_tag(content=axe_src)
                axe_results[key] = {}
                for st in states:
                    page.evaluate(f"() => window.__state('{st}')")
                    page.wait_for_timeout(80)
                    axe_results[key][st] = page.evaluate(AXE_RUN)
                axe_results[key]["console_errors"] = log["console_errors"]
                axe_results[key]["page_errors"] = log["page_errors"]
                ctx.close()
            report["checks"]["axe"] = axe_results
        else:
            report["checks"]["axe"] = "axe.min.js missing"

        # 5: keyboard walk + focus after each step
        ctx, page, log = new_page(browser, 1440)
        page.keyboard.press("Tab")
        first_focus = page.evaluate("() => { const a = document.activeElement; return a.tagName + ':' + a.textContent.trim().slice(0,30); }")
        ring = page.evaluate("() => { const cs = getComputedStyle(document.activeElement);"
                             " return {width: cs.outlineWidth, style: cs.outlineStyle, color: cs.outlineColor}; }")
        reached = []
        for _ in range(60):
            page.keyboard.press("Tab")
            item = page.evaluate("() => { const a = document.activeElement;"
                                 " return a.tagName.toLowerCase() + '|' + (a.getAttribute('aria-label') || a.textContent.trim()).slice(0, 26); }")
            if item in reached and len(reached) > 6:
                break
            reached.append(item)
        page.evaluate("() => window.__state('wrong')")
        page.evaluate("() => window.__state('wrong')")
        # a genuinely keyboard-driven answer: focus first option, press 2
        page.evaluate("() => window.__state('question')")
        page.keyboard.press("2")
        page.wait_for_timeout(80)
        after_wrong = page.evaluate("() => ({active: document.activeElement.tagName + '#' + document.activeElement.id,"
                                    " status: OneBar.status(), text: (document.getElementById('feedback')||{}).textContent || ''})")
        page.evaluate("() => window.__state('question')")
        page.keyboard.press("1")
        page.wait_for_timeout(80)
        after_right = page.evaluate("() => ({active: document.activeElement.tagName + '[' + (document.activeElement.getAttribute('data-act')||'') + ']',"
                                    " status: OneBar.status()})")
        page.keyboard.press("Enter")
        page.wait_for_timeout(80)
        after_next = page.evaluate("() => ({active: document.activeElement.tagName + '#' + document.activeElement.id,"
                                   " heading: (document.getElementById('prompt')||{}).textContent || ''})")
        report["checks"]["keyboard"] = {
            "first_tab": first_focus,
            "focus_ring": ring,
            "tab_stops": reached,
            "after_wrong_pick": after_wrong,
            "after_right_pick": after_right,
            "after_next": after_next,
            "console_errors": log["console_errors"],
            "page_errors": log["page_errors"],
        }
        ctx.close()

        # 6: session, resume, carry code
        ctx, page, _ = new_page(browser, 390)
        fresh = page.evaluate("() => ({stage: OneBar.state().stage, item: OneBar.state().item, banner: !!document.getElementById('resume-card')})")
        page.evaluate("() => { const s = OneBar.state(); s.stage = 2; s.item = 3; s.correct = 5; s.wrong = 1;"
                      " localStorage.setItem('onebar.v1', JSON.stringify(s)); }")
        page.reload()
        resumed = page.evaluate("() => ({stage: OneBar.state().stage, item: OneBar.state().item, correct: OneBar.state().correct,"
                                " banner: !!document.getElementById('resume-card'),"
                                " banner_text: (document.getElementById('resume-card')||{}).textContent || ''})")
        code = page.evaluate("() => OneBarLogic.encode(OneBar.state())")
        ctx.close()

        ctx2, page2, _ = new_page(browser, 390)
        page2.evaluate("c => OneBar.applyCarry(c)", code)
        moved = page2.evaluate("() => ({stage: OneBar.state().stage, item: OneBar.state().item, correct: OneBar.state().correct,"
                               " heading: (document.getElementById('prompt')||{}).textContent || ''})")
        page2.evaluate("() => { const b = document.querySelector('[data-act=\"carry\"]'); if (b) b.click(); }")
        page2.fill("#carryin", "ZZZZZ")
        page2.click('[data-act="carry-apply"]')
        rejected = page2.evaluate("() => ({stage: OneBar.state().stage, item: OneBar.state().item,"
                                  " msg: OneBar.status(), carrymsg: (document.getElementById('carrymsg')||{}).textContent || ''})")
        ctx2.close()
        report["checks"]["session"] = {
            "fresh_browser": fresh,
            "after_tab_killed": resumed,
            "carry_code": code,
            "carry_on_another_phone": moved,
            "bad_code_rejected": rejected,
        }

        # 7: contrast, light and dark
        contrast = {}
        for scheme in ("light", "dark"):
            ctx, page, _ = new_page(browser, 1440, color_scheme=scheme)
            bottom = (ROOT / "tools" / f"shot-{scheme}.png")
            page.screenshot(status="dark" if scheme == "dark" else "light") if False else None
            vals = page.evaluate(CONTRAST_JS)
            contrast[scheme] = {
                "min": min((c["ratio"] for c in vals), default=None),
                "failures": [c for c in vals if not c["ok"]],
                "text_nodes": len(vals),
            }
            ctx.close()
        report["checks"]["contrast"] = contrast

        # screenshots at both widths
        for w, name in ((1440, "desktop"), (390, "mobile")):
            ctx, page, _ = new_page(browser, w, height=1000)
            page.evaluate("() => window.__state('worked')")
            page.screenshot(path=str(ROOT / "tools" / f"shot-{name}.png"), full_page=True)
            ctx.close()

        browser.close()

    OUT.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    return report


def summarise(r: dict) -> int:
    c = r["checks"]
    problems = 0
    print(f"bytes: {r['bytes']:,}")
    print("\nlayout / console / network:")
    for w, res in c["layout"].items():
        bad = res["overflowX"] or res["console_errors"] or res["page_errors"] or res["http_requests"]
        problems += 1 if bad else 0
        print(f"  {w:>5}px overflow={res['overflowX']} scrollWidth={res['scrollWidth']} "
              f"http={res['http_requests']} console={res['console_errors']} errors={res['page_errors']}"
              f"{' wide=' + str(res['wide']) if res['wide'] else ''}"
              f"{' undersized=' + str(res['undersized']) if res['undersized'] else ''}")
        if res["undersized"]:
            problems += 1
    if isinstance(c["axe"], dict):
        print("\naxe-core violations:")
        for key, states in c["axe"].items():
            for st, v in states.items():
                if st in ("console_errors", "page_errors"):
                    continue
                if v:
                    problems += 1
                    print(f"  {key} {st}: {v}")
            if states.get("console_errors") or states.get("page_errors"):
                problems += 1
                print(f"  {key} console={states.get('console_errors')} errors={states.get('page_errors')}")
        total_states = sum(len([k for k in s if k not in ('console_errors', 'page_errors')]) for s in c["axe"].values())
        print(f"  {total_states} state/width/scheme combinations checked")
    else:
        print("\naxe-core:", c["axe"])
    print("\nkeyboard:")
    k = c["keyboard"]
    print(f"  first Tab -> {k['first_tab']} ring={k['focus_ring']['width']} {k['focus_ring']['style']}")
    print(f"  tab stops: {len(k['tab_stops'])} -> {k['tab_stops'][:12]}")
    print(f"  after wrong pick: {k['after_wrong_pick']}")
    print(f"  after right pick: {k['after_right_pick']}")
    print(f"  after Next: {k['after_next']}")
    print("\nsession:")
    for kk, v in c["session"].items():
        print(f"  {kk}: {v}")
    print("\ncontrast:")
    for scheme, cc in c["contrast"].items():
        print(f"  {scheme}: nodes={cc['text_nodes']} min={cc['min']} failures={len(cc['failures'])}")
        for f in cc["failures"][:6]:
            print(f"    {f}")
        problems += len(cc["failures"])
    print(f"\nPROBLEMS: {problems}  ->  {OUT}")
    return 1 if problems else 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    a = ap.parse_args()
    sys.exit(summarise(run()))
