#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""OneBar 검증 — 브라우저 없이 실제 앱 JS 를 실행한다.

1) 빌드 결과물이 단일 파일·외부 요청 0개·바이트 예산 이내인지
2) quickjs 로 lesson.js + logic.js 를 실제 실행해
   - 문항 전환·정답/오답 피드백·오답별 개념 힌트
   - carry code(5자) 왕복·체크섬 오타 거부·키패드 혼동 문자 정규화
3) 접근성 정적 점검(건너뛰기 링크·aria-live·버튼 라벨·확대 가능)
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest
import quickjs

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
DIST = ROOT / "dist" / "onebar.html"


@pytest.fixture(scope="module")
def js():
    ctx = quickjs.Context()
    ctx.eval((SRC / "lesson.js").read_text(encoding="utf-8"))
    ctx.eval((SRC / "logic.js").read_text(encoding="utf-8"))
    return ctx


@pytest.fixture(scope="module")
def html() -> str:
    return DIST.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def app() -> str:
    return (SRC / "app.js").read_text(encoding="utf-8")


# ---------------------------------------------------------------- build budget
def test_single_file_without_network(html: str) -> None:
    assert not re.search(r'(?:src|href)\s*=\s*["\']https?:', html)
    assert "@import" not in html
    assert "fetch(" not in html and "XMLHttpRequest" not in html
    assert len(html.encode("utf-8")) < 160 * 1024


def test_document_is_a_whole_lesson(html: str) -> None:
    assert html.startswith("<!doctype html>")
    assert 'lang="en"' in html
    assert 'name="viewport"' in html
    assert "equivalent fractions" in html.lower()
    # the lesson survives with JS off
    assert "<noscript>" in html
    assert 'id="worksheet"' in html


def test_no_external_assets_or_fonts(html: str) -> None:
    assert "fonts.googleapis" not in html
    assert not re.search(r"<img[^>]+src=", html)
    assert "<link" not in html


# ------------------------------------------------------------------ answer flow
def test_every_item_has_exactly_one_key_and_hints(js) -> None:
    js.eval(
        """
        var _report = {items: LESSON.items.length, bad: []};
        for (var i = 0; i < LESSON.items.length; i++) {
          var it = LESSON.items[i];
          var keys = it.options.filter(function (o) { return o.ok; });
          if (keys.length !== 1) _report.bad.push(it.id + ':keys=' + keys.length);
          for (var j = 0; j < it.options.length; j++) {
            var o = it.options[j];
            if (!o.ok && !(o.hint && o.hint.length > 20) && !(it.hints && it.hints.wrongPick)) {
              _report.bad.push(it.id + ':' + o.id + ':no-hint');
            }
          }
        }
        JSON.stringify(_report);
        """
    )
    report = js.eval("JSON.stringify(_report)")
    import json

    data = json.loads(report)
    assert data["items"] == 8
    assert data["bad"] == []


def test_answer_moves_through_all_items_to_summary(js) -> None:
    js.eval(
        """
        var s = OneBarLogic.blank(); s.stage = 1;
        var seen = [];
        var guard = 0;
        while (s.stage < 3 && guard++ < 40) {
          var it = OneBarLogic.itemAt(LESSON, s.stage, s.item);
          if (!it) { break; }
          var key = it.options.filter(function (o) { return o.ok; })[0];
          seen.push(it.id);
          var r = OneBarLogic.answer(s, LESSON, key.id);
          if (!r.correct) { throw new Error('key option marked wrong: ' + it.id); }
          s = r.state;
        }
        JSON.stringify({ids: seen, stage: s.stage, correct: s.correct, wrong: s.wrong});
        """
    )
    import json

    out = json.loads(js.eval("JSON.stringify({ids: seen, stage: s.stage, correct: s.correct, wrong: s.wrong})"))
    assert out["ids"] == ["g1", "g2", "g3", "p1", "p2", "p3", "p4", "p5"]
    assert out["stage"] == 3
    assert out["correct"] == 8
    assert out["wrong"] == 0


def test_wrong_option_names_the_misconception(js) -> None:
    js.eval(
        """
        var s = OneBarLogic.blank(); s.stage = 1; s.item = 0;
        var r = OneBarLogic.answer(s, LESSON, 'b');
        JSON.stringify({correct: r.correct, text: r.feedback, stage: r.state.stage, item: r.state.item, wrong: r.state.wrong});
        """
    )
    import json

    out = json.loads(js.eval("JSON.stringify({correct: r.correct, text: r.feedback, stage: r.state.stage, item: r.state.item, wrong: r.state.wrong})"))
    assert out["correct"] is False
    assert "multiplied the top by 2" in out["text"]
    # a wrong answer keeps the learner on the same question
    assert out["stage"] == 1 and out["item"] == 0
    assert out["wrong"] == 1


def test_inverted_item_answers_the_odd_one_out(js) -> None:
    js.eval(
        """
        var s = OneBarLogic.blank(); s.stage = 2; s.item = 3;   // p4
        var right = OneBarLogic.answer(s, LESSON, 'd');
        var s2 = OneBarLogic.blank(); s2.stage = 2; s2.item = 3;
        var wrong = OneBarLogic.answer(s2, LESSON, 'a');
        JSON.stringify({right: right.correct, wrong: wrong.correct, hint: wrong.feedback});
        """
    )
    import json

    out = json.loads(js.eval("JSON.stringify({right: right.correct, wrong: wrong.correct, hint: wrong.feedback})"))
    assert out["right"] is True
    assert out["wrong"] is False
    assert "odd one out" in out["hint"]


def test_score_counts_first_try(js) -> None:
    js.eval(
        """
        var s = OneBarLogic.blank(); s.correct = 7; s.wrong = 1;
        var a = OneBarLogic.score(s);
        var b = OneBarLogic.score(OneBarLogic.blank());
        JSON.stringify({a: a, b: b});
        """
    )
    import json

    out = json.loads(js.eval("JSON.stringify({a: a, b: b})"))
    assert out["a"] == {"answered": 8, "correct": 7, "wrong": 1, "firstTry": 88}
    assert out["b"]["firstTry"] == 0


# ------------------------------------------------------------------- carry code
def test_carry_code_is_five_chars_and_round_trips(js) -> None:
    js.eval(
        """
        var states = [
          OneBarLogic.blank(),
          {stage: 2, item: 4, correct: 5, wrong: 2, hints: 1, size: 3, contrast: 1},
          {stage: 1, item: 2, correct: 2, wrong: 1, hints: 0, size: 0, contrast: 0},
          {stage: 3, item: 0, correct: 8, wrong: 1, hints: 0, size: 1, contrast: 0}
        ];
        var out = states.map(function (s) {
          var c = OneBarLogic.encode(s);
          return {code: c, len: c.length, back: OneBarLogic.decode(c)};
        });
        JSON.stringify(out);
        """
    )
    import json

    out = json.loads(js.eval("JSON.stringify(out)"))
    assert [o["len"] for o in out] == [5, 5, 5, 5]
    for o in out:
        assert o["back"] is not None
    assert out[1]["back"] == {"stage": 2, "item": 4, "correct": 5, "wrong": 2, "hints": 1, "size": 3, "contrast": 1}
    assert out[2]["back"]["size"] == 0
    assert out[3]["back"]["stage"] == 3


def test_carry_code_rejects_typos(js) -> None:
    js.eval(
        """
        var code = OneBarLogic.encode({stage: 2, item: 3, correct: 6, wrong: 1, hints: 1, size: 2, contrast: 0});
        var last = code.charAt(4);
        var swapped = code.slice(0, 4) + (last === '0' ? '1' : '0');
        var dropped = code.slice(0, 4);
        var garbage = 'ZZZZZ';
        JSON.stringify({
          ok: OneBarLogic.decode(code) !== null,
          badChecksum: OneBarLogic.decode(swapped),
          short: OneBarLogic.decode(dropped),
          garbage: OneBarLogic.decode(garbage),
          empty: OneBarLogic.decode('')
        });
        """
    )
    import json

    out = json.loads(js.eval("JSON.stringify({ok: OneBarLogic.decode(code) !== null, badChecksum: OneBarLogic.decode(swapped) === null, short: OneBarLogic.decode(dropped) === null, garbage: OneBarLogic.decode(garbage) === null, empty: OneBarLogic.decode('') === null})"))
    assert out == {"ok": True, "badChecksum": True, "short": True, "garbage": True, "empty": True}


def test_carry_code_survives_keypad_confusion(js) -> None:
    js.eval(
        """
        var s = {stage: 1, item: 3, correct: 3, wrong: 2, hints: 0, size: 1, contrast: 0};
        var code = OneBarLogic.encode(s);
        var messy = ' ' + code.toLowerCase().split('').join('-') + ' ';
        JSON.stringify({code: code, messy: messy, back: OneBarLogic.decode(messy)});
        """
    )
    import json

    out = json.loads(js.eval("JSON.stringify({code: code, messy: messy, back: OneBarLogic.decode(messy)})"))
    assert out["back"] == {"stage": 1, "item": 3, "correct": 3, "wrong": 2, "hints": 0, "size": 1, "contrast": 0}
    # 0/O and 1/I/L are folded before the checksum is read
    js.eval("var fold = OneBarLogic.normalise('o0i1l');")
    assert js.eval("fold") == "00111"


def test_carry_code_covers_every_stage(js) -> None:
    assert js.eval("OneBarLogic.encode(OneBarLogic.blank())") != js.eval(
        "OneBarLogic.encode({stage:2,item:4,correct:8,wrong:0,hints:0,size:1,contrast:0})"
    )


# --------------------------------------------------------------- accessibility
def test_accessibility_basics(html: str) -> None:
    assert '<a class="skip" href="#main">' in html
    assert 'aria-live="polite"' in html
    assert 'role="status"' in html
    assert ":focus-visible" in html
    assert "prefers-reduced-motion" in html
    assert "@media print" in html
    assert 'aria-pressed' in html
    # text can grow without a download
    assert 'data-size="' in html and "--root-size" in html


def test_controls_are_real_buttons(html: str) -> None:
    app = (SRC / "app.js").read_text(encoding="utf-8")
    assert "<div class=\"option\"" not in app
    assert re.search(r'<button class="option"', app)
    assert "onclick=" not in html
    # keyboard shortcut documented on screen
    assert "press 1–4" in app


# ------------------------------------------------- promise vs implementation
def test_worked_example_is_rendered(js, html: str) -> None:
    """The story says Guided has a worked example; the screen has to show it."""
    app = (SRC / "app.js").read_text(encoding="utf-8")
    assert "LESSON.worked" in app and "workedHtml" in app
    assert js.eval("LESSON.worked.steps.length") == 4
    # the four steps reach the built file through the lesson data
    assert "3 was multiplied by 2 to become 6." in html
    assert "worked-next" in app and "workedStep" in app


def test_every_item_that_can_show_a_bar_has_one(js) -> None:
    """A visual model on the items where a bar can carry the idea."""
    js.eval("var _bars = LESSON.items.filter(function (i) { return i.stem && i.answer; }).map(function (i) { return i.id; });")
    import json

    ids = json.loads(js.eval("JSON.stringify(_bars)"))
    assert ids == ["g1", "g2", "p1", "p2", "p3", "p5"]
    js.eval(
        "var _bad = LESSON.items.filter(function (i) {"
        " if (!i.stem) return false;"
        " return i.answer.shaded * i.stem.pieces !== i.stem.shaded * i.answer.pieces;"
        "}).map(function (i) { return i.id; });"
    )
    assert json.loads(js.eval("JSON.stringify(_bad)")) == []


def test_summary_does_not_overclaim(html: str) -> None:
    app = (SRC / "app.js").read_text(encoding="utf-8")
    # the old wording claimed a first-time score it could not compute
    assert "answered correctly first time" not in app
    assert "First pick right on" in app
    assert "Restored from a carry code" in app


# -------------------------------------------------------------- live regions
def test_one_live_region_that_survives_rerender(html: str, app: str) -> None:
    assert 'id="status" role="status" aria-live="polite"' in html
    # the card with feedback is plain content now, so nothing is announced twice
    assert 'class="feedback sr-only"' not in app
    assert "setStatus" in app


def test_focus_moves_with_the_lesson(app: str) -> None:
    assert 'ui.focus = "next"' in app and 'ui.focus = "feedback"' in app and 'ui.focus = "prompt"' in app
    assert 'id="prompt" tabindex="-1"' in app


# ----------------------------------------------------------- reading options
def test_dark_screen_and_forced_colours(html: str) -> None:
    assert "prefers-color-scheme: dark" in html
    assert 'html[data-theme="dark"]' in html
    assert "forced-colors: active" in html
    assert "data-act=\"theme\"" in (SRC / "app.js").read_text(encoding="utf-8")


def test_answer_options_advertise_their_keys(app: str) -> None:
    assert 'aria-keyshortcuts' in app


def test_speech_failure_is_explained(app: str) -> None:
    assert "no speech voice installed" in app
    assert "voicesReady" in app


# --------------------------------------------------------- printable support
def test_worksheet_prints_with_and_without_javascript(html: str, js) -> None:
    assert html.count('class="ws-q"') == 8
    assert html.count("<tr><td><b>") == 8
    assert 'id="worksheet"' in html
    noscript = html.split("<noscript>")[1].split("</noscript>")[0]
    assert 'class="ws-q"' not in noscript          # the sheet is real DOM, not a copy
    assert ".worksheet { display: block; }" in noscript
    assert "Answer key (teacher copy)" in html
    # printed layout hides the interactive screen
    printed = re.sub(r"\s+", "", html)
    assert "@mediaprint{" in printed
    assert "#main" in printed.split("@mediaprint{")[1].split("}}")[0]
