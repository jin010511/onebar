# OneBar

**One lesson, one file, no signal.**

OneBar is a twelve-minute lesson on equivalent fractions that lives in a single 32 KB HTML file.
It opens from a download with no connection, no account, no install and no server, and after the
file is on the phone it makes **zero network requests** — including while it runs.
A learner who shares one old Android phone with two siblings can use it, close it, lose the
browser tab, and pick up exactly where they stopped — on that phone or on another one.

AccessED Hacks 2026 entry · solo · Education access.

---

## The learner and the barrier

**Learner.** A 12-year-old in a rural district who shares one four-year-old Android phone with two
younger siblings, on a prepaid plan of about 250 MB a month. The phone lives on the kitchen shelf and
is often handed to someone else mid-session. There is usually no signal at home in the evening, and
the school's computer room is open twice a week.

**Barrier: reach and cost.** The fractions help this learner is pointed to is a video lesson on a
free course site. Reaching it costs tens of megabytes and a steady connection; the video buffers at
2G, the tab is killed when the phone changes hands, and progress disappears. The learner's real
question — *when are two fractions the same amount?* — is answerable in 32 KB.

**Before / after.**

| | Before: video lesson + online quiz | After: OneBar |
| --- | --- | --- |
| Data to start | tens of MB, needs a streaming connection | 32 KB, once, as a file |
| Requests after opening | many, every visit | 0 |
| Interrupted by a sibling closing the browser | progress lost, restart the video | resumes at the same question |
| Moved to a different phone | sign in or start over | five-character carry code |
| No power / no phone at all | nothing | printable worksheet |

## What it does

* **Concept step** — one bar that splits in two, twice: 1/2 = 2/4 = 4/8 = 8/16, so the learner sees
  that multiplying top and bottom changes the number of pieces, not the amount.
* **Guided step (3 questions)** with a worked example, then **practice (5 questions)**, including one
  "which is *not* equivalent" item that has to be read carefully.
* **Every wrong choice is diagnosed.** Each wrong option carries the misconception it represents
  ("you multiplied the top but not the bottom") and answers that misconception instead of printing
  the correct answer.
* **Carry code** — progress, score and reading settings pack into five characters
  (`U6K3A` style) with a checksum, so a mistyped code is rejected rather than silently restoring the
  wrong place. The code is meant to be written on paper or sent in one SMS; it never leaves the phone.
* **Reading tools** — four text sizes, high-contrast mode, read-aloud with the phone's own
  voice engine (nothing downloaded), full keyboard operation (Tab/Enter, or 1–4 to answer),
  visible focus, screen-reader labels, reduced-motion support.
* **A printable worksheet** generated from the same questions, so the lesson still works with no
  electricity at all.

## Run it

```bash
# the built file is the product
open dist/onebar.html              # or: copy it to a phone and open it from Files

python3 build.py                   # rebuild dist/onebar.html and docs/index.html
python3 -m pytest tests -q         # 14 tests: build budget + real JS behaviour
```

Live: <https://jin010511.github.io/onebar/> · Source: this repository.

## How it is built

`src/lesson.js` (content and misconception hints), `src/logic.js` (pure state machine, carry code),
`src/app.js` (rendering and events), `src/styles.css`, `src/index.html` (template). `build.py` inlines
all of them into one file, iterates until the printed file size is exact, and **fails the build** if
the result exceeds 160 KB, contains an external reference, or leaves a placeholder behind.

The byte budget is the point: the learner pays for every kilobyte, so the app ships no framework,
no web font, no image files (diagrams are CSS boxes) and no audio files (speech uses the device).

## What is tested (14 tests, `python3 -m pytest tests -q`)

* The built file is one document, under the byte budget, with **0 external references**, no `fetch`,
  no `XMLHttpRequest`, no `<img>` and no `<link>`.
* No JavaScript: the printable worksheet is still in the HTML (`<noscript>` path).
* The real lesson logic runs headless in QuickJS: every item has exactly one correct option and a
  hint for each wrong one; a correct answer walks the learner through all 8 items into the summary;
  a wrong answer stays on the same question, counts the error and names the misconception;
  the inverted item marks the odd one out as correct.
* Carry code: five characters, round-trips for real states, rejects a broken checksum, a short code,
  `ZZZZZ` and an empty string, and folds 0/O and 1/I/L written by hand.
* Accessibility: skip link, `aria-live` status region, `:focus-visible`, reduced motion, print
  stylesheet, real `<button>` controls, 1–4 keyboard shortcut documented on screen.

## Limitations (honest)

* **One topic.** Equivalent fractions, grade 6. The engine is content-driven, but only one lesson
  ships; nothing here claims to cover a curriculum.
* **Read-aloud depends on the device.** It uses the phone's installed speech voices. Many older
  Android builds have them; some have none and the button then does nothing. Nothing is downloaded
  to make up for it — that trade-off is deliberate.
* **Carry code carries progress, not answers.** It restores place, score and settings. It is not a
  backup of the learner's work and has no privacy value (it is not encrypted; it is five characters).
* **Not yet tested on a real 2G link or a very old Android device.** The zero-request property is
  verified by the build (there is nothing external to request) and checked in the browser, but the
  classroom evaluation is still ahead. No claim of measured learning gains is made.
* **English only** in this version.
* **No teacher view.** A teacher cannot see a class's results; the worksheet and the carry code are
  the only hand-off.

## Credits and AI disclosure

* No third-party libraries, fonts, images, audio or datasets. Everything is hand-written HTML, CSS
  and JavaScript; the fraction diagrams are styled `div`s.
* Built for AccessED Hacks 2026 during the event period. No pre-existing project was reused.
* AI assistance: an AI coding assistant (Pickle, running Claude) wrote the code and tests with the
  author, who chose the learner, the barrier and the design constraints. The lesson content and the
  misconception hints were reviewed by hand. Every claim in this README is backed by the build and
  the test suite in this repository.

MIT licensed.
