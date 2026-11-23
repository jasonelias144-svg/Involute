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
| Berlekamp–Massey, forward and reverse | `dqi_bm_circuit` | 353,238 (163,844 forward) | 1,864 (1,850 since A1.1) | traced on five shots (weights 0, 5, 30, 35 and one with a retain round) |
| σ normalised, ω in place, both undone | `dqi_stages` | 166,760 | 1,864 (1,850 since A1.1) | traced on three shots (weights 3, 30, 35); all three kinds of outcome at weight 30, random at the others |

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
  opens saves 14 qubits: done in A1.1, below.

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

**Revised (Claude, 2026-11-23, later the same day).** Design A0 comes
first: it inverts σ′(β) at every position instead of building Ψ. It has
no degenerate case, so it cannot fail the way a fixed-schedule Euclid does
on 0.27% of shots, and it reuses gadgets already built and traced. It
costs about twice the Toffolis of the Ψ route, so Ψ stays the next step.

## Design A0: the scan by inversion at every position (built)

`vqcc/dqi_scan.py`, traced in `tests/test_dqi_scan.py`; the whole circuit
is `vqcc/dqi_a0.py`, traced in `tests/test_dqi_a0.py`.

- **Chien's search in place.** The words are kept rotated:
  r_k = s_k β^k and w_k = ω_k β^k, with β = α^(−j) at position j.
  - Moving one position multiplies word k by α^(−k): k steps of x⁻¹, each
    three CNOTs and a relabelling of the wires. Above a few steps, one
    elimination circuit is used instead, whichever has fewer CNOTs.
  - After the last position, one more move returns every word to β = 1,
    since α^(−4095k) = 1, and SWAPs undo the relabelling.
- **Three sums, by CNOTs, in place:**
  - A = Σ r_k, so σ(β) = 1 + A;
  - D = Σ over odd k of r_k, which is β σ′(β);
  - Ω = Σ w_k, which is ω(β).
- **Per position, 243 Toffolis:**
  - f = [A = 1] by a chain of 11 ANDs, kept open: 11 Toffolis;
  - D's inverse, kept open: 220;
  - G = f AND Ω: 12.
- **The phase costs no Toffolis.** At a root, e_j = Ω/σ′(β) = β·G·B²,
  with B = D^(2¹¹−1) the inverse's last intermediate.
  - The mask parity Σ_t M_t·(e_j)_t is a bilinear form in G and B:
    Σ over (a, b) of G_a B_b h_(a+2b), with h_n = parity(M_j AND βxⁿ).
  - The 34 bits h_n are computed from the mask bits by classical
    instructions (BIT_STORE0, BIT_INVERT if a mask bit).
  - The form is applied as 144 CZs conditioned on them.
  - kickmix's own `gf2_phase_by_product` does the same for a plain
    product (found in "Involute dqi probe 2"). Here the scale β and the
    square are folded into the classical coefficients.
- **Clean-up.** G and the chain are erased by measurement with CZ
  fix-ups, and the inverse is closed with no Toffolis.
- **Workspace: 83 qubits.** The chain holds 11 throughout, and the open
  inverse 60 (61 while it is built), with G's 12 on top. After ω is
  written in place, 1,750 qubits are live, so the scan stays under the
  locator stage's peak of 1,864 (1,850 since A1.1).
- **Measurement bits are recycled** per position (`Builder.release_bits`).
  Without that, the scan alone would need about 1.2 million bits, over
  the metric's cap of 699,050 ids.

**The whole circuit, measured, as submitted** (`python3 -m vqcc.dqi_a0
--sha256` at commit 8228622; since A1.1 the same command gives 1,850
qubits and b7ecbb18…):

| | |
|---|---|
| Qubits | 1,864 |
| Toffolis | 1,515,083 (353,238 locator + 166,760 stages + 4,095 × 243 scan) |
| Classical bits | 540,326 |
| Instructions | 79,626,491 |
| Text SHA-256 | d92c7cda6df5679a3b3d9019d1e6500b3eaf2cfb0aec7d766cd6b134449aca2b |

**What the traces show:**
- On shots of weight 0, 1, 7, 30 and 35, the scan gives the model's
  phase under random, all-zero and all-one measurement outcomes, restores
  every word and leaves its workspace at 0.
- The whole circuit gives the model's phase on a weight-31 shot,
  restores S0..S69 and leaves every other qubit at 0. To keep that trace
  short, its scan covers only the error positions and four others.

**Expected score.** At zero failures, R = 1.1913, so the cost is about
1.1913 × 1,864² × 1,515,083 ≈ 6.27 × 10¹². That is about 3.9 times better
than the reference. The official verifier on Kaggle is the judge.

## Design A1: the inverse through a tower of fields (built)

`vqcc/gf_tower.py` and `dqi_scan.position_tower`, traced in
`tests/test_gf_tower.py`, `tests/test_dqi_scan.py` and
`tests/test_dqi_a0.py`. The whole circuit is `vqcc/dqi_a1.py`.

**The idea.** GF(2¹²) contains GF(64), which contains GF(8). An inverse
can be taken one level down at a time.
- Over K = GF(64), write D = u + vα. Then:
  - its conjugate D⁶⁴ = (u + tv) + vα is linear in D;
  - its norm N = D⁶⁵ = u² + t·uv + n·v² lies in K and costs one
    K-product;
  - D⁻¹ = D⁶⁴ / N.
- One level down, over L = GF(8): N⁻¹ = N⁸ / N₂, with N₂ = N⁹ in L
  (one L-product), and N₂⁻¹ = (N₂³)² (one L-product).
- Squares and conjugates are linear, so they cost only CNOTs.

**Every product is a bilinear map** with its coordinate changes and
Frobenius powers folded into the linear forms. So the registers stay in
kickmix's polynomial basis, and each product costs one Toffoli. A
K-product is Karatsuba over L, three L-products of six Toffolis each.

| Step | Toffolis |
|---|---|
| f, the zero test (as A0) | 11 |
| N = N(D) | 18 |
| N₂ = N⁹, and N₂³ | 6 + 6 |
| g = f AND N₂⁻¹ (3 bits) | 3 |
| W = N⁸·g = f·N⁻¹ | 12 |
| Y′ = (Ω·W)⁶⁴ | 36 |
| **A position** | **92** |

**The phase.** At a root, e = βΩD⁻¹ = β·Y·D⁶⁴ with Y = Ω·W.
- The mask's parity is Tr(γ_M·e) for the dual element γ_M of the mask's
  linear functional.
- A trace is unchanged by Frobenius, so
  Tr(γ_M β Y D⁶⁴) = Tr((γ_M β)⁶⁴ · Y⁶⁴ · D).
- With Y′ = Y⁶⁴ formed directly, the parity is Σ Y′_a D_c h_(a+c), with
  h_n = parity(M_j AND β x^(64n)): 23 classical bits and 144 conditioned
  CZs, as in A0.

The erasures are by measurement with CZ fix-ups, as in A0. The workspace
is 66 qubits, against A0's 83.

**What the traces show.** Every map is exact on every input, y_map and
conj_f_mul included (all 4,096 × 64 pairs). The inverse identity holds on
all 4,095 nonzero D. The scan gives the model's phase on shots of weight
0, 1, 7, 30 and 35 under all three measurement outcomes, at 92 Toffolis a
position.

**The locator stage uses the tower too.** `gf_tower.TowerInverse` and
`tower_inverse_acc` have the interfaces of `OpenInverse` and
`inverse_acc`: 78 Toffolis and 40 ancillas, against 220 and 61. Both are
exact and clean on all 4,096 inputs. Berlekamp–Massey's three inverses a
round then cost 29,820 fewer Toffolis (353,238 → 323,418). The stage's
qubit peak, set while an inverse is held open in the reverse pass, falls
from 1,864 to 1,843. Normalisation keeps its two Itoh–Tsujii inverses
(440 Toffolis).

**The whole circuit:**

| | A0 | A1 |
|---|---|---|
| Locator (forward and back) | 353,238 | 323,418 |
| Normalisation and ω | 166,760 | 166,760 |
| Scan | 4,095 × 243 | 4,095 × 92 |
| **Toffolis** | **1,515,083** | **866,918** |
| **Qubits** | **1,864** | **1,843** |
| Classical bits | 540,326 | 503,366 |
| Instructions | 79,626,491 | 47,225,175 |
| Against the reference, at zero failures | about 3.9 times | about 7.0 times |

A1's text SHA-256, as submitted (`python3 -m vqcc.dqi_a1 --sha256` at
commit b819eb7), is
2c14c2008fef0a66a6c5ffbf48119a597eb4629ac74186eda025527a5883b794. It has
fewer instructions than A0 mostly through CNOTs, 62.1 million → 37.6
million. CZs fall from 9.9 million to 5.0 million.

## Design A1.1: the peak lowered

Two changes, with the same circuits otherwise (#27):
- **The counter and the stack are undone before the inverse opens.** In
  the reverse round, `_decrement`, the counter's update and `_pop` used
  to run after the open inverse's phase fixes. They read only rep, ret,
  Δ and the round number. Nothing between the two places changes those,
  and the phase fixes there are Z gates on qubits that these steps use
  only as controls, so moving them is exact. Their 8-qubit constant and
  carries then never coexist with the inverse's intermediates. The
  locator stage's peak falls by 14 qubits (1,864 → 1,850 with
  Itoh–Tsujii, 1,843 → 1,829 with the tower), with the same Toffolis.
- **Normalisation uses the layout's inverse.** With the tower in the
  locator stage, normalisation's two Itoh–Tsujii inverses (61 ancillas)
  would set the peak at 1,835. Through the tower they cost 284 fewer
  Toffolis (166,760 → 166,476), and the peak stays at 1,829.

| | A1 (submitted) | A1.1 |
|---|---|---|
| Toffolis | 866,918 | 866,634 |
| Qubits | 1,843 | 1,829 |
| Classical bits | 503,366 | 503,022 |
| Instructions | 47,225,175 | 47,210,135 |
| R · Q² · T at zero failures | 3.508 × 10¹² | 3.454 × 10¹² (1.6% better) |
| Against the reference | 6.97 times | 7.08 times |

A1.1's text SHA-256 (`python3 -m vqcc.dqi_a1 --sha256`) is
0988e07aaabdba8573109bf8d6a82c7dd0a6766d7d570c77aa9afb69be2c319e.

A0 built from the same code now has 1,850 qubits (text SHA-256
b7ecbb18ea0f33f95d84b6ac8fd6b8fb41aee4c4cdadd4b6011a3232fbd0ba2b); its
normalisation is unchanged. The A0 and A1 files that were submitted are
those of commits 8228622 and b819eb7 (`docs/LEDGER.md`).

**Where the peak is now.** A1.1's 1,829 qubits are reached in three
kinds of place: the forward round's tower inverse, the reverse round's
open inverse, and the products that follow while it is open (the review
of #27). The reverse round no longer sets the peak alone, so the next
saving has to address both passes.

**Not yet tried:** better product formulas. GF(64)'s product is known to
need 15 products, not our Karatsuba's 18. At that, a position would cost
83 Toffolis, and the inverses in the locator stage 69.

## Next

1. A0 and A1 passed the official verifier and were submitted: 2.84051
   and 3.45271 (`docs/LEDGER.md`). A0's score implies one failed shot in
   the hidden evaluation (R = 1.1967); A1's implies none. Find out why:
   first an exhaustive check of A0's scan position over every D, as the
   review of #24 did for A1's.
2. A1.1 through the gate, then a submission.
3. Design B: the decoder inside the syndrome registers (the briefs in
   `docs/briefs/`). At the public decoders' 900 qubits, the same
   Toffolis would be worth about 4.1 times again ((1,829 / 900)²).
4. Ψ by the Euclid above, in the zero words. It would replace A1's
   tower inverse at each position (78 Toffolis) with linear maps, for about
   23 Toffolis a position, at the cost of the Euclid and its degenerate
   shots. A1 already takes most of that gain.
5. Fewer CNOTs in the scan, if the file's size or the verifier's time
   needs it.
