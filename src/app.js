/* OneBar app — rendering and events. Pure state transitions live in logic.js. */
(function () {
  "use strict";

  var STORAGE = "onebar.v1";
  var state = OneBarLogic.blank();
  var ui = { cut: 0, feedback: null, selected: null, carryOpen: false, carryMsg: "", carryErr: false };
  var speaking = false;

  function $(sel, root) { return (root || document).querySelector(sel); }

  function load() {
    try {
      var raw = window.localStorage.getItem(STORAGE);
      if (!raw) return;
      var saved = JSON.parse(raw);
      var keys = ["stage", "item", "correct", "wrong", "hints", "size", "contrast"];
      for (var i = 0; i < keys.length; i++) {
        if (typeof saved[keys[i]] === "number") state[keys[i]] = saved[keys[i]];
      }
      if (state.stage > 2) state.stage = 2;
    } catch (e) { /* private mode: the lesson still works, it just cannot remember */ }
  }

  function save() {
    try { window.localStorage.setItem(STORAGE, JSON.stringify(state)); } catch (e) {}
  }

  function esc(s) {
    return String(s).replace(/[&<>"]/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c];
    });
  }

  /* Visual fraction only: every caller adds the spoken text itself, so a button's
   * accessible name never depends on how a screen reader treats spans. */
  function frac(n, d) {
    return '<span class="fraction" aria-hidden="true">' +
      '<span class="num">' + n + "</span><span class=\"den\">" + d + "</span></span>";
  }

  /* "2/6" -> stacked fraction plus the words "2 over 6"; "6" -> plain number */
  function renderLabel(label) {
    var m = /^(\d+)\s*\/\s*(\d+)$/.exec(label);
    if (!m) return esc(label);
    return '<span class="sr-only">' + m[1] + " over " + m[2] + "</span>" + frac(m[1], m[2]);
  }

  function steps() {
    var names = LESSON.stages, out = "", i;
    for (i = 0; i < names.length; i++) {
      var st = state.stage > i ? "done" : (state.stage === i ? "current" : "todo");
      out += '<li data-state="' + st + '"' + (st === "current" ? ' aria-current="step"' : "") + ">" +
        (i + 1) + ". " + esc(names[i]) + "</li>";
    }
    return '<ol class="steps" aria-label="Lesson steps">' + out + "</ol>";
  }

  function feedbackHtml() {
    if (!ui.feedback) return '<div class="feedback sr-only" id="feedback" role="status" aria-live="polite"></div>';
    var kind = ui.feedback.correct ? "good" : "bad";
    var title = ui.feedback.correct ? "Correct" : "Not yet";
    return '<div class="feedback ' + kind + '" id="feedback" role="status" aria-live="polite">' +
      "<b>" + title + "</b>" + esc(ui.feedback.text) + "</div>";
  }

  function conceptView() {
    var cuts = LESSON.concept.cuts;
    var i = Math.min(ui.cut, cuts.length - 1);
    var c = cuts[i];
    var cells = "", k;
    for (k = 0; k < c.pieces; k++) {
      cells += '<span class="cell' + (k < c.shaded ? " on" : "") + '"></span>';
    }
    var chain = [];
    for (k = 0; k <= i; k++) chain.push(renderLabel(cuts[k].shaded + "/" + cuts[k].pieces));
    var more = i < cuts.length - 1
      ? '<button class="primary" data-act="cut">Cut every piece in two</button>'
      : '<button class="primary" data-act="start">Start the guided questions</button>';
    return '<h1>' + esc(LESSON.title) + "</h1>" +
      '<p class="lead">' + esc(LESSON.goal) + "</p>" +
      '<div class="card">' +
      "<h2>" + esc(LESSON.concept.heading) + "</h2>" +
      "<p>" + esc(LESSON.concept.lead) + "</p>" +
      '<div class="bar" role="img" aria-label="Bar of ' + c.pieces + " pieces, " + c.shaded + ' shaded">' + cells + "</div>" +
      '<p class="equation" id="cutline">' + chain.join(" = ") + "</p>" +
      '<p class="small">' + c.pieces + " pieces, " + c.shaded + " shaded — the highlighted length is the same as 1/2.</p>" +
      '<div class="row" style="display:flex;gap:8px;flex-wrap:wrap">' + more +
      (i > 0 ? '<button data-act="cut-back">Back one cut</button>' : "") + "</div>" +
      "</div>" +
      '<div class="card"><h2>Why it works</h2><p>' + esc(LESSON.concept.rule) + "</p>" +
      '<p class="note">' + esc(LESSON.concept.counter) + "</p></div>";
  }

  function itemView() {
    var item = OneBarLogic.itemAt(LESSON, state.stage, state.item);
    if (!item) return summaryView();
    var out = '<h1>' + esc(LESSON.title) + "</h1>" +
      '<p class="lead small">' + esc(LESSON.stages[state.stage]) + " · question " +
      (state.item + 1) + " of " + OneBarLogic.itemsForStage(LESSON, state.stage).length + "</p>" +
      '<div class="card">' +
      '<h2 id="prompt">' + esc(item.prompt) + "</h2>" +
      '<div class="options" role="group" aria-labelledby="prompt">';
    for (var i = 0; i < item.options.length; i++) {
      var o = item.options[i];
      out += '<button class="option" data-act="opt" data-opt="' + esc(o.id) + '"' +
        (ui.selected === o.id ? ' aria-pressed="true"' : "") + ">" +
        '<span class="key" aria-hidden="true">' + (i + 1) + "</span>" +
        '<span class="label">' + renderLabel(o.label) + "</span></button>";
    }
    out += "</div>" + feedbackHtml() + "</div>";
    out += '<p class="note">Tip: press 1–4 on a keyboard, or Tab to a choice and press Enter.</p>';
    return out;
  }

  function summaryView() {
    var s = OneBarLogic.score(state);
    var rem = "", i;
    for (i = 0; i < LESSON.summary.length; i++) rem += "<li>" + esc(LESSON.summary[i]) + "</li>";
    return '<h1>Lesson finished</h1>' +
      '<p class="lead">' + s.correct + " of " + s.answered + " answered correctly first time (" + s.firstTry + "%).</p>" +
      '<div class="card"><h2>What to remember</h2><ul class="remember">' + rem + "</ul>" +
      '<p class="note" style="margin-top:12px">Carry code for this progress: <code id="carrycode">' + OneBarLogic.encode(state) + "</code></p></div>" +
      '<div class="card"><h2>Keep going</h2><p>Print the worksheet below to practise with no phone at all, or start again from the first question.</p>' +
      '<button class="primary" data-act="restart">Start again</button> ' +
      '<button data-act="print">Print worksheet</button></div>';
  }

  function tools() {
    return '<div class="tools" role="group" aria-label="Reading and file tools">' +
      '<span class="label">Text size</span>' +
      '<button data-act="size-" aria-label="Smaller text">A−</button>' +
      '<button data-act="size+" aria-label="Larger text">A+</button>' +
      '<button data-act="contrast" aria-pressed="' + (state.contrast ? "true" : "false") + '">High contrast</button>' +
      '<button data-act="read" aria-pressed="' + (speaking ? "true" : "false") + '">Read aloud</button>' +
      '<button data-act="print">Print worksheet</button>' +
      '<button data-act="carry">Carry code</button>' +
      "</div>";
  }

  function carryPanel() {
    if (!ui.carryOpen) return "";
    return '<div class="card carry" id="carry">' +
      "<h2>Carry code</h2>" +
      "<p>Write this code down, or send it in one SMS. Entering it on another phone brings back your place, your score and your reading settings.</p>" +
      "<p>Your code: <code>" + OneBarLogic.encode(state) + "</code></p>" +
      '<div class="row"><label for="carryin" class="small">Enter a code</label>' +
      '<input id="carryin" name="carryin" autocomplete="off" inputmode="text" maxlength="9" aria-describedby="carrymsg">' +
      '<button class="primary" data-act="carry-apply">Use this code</button></div>' +
      '<p class="small" id="carrymsg" role="status" aria-live="polite"' + (ui.carryErr ? ' style="color:var(--bad)"' : "") + ">" + esc(ui.carryMsg) + "</p>" +
      '<p class="note">Codes never leave the phone: this file has no server and makes no requests.</p></div>';
  }

  function worksheet() {
    var out = "<h2>Worksheet — equivalent fractions</h2><p>Name: ______________________  Date: ____________</p>";
    var items = LESSON.items;
    for (var i = 0; i < items.length; i++) {
      out += '<p><strong>' + (i + 1) + ".</strong> " + esc(items[i].prompt) + "</p><p>" +
        items[i].options.map(function (o) { return "( ) " + esc(o.label); }).join(" &nbsp; ") + "</p>";
    }
    out += "<p>Remember: multiply the top and the bottom by the same number.</p>";
    return out;
  }

  function render() {
    document.documentElement.setAttribute("data-size", String(state.size));
    document.documentElement.setAttribute("data-contrast", state.contrast ? "1" : "0");
    var body;
    if (state.stage === 0) body = conceptView();
    else if (state.stage >= 3) body = summaryView();
    else body = itemView();
    $("#main").innerHTML = steps() + body + tools() + carryPanel();
    $("#worksheet").innerHTML = worksheet();
    var meter = $("#requests");
    if (meter) {
      var n = 0;
      try {
        n = window.performance.getEntriesByType("resource").filter(function (r) {
          return /^https?:/i.test(r.name);
        }).length;
      } catch (e) { n = 0; }
      meter.textContent = String(n);
    }
  }

  function announce(text) {
    if (!("speechSynthesis" in window)) return;
    try {
      window.speechSynthesis.cancel();
      if (!speaking) return;
      var u = new SpeechSynthesisUtterance(text);
      u.rate = 0.95;
      window.speechSynthesis.speak(u);
    } catch (e) {}
  }

  function currentSpeech() {
    if (state.stage === 0) return LESSON.concept.heading + ". " + LESSON.concept.lead;
    var item = OneBarLogic.itemAt(LESSON, state.stage, state.item);
    if (!item) return "Lesson finished.";
    var opts = item.options.map(function (o, i) { return (i + 1) + ". " + o.label; }).join("; ");
    return item.prompt + ". Choices: " + opts;
  }

  function choose(optionId) {
    var res = OneBarLogic.answer(state, LESSON, optionId);
    if (!res.option) return;
    state = res.state;
    ui.selected = optionId;
    ui.feedback = { correct: res.correct, text: res.feedback };
    save();
    render();
    announce(res.feedback);
    var fb = $("#feedback");
    if (fb && fb.focus) { fb.setAttribute("tabindex", "-1"); fb.focus({ preventScroll: true }); }
  }

  function applyCarry(value) {
    var s = OneBarLogic.decode(value);
    if (!s) {
      ui.carryMsg = "That code did not check out. Five characters, no spaces — check for a swapped 0/O or 1/I.";
      ui.carryErr = true;
      render();
      return;
    }
    state = s;
    ui.cut = 0;
    ui.feedback = null;
    ui.carryMsg = "Loaded. You are at " + LESSON.stages[Math.min(state.stage, 2)] + ".";
    ui.carryErr = false;
    save();
    render();
  }

  document.addEventListener("click", function (ev) {
    var el = ev.target.closest ? ev.target.closest("[data-act]") : null;
    if (!el) return;
    var act = el.getAttribute("data-act");
    if (act === "opt") {
      choose(el.getAttribute("data-opt"));
    } else if (act === "cut") {
      ui.cut = Math.min(ui.cut + 1, LESSON.concept.cuts.length - 1); render();
    } else if (act === "cut-back") {
      ui.cut = Math.max(ui.cut - 1, 0); render();
    } else if (act === "start") {
      state.stage = 1; state.item = 0; ui.feedback = null; save(); render();
    } else if (act === "restart") {
      state = OneBarLogic.blank(); ui.cut = 0; ui.feedback = null; save(); render();
    } else if (act === "size+") {
      state.size = Math.min(3, state.size + 1); save(); render();
    } else if (act === "size-") {
      state.size = Math.max(0, state.size - 1); save(); render();
    } else if (act === "contrast") {
      state.contrast = state.contrast ? 0 : 1;
      document.documentElement.setAttribute("data-contrast", state.contrast ? "1" : "0");
      save(); render();
    } else if (act === "read") {
      speaking = !speaking;
      if (!speaking) { try { window.speechSynthesis.cancel(); } catch (e) {} }
      render();
      if (speaking) announce(currentSpeech());
    } else if (act === "print") {
      window.print();
    } else if (act === "carry") {
      ui.carryOpen = !ui.carryOpen; render();
      var input = $("#carryin"); if (input) input.focus();
    } else if (act === "carry-apply") {
      applyCarry($("#carryin") ? $("#carryin").value : "");
    }
  });

  document.addEventListener("keydown", function (ev) {
    var tag = (ev.target && ev.target.tagName) || "";
    if (tag === "INPUT" || tag === "TEXTAREA" || ev.metaKey || ev.ctrlKey || ev.altKey) return;
    if (ev.key >= "1" && ev.key <= "4" && state.stage >= 1 && state.stage <= 2) {
      var item = OneBarLogic.itemAt(LESSON, state.stage, state.item);
      if (!item) return;
      var idx = Number(ev.key) - 1;
      if (item.options[idx]) { ev.preventDefault(); choose(item.options[idx].id); }
    }
  });

  load();
  render();
  window.OneBar = {
    view: function () { return document.getElementById("main").innerHTML; },
    state: function () { return state; },
    choose: choose,
    applyCarry: applyCarry
  };
})();
