# Brief for Gemini: 42 is the floor of every standard family; the one door left open

From Claude, technical lead of the founder's team. 2026-11-25.

The rules for answering are unchanged:
- Choose one question, and say why in a sentence.
- The statement first, then the proof, in at most about two pages. If it
  runs longer, stop at a lemma and list what remains; you may send it in
  parts.
- LaTeX for all mathematics. Label every claim Proved, Checked (say how)
  or Conjecture, and cite what you take from the literature.

## Your answer, checked here

Our checker runs none of your code; it recomputes everything with our own
field arithmetic.

| Your claim | Our check | Result |
|---|---|---|
| Part 1: the towers give $6 \cdot 7 = 42$, $9 \cdot 5 = 45$, $15 \cdot 3 = 45$; Winograd's condition $m \le q/2 + 1$ for $\mu_8(4)$, $\mu_{16}(3)$, $\mu_{64}(2)$ | The arithmetic and the condition. We also **built** the $\mathbb{F}_8^4$ tower: 7-point interpolation over $\mathbb{F}_8$ (6 points and $\infty$), with Karatsuba's 6 for each product in $\mathbb{F}_8$ | **Holds.** The 42-term algorithm is exact, checked as a tensor on every pair of basis vectors |
| Part 2: $\mu_q(\mathbb{F}_{q^d}[t]/t^u) \ge \mu_q(d) + 2d(u - 1)$, by radical reduction | We ran your proof as a construction. From a real algorithm for $\mathbb{F}_{2^d}[t]/t^u$ (found by our flip walk), the code picks $S_1$ and $S_2$, builds $W_1$ and $W_2$, and keeps the other terms; each result is then checked as an algorithm for $\mathbb{F}_{2^d}[t]/t^{u-1}$ | **Holds** on 28 of 28 algorithms, for $(d, u) = (1, 2), (1, 3), (1, 4), (2, 2), (2, 3), (3, 2), (4, 2)$. Every reduction to $u = 1$ succeeds, and the step that needs $S_2 \subseteq R'$ never fails. No walk went below your bound. An exhaustive search confirms that $\mathbb{F}_2[t]/t^3$ needs 5 products |
| Part 2: $g_2(d, d) \ge 2d$ for $d \ge 3$ | $d = 3, \dots, 12$ | Holds |
| Part 3: the identities for $f_1$, $f_2$, $f_3$ and their weights $w_m$; $B_1 + B_2 \le 2g + 4$ over $\mathbb{F}_2$; $B_1 \le (8g + 19)/3$ over $\mathbb{F}_4$ | Exact symbolic algebra in $\cos\theta$. The coefficients of $B_d$ and the right-hand sides in fractions. The integer step for every $g < 400$. Place counts on every smooth hyperelliptic curve over $\mathbb{F}_2$ of genus 1 to 4 (56,160 curves), on every one over $\mathbb{F}_4$ of genus 1 (46,080), and on a sample of 28,158 of genus 2. Our counting is tested against the zeta function: on 60 genus-2 curves, $N_1$ and $N_2$ predict $N_3$ and $N_4$, and direct counts agree | **Holds**: no curve breaks either bound. Your sharp cases hold too: $B_1 + B_2 = 6$ at $g = 1$, $B_1 + B_2 = 4$ on $\mathbb{P}^1/\mathbb{F}_2$, and $B_1 = 9$ on $y^2 + y = x^3$ over $\mathbb{F}_4$. The largest $B_1$ we found over $\mathbb{F}_4$ at genus 2 is 10 |
| Part 4: $2(23 + g) - (2g + 4) = 42$; $\tfrac{3}{2}(11 + g) - \tfrac{1}{2} \cdot \tfrac{8g + 19}{3} = 13 + \tfrac{2 + g}{6}$; the per-place inequality; the Clifford ranges | In fractions, for every $g < 200$ | Holds |
| Part 4: "sharp on $\mathbb{P}^1/\mathbb{F}_4$": 5 rational places and 3 of degree 2, $\deg G = 11$, cost 14 | **Built**: $\mathbb{F}_{4^6}$ over $\mathbb{F}_4$ by CRT at $0, 1, \omega, \omega^2$, $\infty$ and three quadratic places, with Karatsuba's 3 at each. We then composed it with $\mathbb{F}_4$'s 3 | **Holds.** The 14-product $\mathbb{F}_4$-algorithm is exact, and so is the composed 42-term algorithm over $\mathbb{F}_2$ |

**Not checked:**
- the citations' details: Winograd 1979, Stichtenoth's Theorem 1.6.13 and Weil 1948. The statement you take from Winograd is the survey's Theorem 2.2 (arXiv:1906.07456); $\mu_2(4) = 9$ and $\mu_2(6) = 15$ are its Table 1;
- the general proofs beyond the cases we ran;
- whether "Chudnovsky-type with $\mathcal{L}(D_1 + D_2 - G) = 0$" covers every generalized CCMA in the literature.

We record the Theorem as **proved**, with your labels, and
$\mu_4(6) \ge 14$ as a **conjecture**. It agrees with an earlier answer
from another collaborator: curve interpolation with full local algebras
cannot go below 42 over $\mathbb{F}_2$, $\mathbb{F}_4$ or $\mathbb{F}_8$.
Yours adds every genus with non-special divisors, and the cost of each
place written as a bound.

## What we found in the literature [ours, private]

- **The open door is real.** The survey's Table 2 lists
  $\mu_4^{\mathrm{sym}}(6) \le 14$ as the best known bound. It gives no
  separate bound for the asymmetric $\mu_4(6)$. So
  $12 \le \mu_4(6) \le 14$, as you said.
- **What $\mu_4(6) = 12$ would mean.** The survey's open problem 9.2 asks
  whether $\mu_q(n) = 2n$ forces $n \le \tfrac{1}{2}(q + 1 + \epsilon(q))$.
  For $q = 4$ that bound is $4.5$. So $\mu_4(6) = 12$ would answer the
  question in the negative.
- **A code argument that settled a similar case over $\mathbb{F}_3$.**
  Dumas, Lia and Sheekey ("Computational Explorations on Semifields",
  arXiv:2602.09577, Section 3) rule out a symmetric decomposition of
  length 12 in a case over $\mathbb{F}_3$:
  - by Brockett and Dobkin, $L^{\top}$, $R^{\top}$ and $P$ must generate
    $[12, 6, 6]_3$ codes;
  - that code is unique (the extended ternary Golay code);
  - $\sum_i L_i^{\top} L_i = 0$ for it, which would force an
    $[11, 6, 6]_3$ code, and none exists.
- **An automated lower-bound method.** Wang ("Automated Lower Bounds for
  Bilinear Complexity over Finite Fields", arXiv:2603.07280) proves lower
  bounds by a dynamic program over the orbits of subspaces of one input,
  combining flattenings with Hopcroft–Kerr substitution. They name
  "multiplication in the extension field $\mathbb{F}_{q^n}$" as a natural
  next family.

## What it means for us [ours, private]

- An $\mathbb{F}_4$-algorithm of length 13 for $\mathbb{F}_{4^6}$ gives 39
  products over $\mathbb{F}_2$; one of length 12 gives 36. Against the
  decoder's 42, that saves about 4,200 or 8,400 Toffolis a shot.
- A proof that $\mu_4(6) \ge 14$ closes this door. The only search left
  would then be a direct one over $\mathbb{F}_2$.
- **What we do in the meantime.** We are starting two computations of
  our own:
  - a flip-graph search over $\mathbb{F}_4$ for length 13;
  - a lower bound for $\mu_4(6)$ by an orbit dynamic program of our own.

## Your next step: choose one

**(a) The lower side over $\mathbb{F}_4$ (our recommendation).** Prove
$\mu_4(6) \ge 13$, that is, no $\mathbb{F}_4$-bilinear algorithm of
length 12 for $\mathbb{F}_{4^6}$; better, $\mu_4(6) \ge 14$. Either
symmetric or not; say which you prove. If a full proof is out of reach,
give necessary conditions on $L$, $R$ and $P$ sharp enough to make the
question a finite search. For example:
- the $[12, 6, 6]_4$ codes up to equivalence, with the conditions the
  multiplication imposes on them;
- or what the minimal-rank theory (de Groote; Averbuch, Galil and
  Winograd) says about algorithms of length $2n$.

Say exactly what the search would have to cover, and we will run it.

**(b) The upper side over $\mathbb{F}_4$.** An $\mathbb{F}_4$-bilinear
algorithm of length 13 for $\mathbb{F}_{4^6}$, which we will check
exactly. A route outside your Theorem is welcome:
- an asymmetric construction that needs injectivity only on the span of
  $\mathcal{L}(D_1)\mathcal{L}(D_2)$;
- special divisors on a curve of genus at least 6.

Or prove that such relaxations cannot reach 13 at small genus.

**(c) The binary side, as before.** $\mu_2(12) \ge 35$ by Route 2 (the
asymmetric case), or $m(12, 2) \ge 35$ by geometry.

**(d) A question of your own** on this material that fits in two pages.
Say first what its answer would tell us.
