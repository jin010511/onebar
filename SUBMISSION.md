# Devpost submission draft — AccessED Hacks 2026

Event: <https://accessed-hacks.devpost.com/> · Challenge ID 31795 · registered 2026-12-13 18:52 KST (Working solo)
Deadline: 2026-12-20 17:00 EST = **2026-12-21 07:00 KST**

## Project fields

**Project name:** OneBar

**Tagline (max ~60):** A whole fractions lesson in one 32 KB file that works with no signal.

**What it does (short):** OneBar is a twelve-minute lesson on equivalent fractions that is a single
32 KB HTML file. It opens from a download with no connection, no account and no install, makes zero
network requests while it runs, resumes where the learner stopped after someone else closes the
browser, and moves to another phone with a five-character carry code. Every wrong answer names the
misconception behind it. It also prints as a worksheet, for when there is no phone or power at all.

## About the project (long description)

### Inspiration

The learner I had in mind is 12 and shares one four-year-old Android phone with two younger siblings.
The phone sits on the kitchen shelf, the prepaid plan is about 250 MB a month, and there is usually no
signal at home in the evening. The fractions help she is pointed to is a video lesson on a free course
site: tens of megabytes, a steady connection, and a tab that gets killed when the phone changes hands.

Her question — *when are two fractions the same amount?* — fits in 32 KB. The lesson never did, because
it was packaged for a connection she does not have.

### What it does

* A concept step where one bar splits in two, twice: 1/2 = 2/4 = 4/8 = 8/16. The learner sees that
  multiplying top and bottom changes the number of pieces, not the amount.
* Three guided questions with a worked example, then five practice questions, including one
  "which is *not* equivalent" item that has to be read carefully.
* Every wrong option carries the misconception it represents ("you multiplied the top but not the
  bottom") and answers that misconception instead of revealing the answer.
* A five-character carry code with a checksum packs progress, score and reading settings, so a
  half-finished lesson can be written on paper or sent in one SMS and continued on another phone.
  A mistyped code is rejected rather than silently restoring the wrong place.
* Reading tools: four text sizes, high-contrast mode, read-aloud using the phone's own voice engine
  (nothing downloaded), full keyboard use (Tab/Enter, or 1–4 to answer), visible focus, screen-reader
  labels, reduced motion.
* A printable worksheet generated from the same questions.

### Before and after, measured

| | Video lesson + online quiz | OneBar |
| --- | --- | --- |
| Bytes to start | tens of MB; our own reference clip (60 s, 720p, 1 Mbps) is ~7.5 MB, about 240× this whole lesson | **32,289 bytes**, once |
| Network requests after opening | many, every visit | **0** — the build fails if any external reference exists, and the page shows a live request counter |
| Browser closed by a sibling | restart the video | resume at the same question |
| Move to another phone | sign in or start over | five-character carry code |
| No phone or no power | nothing | printed worksheet |

### How it was built

No framework, no web font, no image files, no audio files: the fraction diagrams are styled `div`s,
the audio is the device's own text-to-speech. `build.py` inlines the five source files into one HTML
document, iterates until the printed file size is exact, and fails if the output exceeds 160 KB,
contains an external reference, or leaves a placeholder behind. `src/logic.js` is a pure state machine
(answers, scoring, carry code) so it can be tested headless.

### Challenges

* **The byte budget is a design constraint, not a checklist item.** A carry code, an illustration and
  read-aloud all wanted to be images or audio files; each was solved with CSS, arithmetic or the
  device instead.
* **Diagnosing without a model.** A 32 KB file cannot call an LLM, so the diagnosis lives in the
  content: each wrong option is authored with the misconception it represents. That also makes the
  feedback explainable and identical offline.
* **A progress code a person can copy by hand.** 18 bits of state plus a checksum, base32 without
  I/L/O/U so 1/l and 0/O cannot be confused on a keypad, and 0/O and 1/I/L are folded on entry.

### What I learned

Access is mostly a packaging decision. The same twelve minutes of teaching is either unreachable or
free depending on what has to be downloaded first.

### What's next

More lessons on the same engine (the content is data), a teacher's printable answer key, and a
classroom test on a real old phone over 2G — the evaluation this prototype still lacks.

### Built with

HTML, CSS, vanilla JavaScript, Web Speech API (device voices), localStorage, Python (build + tests),
pytest, QuickJS (headless logic tests).

## Links for the Devpost form

* Try it out (live): <https://jin010511.github.io/onebar/>
* Try it out (source): <https://github.com/jin010511/onebar>
* Single file to download: <https://github.com/jin010511/onebar/blob/main/dist/onebar.html>
* Video: (optional for this event) — see `demo/onebar-demo.mp4` in this folder; upload to YouTube if we
  want it as a link, otherwise the live demo and screenshots carry the entry.

## Screenshots (to upload, 3:2)

See `screens/` — concept step, a diagnosed wrong answer, the carry code, high contrast + large text,
the printed worksheet.

## Judges' four criteria — where the evidence is

| Criterion | Evidence |
| --- | --- |
| Barrier Removed | specific learner, specific barrier (cost + connectivity + a shared device), before/after table, zero-request build rule |
| Learning Value | one concrete task (decide and make equivalent fractions), concept → guided → practice, misconception feedback instead of answers |
| Inclusive Experience | keyboard-only path, 1–4 shortcuts, four text sizes, high contrast, device TTS, reduced motion, printable fallback, no account |
| Working Prototype & Explanation | live URL, 14 automated tests, build byte budget, honest limitations section, AI disclosure |
