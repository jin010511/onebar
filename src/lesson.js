/* OneBar lesson data — equivalent fractions.
 * All content is plain data so the build can inline it into one HTML file.
 * Every wrong option carries the misconception it represents and the hint that answers it.
 * `stem`/`answer` are the two bars drawn next to the question; `key` is the line a
 * teacher reads on the printed answer key.
 */
var LESSON = {
  id: "equivalent-fractions",
  title: "Equivalent fractions",
  goal: "Decide when two fractions are the same amount, and make an equivalent fraction on purpose.",
  minutes: 12,
  standard: "One standard, one task: CCSS 4.NF.A.1 — explain why a/b is equivalent to (n×a)/(n×b).",
  stages: ["Concept", "Guided", "Practice"],
  concept: {
    heading: "Cut the pieces, keep the amount",
    lead: "The bar below is 1/2. Press the cut button: every piece is split in two, so there are twice as many pieces, and it takes twice as many to cover the same amount.",
    cuts: [
      { pieces: 2, shaded: 1, label: "1/2" },
      { pieces: 4, shaded: 2, label: "2/4" },
      { pieces: 8, shaded: 4, label: "4/8" },
      { pieces: 16, shaded: 8, label: "8/16" }
    ],
    rule: "Multiply the top and the bottom by the same number. The amount does not change — only the size and number of the pieces do.",
    counter: "Adding the same number to the top and bottom does change the amount: 1/2 is not 2/3."
  },
  worked: {
    heading: "Watch one that works",
    lead: "Before you answer, watch the rule used once. Press Next step.",
    bars: [{ pieces: 3, shaded: 1 }, { pieces: 6, shaded: 2 }],
    steps: [
      "We want 1/3 written with 6 on the bottom.",
      "3 was multiplied by 2 to become 6.",
      "So the top is multiplied by the same 2: 1 × 2 = 2.",
      "Answer: 1/3 = 2/6. Both fractions cover the same part of the bar."
    ]
  },
  items: [
    {
      id: "g1", stage: 1,
      prompt: "Which fraction is equivalent to 1/3?",
      stem: { pieces: 3, shaded: 1 }, answer: { pieces: 6, shaded: 2 },
      key: "2/6 — multiply 1 and 3 by 2.",
      options: [
        { id: "a", label: "2/6", ok: true },
        { id: "b", label: "2/3", hint: "You multiplied the top by 2 but left the bottom at 3. Both numbers have to be multiplied by the same amount: 1×2 / 3×2 = 2/6." },
        { id: "c", label: "1/6", hint: "Doubling the bottom alone makes the pieces smaller, but you still have only one piece. If each piece is half as big, you need twice as many to cover the same amount." },
        { id: "d", label: "3/1", hint: "The top and bottom swapped places. 3/1 is three whole bars, not a third of one." }
      ]
    },
    {
      id: "g2", stage: 1,
      prompt: "Fill the missing number: 2/5 = ?/15",
      stem: { pieces: 5, shaded: 2 }, answer: { pieces: 15, shaded: 6 },
      key: "6 — multiply 2 and 5 by 3.",
      options: [
        { id: "a", label: "6", ok: true },
        { id: "b", label: "4", hint: "You multiplied the bottom by 3 (5 → 15) but the top by 2. Use the same number on top: 2 × 3 = 6." },
        { id: "c", label: "8", hint: "About right direction, wrong number: the bottom grew by 3, so the top grows by 3 too — not by 4." },
        { id: "d", label: "30", hint: "You multiplied only the top. That makes the fraction ten times bigger, not the same amount." }
      ]
    },
    {
      id: "g3", stage: 1,
      prompt: "Which pair is equivalent?",
      key: "3/4 and 9/12 — both numbers multiplied by 3.",
      options: [
        { id: "a", label: "3/4 and 9/12", ok: true },
        { id: "b", label: "2/3 and 4/9", hint: "The top doubled but the bottom stayed the same size step. 2/3 = 4/6, not 4/9." },
        { id: "c", label: "1/2 and 2/3", hint: "2/3 is bigger than 1/2. Picture both on a bar: one covers a half, the other more than a half." },
        { id: "d", label: "4/5 and 5/4", hint: "That pair is swapped, not equivalent. 5/4 is more than a whole bar." }
      ]
    },
    {
      id: "p1", stage: 2,
      prompt: "Fill the missing number: 3/4 = ?/8",
      stem: { pieces: 4, shaded: 3 }, answer: { pieces: 8, shaded: 6 },
      key: "6 — multiply 3 and 4 by 2.",
      options: [
        { id: "a", label: "6", ok: true },
        { id: "b", label: "5", hint: "Adding 1 to each number is not the same as multiplying. 4 → 8 is ×2, so 3 → 6." },
        { id: "c", label: "7", hint: "4 → 8 is ×2, not +4. Multiply the top by the same 2." },
        { id: "d", label: "12", hint: "You multiplied the top by 4 while the bottom grew by 2. Use one number for both." }
      ]
    },
    {
      id: "p2", stage: 2,
      prompt: "Which fraction is equivalent to 6/8?",
      stem: { pieces: 8, shaded: 6 }, answer: { pieces: 4, shaded: 3 },
      key: "3/4 — divide 6 and 8 by 2.",
      options: [
        { id: "a", label: "3/4", ok: true },
        { id: "b", label: "12/8", hint: "Only the top doubled, so this fraction is twice as big. Both numbers divide or multiply together." },
        { id: "c", label: "6/16", hint: "Only the bottom doubled: the pieces got smaller but you kept 6 of them, so the amount halved." },
        { id: "d", label: "8/6", hint: "That is the fraction turned upside down. 8/6 is more than one whole bar." }
      ]
    },
    {
      id: "p3", stage: 2,
      prompt: "Fill the missing number: 5/6 = ?/12",
      stem: { pieces: 6, shaded: 5 }, answer: { pieces: 12, shaded: 10 },
      key: "10 — multiply 5 and 6 by 2.",
      options: [
        { id: "a", label: "10", ok: true },
        { id: "b", label: "11", hint: "6 → 12 is ×2, not +6. The top must also be doubled, not increased by 6." },
        { id: "c", label: "6", hint: "The bottom doubled, so the top doubles too: 5 × 2 = 10." },
        { id: "d", label: "12", hint: "That would copy the bottom into the top. Multiply the top by the same 2 you used below." }
      ]
    },
    {
      id: "p4", stage: 2,
      prompt: "Which one is NOT equivalent to 1/2?",
      key: "5/8 — 8 ÷ 2 = 4, but 5 is not 2 × 4.",
      options: [
        { id: "a", label: "3/6", ok: false, hint: "" },
        { id: "b", label: "5/10", ok: false, hint: "" },
        { id: "c", label: "4/8", ok: false, hint: "" },
        { id: "d", label: "5/8", ok: true }
      ],
      note: "This item is inverted: the odd one out is the answer.",
      hints: {
        wrongPick: "You picked a pair that does match. 1/2 = 3/6 = 5/10 = 4/8, so the odd one out is the fraction that does not double both numbers."
      }
    },
    {
      id: "p5", stage: 2,
      prompt: "Fill the missing number: 2/3 = 8/?",
      stem: { pieces: 3, shaded: 2 }, answer: { pieces: 12, shaded: 8 },
      key: "12 — multiply 2 and 3 by 4.",
      options: [
        { id: "a", label: "12", ok: true },
        { id: "b", label: "9", hint: "8 came from 2 × 4, so the bottom is 3 × 4 = 12, not 3 × 3." },
        { id: "c", label: "24", hint: "You multiplied the bottom but the top only grew by 4. Both use the same multiplier: ×4." },
        { id: "d", label: "4", hint: "That is the other order of the digits. The same multiplier ×4 applies to the bottom: 3 × 4 = 12." }
      ]
    }
  ],
  summary: [
    "Multiplying top and bottom by the same number keeps the amount the same.",
    "Adding the same number to top and bottom does not.",
    "If one number grows by ×2, the other grows by ×2 as well — check both before you answer."
  ]
};
