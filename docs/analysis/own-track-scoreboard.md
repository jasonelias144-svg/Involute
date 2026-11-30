# Own track: the scoreboard and the idea list

Claude, from 2026-11-29. Kept for the founder's weekly review ("We can go
week to week ... if we are moving forward and coming up with new solutions
and making good progress, learning a lot along the way, then we can keep it
going"; `STATUS.md`, "Decided"). The first review is due by day 14,
2026-12-06.

Only official verifier results count as gains here. Local figures are marked
as local. A task's ratio is the reference's cost over ours; the score is the
cube root of the product of the three ratios.

## Entries

| Round | Kaggle entry | `invsqrt` cost (ratio) | `dqi` Toffolis, qubits (ratio) | `dfthcsos` λ_eff (ratio) | Public score |
|---|---|---:|---:|---:|---:|
| 1, 2026-11-29 | 59123312 | 351,531.65 (5.91) | 865,794, 1,828 (7.09) | 49.3014 (1.000) | 3.47307 |
| 2, 2026-11-29 | 59125617 | 325,561.68 (6.38) | 853,509, 1,828 (7.19) | 48.0528 (1.026) | 3.61083 (3.61083 predicted) |
| 3, 2026-11-29 | 59125996 | 301,739.17 (6.88) | 816,654, 1,828 (7.52) | 48.0528 (1.026) | 3.75835 (3.75835 predicted) |
| 4, 2026-11-29 | 59127063 | as round 3 | 797,646, 1,828 (7.70) | as round 3 | 3.78797 (3.78797 predicted) |
| 5, 2026-11-30 | 59129512 | as round 3 | 795,102, 1,828 (7.72) | as round 3 | 3.79200 (3.79201 predicted) |

What each round added:

- **Round 1:** every circuit built by our code. `invsqrt` v1.1; `dqi` A1.1
  with ChatGPT's #87 (the inverse selection undone by measurement, after
  Gemini's sequential cleanup) and #88 (the retain flag's shorter
  lifetime); our chemistry loaders on the hosts' table.
- **Round 2:**
  - `invsqrt`: Codex's #90 (a four-bit terminal comparison, 34 steps), #93
    (only the borrows) and #94 (Toffoli controls proved fixed, folded).
  - `dqi`: Gemini's explicit three-product GF(8) inverse in the scan.
  - `dfthcsos`: the orthogonal gauge of each group's weights (Gemini's
    Theorem 1; this verifier's Λ uses |ω|). λ_eff −2.53%, with the errors
    and the gap unchanged.
- **Round 3:**
  - `invsqrt`: Codex's #95, the square root's low remainder lent to the
    divider, at 98 qubits.
  - `dqi`: our fifteen-product GF(64) product by interpolation over GF(4),
    so 80 Toffolis a position in the scan.
- **Round 4:**
  - `dqi`: our 42-product GF(2¹²) multiplier, by CRT over GF(4): five
    points of P¹(GF(4)) (three ANDs each) and three quadratic places (nine
    each), in place of our 44-product formula, in every product of the
    decoder.

A prediction is the cube root of the three ratios, with each verifier's
cost from our gate and the hosts' reference costs; `dqi`'s also assumes no
failed shot in the hidden draw. Rounds 1 to 4 matched to five digits.
Round 4's gate saw one failed shot under the empty salt, a known limit of
the decoder's design (`docs/analysis/dqi-scope.md`); the hidden draw had none.

## Ready, not yet gated

- **`dqi` "tower66":** the tower inverse in 66 Toffolis in place of 78 (our
  fifteen-product GF(64) product and Gemini's three-product GF(8) inverse
  inside it), in the key equation's 282 inverses. 795,102 Toffolis at
  1,828 qubits, a score of about 3.7920 with round 4's other circuits
  (+0.11%). Checked on every input of the inverse; the full suite passes.

## The idea list

| Idea | Task | Gain on the score (estimate) | Effort | Risk | State |
|---|---|---:|---|---|---|
| The chemistry table at 11 bits (our rounding, then the gauge) | `dfthcsos` | about +3% | running | it may not pass with margin | Kaggle run on the GPU |
| `invsqrt` on fewer qubits (Codex) | `invsqrt` | +2 to +50% | days | open | in progress |
| The 66-Toffoli tower inverse in the key equation (282 inverses) | `dqi` | +0.11% | done | low | built ("tower66"); to gate with the next round |
| Gemini's fused Chien–Forney kernel (80 → 77 a position) | `dqi` | +0.4% | needs Gemini's formula | low | asked |
| Chemistry loaders closer to the public ones (Gemini's Stage 7) | `dfthcsos` | large | a week or more | medium | listed |
| Codex's measurement cleanup of each reverse round's discrepancy (their Block-Schur experiment, 2026-11-26; never merged until now) | `dqi` | +2.6% (1,394 products of 42 Toffolis: 795,102 → 736,554) | done; tests and the gate | low | round 6 |
| Gemini's Hybrid 2: the Block-Schur decoder, in place in the syndrome registers (their table: 1,146 qubits, 1,039,329 Toffolis at B = 5) | `dqi` | +22% against round 6 (Q²T 1.37 × 10¹² against 2.46 × 10¹²), if it holds | weeks | high: Codex found a weight-7 counterexample to its lookahead (Theorem 24) | the fix and the whole schedule asked of Gemini (`docs/briefs/2026-11-30-1-brief-for-Gemini.md`) |
| The forward and reverse rounds' open inverse (39 qubits over the 1,789 of the rest) | `dqi` | +0.4% if the peak falls to the scan's 1,816 | a day | low | listed |
