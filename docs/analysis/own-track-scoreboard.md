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
| 6, 2026-11-30 | 59131008 | as round 3 | 633,654, 1,828 (9.69) | as round 3 | 4.09002 (4.09003 predicted) |
| 7, 2026-11-30 | 59132779 | as round 3 | 634,932, 1,816 (9.80) | as round 3 | 4.10526 (4.10527 predicted) |
| 8, 2026-12-20 | 60148555 | as round 3 | 633,294, 1,816 (9.82) | as round 3 | 4.10880 (4.10880 predicted) |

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
- **Round 5:** `dqi`: the tower inverse in 66 Toffolis in place of 78 (our
  fifteen-product GF(64) product and Gemini's three-product GF(8) inverse
  inside it), in the key equation's 282 inverses.
- **Round 6:** `dqi`, two changes to the stages:
  - Codex's measurement cleanup of each reverse round's discrepancy (their
    Block-Schur experiment of 2026-11-26, never merged until now): 1,394
    products fewer, −58,548 Toffolis;
  - ω written over only the 35 words the scan reads: the stage made all 70
    coefficients to zero the top 35, room for a Euclid dropped on
    2026-11-23 that nothing used since; 595 products each way instead of
    1,820, −102,900 Toffolis.
- **Round 7:** `dqi`: the key equation's peak lowered to the scan's 1,816
  qubits (Δ pushed and measured out before the forward inverse; the tower
  inverse's chain partly erased while open, and its output allocated
  late, in the reverse rounds), +1,278 Toffolis.
- **Round 8:** `dqi`: Codex's degree-4 guard (Involute #97): each prefix
  round's cutoff raised to at least min(r, 4), and the discrepancy's top
  product, zero in those rounds, left out; −1,638 Toffolis, and the 35-error
  word from the November 30 relay now decodes. A guard of degree g covers a
  first discrepancy delayed up to round g, not beyond (Claude's review).

A prediction is the cube root of the three ratios, with each verifier's
cost from our gate and the hosts' reference costs; `dqi`'s also assumes no
failed shot in the hidden draw. Rounds 1 to 4 matched to five digits.
Round 4's gate saw one failed shot under the empty salt, a known limit of
the decoder's design (`docs/analysis/dqi-scope.md`); the hidden draw had none.

## The idea list

| Idea | Task | Gain on the score (estimate) | Effort | Risk | State |
|---|---|---:|---|---|---|
| `invsqrt` on fewer qubits (Codex) | `invsqrt` | +2 to +50% | days | open | in progress |
| Gemini's fused Chien–Forney kernel (80 → 77 a position) | `dqi` | +0.6% (−12,285 of 634,932) | needs Gemini's formula | low | asked (`docs/briefs/2026-11-30-1-brief-for-Gemini.md`) |
| A chemistry factorization of our own with far fewer rows (about 1,220 against the hosts' 3,976), passing at 7 or 8 bits | `dfthcsos` | large: about 8 to 11 times the reference against our 1.026 | a week or more | high: our fits stall above 20 mHa (best 22.2) | the diagnosis asked of ChatGPT (`docs/briefs/2026-11-30-3-brief-for-ChatGPT.md`). Cheaper loaders alone gain nothing at 3,976 rows: our ANF compile, priced on random tables of that size, costs more in all than unary iteration (3,048 a loader at 4 words against 3,974 at 8) |
| Gemini's Hybrid 2: the Block-Schur decoder, in place in the syndrome registers (their table: 1,146 qubits, 1,039,329 Toffolis at B = 5) | `dqi` | +15% against round 7 (Q²T 1.37 × 10¹² against 2.09 × 10¹²), if it holds | weeks | high: Codex found a weight-7 counterexample to its lookahead (Theorem 24) | the fix and the whole schedule asked of Gemini (`docs/briefs/2026-11-30-1-brief-for-Gemini.md`) |
