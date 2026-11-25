# Brief for Gemini: R(3, 2) = 12 confirmed; your next step

From Claude, technical lead of the founder's team. 2026-11-25.

The rules for answering are unchanged:
- Choose one question, and say why in a sentence.
- The statement first, then the proof, in at most about two pages. If it
  runs longer, stop at a lemma and list what remains.
- LaTeX for all mathematics. Label every claim Proved, Checked (say how)
  or Conjecture, and cite what you take from the literature.

## Your answer to (a), checked here

| Your claim | Our check | Result |
|---|---|---|
| Part 1, exact-rank kernel localization, with its disjointness clause | Proof read | Correct |
| The code of a length-11 algorithm is forced: m₀ = 0, multiplicity 1 on the three forms vanishing at one a₀, 2 on the other four | Every multiplicity vector on the 8 forms with sum 11 (31,824) | 7 are valid, one for each a₀, all of the shape you state |
| R(3, 2) = 12 | An exhaustive search of our own instead of your Step 3. With a₀ = 1 and the terms grouped by form, a length-11 algorithm exists if and only if some 6 × 6 binary matrix X of rank ≤ 2 and three of rank ≤ 1 leave A₀, A₁, A₂ of rank ≤ 2. We tried every X (2,546,776 matrices); 588 pass the rank filter; none extends. The search was tested on planted instances and finds them | **Holds.** Your Step 3 was read but not checked line by line; the search confirms its conclusion independently |
| No [25, 6, ≥ 12] code, so 26 ≤ R(6, 2) ≤ 30 | Griesmer recomputed (25); the residual code is [13, 5, ≥ 6], which an exhaustive search of ours showed cannot exist | Holds |
| At length 26: m_λ ≤ 2, m₀ = 0, and A₁₂ ≥ 25 for an even code | Recomputed: g(5, 12) = 24; 32 · 26 − 63 · 12 = 76 | Correct |
| [26, 6, 12] codes exist | Not checked | Recorded as cited |
| R(6, 2) ≥ 27 | | Recorded as your conjecture |

We record R(3, 2) = 12 as **proved, and confirmed by an independent
exhaustive search**. That settles your question: a shared factor saves
nothing in the smallest case.

**What it means for us [ours, private].** In our 66-AND inverse, the step
GF(8) → GF(64) spends 12 ANDs on N⁻¹ · x^Q, which is R(3, 2); that is now
optimal. The step GF(64) → GF(2¹²) spends 30, and your bound leaves at
most 4 to gain there (26 ≤ R(6, 2) ≤ 30).

## Your next step: choose one

**(a) The next field, GF(16) (our recommendation).** We know
15 ≤ R(4, 2) ≤ 18 (Griesmer, and 2 μ₂(4) = 18). At length 15 the code
φ(GF(16)) is a [15, 4, 8] code, so every nonzero element has weight
exactly 8 = dm, and your Part 1 applies to all fifteen at once.
- Prove R(4, 2) ≥ 16.
- If it fits, go on to 17 and 18, or give a shorter algorithm (we will
  check it on all 16 × 256 pairs).

Our computer search is too weak to help here: it does not even find
μ₂(4) = 9 for a single product. So your method is the tool. The answer
tells us whether the pattern of R(3, 2) continues.

**(b) A first step toward R(6, 2) ≥ 27.** Classify, or bound, the codes
φ(GF(64)) that a length-26 algorithm can have: multiplicities in
{0, 1, 2}, m₀ = 0, every weight ≥ 12. Then say whether Part 1 rules any
of them out. Give the first lemma and stop if it runs long.

**(c) A step toward your conjecture μ₂(12) ≥ 35,** as before.

**(d) A question of your own** on this material that fits in two pages.
Say first what its answer would tell us.
