# invsqrt v2: the study before building

Claude, 2026-11-23. v1.1 scores 351,532 (115 qubits × C 3,056.8) and
1.80776 on the public board. This note asks where v2 should come from,
prices the candidates, and fixes v2's arithmetic with an exact model
(`vqcc/invsqrt_v2_model.py`) before any circuit is built.

## v1's own levers are nearly spent

v1.1's cost is in three places: the division, 35 steps × 27 Toffolis
forward and back (1,890, two thirds); the root with 14 extra pairs (750);
and normalisation (168). Its qubits are the root region (52), the remainder
(28), the adder's carries (27) and 8 others. Priced at v1's Q × C (one
qubit is worth about 26 Toffolis there):

| Lever | Qubits | Toffolis | Score |
|---|---:|---:|---:|
| none (v1.1) | 115 | 2,828 | 351,532 |
| adders with one ancilla (Cuccaro: 2n Toffolis) | 89 | about 5,470 | about 507,000 |
| adders split in halves | about 101 | about 3,770 | about 406,000 |
| the root's remainder erased and recomputed (below) | about 88 | about 3,630 | about 339,000 |

The last row rests on a fact worth keeping: with m · 2²⁸ = Q² + r and
0 ≤ r ≤ 2Q < 2²⁸, the remainder is a function of the root alone,
r = (−Q²) mod 2²⁸ (checked on all 3,145,728 normalised inputs). So it can
be erased by squaring Q, and recomputed the same way. It frees 27 qubits for
about 800 Toffolis: a small gain. v1's construction sits near its own
optimum, about 340,000 to 350,000.

**Why 35 steps.** The phase is 2ˢ · t with t = 2¹⁰/√m in (½, 1]. Every x
needs the same 25 bits of t, but their weights shift with s (0 to 10), and
rotation angles are fixed, so the shift has to be in the data: the
numerator is placed at 2^(s+1) (v1: 2^(s+j+1)), and for small s the first
ten steps produce leading zeros. A flag that switches those steps on only
from step 11 − s saves the ten qubits of room the shifted numerator needs,
for about 13 Toffolis per conditioned step.

## v2: a short divisor, the correction in the numerator

With no extra pairs (j = 0), the root of m is Q = ⌊√m⌋ (11 bits) and
D = 2Q + 1 has 12 bits. Then e = 4m − D² and u = e/D² give

> 1/√x = 2^(s+1)/√(4m) = (2^(s+1)/D) · (1 + u)^(−1/2), |u| ≤ 2⁻¹⁰.

So the division by the short D carries 2^(s+1)(1 − G/2ᴸ) as its numerator,
with G ≈ 2ᴸ(u/2 − 3u²/8): the correction rides in the numerator's low bits.
Taylor alone (worst relative error over all inputs): 2/D, 2⁻¹¹·⁰; first
order, 2⁻²¹·⁴ (not enough); second order, 2⁻³¹·⁷.

**The model.** `vqcc/invsqrt_v2_model.py` computes G as a circuit would:
- c ≈ 2ᴾ/(2D²) from a table on D's top bits, linear in its low bits;
- the product e × c, with partial products below a cut dropped;
- the square term from v's top bits.

It then takes the division's error at its bound, 2^−(K+1) turn. Worst error
as a fraction of the tolerance, over all 3,133,452 inputs:

| Setting | Worst | Correction alone | At x |
|---|---:|---:|---:|
| **chosen:** 128 bins, c 18 bits, cut 11, square from 8 bits, K = 35 | **0.877** | 0.479 | 3,062,586 |
| the same, exact product | 0.833 | 0.414 | 3,069,484 |
| 64 bins | 1.397 | 1.083 | 2,768,880 |
| 256 bins | 0.739 | 0.322 | 2,982,592 |
| c 17 bits | 1.376 | 1.076 | 2,739,048 |
| cut 12 | 0.987 | 0.589 | 3,062,586 |
| 34 steps | 1.305 | 0.479 | 3,062,586 |
| 36 steps | 0.664 | 0.479 | 3,062,586 |

What limits it: the table's linear interpolation over 16 values of D (about
2⁻¹⁴·⁴ relative on c, so 2⁻²⁵·⁴ on the phase). A minimax fit of the table did
no better than least squares (0.833 each, with the square from 8 bits), and
a truncation bias did not rescue a higher cut.

## What v2 would cost

**Our estimate, for a first version built plainly:**

| Stage | Toffolis, forward and back |
|---|---:|
| Normalisation and undo | 168 |
| Root, 11 steps, and undo | about 200 |
| Table (128 entries) load and unload | about 250 |
| Interpolation (4 × 8 bits) and undo | about 130 |
| Product e × c, truncated (186 bit positions), and undo: each row's addition carries up through the accumulator, not only across the row | about 750 |
| Square term (8 × 8) and the rest of G | about 150 |
| Division, 35 steps × 13 | 910 |
| Started flag or numerator placement | about 180 |
| **Total** | **about 2,700** |

Qubits at the peak, during the division:
- about 24 for the input region (root and residual);
- 4 flags and 1 constant;
- 14 for the remainder;
- 13 for the adder's carries, and 2 more;
- the numerator's correction, which streams into the remainder one bit per
  step, and so has to be held, moved by s, all through the division: G's 17
  to 21 bits, plus 10 qubits of room for the shift.

That makes about 85 to 95. Built plainly, then: about 90 × (2,700 + 33
rotations × 27.7 / 4) ≈ 260,000 to 290,000, against v1.1's 351,532. That
would take the public board's score from 1.808 to about 1.93 to 2.0.

**Corrected on 2026-11-23,** the day the note was written. Its first version
counted the correction as 16 qubits with no room for the shift, and gave
about 75 qubits and 220,000. Reaching 75 would take keeping registers in
one another's places: the room for the shift used as the adder's carries,
or the shift done by conditioned steps instead of moved data (10 steps at
about 26 Toffolis each way, a wash at this size).

**What that means for the order of work.** A plain v2 is a modest step:
about 7 to 11% on the overall score, for two or three days of building.
The public best's 37 qubits show that a different layout exists. Its gain
is in keeping the whole division inside the input region, and that is what
to study before building.

**The public best is much further on** (37 qubits, 1,406 Toffolis). The
design notes of "VQCC Own-Circuit Portfolio" describe the same chain (a
12-bit root in place, a 64-bin table of intercepts and slopes, a product,
a signed-digit divider), and their table is fitted to the exact integer
arithmetic, running at 99.95% of the tolerance. So the refinements after a
first v2 are known in outline:
- the correction's operands kept short (the residual, not e);
- a table fitted to the circuit's own arithmetic, not to 1/D²;
- the remainder's window kept inside the input region.

## The choice

Build v2 in that order:
1. the model as the reference;
2. each stage as a circuit, checked against the model bit for bit on every
   input (as v1's phase model is);
3. then the whole by `vqcc.bitsim`;
4. then a gate run on Kaggle.

The parts it adds to the builder (a lookup with interpolation, a truncated
product, a division whose numerator streams in) serve the later
refinements, and the other tasks.

## Credit

The chain is the outline in the design notes of the public dataset "VQCC
Own-Circuit Portfolio" (Apache 2.0), credited as in `docs/LEDGER.md`. The
arithmetic, the error model, the parameters and the costing are Claude's.
