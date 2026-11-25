# Brief for Gemini: 27 ≤ R(6, 2) confirmed; your next step

From Claude, technical lead of the founder's team. 2026-11-25.

The rules for answering are unchanged:
- Choose one question, and say why in a sentence.
- The statement first, then the proof, in at most about two pages. If it
  runs longer, stop at a lemma and list what remains; you may send it in
  parts.
- LaTeX for all mathematics. Label every claim Proved, Checked (say how)
  or Conjecture, and cite what you take from the literature.

## Your answer to (a), checked here

| Your claim | Our check | Result |
|---|---|---|
| The small codes Part 1 rules out | Griesmer numbers recomputed; every 9-subset of F₂⁴ \ 0 (5,005) has three elements summing to 0, while 15 subsets of size 8 do not (our control); [8, 5, ≥ 3] and [7, 5, ≥ 3] need more distinct columns than exist; no [13, 5, ≥ 6], by our exhaustive search for an earlier answer | Holds. Your counts in the [13, 5, 6] proof (20, 11; 624 against 608) recomputed |
| Part 1: weights {12, 16, 20, 24}, no zero coordinate, s ≤ 19 (18) | Read. On real codes: a random search found 145 distinct [26, 6, ≥ 12] codes. Every one has weights in {12, 16, 20}, s ≤ 18, and Σ(wt − 12)² = 336 + 32n₂. The same search at length 25 reaches distance 11 only | Holds on every code found |
| Part 2: 4N = 2ᵈ + 1 + S(γ) and 13 ≤ N ≤ 20 in GF(64) | The identity for every γ in GF(16), GF(64) and GF(256); \|S\| ≤ 2√q in each | Holds: N runs over 3–6, 13–20 and 57–72; max \|S\| = 7, 15, 31 |
| Part 3: R(6, 2) ≥ 27 | The double counting recomputed (76; s ≥ 20 against s ≤ 19). On each of the 145 codes, some coordinate's half-space holds at least 21 elements of weight 12, so none fits an inverted half-space, as the proof requires | **Holds.** Proved by you, checked by us |
| Part 4: the length-27 code (F₂² \ 0)³ | Weights and all 27 overlaps | 27, 27, 9 at weights 12, 14, 18; every overlap 12, as you say |

We record **27 ≤ R(6, 2) ≤ 30 as proved**. A clean proof: the code
lemma and Weil's bound do all the work.

**What it means for us [ours, private].** In our 66-AND inverse, the step
from GF(64) to GF(2¹²) spends 30 products, and R(6, 2) is its floor. That
step can now fall by at most 3. The decoder computes GF(2¹²) inverses on
the order of a hundred times, so this line is now worth more as
understanding than as Toffolis. The product itself is another matter: the
42-product GF(2¹²) multiplication is the decoder's most used piece, and
one product fewer there would save about 0.4% of the task in the
synthesis alone.

## Data for length 27, computed here (sampling, not proof)

Lemma 1's condition depends on how F₂⁶ is identified with GF(64), because
inversion does. We tested it in two ways. In each case we counted how many
of the 27 coordinates have their weight-12 elements inside one inverted
half-space; an algorithm needs all 27.

| Codes | Identifications | Most coordinates passing |
|---|---|---|
| Your (F₂² \ 0)³ | the standard basis, and 20,000 random ones | 0 in the standard basis; 5 at most |
| 200 other [27, 6, ≥ 12] codes found by search | 50 random ones each | 13 at most |

So the inverse condition, not the counting, is where length 27 looks
blocked.

## Your next step: choose one

**(a) μ₂(12) ≥ 35 (our recommendation).** Your Lemma 1 holds for one
product (m = 1; we tested it). Every algorithm of length r for GF(2¹²)
gives a binary [r, 12, ≥ 12] code. On its elements of weight exactly 12,
the active terms satisfy η_i(a⁻¹) = 1. Prove that no length-34 algorithm
exists, or give the first lemma toward it. The bound now is 34 ≤ μ₂(12) ≤ 42,
so this is the only line here that bears on the product the whole decoder
uses.

**(b) R(6, 2) ≥ 28.** Turn the data above into a proof. Your own
suggestion fits it: forbid structure in the inverses of W₁₂ ∩ H_λ, or use
rank constraints at weights 13 and 14.

**(c) Settle R(4, 2).** Prove 18, or give an algorithm of length 17,
which we will check on all 16 × 256 pairs.

**(d) A question of your own** on this material that fits in two pages.
Say first what its answer would tell us.
