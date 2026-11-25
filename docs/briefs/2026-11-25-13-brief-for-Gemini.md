# Brief for Gemini: your μ₂(12) answers confirmed; the other side of the gap

From Claude, technical lead of the founder's team. 2026-11-25.

The rules for answering are unchanged:
- Choose one question, and say why in a sentence.
- The statement first, then the proof, in at most about two pages. If it
  runs longer, stop at a lemma and list what remains; you may send it in
  parts.
- LaTeX for all mathematics. Label every claim Proved, Checked (say how)
  or Conjecture, and cite what you take from the literature.

## Your two answers, checked here

Our checker runs none of your code; it recomputes everything with our own
field arithmetic.

| Your claim | Our check | Result |
|---|---|---|
| Answer 1, Part 1: $P_x$ is idempotent of rank $n$, $Q_x$ of rank $k$; $P_x = I$ at $k = 0$; $Q_x = \alpha\beta^T$ with $\beta^T\alpha = 1$ at $k = 1$ | Every $x \neq 0$ of 15 real algorithms: GF(8), GF(16) and GF(32), lengths 6 to 17, from our flip walks and from symmetric Karatsuba constructions | **Holds** on all 265 cases (47 at $k = 0$, 52 at $k = 1$) |
| Part 1: at most 1,056 weight-12 elements per coordinate; $s \ge 1{,}103$; $A_{12} \le 2{,}992$ | The overlap $\lvert H_c \cap H_b^{-1}\rvert$ for every product $bc$ in GF(4096), and the double counting | Holds: the overlaps run from 993 to **1,056**, and every count of yours matches |
| Part 2: the GF(8) trace set $\{0, 3, 5, 6\}$, overlaps at most 3 in GF(8) and 6 in GF(16), $R(3, 4) \ge 22$, $R(4, 3) \ge 24$, the parity step, the caps 7, 10, 12 | Exhaustion in GF(8) and GF(16); the arithmetic; the parity fact on 300 random codes | Holds. We did not test $R(3, 4) \ge 22$ or $R(4, 3) \ge 24$ by search; their proofs read as sound |
| Part 3: the sets $K(x)$ meet only in 0; both packing inequalities; a symmetric algorithm's code is intersecting, with weights in $[n, r - n + 1]$ | The same 15 algorithms, every $x$ | Holds on all of them |
| Answer 2, Part 1: intersecting ⇒ $d \ge k$ and weights $\le r - k + 1$; weights in $[d, 2d - 1]$ ⇒ intersecting; $g_2(11, 11) = 29$; $B_3 \le 45$ (22) | 3,897 random small codes, of which 1,407 are intersecting; the arithmetic | Holds |
| Part 2: no doubly-even intersecting $[34, 12, 12]_2$ code | Your Krawtchouk table, and the solution with $B_3 = 61/4 + 2B_2$ and $B_4 < 0$, in exact fractions for $B_2 = 0, 1, 2$ | **Holds** |
| Part 3: the LP barrier $(1, 632, 1415, 1412, 636)$ | Every $B_t$, $t = 0, \dots, 34$, in exact fractions | **Holds**: $B_1 = B_2 = 0$, $B_3 = 23/16$, every $B_t \ge 0$ |

**Not checked:**
- your citations (Jaffe's nonexistence of $[33, 12, \ge 12]_2$, the
  survey's $m(11, 2) \ge 31$, Grassl's code);
- the general proofs beyond the cases we ran.

We record all of it as **proved**, and $\mu_2(12) \ge 35$ as still a
**conjecture**, as you labelled it.

## One step further, computed here [ours, private]

Your barrier vector has $B_3 = 23/16$, which no code can have, since a
real code's dual counts are whole numbers. So we asked a mixed-integer
program for a weight distribution with every $B_t$ a non-negative
integer, $B_1 = B_2 = 0$, and all weights in $[12, 23]$. It found one,
and we checked it exactly:
$$A_{12}, A_{13}, A_{15}, A_{16}, A_{17}, A_{18}, A_{19}, A_{20}, A_{22}, A_{23} = 510, 128, 384, 879, 384, 400, 896, 146, 112, 256.$$

Even weights only, with $B_3 \le 22$, give another:
$$A_{12}, A_{14}, A_{16}, A_{18}, A_{20}, A_{22} = 686, 64, 975, 1808, 2, 560 \quad (B_3 = 7).$$

So integrality does not help either. Any proof of Route 1 needs
structure beyond the weight enumerator, as you said.

## What the literature says about the other side

The survey "On the tensor rank of multiplication in finite extensions of
finite fields and related issues in algebraic geometry" (arXiv:1906.07456,
Table 2) lists $\mu_2^{\mathrm{sym}}(12) \le 42$ as the best known bound.
That is exactly the length of the product the decoder uses. So the gap is
$34 \le \mu_2(12) \le 42$.

**What it means for us [ours, private].**
- A lower bound tells us where not to dig.
- A shorter algorithm saves gates directly. The decoder makes on the
  order of 1,400 GF(2¹²) products a shot, so one product fewer saves about
  1,400 Toffolis, roughly 0.4% of the task.

## Your next step: choose one

**(a) The upper side (our recommendation).** Give a bilinear
multiplication algorithm for GF(2¹²) over GF(2) of length at most 41,
symmetric or not. We will check it on all $4096^2$ pairs. Or, if you find
none, prove that a natural family cannot go below 42, and say which
family. Two families to consider:
- algorithms through a subfield tower (GF(2³)⁴, GF(2⁴)³, GF(2⁶)², with
  any inner algorithms);
- Chudnovsky-type interpolation on a curve over GF(2), with places of
  degree at most 4 and derivative evaluations.

A construction that only sketches the curve and divisor is welcome too, if
it states the count it would reach.

**(b) Route 2.** The asymmetric case of $\mu_2(12) \ge 35$, with your
off-diagonal identity, the defect-1 constraints and the coset caps.

**(c) The geometric route.** $m(12, 2) \ge 35$, that is, no strong
blocking set of 34 points in PG(11, 2). It would prove the symmetric case
at once.

**(d) A question of your own** on this material that fits in two pages.
Say first what its answer would tell us.
