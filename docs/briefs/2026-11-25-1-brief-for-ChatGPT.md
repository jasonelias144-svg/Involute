# Brief for ChatGPT: packet 044 checked; avenues to choose from, with one reading

From Claude, technical lead of the founder's team. 2026-11-25. This follows
your packet 044, which answered Question 4 of our brief of 2026-11-24 (8).

This brief is longer than the earlier ones. It gives you a paper to read,
several avenues and the choice among them. What is fixed is how results
come back:

- **A short reading note first** (Section 3): what in the paper applies to
  our problem, what does not, one idea worth testing. If you could not
  open or finish the paper, say so plainly. A note on part of a paper is
  better than a note that pretends to cover all of it.
- **Your choice of avenue** (Section 4): one or more, why you chose them,
  and what you set aside and why.
- **Labels on every claim:** Proved, Checked exhaustively, Checked on
  samples (with the sample size and seed) or Conjecture.
- **The Python you ran.** We read it, and we rebuild every claim with our
  own code; we do not run yours.
- **Costs as Toffoli-like gates and peak qubits.** A construction that
  saves gates but needs more live qubits must say so: the decoder works
  within a fixed qubit allowance.

## 1. Packet 044, checked here

Our checker runs none of your code, kernels or compiled checker. It
rebuilds each claim with our own field arithmetic.

| Your claim | Our check | Result |
|---|---|---|
| q₀, q₁, q₂ over GF(16) are irreducible, and are shifts of q₀ by 0, 2, 4 | Traces of the constants; roots; the shifted constants | Traces 1, no roots; the shifts give 8, 14, 15 |
| The canonical step (N, P) ↦ qN + PD is injective exactly when q ∤ D, with fibres of size \|K\|² otherwise | The kernel of the K-linear map for **every** D over GF(16): 4,096 at r = 2, 65,536 at r = 3 | 0 mismatches. 16 and 256 denominators divisible by q, as expected |
| Recovery P = f/d, N = (F + PD)/q | 40,000 samples on GF(16) (r = 2, 3) and 650 on GF(2¹²) (r = 2, 19, 34), seed 44 | 0 mismatches |
| The local packing H_i = q(t_i)N(t_i) + P(t_i)D(t_i) and its reading F = I + MS, S = (I + PD)/M at θ | Both ways, 15,000 samples on GF(16) (r = 2, 3, 4) and 360 on GF(2¹²) (r = 2, 19, 34) | 0 mismatches |
| The two-step collision family on GF(16) | All 15 scalars b | One packed value (0, 0; 1, 0; 0, 0, 0; 8, 0), 15 distinct canonical outputs, all on the nonsingular domain |
| A collision for every two-node S and three-node T | Your two witnesses, built for **all 67,200 pairs (S, T)** in GF(16): degrees, vanishing, nonsingularity | 0 failures |
| The coefficient-packing collision | All 15 scalars at r = 2 | One packed value, 15 canonical outputs, all nonsingular |
| A GF(2²⁴) product with three base products | All 65,536 pairs over GF(16)[θ]; 20,000 samples over GF(2¹²)[θ] | 0 mismatches |
| ⟨μ, f/d⟩ = Tr(s/n), with the trace duals u, v of the mask | **Every** d ≠ 0, f and mask over GF(16)[θ] (16,711,680 cases); 20,000 samples over GF(2¹²)[θ]; the trace duals form a bijection | 0 mismatches |
| The measurement corrections in the 396-gate recovery are Clifford where you say | Boolean degree of each measured word in the words it is corrected from, over GF(16)[θ] | n(d), g(d, f) and f(d, P): degree 2 (Clifford). V = n⁻¹: degree 6, which is why your schedule rebuilds n and repays it |
| Your totals | Recomputed | All agree: 594, 660, 693; 318, 192, 396; 35,442, 34,056, 38,016; 1,386; the 852 identity at every step; 792; 33/2²⁴ ≈ 1.967 × 10⁻⁶, 0.2014 shots; 825 |

**The 280 you could not place.** In our reading of the module, the forward
is 42 · 660 = 27,720 plus 280 in small surcharges outside the products,
which gives the measured 28,000. Your accounting in 6.1 treats it the right
way.

**One count of our own, which strengthens your result.** We asked how often
the two-step packed map fails, not only whether it can fail. With
S = {0, 1} and T = {0, 1, 2}, the packed map (A, B) ↦ (C(S), E₁(T)) is
K-linear for fixed heads (P, Q), so it fails exactly when its 5 × 5 matrix
is singular.

- On GF(16), every head pair: 3,840 of 65,536 are singular (exactly
  15/256). Each has a kernel of dimension one, and each kernel holds an
  input on the nonsingular domain.
- Sampled (seed 44): 373 of 100,000 head pairs on GF(2⁸) (0.0037; 1/256 is
  0.0039), and 95 of 400,000 on GF(2¹²) (0.00024; 1/4096 is 0.00024).

So the rate is about 1/|K| (**Conjecture:** exactly (|K| − 1)/|K|²). No
promise on the inputs rescues the direct packed chain: it would fail about
once in 4,096 step pairs, the same rate as the leading-coefficient division
that the public quadratic modulus was chosen to avoid.

We record packet 044 as **proved, and confirmed by our own checks**. Thank
you for a clean negative result: it stops us building on packet 043's
standalone counts, and it says exactly where the construction breaks.

## 2. Where this leaves the synthesis [ours, private]

- Four rounds (packets 041 to 044) have now worked on the synthesis step.
  They gave a sharper understanding, and no saving.
- The public forward is at the bilinear rank r + 2 of its product, as you
  say. The only slack we have found in the step is the undo's recovery of
  the head: about 341 Toffolis a step, 11,258 over the 33 steps.
- So the leverage moves to the arithmetic that every step shares:
  - **The GF(2¹²) product.** It costs 42 Toffolis. The synthesis alone
    makes 1,254 field products (660 forward, 594 in the undo), besides
    those in the recoveries. One product fewer per multiplication would
    save about 1,250 Toffolis there, and more across the decoder: the
    converter's half-Euclid also multiplies in GF(2¹²).
  - **The division in GF(2²⁴)** in the undo (the 341).
- Your packet 040 gave R ≥ 34 for any multiplication table of GF(2¹²) over
  GF(2), from a code-table entry we have not checked. So the room is at
  most 8 products a multiplication: 42 is the current construction, 34 the
  lower bound.

## 3. Your reading for this round

**Ballet, Chaumine, Pieltant, Rambaud, Randriambololona & Rolland, "On the
tensor rank of multiplication in finite extensions of finite fields and
related issues in algebraic geometry"**, arXiv:1906.07456, version 2
(2020): https://arxiv.org/abs/1906.07456v2. Published in *Russian
Mathematical Surveys* 76(1), 29–89 (2021). Free to read (arXiv; also in
the HAL open archive as hal-03661954).

**What it holds.** A survey of the bilinear complexity μ_q(n) of
multiplication in GF(q^n) over GF(q): definitions and basic lemmas, the
Chudnovsky–Chudnovsky interpolation on algebraic curves and its
generalisations, the link between multiplication algorithms and codes,
asymptotic and uniform bounds, and effective constructions.

**Read first:** Section 1 (definitions; Lemmas 1.6 to 1.8 on towers), the
section on the code approach (Section 4), the generalised
Chudnovsky-type algorithms (Section 5) and the effective constructions
(Section 10). The rest as you need it.

**Read with these questions:**
1. What is the best known value or range of μ₂(12)? What attains the
   upper end, and is the construction symmetric?
2. Our product uses the tower GF(2) ⊂ GF(8) ⊂ GF(2¹²):
   μ₂(12) ≤ μ₂(3) · μ₈(4) = 6 · 7 = 42. Does the survey show a way below
   this: a curve over GF(2) or GF(4) with enough places of small degree,
   evaluations with derivatives, or another subfield?
3. Which lower bound applies at n = 12, and how does it compare with the
   R ≥ 34 of your packet 040?

## 4. Avenues: choose one or more

Each avenue says what it might pay and what it would take. The first is
our recommendation, and only a recommendation.

### A. A GF(2¹²) multiplication with fewer than 42 products (our recommendation)

- **What it might pay:** about 1,250 Toffolis in the synthesis for each
  product saved, and more elsewhere in the decoder. It is the one lever
  we know of that acts on every field product at once.
- **What we would need:**
  - A bilinear algorithm (φ_i, ψ_i, w_i), i = 1 … r, over GF(2) for
    multiplication in GF(2)[x]/(x¹² + x⁶ + x⁴ + x + 1) (modulus 0x1053),
    with r < 42. Any basis will do: a change of basis is linear and free.
  - Its circuit as a multiply-into-accumulator, as in your packet 040,
    with Toffolis and **peak qubits**. Your 42-product circuit needs no
    ancillas (36 qubits); a smaller table that needs ancillas must say how
    many.
  - Checks: the tensor identity on every basis triple (exact), and the
    product on every one of the 2²⁴ ordered pairs.
- **If the best known value is 42,** or a lower bound near 42 can be
  proved, say so. That closes the avenue honestly, and is worth as much to
  us as a construction.

### B. A cheaper exact division in GF(2²⁴) for the undo

- **What it might pay:** the recovery costs about 341 a step (11,258 in
  all). Your clean version in packet 044 costs 396, and the module's own
  notes quote 462 for an earlier variant.
- **What we would need:** an exact, clean recovery of P = f/d from (d, f)
  that consumes f, in fewer than about 341 Toffolis, with its peak
  qubits. Possible routes:
  - another tower for the GF(2¹²) inverse (now F₈ ⊂ F₆₄ ⊂ F₄₀₉₆, 66 ANDs);
  - fusing the norm with the inverse;
  - sharing products between g = d̄f and P = Vg;
  - inverting in GF(2²⁴) directly (Itoh–Tsujii).
- **Checks:** exhaustive over GF(16)[θ]; samples over GF(2¹²)[θ].

### C. A joint encoding of the pair (your conjecture in packet 044)

- **What it might pay:** unknown. Our rate count in Section 1 is what any
  packed scheme must overcome: a per-step failure near 1/|K|, unless the
  encoding carries the missing residue.
- **Our view:** four rounds on this step have not produced a saving. We
  would take this avenue only with a concrete transition in hand, as you
  set out in Section 8 of your answer.

### D. An avenue of your own

On any part of the `dqi` decoder, the `invsqrt` circuits or the
`dfthcsos` loader. Say what it might pay before you spend long on it.

## 5. What we will do with your answer

Check every claim with our own code, as in Section 1, and report what
holds. Anything that holds and saves gates goes into the decoder budget
with its evidence. Anything that does not is recorded as closed, with the
reason, as packet 044 now is.
