# tools/

Scripts that check the claims in the README and the Devpost story. They are not part of the
product — nothing here ships in `dist/onebar.html`.

| Script | What it does | Output |
| --- | --- | --- |
| `audit.py` | Loads `dist/onebar.html` in Chromium: layout at 320–1440 px, console errors, HTTP requests, axe-core (7 screens × 390/1440 × light/dark), keyboard focus order, session resume, carry code, contrast | `audit-report.json`, prints a summary |
| `benchmark_alternatives.py` | Loads four public free fractions lessons and OneBar on a throttled 400 kbps / 400 ms link and counts bytes and requests | `alternatives.json` |
| `make_screens.py` | Captures the 3:2 gallery images and the thumbnail from the built file | `../screens/*.png`, `../thumbnail-3x2.png` |
| `axe.min.js` | axe-core 4.10.3 (MPL 2.0), used only by `audit.py` | — |

```bash
python3 tools/audit.py
python3 tools/benchmark_alternatives.py
python3 tools/make_screens.py
```

They need Playwright with a Chromium build. On a machine whose Chromium is missing shared
libraries, download and unpack the Debian packages into a directory and point
`LD_LIBRARY_PATH` at it, for example:

```bash
LD_LIBRARY_PATH=/workspace/.libs/usr/lib/x86_64-linux-gnu python3 tools/audit.py
```

The demo shots have their own capture script: `demo/capture_shots.py`, then `demo/make_video.py`.
