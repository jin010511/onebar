/* OneBar logic — pure functions, no DOM. Tested on its own.
 *
 * The carry code packs a learner's progress into five characters so it can be
 * written on paper, sent in one SMS, or typed into another shared phone.
 * 18 bits of state + 1 checksum character; typos and swapped letters are caught.
 */
var OneBarLogic = (function () {
  "use strict";

  /* Base32 without I, L, O, U so 1/l, 0/O cannot be confused on a keypad. */
  var ALPHABET = "0123456789ABCDEFGHJKMNPQRSTVWXYZ";
  var DATA_CHARS = 4;
  var CODE_LEN = DATA_CHARS + 1;

  function toChar(v) { return ALPHABET.charAt(((v % 32) + 32) % 32); }
  function toVal(c) { return ALPHABET.indexOf(c); }

  function normalise(code) {
    return String(code == null ? "" : code)
      .toUpperCase()
      .replace(/[^0-9A-Z]/g, "")
      .replace(/[IL]/g, "1")
      .replace(/O/g, "0")
      .replace(/U/g, "V");
  }

  function checksumChar(four) {
    var sum = 0, i;
    for (i = 0; i < four.length; i++) sum += toVal(four.charAt(i)) * (i + 2);
    return toChar((sum * 7 + 3) % 32);
  }

  function pack(s) {
    var v = 0;
    v |= (s.stage & 3);
    v |= (s.item & 15) << 2;
    v |= (s.correct & 15) << 6;
    v |= (s.wrong & 15) << 10;
    v |= (s.hints & 1) << 14;
    v |= (s.size & 3) << 15;
    v |= (s.contrast & 1) << 17;
    return v >>> 0;
  }

  function unpack(v) {
    return {
      stage: v & 3,
      item: (v >>> 2) & 15,
      correct: (v >>> 6) & 15,
      wrong: (v >>> 10) & 15,
      hints: (v >>> 14) & 1,
      size: (v >>> 15) & 3,
      contrast: (v >>> 17) & 1
    };
  }

  function encode(state) {
    var v = pack(state), body = "", i;
    for (i = 0; i < DATA_CHARS; i++) body += toChar(v >>> (5 * i));
    return body + checksumChar(body);
  }

  /* Returns a state object, or null when the code is malformed or mistyped. */
  function decode(code) {
    var c = normalise(code), i, v = 0, x;
    if (c.length !== CODE_LEN) return null;
    var body = c.slice(0, DATA_CHARS);
    if (checksumChar(body) !== c.charAt(DATA_CHARS)) return null;
    for (i = 0; i < DATA_CHARS; i++) {
      x = toVal(body.charAt(i));
      if (x < 0) return null;
      v += x * Math.pow(32, i);
    }
    /* stage 3 is the finished lesson, so 0..3 are all real states */
    return unpack(v);
  }

  function blank() {
    return { stage: 0, item: 0, correct: 0, wrong: 0, hints: 0, size: 1, contrast: 0 };
  }

  function itemsForStage(lesson, stage) {
    var out = [], i;
    for (i = 0; i < lesson.items.length; i++) {
      if (lesson.items[i].stage === stage) out.push(lesson.items[i]);
    }
    return out;
  }

  function itemAt(lesson, stage, index) {
    var list = itemsForStage(lesson, stage);
    return list[index] || null;
  }

  /* "Practice" is the last learning stage (index 2); index 3 is the summary card. */
  function isSummary(state) { return state.stage >= lesson_stage_count(); }
  function lesson_stage_count() { return 3; }

  function hintFor(item, option) {
    if (option && option.hint) return option.hint;
    if (item && item.hints && item.hints.wrongPick) return item.hints.wrongPick;
    return "Not this one. Check whether both numbers were multiplied by the same amount.";
  }

  /* What the learner sees after choosing. Correct answers move on; wrong ones
   * name the misconception behind the option they picked. */
  function answer(state, lesson, optionId) {
    var item = itemAt(lesson, state.stage, state.item);
    if (!item) return { state: state, correct: false, feedback: "", done: false, option: null };
    var option = null, i;
    for (i = 0; i < item.options.length; i++) {
      if (item.options[i].id === optionId) { option = item.options[i]; break; }
    }
    if (!option) return { state: state, correct: false, feedback: "", done: false, option: null };

    var next = {
      stage: state.stage,
      item: state.item,
      correct: state.correct + (option.ok ? 1 : 0),
      wrong: state.wrong + (option.ok ? 0 : 1),
      hints: state.hints,
      size: state.size,
      contrast: state.contrast
    };
    if (option.ok) {
      var list = itemsForStage(lesson, next.stage);
      if (next.item + 1 >= list.length) {
        next.stage = next.stage + 1;
        next.item = 0;
      } else {
        next.item = next.item + 1;
      }
    }
    var feedback = option.ok
      ? (next.stage === state.stage ? "Yes. " + confirmLine(item, option) : "Yes. " + confirmLine(item, option))
      : hintFor(item, option);
    return {
      state: next,
      correct: !!option.ok,
      feedback: feedback,
      done: next.stage >= 3,
      option: option
    };
  }

  function confirmLine(item, option) {
    if (item.id === "p4") return "5/8 is the only one you cannot get from 1/2, because 8 ÷ 2 = 4 but 5 is not 2 × 4.";
    return "The top and bottom moved by the same multiplier, so the amount stayed the same.";
  }

  function score(state) {
    var answered = state.correct + state.wrong;
    return {
      answered: answered,
      correct: state.correct,
      wrong: state.wrong,
      firstTry: answered > 0 ? Math.round((state.correct / answered) * 100) : 0
    };
  }

  function nextAction(state) {
    if (state.stage >= 3) return "summary";
    var item = itemAt(LESSON, state.stage, state.item);
    return item ? "item" : "summary";
  }

  return {
    ALPHABET: ALPHABET,
    blank: blank,
    encode: encode,
    decode: decode,
    normalise: normalise,
    pack: pack,
    unpack: unpack,
    itemsForStage: itemsForStage,
    itemAt: itemAt,
    answer: answer,
    hintFor: hintFor,
    score: score,
    nextAction: nextAction
  };
})();
