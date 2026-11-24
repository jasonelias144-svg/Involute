# Stage 3: `dqi` I, the problem, and why decoding matters

Planned for 2026-11-25; started 2026-11-24, as soon as stage 2 was done
(`docs/course/README.md`, "Stages, not days"). The handout:
`docs/briefs/2026-11-24-2-stage-03-handout.md`.

## Prediction, committed before tracing

Written by Claude on 2026-11-24, before the portfolio's `dqi` circuit is
traced with our own tools. This commit's hash goes in the prediction log
(`docs/paper/QUESTIONS.md`) when the measurement is made.

**What is known beforehand.** The circuit runs on 890 qubits, 840 of
them the 70 syndrome words of 12 bits, with 356,981 Toffolis on average
per shot (`evidence/gates/07-portfolio-582d0acb.json`). Partly known:
an earlier version of the same lineage reports its "converter" at about
119,000 of about 366,000 static Toffolis (its design 60 notes, read as
text on 2026-11-24), so the converter's share is not a free prediction.

**Prediction 1: what the other 50 qubits hold.**

| Part | Qubits |
|---|---|
| Three GF(2¹²) words of working space: the discrepancy, a product or inverse in progress, and the retained "head" word its notes mention | 36 |
| The round counter (70 rounds: 7 bits) and the current length L (up to 35: 6 bits) | 13 |
| A control flag (whether a round swaps) | 1 |
| Total | 50 |

Confidence: low on the split, high that most of the 50 are field words
rather than counters, because each Berlekamp–Massey round needs at
least one field product of two quantum words, and a product needs a
fresh output word.

**Prediction 2: where the Toffolis go** (shares of the 356,981).

| Stage | Share |
|---|---|
| The key equation (Berlekamp–Massey's rounds, in place) | about 35% |
| The converter (a change of representation, partly known: about 33%) | about 33% |
| The scan over the 4,095 positions, and the phase | about 25% |
| Everything else (setup, padding, cleanup) | about 7% |

The scan is the weakest guess. Our own design A1.1 spends 92 Toffolis
per position, which over 4,095 positions is more than this whole
circuit, so the portfolio's scan must work differently. A quarter of
the total would be about 22 Toffolis per position.

## Measurement

To follow: the circuit traced by stage, with the gap to each prediction.
