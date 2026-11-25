# The portfolio's `dqi` decoder, taken apart

Claude, 2026-11-24. The circuit is not ours. It is `dqi.kmb` from the
public dataset "VQCC Own-Circuit Portfolio" (v17, Apache 2.0), which we
submitted as our portfolio track's first entry (`docs/LEDGER.md`). Its
generator was read as text, here; it ran only on Kaggle, as the rules
require. Nothing of the circuit or the generator is kept in this
repository: only what we measured, and our reading of it.

This note collects what the course's stages found: stage 3
(`docs/course/stages/stage-03.md`) and stage 4
(`docs/course/stages/stage-04.md`). Each stage note has the predictions
made first, the method, and the checks.

## The circuit

- **Size:** 890 qubits and 105,702,547 instructions; 359,597
  Toffoli-like gates in the file, 356,981 a shot on average (stage 3).
- **Registers:** 840 syndrome qubits in 70 registers `S0` to `S69` of 12
  qubits each (`S`i is qubits 12i to 12i + 11), and 4,095 classical
  registers `E0` to `E4094` of 12 bits each, the error values' masks.
- **The rest:** 50 qubits, 840 to 889, used by the decoder while it runs.

## The order of the work (read from the generator)

The generator's full emit does ten things, in this order:

1. opens the **mask gauge** (classical bits only);
2. the **key equation**, forward;
3. the **converter** ("outer" handoff), forward;
4. the **finish**, forward;
5. the **scan** over the 4,095 positions;
6. the finish, undone, keeping one inverse;
7. the converter, undone;
8. a clean-up of the converter's carrier;
9. the key equation, undone;
10. closes the mask gauge.

At the end, the 840 syndrome qubits hold the syndromes again and every
other qubit is free.

## The key equation (read from the generator)

There is no Berlekamp–Massey round loop. The key equation works in
three parts:

- a special first part for the first three syndrome slots;
- an **extraction** over 15 groups. Group g takes the pair of syndrome
  words at slot s = 3 + 2g (s = 3, 5, ..., 31). It reduces the pair
  against every earlier slot with one "pair query" per slot (s in all),
  then divides: with a deferred inverse for s < 17, and with a
  controller that carries a one-qubit "rolling flag" from group to group
  for s ≥ 17;
- an "axis" and a "local" step, and a **synthesis** over the nodes,
  which maps (N, D) to (D, N + P) at each node, like a continued
  fraction, and ends with a numerator of 35 words and a denominator of
  36.

The generator's run also patches some of these functions before the
emit (its "70B" parts), so the code that runs is not exactly the code in
the module read here. The stage-4 trace recorded what ran: the patched
extraction makes s − 3 pair queries in the group at slot s, not s.

## Where the Toffolis go

At function boundaries (stage 4), the ten pieces of the full emit:

| Part | Forward | Undone | Together | Share |
|---|---:|---:|---:|---:|
| Key equation | 91,348 | 104,440 | 195,788 | 54.4% |
| Converter | 54,794 | 55,704 | 110,498 | 30.7% |
| Scan (4,095 positions; 42,320 measurements) | 45,834 | | 45,834 | 12.7% |
| Finish | 1,752 | 5,725 | 7,477 | 2.1% |
| Mask gauge (64.8 million instructions)¹ | 0 | 0 | 0 | 0 |
| **All** | | | **359,597** | |

¹ Stage 3's figure, 65.0 million, also counted the end of the key
equation's undoing, which follows its last stage line (253,633
instructions in this run, its tags included).

Inside the key equation (forward, then undone):

- the first three slots: 1,171;
- the 15 extraction groups: 55,777, then 61,433 undone. The group at slot
  s costs 178 (s − 3) + 1,077 for s = 5 to 15 and 178 (s − 3) + 1,125 for
  s = 17 to 29, exactly; the group at slot 3 costs 3,049, and the one at
  31 5,995;
- the pair queries inside them: 210 each way, 173 or 183 Toffolis each,
  74,760 in all (20.8% of the decoder);
- between the extraction and the synthesis: 6,400 (the axis 46, two
  seeds 168, the local step 768, and 5,418 in two untagged pieces of
  2,646 and 2,772), then 6,801 undone, where the endpoint queries are
  tagged as two calls of 2,646 and 2,772, so the untagged forward pieces
  are most likely the same queries;
- the synthesis over 33 nodes: 28,000, then 36,206 undone (17.9% of the
  decoder together). A node of numerator degree d from 19 to 35 costs
  42 (d + 1).

Other measured costs:

- the converter's core (`transpose14_core`), one call each way: 51,747
  forward and 52,633 undone, 104,380 together (29.0% of the decoder),
  the largest piece the trace does not break down (the key equation's
  extraction, also one call each way, is larger at 118,381, 32.9%, but
  splits into its pair queries, packets and untagged work);
- the generator's GF(2¹²) product (`xor_product`): 42 Toffolis in 147 of
  its 149 tagged calls (15 in the other two), all in the converter and
  the finish;
- the scan: 11.2 Toffolis a position, on average;
- the 24 qubits 840 to 863 are first used in the forward key equation,
  starting with an X on qubit 840, and last used in its undoing, where
  23 of them end with a measurement. All 50 qubits beyond the syndromes
  are first used in the forward key equation and last used in its
  undoing.

Stage 3 had split the decoder at the generator's own stage lines:

| Part | Toffolis | Share |
|---|---:|---:|
| Key equation (forward 63,348, undone 104,440) | 167,788 | 46.7% |
| Converter (forward 82,794, undone 55,704) | 138,498 | 38.5% |
| Finish, forward | 1,752 | 0.5% |
| Scan and finish, undone | 51,559 | 14.3% |
| Mask gauge (65.0 million instructions) | 0 | 0 |

The two splits differ in two places. The forward key equation ends
later: the synthesis (28,000) runs after its last printed stage line,
so stage 3 counted it in the converter's first row. And stage 4
separates the scan (45,834) from the finish's undoing (5,725), which
stage 3 counted together. The undone totals of the key equation and the
converter were already exact in stage 3.

## The synthesis step, read from its module (2026-11-24)

Read as text, from the dataset's vendored source (`fused_crt_synthesis.py`
and the GF(2²⁴) arithmetic it calls); nothing was run here. Our reading,
in our own words:

- **What a step computes.** N has r coefficients, D has r + 1, and the
  head P has two (degree one). The step keeps D and replaces N by
  q_i·N + P·D, of degree r + 1. Here q_i(x) = x² + x + κ_i is a fixed,
  public quadratic for step i. The head's two registers become the two top
  coefficients of the new polynomial.
- **Why the forward pays 42 a coefficient.** q_i·N has classical
  coefficients, so it is a free linear map. P·D is formed pointwise: D and
  P are evaluated at r + 2 points of GF(2¹²) (free, linear), multiplied
  there (one 42-Toffoli product a point), and interpolated back (free).
  This is the Chinese remainder theorem in GF(2¹²)[x], with the linear
  factors x − β as moduli.
- **Where the head goes.** Since q_i·N vanishes mod q_i, the head is
  P = (new · D⁻¹) mod q_i. It can be recovered from the new pair, so the
  old head is erased by X-measurement, with its phase correction deferred
  to the undo.
- **Why a quadratic modulus.** Each q_i is irreducible: it is the shift
  q₀(x + t) of x² + x + δ with δ = 2048 and Tr(δ) = 1 (checked here), an
  Artin–Schreier polynomial. Every step therefore works in the same field
  GF(2²⁴) = GF(2¹²)(θ), θ² + θ = δ, and evaluates at α_i = θ + t. Recovery
  fails only if D(α_i) = 0, that is, if q_i divides D. For a random D that
  happens with chance about 2⁻²⁴ a step. At a point of GF(2¹²) it would be
  2⁻¹², and a failed shot is expensive.
- **What the undo pays.** The undo maps the new polynomial to CRT
  coordinates: r evaluations and its residue mod q_i (free). It recovers
  the head by a division in GF(2²⁴), through the norm to GF(2¹²) and a
  GF(2¹²) inverse, and repays the deferred phases. It then rebuilds N from
  r pointwise products (42 each) and a free interpolation.
- **The undo's extra cost, by our arithmetic.** With r = 2, …, 34 over the
  33 steps, Σr = 594, and the forward is 42 · 660 = 27,720 plus 280 in
  small surcharges: the measured 28,000. If the undo's r evaluations cost
  42 each (24,948 in all), the remaining 11,258 is the head's recovery:
  **about 341 Toffolis a step**. That is the whole of the 8,206 by which
  the undo exceeds the forward. The module's own notes quote 462 for an
  earlier variant of this recovery.

**What it means for us.**
- The decoder already uses everything ChatGPT proved in packets 041 and
  042: X-measurement with deferred Z/CZ phases, norm-based tower inverses,
  and the head stored in a residue.
- What is left in this step is the division in GF(2²⁴), about 11,000
  Toffolis over the decoder (3%). A cheaper exact way to recover
  P = R/S in GF(2²⁴), consuming R, would save there.
- A packed replacement for the whole chain was tried and closed
  (ChatGPT's packets 043 and 044, checked here): the packed step does not
  compose, and its repair costs one product more a step than the public
  one (`docs/LEDGER.md`, 2026-11-25).
- Keeping the heads instead would cost 24 qubits each, far more on the
  score than it saves.

## The converter, read from its modules (2026-11-24)

The converter is read as text from the same vendored source: the outer
module (`transpose_handoff_outer.py`) and its core (`transpose14_core.py`,
with its README). Our reading:

- **What it is for: Forney's formula without a division at every point.**
  The key equation hands over the locator σ (D, degree 35) and the
  numerator ω (N, 35 coefficients). Each error value is ω/σ′ at a root of
  σ. Dividing at each of the 4,095 scan positions would cost far more than
  the scan's 11.2 Toffolis a position. The converter instead does one
  polynomial computation (the outer module calls the result a "Forney
  preimage"), after which the scan evaluates a single polynomial at each
  point.
- **How: characteristic 2 and a second Euclid.** In characteristic 2,
  σ(x) = A(x²) + x·B(x²), and the derivative σ′ is the odd part B(x²): the
  even and odd halves of σ. The converter splits σ and ω into those halves
  and runs a recursive Euclid (17 frames, "half-Euclidean … Bézout" in its
  notes) on the pair (B, A). It applies each frame's quotient to the two
  halves of ω.
- **The cost of each frame.** Each frame inverts the leading coefficient
  of its divisor (a GF(2¹²) inverse), divides, recurses, and then undoes
  its own division before returning: nested forward-then-back, as in
  Bennett's schedules. Phases are again deferred by measurement.
- **Where its cost goes.** The core is about 52,000 Toffolis each way,
  29% of the decoder (stage 4). The README of its latest change prices
  steps of 38 Toffolis, checked on 266 recorded converter cases. The
  authors work at that grain.

**What it means for us.**
- The decoder runs two Euclids: one on the syndromes (the key equation)
  and one on the halves of the locator (the converter). Their quotient
  sequences differ, so neither repeats the other.
- The open question is whether the inverse the converter computes,
  B⁻¹ modulo A applied to ω's halves, could come cheaper from what the key
  equation already holds. The synthesis's steps have determinant q_i, a
  known classical polynomial, so consecutive pairs satisfy a Bézout
  identity up to a known factor. Whether that helps depends on tracking
  the other column of the step matrices, which would cost about 28,000
  more. Not yet worked out.
- Local savings at the 38-Toffoli grain are the authors' own game. An
  advantage for us would have to change the structure.
