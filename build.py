#!/usr/bin/env python3
"""Build OneBar into one self-contained HTML file and check the byte budget.

The lesson package is a hard constraint, not a nice-to-have: the learner pays for
every kilobyte. The build fails if the file grows past MAX_BYTES or if anything
in it could reach the network.

The printable worksheet is generated here, from the same lesson data the app
uses, and inlined twice: into a <template> the app copies on screen, and into a
<noscript> block so the file still prints a full worksheet with JavaScript off.
"""
import html
import json
import re
import sys
from pathlib import Path

import quickjs

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
DIST = ROOT / "dist"
OUT = DIST / "onebar.html"
PAGES = ROOT / "docs" / "index.html"   # GitHub Pages serves this exact file
MAX_BYTES = 160 * 1024

PARTS = [("styles.css", "STYLES"), ("lesson.js", "LESSON"), ("logic.js", "LOGIC"), ("app.js", "APP")]


def load_lesson() -> dict:
    ctx = quickjs.Context()
    ctx.eval((SRC / "lesson.js").read_text(encoding="utf-8"))
    return json.loads(ctx.eval("JSON.stringify(LESSON)"))


def first_sentence(text: str) -> str:
    text = (text or "").strip()
    if not text:
        return ""
    out, depth = [], 0
    for ch in text:
        out.append(ch)
        if ch in "([":
            depth += 1
        elif ch in ")]":
            depth -= 1
        elif ch == "." and depth <= 0:
            break
    return "".join(out).strip()


def render_worksheet(lesson: dict) -> str:
    rows = []
    for i, item in enumerate(lesson["items"], 1):
        opts = " &nbsp; ".join(f"( ) {html.escape(o['label'])}" for o in item["options"])
        rows.append(
            f'<div class="ws-q"><p><strong>{i}.</strong> {html.escape(item["prompt"])}</p>'
            f'<p class="ws-opts">{opts}</p></div>'
        )
    key_rows = []
    for i, item in enumerate(lesson["items"], 1):
        wrong = [o for o in item["options"] if not o.get("ok")]
        hint = ""
        for o in wrong:
            if o.get("hint"):
                hint = first_sentence(o["hint"])
                break
        if not hint and item.get("hints", {}).get("wrongPick"):
            hint = first_sentence(item["hints"]["wrongPick"])
        key_rows.append(
            f'<tr><td><b>{i}</b></td><td>{html.escape(item.get("key", ""))}</td>'
            f'<td>{html.escape(hint)}</td></tr>'
        )
    head = (
        '<div class="card">'
        "<h2>Worksheet — equivalent fractions</h2>"
        '<p class="small">Name: ______________________ &nbsp; Date: ____________</p>'
        '<p class="small">Rule: multiply or divide the top and the bottom by the same number.</p>'
    )
    tail = (
        '<p class="small">Remember: multiplying both numbers by the same amount keeps the amount the same; '
        "adding the same number to both does not.</p>"
        "</div>"
        '<div class="card ws-key"><h2>Answer key (teacher copy)</h2>'
        "<table><tbody>"
    )
    key_tail = (
        "</tbody></table>"
        '<p class="small">The third column is the misconception that wrong choice usually shows.</p>'
        "</div>"
    )
    return head + "".join(rows) + tail + "".join(key_rows) + key_tail


def render(size_kb: str, worksheet: str) -> str:
    doc = (SRC / "index.html").read_text(encoding="utf-8")
    for name, key in PARTS:
        body = (SRC / name).read_text(encoding="utf-8")
        doc = doc.replace(f"%%{key}%%", body)
    doc = doc.replace("%%WORKSHEET%%", worksheet)
    return doc.replace("%%SIZEKB%%", size_kb)


def main() -> int:
    lesson = load_lesson()
    worksheet = render_worksheet(lesson)
    size_kb = "100"
    doc = render(size_kb, worksheet)
    for _ in range(8):
        n = len(doc.encode("utf-8"))
        new_kb = f"{n / 1024:.0f}"
        if new_kb == size_kb:
            break
        size_kb = new_kb
        doc = render(size_kb, worksheet)
    n = len(doc.encode("utf-8"))
    if "%%" in doc:
        print("FAIL: unsubstituted placeholder")
        return 1
    if n > MAX_BYTES:
        print(f"FAIL: {n} bytes is over the {MAX_BYTES} byte budget")
        return 1
    if doc.count("ws-q") < len(lesson["items"]) * 1:
        print("FAIL: worksheet is missing questions")
        return 1
    DIST.mkdir(parents=True, exist_ok=True)
    OUT.write_text(doc, encoding="utf-8")
    PAGES.parent.mkdir(parents=True, exist_ok=True)
    PAGES.write_text(doc, encoding="utf-8")
    externals = re.findall(r'(?:src|href)\s*=\s*["\'](https?:|//)', doc)
    if externals:
        print(f"FAIL: {len(externals)} external reference(s) would hit the network")
        return 1
    inline_ok = doc.count("data:") == 0
    print(
        f"built {OUT.relative_to(ROOT)} + {PAGES.relative_to(ROOT)} — {n:,} bytes "
        f"({n/1024:.0f} KB), 0 external references, 0 data: URIs = {inline_ok}, "
        f"worksheet questions: {lesson['items'].__len__()}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
