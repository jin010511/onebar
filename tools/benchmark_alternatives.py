#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Measure OneBar against public free fractions lessons on the same slow link.

The before/after table in the project story is a measured claim, so the "before"
side is measured here rather than estimated: real public lesson pages, loaded on
a 400 kbps / 400 ms link (a common rural prepaid profile), counting the bytes
actually transferred and the requests made, and timing until the document is
interactive.

  python3 tools/benchmark_alternatives.py            # writes tools/alternatives.json

Pages are public and were reached without an account on 2026-12-15. They are
the kind of resource a learner is pointed to, not competitors we disparage:
the comparison is about what has to be downloaded, not about teaching quality.
"""
from __future__ import annotations

import json
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist" / "onebar.html"
OUT = Path(__file__).resolve().parent / "alternatives.json"

THROTTLE = {
    "offline": False,
    "downloadThroughput": 400 * 1024 / 8,   # 400 kbps
    "uploadThroughput": 400 * 1024 / 8,
    "latency": 400,                          # 400 ms RTT
}

ALTERNATIVES = [
    ("Khan Academy — equivalent amount of pizza (video lesson)",
     "https://www.khanacademy.org/math/cc-fourth-grade-math/comparing-fractions-and-equivalent-fractions/imp-equivalent-fractions-2/v/equivalent-amount-of-pizza"),
    ("BBC Bitesize — Fractions (KS3 topic lesson)",
     "https://www.bbc.co.uk/bitesize/topics/zsxhfg8"),
    ("IXL — Identify equivalent fractions (grade 4 practice)",
     "https://www.ixl.com/math/grade-4/identify-equivalent-fractions"),
    ("Math is Fun — Fractions (reference lesson)",
     "https://www.mathsisfun.com/fractions.html"),
]


def measure(page, url: str, settle_ms: int = 8000) -> dict:
    cdp = page.context.new_cdp_session(page)
    cdp.send("Network.enable")
    cdp.send("Network.emulateNetworkConditions", THROTTLE)
    state = {"bytes": 0, "requests": 0, "failed": 0}
    hosts: dict[str, int] = {}

    def on_finished(e):
        state["bytes"] += int(e.get("encodedDataLength", 0) or 0)

    def on_response(e):
        state["requests"] += 1

    def on_failed(e):
        state["failed"] += 1

    cdp.on("Network.loadingFinished", on_finished)
    cdp.on("Network.responseReceived", on_response)
    cdp.on("Network.loadingFailed", on_failed)

    t0 = time.monotonic()
    out = {"url": url}
    try:
        page.goto(url, wait_until="domcontentloaded", timeout=90000)
        out["dom_interactive_s"] = round(time.monotonic() - t0, 2)
        page.wait_for_timeout(settle_ms)
        out["window_s"] = round(time.monotonic() - t0, 2)
        out["title"] = page.title()[:90]
        out["visible_chars"] = page.evaluate("() => document.body.innerText.trim().length")
    except Exception as e:
        out["error"] = type(e).__name__ + ": " + str(e)[:140]
        out["window_s"] = round(time.monotonic() - t0, 2)
    out.update(
        bytes=state["bytes"],
        kilobytes=round(state["bytes"] / 1024),
        requests=state["requests"],
        failed=state["failed"],
    )
    return out


def measure_onebar(page) -> dict:
    cdp = page.context.new_cdp_session(page)
    cdp.send("Network.enable")
    cdp.send("Network.emulateNetworkConditions", THROTTLE)
    http_requests: list[str] = []
    page.on("request", lambda r: http_requests.append(r.url))
    t0 = time.monotonic()
    page.goto(DIST.as_uri(), wait_until="load", timeout=60000)
    loaded = time.monotonic() - t0
    page.evaluate("() => { OneBar.state().stage = 1; OneBar.applyCarry(OneBarLogic.encode(OneBar.state())); }")
    page.keyboard.press("1")
    answered = time.monotonic() - t0
    return {
        "bytes": DIST.stat().st_size,
        "kilobytes": round(DIST.stat().st_size / 1024),
        "requests": len([u for u in http_requests if u.startswith("http")]),
        "load_s": round(loaded, 2),
        "time_to_answered_question_s": round(answered, 2),
        "dom_nodes": page.evaluate("() => document.getElementsByTagName('*').length"),
    }


def main() -> int:
    results = {
        "measured_at": time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime()),
        "link": "400 kbps down / 400 kbps up / 400 ms RTT (Chrome DevTools throttling, Chromium 160 headless)",
        "onebar": None,
        "alternatives": [],
    }
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
        results["onebar"] = measure_onebar(ctx.new_page())
        ctx.close()
        for name, url in ALTERNATIVES:
            ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
            r = measure(ctx.new_page(), url)
            r["name"] = name
            results["alternatives"].append(r)
            ctx.close()
        browser.close()
    OUT.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(results, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
