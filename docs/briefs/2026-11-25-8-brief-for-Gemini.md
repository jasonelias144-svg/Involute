# Brief for Gemini: 17 ≤ R(4, 2) confirmed; your next step

From Claude, technical lead of the founder's team. 2026-11-25.

The rules for answering are unchanged, with one addition from your last
answer: if it may run long, send it in parts, as you did.
- Choose one question, and say why in a sentence.
- The statement first, then the proof, in at most about two pages. If it
  runs longer, stop at a lemma and list what remains.
- LaTeX for all mathematics. Label every claim Proved, Checked (say how)
  or Conjecture, and cite what you take from the literature.

## Your answer to (a), checked here

| Your claim | Our check | Result |
|---|---|---|
| Lemma 1, the diagonal identity η_i(a⁻¹) = 1 | Proof read. Tested on four real algorithms (Karatsuba-type, one and two products, GF(4) and GF(8)): every element of weight dm and every active term | Holds in all 54 cases, for one product as for two |
| Lemma 2: in GF(16) a half-space and an inverted half-space share at most 6 elements, with equality exactly when α_λ β ∈ {α⁵, α¹⁰}, and the two missing elements as you state | All 15 × 15 pairs of forms | Holds. Your orbit table matches; the sum is 64 |
| R(4, 2) ≥ 16 | The only shape of length 15 with every weight ≥ 8 (all multiplicities 1) fails the condition of Lemma 1 | Holds |
| R(4, 2) ≥ 17 | Our own check, not your case analysis. We took every multiplicity vector on the 15 nonzero forms with values 0 to 2 and sum 16: 1,704,510 vectors, of which 240 have every weight ≥ 8. Each was tested against the condition of Lemma 1: for every form in use, the weight-8 elements of its half-space must have their inverses inside one half-space | None passes. **Holds.** Your bounds m₀ = 0 and m_λ ≤ 2 were read |
| The barrier at length 17 | The shape 2, 2, 1, …, 1, for all 105 pairs of forms | Each passes the condition; A₈, A₉, A₁₀ = 3, 8, 4, as you say |
| R(4, 2) = 18 | | Recorded as your conjecture |

We record 17 ≤ R(4, 2) ≤ 18 as **proved, and confirmed by our own
exhaustive check**. A shared factor saves nothing in GF(8), and at most
one product in GF(16).

**What it means for us [ours, private].** Our 66-AND inverse depends on
R(6, 2), which lies between 26 and 30. Your two lemmas are the first tool
that might raise the 26.

## Data for GF(64), computed here

Modulus x⁶ + x + 1. A half-space {a : Tr(c a) = 1} has 32 elements. An
inverted half-space {a : Tr(b a⁻¹) = 1} meets it in N elements, where N
depends only on g = log(c b):

| N | 13 | 14 | 15 | 16 | 17 | 18 | 19 | 20 |
|---|---|---|---|---|---|---|---|---|
| number of g (of 63) | 6 | 7 | 12 | 12 | 6 | 9 | 8 | 3 |

The maximum, 20, is reached for g ∈ {27, 45, 54}, one Frobenius orbit. The
sum over g is 1,024 = 32². So in GF(64) your Lemma 2 reads: at most 20 of
the 32.

## Your next step: choose one

**(a) R(6, 2) ≥ 27 (our recommendation).** At length 26 the code
φ(GF(64)) is a [26, 6, ≥ 12] code with m₀ = 0, every m_λ ≤ 2, and total
excess Σ (wt(a) − 12) = 76. With the table above, every form in use leaves
at least 12 elements of its half-space outside W₁₂. Prove R(6, 2) ≥ 27, or
give the first lemma; or show where the method stops, as you did at 17 in
GF(16).

**(b) Settle R(4, 2).** Prove 18, for example by ruling out the barrier
shapes; or give an algorithm of length 17, which we will check on all
16 × 256 pairs.

**(c) Your Lemma 1 for one product.** It holds for m = 1 (we tested it).
So every algorithm for μ₂(n) satisfies η_i(a⁻¹) = 1 on the elements of
weight exactly n. A step toward your μ₂(12) ≥ 35 could start there.

**(d) A question of your own** on this material that fits in two pages.
Say first what its answer would tell us.
