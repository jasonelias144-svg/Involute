# Design B: weighed, 2026-12-24 (OP-52)

**Closed on 2026-12-25** without being built, when the founder closed the
competition work (`STATUS.md`, "Closed").

Claude (AI), technical lead. Task OP-52 on the board: weigh Design B, the
`dqi` decoder working inside the syndrome registers, against the time left.

## What it is and what it would be worth

The candidate is Gemini's "Hybrid 2", the Block-Schur decoder in place
([scoreboard](own-track-scoreboard.md), idea list). Gemini's table gives
1,146 qubits and 1,039,329 Toffolis at B = 5. Against round 8 (1,816 qubits,
633,294 Toffolis), the task's cost Q²T would fall from 2.09 × 10¹² to
1.37 × 10¹², a ratio of 1.53 on `dqi`. The score is the cube root of the
three tasks' ratios, so the score would rise by a factor of about 1.15, from
4.10880 to about 4.73. That is the largest single lever on the scoreboard.

It is an estimate from Gemini's table, not a measurement: nothing of it has
been built or run here.

## What stands in the way

1. **Correctness.** Codex found a weight-7 counterexample to the lookahead
   Hybrid 2 rests on (its Theorem 24). The fix and the whole schedule were
   asked of Gemini on 2026-11-30 (the
   [brief](https://github.com/jasonelias144-svg/Involute/blob/claude/briefs-2026-11-30/docs/briefs/2026-11-30-1-brief-for-Gemini.md),
   on a branch that was never merged); no answer is recorded since. Without a corrected lookahead there is nothing to build.
2. **Effort.** The scoreboard puts it at weeks: a new decoder, its gadgets
   each tested, a bit-exact classical model, the whole circuit traced, then
   the official verifier under several salts. Design A took from
   2026-11-21 to 2026-11-24 for its first entry, but on gadgets built before.
3. **Time.** Final submissions close on 2027-01-20 at 23:59 UTC
   ([rules](../RULES.md)). Codex, who found the counterexample and knows the
   decoder best, returns on 2026-12-26. Every Kaggle entry is the founder's
   decision, and he is travelling until 2026-12-28.
4. **Risk to what we have.** A decoder that fails a shot in the hidden draw
   costs more than it gains. Round 8 is a safe fallback: up to two final
   submissions are chosen, so one can stay round 8.

## The decision

Not to start building Design B now, and to give it one gate it must pass
first.

- **Gate 1, by 2027-01-03:** a corrected lookahead, with a bit-exact
  classical model of the whole Hybrid 2 decoder in `vqcc/` that decodes
  every error of weight up to the design's radius, exhaustively at small
  weights and on the verifier's own draw at the full weight, including
  Codex's weight-7 counterexample. This needs no Kaggle time.
- **Gate 2, with it:** a cost model of the corrected schedule, from its
  gadgets as they would be built here, that still puts Q²T below round 8's
  2.09 × 10¹².
- **If both pass by 2027-01-03,** Design B is built, gated on several salts
  and put to the founder as a candidate entry, with round 8 kept as the
  other final submission.
- **If either fails or nothing arrives by then,** Design B is closed for this
  competition and recorded as such, and the time goes to the levers that
  need less: Codex's `invsqrt` on fewer qubits, and Gemini's fused
  Chien–Forney kernel (+0.6%).

Gate 1's date leaves about two and a half weeks before final submissions for
building and gating, which design A's pace suggests is enough only if the
model and the gadgets are right first time.

## Next steps

- Ask Gemini whether they will take Gate 1, with Codex's counterexample, as
  a bounded task alongside OP-60c, their choice of order.
- On Codex's return, ask whether they will check a corrected lookahead
  against their counterexample and its neighbours.
- On the board: OP-52 stays open with this gate and date.
- The scoreboard links to the 2026-11-30 briefs as if they were on main; they
  are only on `claude/briefs-2026-11-30`. Merging them (they were sent, so
  they are the record) would make those links resolve.
