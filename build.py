#!/usr/bin/env python3
"""Build OneBar into one self-contained HTML file and check the byte budget.

The lesson package is a hard constraint, not a nice-to-have: the learner pays for
every kilobyte. The build fails if the file grows past MAX_BYTES or if anything
in it could reach the network.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
DIST = ROOT / "dist"
OUT = DIST / "onebar.html"
PAGES = ROOT / "docs" / "index.html"   # GitHub Pages serves this exact file
MAX_BYTES = 160 * 1024

PARTS = [("styles.css", "STYLES"), ("lesson.js", "LESSON"), ("logic.js", "LOGIC"), ("app.js", "APP")]


def render(size_kb: str) -> str:
    html = (SRC / "index.html").read_text(encoding="utf-8")
    for name, key in PARTS:
        body = (SRC / name).read_text(encoding="utf-8")
        html = html.replace(f"%%{key}%%", body)
    return html.replace("%%SIZEKB%%", size_kb)


def main() -> int:
    size_kb = "100"
    html = render(size_kb)
    for _ in range(8):
        n = len(html.encode("utf-8"))
        new_kb = f"{n / 1024:.0f}"
        if new_kb == size_kb:
            break
        size_kb = new_kb
        html = render(size_kb)
    n = len(html.encode("utf-8"))
    if "%%" in html:
        print("FAIL: unsubstituted placeholder")
        return 1
    if n > MAX_BYTES:
        print(f"FAIL: {n} bytes is over the {MAX_BYTES} byte budget")
        return 1
    DIST.mkdir(parents=True, exist_ok=True)
    OUT.write_text(html, encoding="utf-8")
    PAGES.parent.mkdir(parents=True, exist_ok=True)
    PAGES.write_text(html, encoding="utf-8")
    externals = re.findall(r'(?:src|href)\s*=\s*["\'](https?:|//)', html)
    if externals:
        print(f"FAIL: {len(externals)} external reference(s) would hit the network")
        return 1
    print(f"built {OUT.relative_to(ROOT)} + {PAGES.relative_to(ROOT)} — {n:,} bytes ({n/1024:.0f} KB), 0 external references")
    return 0


if __name__ == "__main__":
    sys.exit(main())
