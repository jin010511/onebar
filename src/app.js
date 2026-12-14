/* OneBar app — rendering and events. Pure state transitions live in logic.js. */
(function () {
  "use strict";

  var STORAGE = "onebar.v1";
  var THEME_KEY = "onebar.theme";

  var state = OneBarLogic.blank();
  var ui = {
    cut: 0,
    workedStep: 0,
    feedback: null,
    done: null,          /* the question just answered correctly, waiting for "Next" */
    carryOpen: false,
    carryMsg: "",
    carryErr: false,
    resume: null,        /* saved position found on load */
    firstRight: {},      /* item id -> was the first pick right? (this round only) */
    focus: null,         /* 'prompt' | 'feedback' | 'next' | 'summary' */
    theme: "",           /* '' = follow the device, 'dark', 'light' */
    voiceNote: ""
  };
  var speaking = false;

  function $(sel, root) { return (root || document).querySelector(sel); }

  /* ---------------------------------------------------------------- storage */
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
      if (state.stage > 0 || state.item > 0) {
        ui.resume = { stage: state.stage, item: state.item };
      }
    } catch (e) { /* private mode: the lesson still works, it just cannot remember */ }
  }

  function save() {
    try { window.localStorage.setItem(STORAGE, JSON.stringify(state)); } catch (e) {}
  }

  function loadTheme() {
    try { ui.theme = window.localStorage.getItem(THEME_KEY) || ""; } catch (e) { ui.theme = ""; }
    applyTheme();
  }

  function applyTheme() {
    var root = document.documentElement;
    if (ui.theme) root.setAttribute("data-theme", ui.theme);
    else root.removeAttribute("data-theme");
    try { window.localStorage.setItem(THEME_KEY, ui.theme); } catch (e) {}
  }

  /* ------------------------------------------------------------------- text */
  function esc(s) {
    return String(s).replace(/[&<>"]/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c];
    });
  }

  /* Visual fraction only: every caller adds the spoken text itself, so a button's
   * accessible name never depends on how a screen reader treats spans. */
  function frac(n, d) {
    return '<span class="fraction" aria-hidden="true">' +
      '<span class="num">' + n + '</span><span class="den">' + d + "</span></span>";
  }

  /* "2/6" -> stacked fraction plus the words "2 over 6"; "6" -> plain number */
  function renderLabel(label) {
    var m = /^(\d+)\s*\/\s*(\d+)$/.exec(label);
    if (!m) return esc(label);
    return '<span class="sr-only">' + m[1] + " over " + m[2] + "</span>" + frac(m[1], m[2]);
  }

  /* One fraction bar. The shading is the only thing that carries meaning, so the
   * picture gets a sentence as its accessible name. */
  function bar(spec, name) {
    if (!spec) return "";
    var cells = "", k;
    for (k = 0; k < spec.pieces; k++) {
      cells += '<span class="cell' + (k < spec.shaded ? " on" : "") + '"></span>';
    }
    return '<div class="bar' + (spec.pieces > 10 ? " thin" : "") + '" role="img" aria-label="' +
      esc(name) + '">' + cells + "</div>";
  }

  function barPair(a, b) {
    return '<div class="bars">' +
      '<div class="bcol"><span class="small">' + esc(a.label) + "</span>" +
      bar(a.spec, a.name) + "</div>" +
      '<div class="beq" aria-hidden="true">=</div>' +
      '<div class="bcol"><span class="small">' + esc(b.label) + "</span>" +
      bar(b.spec, b.name) + "</div></div>";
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

  /* The feedback card is plain content, not a live region: the one live region on
   * the page (#status, in the template) is what speaks, so a screen reader hears
   * the same sentence once. */
  function feedbackHtml() {
    if (!ui.feedback) return "";
    var kind = ui.feedback.correct ? "good" : "bad";
    var title = ui.feedback.correct ? "Correct" : "Not yet";
    return '<div class="feedback ' + kind + '" id="feedback" tabindex="-1">' +
      "<b>" + title + "</b>" + esc(ui.feedback.text) + "</div>";
  }

  /* ---------------------------------------------------------------- screens */
  function conceptView() {
    var cuts = LESSON.concept.cuts;
    var i = Math.min(ui.cut, cuts.length - 1);
    var c = cuts[i];
    var chain = [];
    for (var k = 0; k <= i; k++) chain.push(renderLabel(cuts[k].shaded + "/" + cuts[k].pieces));
    var more = i < cuts.length - 1
      ? '<button class="primary" data-act="cut">Cut every piece in two</button>'
      : '<button class="primary" data-act="start">Start the guided questions</button>';
    return '<h1>' + esc(LESSON.title) + "</h1>" +
      '<p class="lead">' + esc(LESSON.goal) + "</p>" +
      '<div class="card">' +
      "<h2>" + esc(LESSON.concept.heading) + "</h2>" +
      "<p>" + esc(LESSON.concept.lead) + "</p>" +
      bar({ pieces: c.pieces, shaded: c.shaded }, "Bar of " + c.pieces + " pieces, " + c.shaded + " shaded") +
      '<p class="equation" id="cutline">' + chain.join(" = ") + "</p>" +
      '<p class="small">' + c.pieces + " pieces, " + c.shaded + " shaded — the highlighted length is still 1/2.</p>" +
      '<div class="row">' + more +
      (i > 0 ? '<button data-act="cut-back">Back one cut</button>' : "") + "</div>" +
      "</div>" +
      '<div class="card"><h2>Why it works</h2><p>' + esc(LESSON.concept.rule) + "</p>" +
      '<p class="note">' + esc(LESSON.concept.counter) + "</p>" +
      '<p class="note">' + esc(LESSON.standard) + "</p></div>";
  }

  /* The worked example the guided step promises. Shown before the first guided
   * question, one step at a time, on the same bar the concept step used. */
  function workedHtml() {
    var w = LESSON.worked;
    var shown = Math.min(ui.workedStep, w.steps.length);
    var out = '<div class="card worked"><h2>' + esc(w.heading) + "</h2>" +
      '<p class="small">' + esc(w.lead) + "</p>";
    if (shown >= 2) {
      out += barPair(
        { label: "1/3", spec: w.bars[0], name: "Bar of 3 pieces, 1 shaded" },
        { label: "2/6", spec: w.bars[1], name: "Bar of 6 pieces, 2 shaded" }
      );
    }
    out += '<ol class="worked-steps">';
    for (var i = 0; i < shown; i++) out += "<li>" + esc(w.steps[i]) + "</li>";
    out += "</ol>";
    if (shown < w.steps.length) {
      out += '<button class="primary" data-act="worked-next">' + (shown === 0 ? "Show the first step" : "Next step") + "</button>";
    } else {
      out += '<button class="primary" data-act="worked-done">Start question 1</button>';
    }
    out += "</div>";
    return out;
  }

  function itemView() {
    var item = OneBarLogic.itemAt(LESSON, state.stage, state.item);
    if (!item) return summaryView();
    var total = OneBarLogic.itemsForStage(LESSON, state.stage).length;

    /* A question just answered right: show both bars and the next step, instead of
     * replacing the screen before the learner can see why it was right. */
    if (ui.done) {
      var d = ui.done;
      return '<h1>' + esc(LESSON.title) + "</h1>" +
        '<p class="lead small">' + esc(LESSON.stages[d.stage]) + " · question " + d.item + " of " + d.total + "</p>" +
        '<div class="card"><h2 id="prompt" tabindex="-1">' + esc(d.prompt) + "</h2>" +
        feedbackHtml() +
        (d.bars || "") +
        '<div class="row"><button class="primary" data-act="next">' + (d.last ? "See what to remember" : "Next question") + "</button></div></div>";
    }

    var out = '<h1>' + esc(LESSON.title) + "</h1>" +
      '<p class="lead small">' + esc(LESSON.stages[state.stage]) + " · question " +
      (state.item + 1) + " of " + total + "</p>";
    if (state.stage === 1 && state.item === 0 && !ui.feedback) out += workedHtml();
    out += '<div class="card">' +
      '<h2 id="prompt" tabindex="-1">' + esc(item.prompt) + "</h2>";
    if (item.stem) {
      out += bar(item.stem, "Bar of " + item.stem.pieces + " pieces, " + item.stem.shaded + " shaded");
    }
    out += '<div class="options" role="group" aria-labelledby="prompt">';
    for (var i = 0; i < item.options.length; i++) {
      var o = item.options[i];
      out += '<button class="option" data-act="opt" data-opt="' + esc(o.id) + '" aria-keyshortcuts="' + (i + 1) + '">' +
        '<span class="key" aria-hidden="true">' + (i + 1) + "</span>" +
        '<span class="label">' + renderLabel(o.label) + "</span></button>";
    }
    out += "</div>" + feedbackHtml() + "</div>";
    if (item.note) out += '<p class="note">' + esc(item.note) + "</p>";
    out += '<p class="note">Tip: press 1–4 on a keyboard, or Tab to a choice and press Enter.</p>';
    return out;
  }

  function summaryView() {
    var s = OneBarLogic.score(state);
    var ids = Object.keys(ui.firstRight), first = 0, i;
    for (i = 0; i < ids.length; i++) if (ui.firstRight[ids[i]]) first++;
    var line;
    if (ids.length) {
      line = "First pick right on " + first + " of " + ids.length + " questions. " +
        "Wrong picks along the way: " + s.wrong + ".";
    } else {
      line = "Restored from a carry code: " + s.correct + " correct answers and " + s.wrong + " wrong picks.";
    }
    var rem = "";
    for (i = 0; i < LESSON.summary.length; i++) rem += "<li>" + esc(LESSON.summary[i]) + "</li>";
    return '<h1 id="prompt" tabindex="-1">Lesson finished</h1>' +
      '<p class="lead">' + esc(line) + "</p>" +
      '<div class="card"><h2>What to remember</h2><ul class="remember">' + rem + "</ul>" +
      '<p class="note" style="margin-top:12px">Carry code for this progress: <code>' + OneBarLogic.encode(state) + "</code></p></div>" +
      '<div class="card"><h2>Keep going</h2>' +
      "<p>The five practice questions again, with a fresh score — or print the worksheet and answer key to work with no phone at all.</p>" +
      '<button class="primary" data-act="review">Practise the five questions again</button> ' +
      '<button data-act="print">Print worksheet</button></div>';
  }

  function tools() {
    return '<div class="tools" role="group" aria-label="Reading and file tools">' +
      '<span class="label">Text size</span>' +
      '<button data-act="size-" aria-label="Smaller text">A−</button>' +
      '<button data-act="size+" aria-label="Larger text">A+</button>' +
      '<button data-act="contrast" aria-pressed="' + (state.contrast ? "true" : "false") + '">High contrast</button>' +
      '<button data-act="theme" aria-pressed="' + (ui.theme === "dark" ? "true" : "false") + '">Dark screen</button>' +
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
      '<div class="carry-entry"><label for="carryin" class="small">Enter a code from another phone</label>' +
      '<div class="row"><input id="carryin" name="carryin" autocomplete="off" inputmode="text" maxlength="9" aria-describedby="carrymsg">' +
      '<button class="primary" data-act="carry-apply">Use this code</button></div></div>' +
      '<p class="small" id="carrymsg"' + (ui.carryErr ? ' style="color:var(--bad)"' : "") + ">" + esc(ui.carryMsg) + "</p>" +
      '<p class="note">Codes never leave the phone: this file has no server and makes no requests.</p></div>';
  }

  function resumeBanner() {
    if (!ui.resume) return "";
    var stage = LESSON.stages[Math.min(ui.resume.stage, 2)];
    return '<div class="card resume" id="resume-card"><h2>Welcome back</h2>' +
      "<p>You stopped at <b>" + esc(stage) + " · question " + (ui.resume.item + 1) + "</b> on this phone. " +
      "Pick up there, or start the lesson again.</p>" +
      '<div class="row"><button class="primary" data-act="resume">Continue where I stopped</button>' +
      '<button data-act="restart">Start over</button></div></div>';
  }

  function render() {
    document.documentElement.setAttribute("data-size", String(state.size));
    document.documentElement.setAttribute("data-contrast", state.contrast ? "1" : "0");
    var body;
    if (state.stage === 0) body = conceptView();
    else if (state.stage >= 3) body = summaryView();
    else body = itemView();
    $("#view").innerHTML = steps() + body;
    $("#resume").innerHTML = resumeBanner();
    $("#view").insertAdjacentHTML("beforeend", tools() + carryPanel());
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
    var target = null;
    if (ui.focus === "prompt") target = $("#prompt");
    else if (ui.focus === "feedback") target = $("#feedback");
    else if (ui.focus === "next") target = $('[data-act="next"]');
    else if (ui.focus === "worked") target = $('[data-act="worked-next"], [data-act="worked-done"]');
    ui.focus = null;
    if (target && target.focus) target.focus({ preventScroll: false });
  }

  /* -------------------------------------------------------------- speaking */
  var lastStatus = "";
  function setStatus(text) {
    var el = $("#status");
    if (!el) return;
    if (text === lastStatus) text = text + "\u200B";  /* so a repeated sentence still announces */
    lastStatus = text;
    el.textContent = "";
    window.setTimeout(function () { el.textContent = text; }, 30);
  }

  function voicesReady() {
    try {
      return !!(window.speechSynthesis && window.speechSynthesis.getVoices().length);
    } catch (e) { return false; }
  }

  function announce(text) {
    setStatus(text);
    if (!speaking) return;
    try {
      if (!("speechSynthesis" in window)) return;
      window.speechSynthesis.cancel();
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

  /* ---------------------------------------------------------------- actions */
  function choose(optionId) {
    var item = OneBarLogic.itemAt(LESSON, state.stage, state.item);
    if (!item) return;
    var res = OneBarLogic.answer(state, LESSON, optionId);
    if (!res.option) return;
    if (!(item.id in ui.firstRight)) ui.firstRight[item.id] = !!res.correct;
    var answeredStage = state.stage, answeredItem = state.item + 1;
    var total = OneBarLogic.itemsForStage(LESSON, state.stage).length;
    state = res.state;
    save();
    if (res.correct) {
      var good = item.options.filter(function (o) { return o.ok; })[0];
      var stemLabel = item.stem ? (item.stem.shaded + "/" + item.stem.pieces) : "";
      ui.feedback = { correct: true, text: res.feedback };
      ui.done = {
        prompt: item.prompt, stage: answeredStage, item: answeredItem, total: total,
        last: state.stage >= 3,
        bars: item.stem && item.answer
          ? barPair(
              { label: stemLabel, spec: item.stem, name: "Bar of " + item.stem.pieces + " pieces, " + item.stem.shaded + " shaded" },
              { label: good.label, spec: item.answer, name: "Bar of " + item.answer.pieces + " pieces, " + item.answer.shaded + " shaded" }
            )
          : ""
      };
      ui.focus = "next";
      render();
      announce("Correct. " + (ui.done.last ? "That was the last question." : "Press Next question to continue."));
    } else {
      ui.done = null;
      ui.feedback = { correct: false, text: res.feedback };
      ui.focus = "feedback";
      render();
      announce("Not yet. " + res.feedback);
    }
  }

  function applyCarry(value) {
    var s = OneBarLogic.decode(value);
    if (!s) {
      ui.carryMsg = "That code did not check out. Five characters, no spaces — check for a swapped 0/O or 1/I.";
      ui.carryErr = true;
      render();
      setStatus(ui.carryMsg);
      return false;
    }
    if (s.stage > 2) s.stage = 2;
    state = s;
    ui.cut = 0;
    ui.feedback = null;
    ui.done = null;
    ui.firstRight = {};
    ui.resume = null;
    ui.carryMsg = "Loaded. You are at " + LESSON.stages[Math.min(state.stage, 2)] + ", question " + (state.item + 1) + ".";
    ui.carryErr = false;
    ui.focus = "prompt";
    save();
    render();
    setStatus(ui.carryMsg);
    return true;
  }

  document.addEventListener("click", function (ev) {
    var el = ev.target.closest ? ev.target.closest("[data-act]") : null;
    if (!el) return;
    var act = el.getAttribute("data-act");
    if (act === "opt") {
      choose(el.getAttribute("data-opt"));
    } else if (act === "next") {
      ui.done = null; ui.feedback = null; ui.focus = "prompt"; render();
    } else if (act === "cut") {
      ui.cut = Math.min(ui.cut + 1, LESSON.concept.cuts.length - 1); ui.focus = "prompt"; render();
    } else if (act === "cut-back") {
      ui.cut = Math.max(ui.cut - 1, 0); render();
    } else if (act === "start") {
      state.stage = 1; state.item = 0; ui.feedback = null; ui.done = null; ui.workedStep = 0;
      save(); render();
    } else if (act === "restart") {
      state = OneBarLogic.blank(); ui.cut = 0; ui.feedback = null; ui.done = null;
      ui.resume = null; ui.firstRight = {}; ui.workedStep = 0; save(); render();
    } else if (act === "resume") {
      ui.resume = null; ui.focus = "prompt"; render();
      announce("Continuing at " + LESSON.stages[Math.min(state.stage, 2)] + ", question " + (state.item + 1) + ".");
    } else if (act === "worked-next") {
      ui.workedStep = Math.min(ui.workedStep + 1, LESSON.worked.steps.length); ui.focus = "worked"; render();
    } else if (act === "worked-done") {
      ui.workedStep = LESSON.worked.steps.length; ui.focus = "prompt"; render();
    } else if (act === "review") {
      state = OneBarLogic.blank();
      state.stage = 2; state.item = 0;
      ui.feedback = null; ui.done = null; ui.firstRight = {}; save(); ui.focus = "prompt"; render();
      announce("Practice again, question 1 of 5.");
    } else if (act === "size+") {
      state.size = Math.min(3, state.size + 1); save(); render(); setStatus("Text size " + (state.size + 1) + " of 4.");
    } else if (act === "size-") {
      state.size = Math.max(0, state.size - 1); save(); render(); setStatus("Text size " + (state.size + 1) + " of 4.");
    } else if (act === "contrast") {
      state.contrast = state.contrast ? 0 : 1;
      save(); render();
      setStatus(state.contrast ? "High contrast on." : "High contrast off.");
    } else if (act === "theme") {
      ui.theme = ui.theme === "dark" ? "light" : "dark";
      applyTheme(); render();
      setStatus(ui.theme === "dark" ? "Dark screen on." : "Light screen on.");
    } else if (act === "read") {
      if (!speaking && !voicesReady()) {
        ui.voiceNote = "This device has no speech voice installed, so reading aloud cannot start. Your phone's screen reader still reads the page.";
        setStatus(ui.voiceNote);
        return;
      }
      speaking = !speaking;
      try { if (!speaking) window.speechSynthesis.cancel(); } catch (e) {}
      render();
      if (speaking) announce(currentSpeech());
    } else if (act === "print") {
      window.print();
    } else if (act === "carry") {
      if (!ui.carryOpen) { ui.carryMsg = ""; ui.carryErr = false; }
      ui.carryOpen = !ui.carryOpen; render();
      var input = $("#carryin"); if (input) input.focus();
    } else if (act === "carry-apply") {
      applyCarry($("#carryin") ? $("#carryin").value : "");
    }
  });

  document.addEventListener("keydown", function (ev) {
    var tag = (ev.target && ev.target.tagName) || "";
    if (tag === "INPUT" || tag === "TEXTAREA" || ev.metaKey || ev.ctrlKey || ev.altKey) return;
    if (ev.key >= "1" && ev.key <= "4" && state.stage >= 1 && state.stage <= 2 && !ui.done) {
      var item = OneBarLogic.itemAt(LESSON, state.stage, state.item);
      if (!item) return;
      var idx = Number(ev.key) - 1;
      if (item.options[idx]) { ev.preventDefault(); choose(item.options[idx].id); }
    }
  });

  load();
  loadTheme();
  render();
  if (ui.resume) {
    setStatus("You have a lesson in progress on this phone. Continue where you stopped, or start over.");
  }
  try {
    if (window.speechSynthesis) {
      window.speechSynthesis.onvoiceschanged = function () { if (!voicesReady()) ui.voiceNote = ""; };
    }
  } catch (e) {}

  window.OneBar = {
    view: function () { return document.getElementById("view").innerHTML; },
    state: function () { return state; },
    ui: function () { return ui; },
    choose: choose,
    applyCarry: applyCarry,
    status: function () { return document.getElementById("status").textContent; }
  };
})();
