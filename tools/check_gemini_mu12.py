"""Our own check of Gemini's two answers on mu_2(12) >= 35 (Claude).

Gemini answered brief 2026-11-25-11 with question (a), and then, at the
founder's prompt, took "Route 1" of their own closing list. The answers are
kept in involute-records, not here. Their claims:

Answer 1 (brief 11).
  Part 1. For a bilinear algorithm xy = sum phi_i(x) psi_i(y) c_i of length r
  for GF(2^n), and x != 0 with I(x) = {i : phi_i(x) = 1} of size n + k, the
  matrix P_x = (psi_i(x^-1 c_j))_{i, j in I(x)} is idempotent of rank n and
  Q_x = I + P_x of rank k; at k = 0, P_x = I; at k = 1, Q_x = alpha beta^T
  with beta^T alpha = 1. At n = 12, r = 34, Weil's bound gives at most 1,056
  elements of weight 12 in each coordinate's half-space, and double counting
  only gives s >= 1,103: counting alone does not exclude r = 34.
  Part 2. Restricting x to a coset u GF(2^d) leaves at least R(d, 12/d)
  terms; R(3, 4) >= 22 and R(4, 3) >= 24 (with R(6, 2) >= 27, checked
  earlier), so at r = 34 at most 12, 10 and 7 coordinates vanish on a coset.
  Part 3. With K(x) = {y : supp psi(y) within supp phi(x)}, x y = L(y) on
  K(x), so the K(x) meet only in 0: dim K(x1) + dim K(x2) <= n and
  sum (2^dim K(x) - 1) <= 2^n - 1. For a symmetric algorithm (phi = psi) the
  code is intersecting, with weights in [12, 23] at r = 34.
Answer 2 (Route 1).
  Part 1. A binary [34, 12] code is intersecting iff d = 12 and every weight
  is in [12, 23]; such a code is projective, with B_3 <= 45 (22 with a bound
  from a survey).
  Part 2. No doubly-even such code: weights {12, 16, 20} give
  B_3 = 61/4 + 2 B_2 and B_4 < 0.
  Part 3. The Delsarte LP cannot exclude an even one: the vector
  (A_0, A_12, A_16, A_18, A_22) = (1, 632, 1415, 1412, 636) has every dual
  B_t >= 0, B_1 = B_2 = 0 and B_3 = 23/16.

This script checks, with our own arithmetic and real algorithms (none of
Gemini's code is run):
1. Part 1's matrix lemma on every x != 0 of real algorithms for GF(8),
   GF(16) and GF(32): flip-walk ones of several lengths, and symmetric
   Karatsuba ones;
2. the half-space overlaps |H_c and H_b^-1| in GF(8), GF(16) and GF(4096)
   by exhaustion (at most 3, 6 and 1,056), and Part 1's counting numbers;
3. Part 2's arithmetic and its GF(8) trace facts; the parity fact it uses;
4. Part 3 on the same real algorithms: K(x) pairwise meet only in 0, the
   dimension bounds; symmetric algorithms' codes are intersecting with
   weights in [n, r - n + 1];
5. Answer 2, Part 1's code lemmas on random small codes (intersecting
   implies d >= k and weights <= r - k + 1; weights in [d, 2d - 1] imply
   intersecting), and its Griesmer number and B_3 arithmetic;
6. Answer 2, Part 2: the Krawtchouk table and the contradiction, exactly;
7. Answer 2, Part 3: every B_t of the barrier vector, exactly;
8. data for the next step (ours): whether an integral weight distribution
   exists, with every B_t a non-negative integer, B_1 = B_2 = 0 and all
   weights in [12, 23]. A mixed-integer program; any solution found is then
   checked exactly. Its "infeasible" is a solver's answer, not a proof.

    python3 tools/check_gemini_mu12.py > result.json
"""
import json
import os
import random
import sys
from fractions import Fraction
from math import comb

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "kaggle"))
import flip_tensor  # noqa: E402
from gfield import Field  # noqa: E402

MODS = {3: 0b1011, 4: 0b10011, 5: 0b100101, 12: 0x1053}
out = {}


def par(v):
    return bin(v).count("1") & 1


def rank2(rows):
    """Rank over GF(2) of row bitmasks."""
    basis = {}                              # leading bit -> row
    for v in rows:
        while v:
            hb = v.bit_length() - 1
            if hb not in basis:
                basis[hb] = v
                break
            v ^= basis[hb]
    return len(basis)


def matmul2(A, B, n):
    """A, B: lists of row bitmasks (n x n over GF(2))."""
    out_rows = []
    for row in A:
        acc = 0
        for j in range(n):
            if row >> j & 1:
                acc ^= B[j]
        out_rows.append(acc)
    return out_rows


class F:
    def __init__(self, n):
        self.n, self.K = n, Field(n, MODS[n])

    def mul(self, a, b):
        return self.K.mul(a, b)

    def inv(self, a):
        return self.K.exp[(self.K.q - 1 - self.K.log[a]) % (self.K.q - 1)]

    def tr(self, a):
        t, s = a, 0
        for _ in range(self.n):
            s ^= t
            t = self.mul(t, t)
        assert s in (0, 1)
        return s


def schoolbook(f):
    n = f.n
    return [(1 << i, 1 << j, f.mul(1 << i, 1 << j)) for i in range(n) for j in range(n)]


def is_algorithm(f, terms):
    for x in range(1, 1 << f.n):
        for y in range(1, 1 << f.n):
            acc = 0
            for a, b, c in terms:
                if par(a & x) and par(b & y):
                    acc ^= c
            if acc != f.mul(x, y):
                return False
    return True


def walk_algorithms(f, seed, steps, keep):
    """Algorithms met on a flip walk from schoolbook: the shortest, and some longer ones."""
    rng = random.Random(seed)
    w = flip_tensor.Walk([list(t) for t in schoolbook(f)], rng)
    found = {}
    for step in range(steps):
        if not w.flip():
            w.plus()
        L = len(w)
        if L not in found or rng.random() < 0.01:
            found[L] = [tuple(t) for t in w.terms.values()]
    lengths = sorted(found)[:keep]
    return [found[L] for L in lengths]


def karatsuba_poly(n):
    """Symmetric bilinear algorithm for polynomial products of n coefficients:
    a list of (input mask, output-coefficient mask), the product being
    sum over terms of L(A) L(B) * x^output."""
    if n == 1:
        return [(1, 1)]
    h = (n + 1) // 2
    full = (1 << n) - 1
    terms = []
    for m, o in karatsuba_poly(h):                                   # A0 B0
        terms.append((m, o ^ (o << h)))
    for m, o in karatsuba_poly(n - h):                               # A1 B1
        terms.append((m << h, (o << 2 * h) ^ (o << h)))
    for m, o in karatsuba_poly(h):                                   # (A0 + A1)(B0 + B1)
        terms.append((m | ((m << h) & full), o << h))
    return terms


def karatsuba_field(f):
    terms = []
    for m, o in karatsuba_poly(f.n):
        c = 0
        for p in range(2 * f.n - 1):
            if o >> p & 1:
                c ^= f.K.exp[p] if p < f.K.q - 1 else 0
        terms.append((m, m, c))
    return [t for t in terms if t[2]]


# 1 and 4. Part 1's lemma and Part 3's packing, on real algorithms.
def lemma_checks(f, terms):
    n, r = f.n, len(terms)
    res = dict(n=n, length=r, x_checked=0, idempotent=0, rank_P_n=0, rank_Q_k=0,
               exact_identity=0, exact_cases=0, defect1_ok=0, defect1_cases=0,
               packing_disjoint=True, packing_dim_bound=True, pair_bound=True, sum_bound=None)
    K = {}
    for x in range(1, 1 << n):
        I = [i for i, (a, b, c) in enumerate(terms) if par(a & x)]
        m, k = len(I), len(I) - n
        xi = f.inv(x)
        # P[i][j] = psi_i(x^-1 c_j); row masks over j
        P = []
        for i in I:
            b = terms[i][1]
            row = 0
            for jj, j in enumerate(I):
                if par(b & f.mul(xi, terms[j][2])):
                    row |= 1 << jj
            P.append(row)
        P2 = matmul2(P, P, m)
        Q = [P[i] ^ (1 << i) for i in range(m)]
        res["x_checked"] += 1
        res["idempotent"] += P2 == P
        res["rank_P_n"] += rank2(P) == n
        res["rank_Q_k"] += rank2(Q) == k
        if k == 0:
            res["exact_cases"] += 1
            res["exact_identity"] += P == [1 << i for i in range(m)]
        if k == 1:
            res["defect1_cases"] += 1
            # Q = alpha beta^T with beta^T alpha = 1: rank 1 and trace 1
            tr = sum(Q[i] >> i & 1 for i in range(m)) & 1
            res["defect1_ok"] += rank2(Q) == 1 and tr == 1
        # K(x): y with supp psi(y) within supp phi(x)
        Kx = [y for y in range(1 << n)
              if all(par(a & x) or not par(b & y) for a, b, c in terms)]
        K[x] = Kx
        dim = len(Kx).bit_length() - 1
        assert len(Kx) == 1 << dim
        if dim < max(0, m + n - r):
            res["packing_dim_bound"] = False
    seen = {}
    for x, Kx in K.items():
        for y in Kx:
            if y and y in seen:
                res["packing_disjoint"] = False
            seen[y] = x
    dims = {x: len(Kx).bit_length() - 1 for x, Kx in K.items()}
    xs = list(dims)
    for i in range(len(xs)):
        for j in range(i + 1, len(xs)):
            if dims[xs[i]] + dims[xs[j]] > n:
                res["pair_bound"] = False
    res["sum_bound"] = [sum(2 ** d - 1 for d in dims.values()), 2 ** n - 1]
    return res


lemma = []
symmetric = []
for n, steps in ((3, 20000), (4, 60000), (5, 200000)):
    f = F(n)
    algs = walk_algorithms(f, seed=n, steps=steps, keep=4)
    for terms in algs:
        assert is_algorithm(f, terms)
        lemma.append(lemma_checks(f, terms))
    kt = karatsuba_field(f)
    assert is_algorithm(f, kt)
    row = lemma_checks(f, kt)
    row["symmetric"] = True
    codes = [tuple(par(a & x) for a, b, c in kt) for x in range(1, 1 << n)]
    weights = sorted(set(sum(cw) for cw in codes))
    inter = all(any(u[i] and v[i] for i in range(len(kt))) for u in codes for v in codes)
    row["code_intersecting"] = inter
    row["weights"] = weights
    row["weights_within_n_to_r_minus_n_plus_1"] = all(n <= w <= len(kt) - n + 1 for w in weights)
    lemma.append(row)
out["1_4_lemma_and_packing_on_real_algorithms"] = lemma
out["1_4_all_hold"] = all(
    r["idempotent"] == r["x_checked"] and r["rank_P_n"] == r["x_checked"] and r["rank_Q_k"] == r["x_checked"]
    and r["exact_identity"] == r["exact_cases"] and r["defect1_ok"] == r["defect1_cases"]
    and r["packing_disjoint"] and r["packing_dim_bound"] and r["pair_bound"]
    and r["sum_bound"][0] <= r["sum_bound"][1]
    and (not r.get("symmetric") or (r["code_intersecting"] and r["weights_within_n_to_r_minus_n_plus_1"]))
    for r in lemma)


# 2. Half-space overlaps |{x : Tr(cx) = 1, Tr(b/x) = 1}|, which depend only on g = bc.
def overlaps(n):
    f = F(n)
    q = 1 << n
    T = np.array([0] + [f.tr(x) for x in range(1, q)], dtype=np.int64)
    logs = np.array([0] + [f.K.log[x] for x in range(1, q)], dtype=np.int64)
    exp = np.array(f.K.exp[:q - 1], dtype=np.int64)
    xs = np.arange(1, q)
    best, worst = 0, q
    for g in range(1, q):
        gx = exp[(f.K.log[g] - logs[xs]) % (q - 1)]
        N = int(np.sum((T[xs] == 1) & (T[gx] == 1)))
        best, worst = max(best, N), min(worst, N)
    return best, worst


ov = {}
for n, claim in ((3, 3), (4, 6), (12, 1056)):
    hi, lo = overlaps(n)
    ov[f"GF(2^{n})"] = dict(max=hi, min=lo, claimed_max=claim, holds=hi <= claim)
out["2_overlaps"] = ov
E = 34 * 2048 - 4095 * 12
s_min = -(-(34 * (2048 - 1056) - E) // 12)
out["2_counting"] = dict(excess=E, excess_claimed=20492, s_min=s_min, s_claimed=1103,
                         A12_max=4095 - s_min, A12_claimed=2992,
                         holds=E == 20492 and s_min == 1103 and 4095 - s_min == 2992)

# 3. Part 2: GF(8) trace facts, the R(3, m) and R(4, 3) arithmetic, the parity fact.
f8 = F(3)
tr_pows = {k: f8.tr(f8.K.exp[k]) for k in range(7)}
S1 = {k for k, t in tr_pows.items() if t}
inter_max = max(len(S1 & {(g - s) % 7 for s in S1}) for g in range(7))
rng = random.Random(4)
parity_ok = True
for _ in range(300):
    kk = rng.randrange(1, 6)
    gens = [rng.randrange(1, 1 << 12) for _ in range(kk)]
    words = {0}
    for g in gens:
        words |= {w ^ g for w in words}
    odd = sum(par(w) for w in words)
    if odd not in (0, len(words) // 2):
        parity_ok = False
out["3_part2"] = dict(
    trace_of_powers=tr_pows, S1=sorted(S1), S1_claimed=[0, 3, 5, 6],
    max_overlap_GF8=inter_max, R34_count=[7 * 3 * 4, 4 * 21],
    R43_counts=dict(lhs=15 * 12, rhs=8 * 23, m0_case=8 * 22, excess=8 * 23 - 15 * 12,
                    double_count_min=23 * 2, s_min=-(-(46 - 4) // 12)),
    odd_weight_count_is_0_or_half=parity_ok,
    coset_ceilings_at_34=[34 - 27, 34 - 24, 34 - 22],
    holds=sorted(S1) == [0, 3, 5, 6] and inter_max == 3 and parity_ok)

# 5. Answer 2, Part 1: the code lemmas on random small codes.
def code_words(gens):
    words = {0}
    for g in gens:
        words |= {w ^ g for w in words}
    return words


lem = dict(codes=0, intersecting=0, d_ge_k=True, max_wt_le=True, window_implies_intersecting=True)
rng = random.Random(5)
for _ in range(4000):
    nn = rng.randrange(6, 13)
    kk = rng.randrange(2, 5)
    gens = [rng.randrange(1, 1 << nn) for _ in range(kk)]
    W = code_words(gens)
    if len(W) != 1 << kk:
        continue
    lem["codes"] += 1
    nz = [w for w in W if w]
    inter = all(u & v for u in nz for v in nz)
    wts = [bin(w).count("1") for w in nz]
    d = min(wts)
    if inter:
        lem["intersecting"] += 1
        lem["d_ge_k"] &= d >= kk
        lem["max_wt_le"] &= max(wts) <= nn - kk + 1
    if max(wts) <= 2 * d - 1 and not inter:
        lem["window_implies_intersecting"] = False
g11 = sum(-(-11 // 2 ** i) for i in range(11))
out["5_answer2_part1"] = dict(lemmas=lem, griesmer_11_11=g11, B3_bounds=[(34 * (33 - 29)) // 3, (34 * (33 - 31)) // 3],
                              holds=lem["d_ge_k"] and lem["max_wt_le"] and lem["window_implies_intersecting"]
                              and g11 == 29)


# 6 and 7. Krawtchouk polynomials at length 34, exactly.
def kraw(t, w, n=34):
    return sum((-1) ** j * comb(w, j) * comb(n - w, t - j) for j in range(t + 1))


table = {w: [kraw(t, w) for t in range(5)] for w in (0, 12, 16, 20)}
claimed = {0: [1, 34, 561, 5984, 46376], 12: [1, 10, 33, 0, -264], 16: [1, 2, -15, -32, 104], 20: [1, -6, 1, 64, -104]}
# A12 + A16 + A20 = 4095; B1 = 0; B2 free: solve in terms of B2 = 0, 1, 2
sol_ok = True
for B2 in range(3):
    A12, A16, A20 = 694 + 64 * B2, 1679 - 128 * B2, 1722 + 64 * B2
    A = {0: 1, 12: A12, 16: A16, 20: A20}
    B = [Fraction(sum(A[w] * kraw(t, w) for w in A), 4096) for t in range(5)]
    sol_ok &= B[0] == 1 and B[1] == 0 and B[2] == B2 and B[3] == Fraction(61, 4) + 2 * B2 and B[4] < 0
out["6_doubly_even"] = dict(table_matches=table == claimed, solution_and_contradiction=sol_ok)

Abar = {0: 1, 12: 632, 16: 1415, 18: 1412, 22: 636}
Bbar = [Fraction(sum(a * kraw(t, w) for w, a in Abar.items()), 4096) for t in range(35)]
out["7_lp_barrier"] = dict(
    total=sum(Abar.values()), B0=str(Bbar[0]), B1=str(Bbar[1]), B2=str(Bbar[2]), B3=str(Bbar[3]),
    all_nonnegative=all(b >= 0 for b in Bbar), positive_from_3_to_31=all(Bbar[t] > 0 for t in range(3, 32)),
    symmetric=all(Bbar[t] == Bbar[34 - t] for t in range(35)),
    listed_K12=[kraw(t, 12) for t in (0, 1, 2, 3, 4, 5, 6, 8)],
    listed_K16=[kraw(t, 16) for t in (0, 1, 2, 3, 4, 5, 6, 8)],
    holds=sum(Abar.values()) == 4096 and Bbar[0] == 1 and Bbar[1] == 0 and Bbar[2] == 0
    and Bbar[3] == Fraction(23, 16) and all(b >= 0 for b in Bbar))


# 8. Ours: an integral weight distribution with integral dual?
def integral_search(ws, b3_max=None):
    try:
        from scipy.optimize import LinearConstraint, milp, Bounds
    except Exception as e:  # pragma: no cover
        return dict(skipped=str(e))
    nA, nB = len(ws), 35
    # variables: A_w (w in ws), then B_t (t = 0..34)
    rows, lo, hi = [], [], []
    for t in range(35):
        row = [kraw(t, w) for w in ws] + [-4096 if s == t else 0 for s in range(nB)]
        rows.append(row)
        lo.append(-kraw(t, 0))
        hi.append(-kraw(t, 0))
    rows.append([1] * nA + [0] * nB)
    lo.append(4095)
    hi.append(4095)
    A = np.array(rows, dtype=float)
    cons = LinearConstraint(A, lo, hi)
    lb = [0] * (nA + nB)
    ub = [4095] * nA + [np.inf] * nB
    lb[nA + 1] = ub[nA + 1] = 0          # B_1 = 0
    lb[nA + 2] = ub[nA + 2] = 0          # B_2 = 0
    if b3_max is not None:
        ub[nA + 3] = b3_max
    res = milp(c=np.zeros(nA + nB), constraints=cons, integrality=np.ones(nA + nB),
               bounds=Bounds(lb, ub), options=dict(time_limit=120))
    outd = dict(status=int(res.status), message=str(res.message))
    if res.x is not None:
        Aw = {0: 1}
        Aw.update({w: int(round(v)) for w, v in zip(ws, res.x[:nA])})
        Bt = [Fraction(sum(a * kraw(t, w) for w, a in Aw.items()), 4096) for t in range(35)]
        outd["solution"] = {str(w): a for w, a in Aw.items() if a}
        outd["exact_check"] = dict(integral=all(b.denominator == 1 for b in Bt), nonnegative=all(b >= 0 for b in Bt),
                                   B1=str(Bt[1]), B2=str(Bt[2]), B3=str(Bt[3]), total=sum(Aw.values()),
                                   weights_in_window=all(12 <= int(w) <= 23 for w in outd["solution"] if w != "0"))
    return outd


out["8_integral_dual_search"] = {
    "weights 12..23": integral_search(list(range(12, 24))),
    "weights 12..23, B3 <= 45 (Griesmer, self-contained)": integral_search(list(range(12, 24)), 45),
    "weights 12..23, B3 <= 22 (with the survey's m(11, 2) >= 31)": integral_search(list(range(12, 24)), 22),
    "even weights 12..22, B3 <= 22": integral_search(list(range(12, 24, 2)), 22),
}
print(json.dumps(out, indent=1, default=str))
