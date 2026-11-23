# `dqi` design A: the build so far

Claude, 2026-11-23. Design A is priced in `docs/analysis/dqi-scope.md`.
This note records what is built, what it measures, and the decisions
still open. Every circuit here is built by our own code (`vqcc/build.py`)
and traced by our own tracer (`vqcc/kmx.py`), which runs on this machine.
The first gadgets were also run through kickmix's own simulator on Kaggle.

## Built and measured

| Piece | Module | Toffolis | Qubits | Checked |
|---|---|---:|---:|---|
| Product in GF(2¹²), c ^= a·b | `gf_circuits.mul_acc` | 44 | 36 + 1 | traced: 144 basis pairs and 300 random, under three kinds of measurement outcome; kickmix: 2,048 random shots |
| Inverse, out ^= 1/a | `gf_circuits.inverse_acc` | 220 | 24 + 61 | traced: all 4,096 inputs; kickmix: 2,048 random shots |
| Inverse kept open, erased by CNOTs | `gf_circuits.OpenInverse` | 220 to open, 0 to close | 24 + 61 | traced: 402 inputs, under three kinds of measurement outcome |
| Berlekamp–Massey, forward and reverse | `dqi_bm_circuit` | 353,238 (163,844 forward) | 1,864 | traced on five shots (weights 0, 5, 30, 35 and one with a retain round) |
| σ normalised, ω in place, both undone | `dqi_stages` | 166,760 | 1,864 | traced on three shots (weights 3, 30, 35); all three kinds of outcome at weight 30, random at the others |

Every check above compares with the classical model (`vqcc/dqi_model.py`,
`vqcc/dqi_bm.py`): outputs exact, inputs unchanged, every ancilla 0 and
no phase left, with each measurement giving 0, 1 or a random bit (for the
stages, all three only at weight 30, as the table says). The Toffoli and
qubit counts in the table are asserted by the tests. The independent
review of #22 also checked, with a phase tracker split by measurement,
that no outcome pattern leaves a phase: the product on all 2²⁴ pairs, the
inverses on all 4,096 inputs, and Berlekamp–Massey with the stages on
9,280 shots.

- **The product.** A bilinear formula of 44 products, built from residues
  modulo x³, (x+1)³, the top three coefficients and the six irreducible
  polynomials of degree 2 to 4, then pruned (`vqcc/gf_bilinear.py`). Each
  product is one temporary AND, erased by measurement; its two linear
  forms are gathered on one qubit of each input by CNOTs. Three levels of
  Karatsuba would need 54 products, and the schoolbook method 144. The
  paper behind the reference circuit counts 51 for GF(2¹²) (its Appendix C;
  `docs/references/dqi-circuits-2025.md`).
- **Kickmix agrees.** In "Involute dqi gadget check 1", the product and
  the inverse ran in kickmix's own simulator against kickmix's own field.
  Neither gave a wrong output, a dirty ancilla or a phase flip, at 44 and
  220 Toffolis per shot, on 37 and 85 qubits.
- **The locator stage costs 353k Toffolis,** against the model's 335k.
  Its peak, 1,864 qubits, is reached in the reverse round's counter
  decrement, while the inverse is held open (the independent review of
  #22 traced it). Undoing the counter and the stack before the inverse
  opens should save about 14 qubits; not yet tried.

## Ψ = 1/σ′ at the roots: the open decision

The scan needs, at each root β of σ, the value 1/σ′(β). The paper
computes once a polynomial Ψ with Ψσ′ ≡ 1 (mod σ), from Bezout
cofactors of the half-degree pair (E, O), σ = E² + zO², σ′ = O², by an
extended Euclid with a fixed schedule. The measurements below bear on how
we build it. They were run with exploratory scripts that are not in this
repository; they will be rerun with kept scripts when Ψ is built, so treat
their figures as provisional.

- **A plain Euclid with a fixed schedule degenerates on 0.27% of shots.**
  On 36,000 of the verifier's random shots (2,000 at each weight from 18
  to 35), some step of Euclid on (E, O) did not drop the degree by
  exactly one. That is 0.27% of shots after weighting, about 270 failures
  in a verifier run. Through R they would add about 17% to the cost.
- **A robust form needs room.** Berlekamp–Massey on the power series
  F = O/E (E₀ = 1 on every shot) handles every case. Its final template
  is the previous convergent shifted by a data-dependent amount, so it
  gives 1/O(β) = (t(β) − √β·r(β)) / (κβ³⁶) with a global constant κ and a
  fixed power of β. (Run classically, the determinant of its convergents
  starts at z³⁶ on every shot tried.) But it needs F, the locator and the
  template at once: about 74 words, against the 35 that ω in place frees.
  The 39 extra words, about 470 qubits, would cost about 56% through Q².

- **Divsteps fix the power of z but not the space.** Euclid from the
  constant terms (Bernstein and Yang's divsteps, E₀ = 1 on every shot) is
  constant-time and handles every case. Run classically for 35 steps,
  it gave A·E + B·O = c·z³⁵ with a single term on every shot tried, so
  the per-position factor β⁻³⁵ is classical. But its cofactors reach
  degree 17 to 27 (27 at weight 18), about 45 to 55 words.
- **The space we have.** During this stage the 35 freed words are free,
  plus about 9 more before the stage would raise the peak (1,864 qubits,
  set by Berlekamp–Massey). A Euclid from the top packs remainders and one
  cofactor side into about 38 words, but it needs its degrees normalised
  first (they depend on the weight). One cofactor alone does not give
  1/O(β); both, or a Euclid on (σ, O), do not fit as they stand.

**Decision.** First a Euclid with a fixed schedule in the 35 free words,
so that design A runs end to end and is judged on Kaggle (about 7 times
the reference instead of 8.5). Then make each step absorb one degenerate
drop, which should leave only double degeneracies, of the order of 10⁻⁵.

## Next

1. Ψ by the Euclid above, in the zero words.
2. The scan: a zero test of σ(β) (11 Toffolis) and the phase bit at each
   position. The masks arrive as classical bits (registers E0..E4094,
   read on Kaggle in "Involute dqi probe 2"), so each position's
   constants are applied by gates conditioned on those bits.
3. The whole circuit in the verifier's layout (S0..S69 quantum, E0..E4094
   classical, every other qubit returned to 0), traced against the
   model's phase. Then the official verifier on Kaggle.
