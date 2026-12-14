# OneBar

**One lesson, one file, no signal.**

OneBar is a twelve-minute lesson on equivalent fractions in a single 48 KB HTML file.
It opens from a download with no connection, no account, no install and no server, and after the
file is on the phone it makes **zero network requests** — while it runs, and every time after.
A learner who shares one old Android phone with two siblings can close it, lose the tab, and pick up
exactly where they stopped — on that phone or on another one, with a five-character code.

AccessED Hacks 2026 entry · solo · education access.

---

## Try it in 30 seconds

1. Open <https://jin010511.github.io/onebar/>.
2. Press **Cut every piece in two** twice, then **Start the guided questions**.
3. Answer with the keys **1–4** or by touch. Choose a wrong one on purpose: the page answers
   the mistake, not the question.

To check the offline claim yourself: save the page (`Ctrl+S`, or Share → Save to Files on a phone),
turn the data off, open the saved file. The counter in the header reads 0 network requests.

## The learner and the barrier

**Learner.** A 12-year-old in a rural district who shares one four-year-old Android phone with two
younger siblings, on a prepaid plan of about 250 MB a month. The phone lives on the kitchen shelf and
is often handed to someone else mid-session. There is usually no signal at home in the evening, and
the school's computer room is open twice a week.

**Barrier: reach and cost.** The fractions help this learner is pointed to is a free lesson page.
Reaching it costs hundreds of kilobytes to megabytes and a steady connection; the page buffers, the
tab is killed when the phone changes hands, and progress disappears. The learner's real question —
*when are two fractions the same amount?* — is answerable in 48 KB.

**Measured, not estimated** (`tools/benchmark_alternatives.py`, 2026-12-15, 400 kbps / 400 ms link,
Chromium 160, 390×844 viewport, first visit, no cache):

| | Bytes to start | Requests |
| --- | --- | --- |
| Khan Academy — equivalent amount of pizza | 259 KB | 11 |
| BBC Bitesize — Fractions (KS3) | 235 KB | 51 |
| Math is Fun — Fractions | 320 KB | 33 |
| IXL — identify equivalent fractions (grade 4) | 2,804 KB | 186 |
| **OneBar** | **48 KB, once** | **0** |

OneBar opened and answered a question 0.2 s after the file loaded, with no network at all. IXL took
59 s to reach an interactive state on the same link. The full JSON, including the exact URLs and
timestamps, is `tools/alternatives.json`; the pages are public lesson pages of the kind a learner is
pointed to — the comparison is about what has to be downloaded, not about how well they teach.

**Before / after.**

| | Before: online lesson + quiz | After: OneBar |
| --- | --- | --- |
| Data to start | 235 KB – 2.8 MB, needs a connection | 48 KB, once, as a file |
| Requests after opening | 11 – 186, every visit | 0 |
| Interrupted by a sibling closing the browser | progress lost, start again | resumes at the same question |
| Moved to a different phone | sign in or start over | five-character carry code |
| No power / no phone at all | nothing | printed worksheet and answer key |

## What it does

* **Concept step** — one bar that splits in two, twice: 1/2 = 2/4 = 4/8 = 8/16, so the learner sees
  that multiplying top and bottom changes the number of pieces, not the amount.
* **Worked example** — the rule used once on the same bar, one step at a time, before any question is
  asked.
* **Guided (3 questions) then practice (5)** — every fraction question carries a bar for the fraction
  in the question, including one "which is *not* equivalent" item that has to be read carefully.
* **Every wrong choice is diagnosed.** Each wrong option carries the misconception it represents
  ("you multiplied the top but not the bottom") and answers that misconception instead of printing
  the correct answer. The learner stays on the question until they fix it.
* **A right answer is shown, not just scored** — the two fraction bars are put side by side
  (6/8 = 3/4) before moving on.
* **Honest score.** The summary reports first picks that were right and the number of wrong picks,
  not an inflated "correct" count. A lesson restored from a carry code says so instead.
* **Carry code** — progress, score and reading settings pack into five characters (`JA21C` style) with
  a checksum, so a mistyped code is rejected rather than silently restoring the wrong place. The code
  is meant to be written on paper or sent in one SMS; it never leaves the phone.
* **Welcome back** — reopening the file offers the exact question the learner stopped at, or a clean
  start.
* **Reading tools** — four text sizes, high contrast, dark screen (follows the phone), read-aloud with
  the phone's own voice engine (nothing downloaded), full keyboard operation (Tab/Enter, or 1–4 to
  answer), visible focus, screen-reader labels and one live region that announces each change,
  reduced-motion support, Windows high-contrast (forced colours) rules.
* **Printable worksheet and teacher's answer key** — generated by the build from the same questions,
  with the misconception behind each wrong choice. Present in the file even with JavaScript off.

## How it was tested

| What | Result | How |
| --- | --- | --- |
| Build size / network references | 48,733 bytes, 0 external references, 0 `data:` URIs | build fails otherwise |
| Automated tests | **23 passed** | `python3 -m pytest tests -q` (QuickJS runs the real lesson logic) |
| Horizontal overflow | none at 320 / 360 / 390 / 768 / 1024 / 1440 px | `tools/audit.py` |
| Console / page errors / requests | 0 / 0 / 0 in every state | `tools/audit.py` |
| axe-core 4.10.3 (WCAG 2.0–2.2 A+AA, best practice) | **0 violations** in 28 combinations: 7 screens × 390/1440 px × light/dark | `tools/audit.py` |
| Text contrast | lowest 6.71:1 light, 8.86:1 dark | every text node measured |
| Keyboard | focus moves to the feedback after a wrong pick, to "Next question" after a right one, and to the question heading on advance | `tools/audit.py` |
| Session | fresh → concept; tab killed → same question + welcome-back card; carry code → same question on a clean browser; `ZZZZZ` rejected | `tools/audit.py` |
| Slow link | table above | `tools/benchmark_alternatives.py` |

The audit writes `tools/audit-report.json`; screenshots of every state are in `screens/` and the
demo frames in `demo/shots/`.

**Not tested:** no classroom, no measured learning gains, no real 2G link, no very old Android device,
one English-only lesson, no screen-reader session by a blind user (the announcement path is built and
inspectable, but the honest evidence here is an automated audit plus keyboard testing).
Read-aloud depends on the phone having a speech voice; if it has none the button says so.

## Run it

```bash
python3 build.py                     # builds dist/onebar.html + docs/index.html, checks the byte budget
python3 -m pytest tests -q           # 23 tests
python3 tools/audit.py               # browser audit (needs playwright + chromium)
python3 demo/capture_shots.py && python3 demo/make_video.py   # demo video, captions, transcript
```

**On a phone, with no data:** open the page once, save it (Share → Save to Files, or long-press →
Download), then open the saved file. There is nothing else to install and nothing to sign in to.

## How it is built

`src/lesson.js` (content, misconception hints, bars, answer keys), `src/logic.js` (pure state machine,
carry code), `src/app.js` (rendering and events), `src/styles.css`, `src/index.html` (template).
`build.py` inlines the sources into one file, generates the printable worksheet and answer key from
the same lesson data, iterates until the printed size is exact, and **fails the build** if the result
exceeds 160 KB, contains an external reference or leaves a placeholder behind.

The byte budget is the point: the learner pays for every kilobyte, so the app ships no framework,
no web font, no image files (diagrams are CSS boxes) and no audio files (speech uses the device).

## Limitations

* **One topic.** Equivalent fractions, one standard (CCSS 4.NF.A.1). The engine is content-driven, but
  only one lesson ships; nothing here claims to cover a curriculum.
* **Read-aloud depends on the device.** Many older Android builds have speech voices; some have none,
  and the button then says so. Nothing is downloaded to make up for it — that trade-off is deliberate.
* **Carry code carries progress, not answers.** It restores place, score and reading settings. It is
  five characters and not encrypted; it is not a backup and has no privacy value.
* **No teacher view.** A teacher cannot see a class's results; the printed answer key and the carry
  code are the only hand-off.
* **English only** in this version.

## Credits and AI disclosure

* No third-party libraries, fonts, images, audio or datasets in the product. The fraction diagrams are
  styled `div`s. `tools/axe.min.js` (MPL 2.0) is used by the audit script only and is never part of
  the file a learner opens.
* Built during the event (2026-12-13, revised 2026-12-15). No pre-existing project was reused.
* AI assistance: an AI coding assistant (Pickle, running Claude) wrote the code, tests, audit scripts
  and demo assets with the author, who chose the learner, the barrier and the design constraints.
  The lesson content and misconception hints were reviewed by hand. Every number in this README is
  produced by the build, the test suite, `tools/audit.py` or `tools/benchmark_alternatives.py`.

MIT licensed.
