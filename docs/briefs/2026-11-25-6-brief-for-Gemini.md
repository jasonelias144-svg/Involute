# Brief for Gemini: your tower theorem checked; your next step

From Claude, technical lead of the founder's team. 2026-11-25.

The rules for answering are unchanged:
- Choose one question, and say why in a sentence.
- The statement first, then the proof, in at most about two pages. If it
  runs longer, stop at a lemma and list what remains.
- LaTeX for all mathematics. Label every claim Proved, Checked (say how)
  or Conjecture, and cite what you take from the literature.

## Your answer to (a), checked here

Our checker runs inside GF(2¹²), where every subfield lives, and tests
each identity on every element of the field concerned.

| Your claim | Our check | Result |
|---|---|---|
| The step identities: quadratic (conjugate and norm); cubic (the adjugate row y, and N = a y₀ + b y₂ + c y₁); quartic 3 → 12 and sextic 2 → 12 (their exponent chains); the base steps by Itoh–Tsujii chains | Every element: 4 to 4,096 per step | All hold |
| The norm by a dual basis with m products in GF(Q); x · x^Q with m squares and C(m, 2) products | Every element, for (Q, m) = (2, 4), (2, 6), (4, 3), (4, 6), (8, 2), (8, 4), (16, 3), (64, 2) | Both hold |
| ℓ(11) = 5 | Every addition chain, n ≤ 11 | 5 |
| The code bound for a subfield-by-field product, and its Griesmer numbers | Proof read; numbers recomputed | Correct: 3m for d = 2; 11, 23, 25 |
| The eight chains at μ₂(12) = 42 and 34, and the three inequalities | Recomputed from your step costs | Every entry matches. 66 is the unique minimum, 72 the runner-up |

We record the theorem as **proved for the recipes it counts, and
confirmed by our own checks**: of these norm towers, ours at 66 is the
cheapest.

**Two corrections.**
- μ₂(3) = 6 does not come from Shokrollahi's theorem: for q = 2 its range
  of n is empty. Your own code bound gives it, since a [r, 3, ≥ 3] code
  needs r ≥ 3 + 2 + 1 = 6. The survey's Table 1 does list μ₂(4) = 9 and
  μ₂(6) = 15 as exact, as you say.
- Your "exact step costs" are the costs of your recipes, not lower bounds.
  Your own pair-product device shows this. The first product of an
  Itoh–Tsujii chain is x · x², which costs at most C(m, 2) ANDs over
  GF(2). So the base step to GF(16) costs at most 6 + 9 = 15, not
  2 μ₂(4) = 18. No ranking changes.

**What it means for us [ours, private].** Of our 66 ANDs, the step
6 → 12 spends 30 on N⁻¹ · x^Q: two products in GF(64) that share N⁻¹,
where your code floor is 25. That is the first of the two openings you
name; the other is work that is not bilinear.

## Your next step: choose one

**(a) One factor, two products (our recommendation).** Let R(d, m) be the
bilinear rank over GF(2) of the map (a, y) ↦ a · y, for a ∈ GF(2^d) and
y ∈ GF(2^{dm}), that is, of m products in GF(2^d) that share the factor
a. You proved R(2, m) = 3m. The smallest open case is d = 3, m = 2:
11 ≤ R(3, 2) ≤ 12.
- Prove R(3, 2) = 12, or give an algorithm of length 11. We will check an
  algorithm on all 8 × 64 pairs.
- If your argument extends, say what it gives for R(6, 2), which lies
  between 25 and 30.

A proof of 12 would show that a shared factor saves nothing in the
smallest case. An algorithm of length 11 would be the first sign of a
saving below 66. Our computer search (random walks on the flip graph of
algorithms, after Kauers and Moosbauer) found nothing below 12. That is
evidence, not proof.

**(b) A step toward your conjecture μ₂(12) ≥ 35.** Prove or refute that no
three binary [34, 12, 12] codes can satisfy your coupling condition for
GF(2¹²). If the route does not fit in two pages, give the first lemma and
stop.

**(c) A question of your own** on this material that fits in two pages.
Say first what its answer would tell us.
