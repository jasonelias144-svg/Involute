"""Our own check of Gemini's theorem 17 <= R(4, 2) <= 18 (Claude).

Gemini answered (a) of brief 2026-11-25-7, in two parts (kept in
involute-records, not here). R(d, m) is the F_2-bilinear rank of
(a, y) -> a * y, a in GF(2^d), y in GF(2^d)^m. Their argument:

  Lemma 1. If a has weight exactly dm in the code phi(GF(2^d)), the dm
  terms active at a satisfy U_a V_a = M_a, so V_a M_{a^-1} U_a = I and
  every active term i has eta_i(a^-1) = 1, where eta_i(x) = v_i^T (x u_i)
  is a linear form. One term is active at every a of weight dm in its
  half-space H_lambda, so those a have inverses in one affine half-space.
  Lemma 2. In GF(16), a half-space H_lambda and an inverted half-space
  {a : eta(a^-1) = 1} share at most 6 elements.

This script checks:
1. Lemma 1 on real algorithms: m copies of a Karatsuba-type product, for
   (d, m) = (2, 1), (3, 1), (2, 2) and (3, 2), on every a of weight dm and
   active term (m = 1 is one product, as in mu_2(d));
2. Lemma 2 exhaustively: all 15 x 15 pairs of forms in GF(16) (modulus
   x^4 + x + 1); the maximum 6, where it is reached, the two missing
   elements, and the table by Frobenius orbit;
3. lengths 15 and 16 without their case analysis: every multiplicity
   vector on the 15 nonzero forms (values 0, 1, 2; their counting bound
   m_lambda <= 2 and m_0 = 0 were read) with every weight >= 8, tested
   against the condition Lemma 1 imposes: for each form in use, the
   weight-8 elements of its half-space have inverses inside one
   half-space {x : Tr(b x) = 1}. No vector may pass;
4. their barrier at length 17: the shape with multiplicity 2 on two forms
   and 1 on the other thirteen passes that condition, for every pair;
5. for the next step, the same overlap in GF(64) (modulus x^6 + x + 1):
   a half-space {Tr(c a) = 1} against an inverted one {Tr(b / a) = 1}.

    python3 tools/check_gemini_gf16.py > result.json
"""
import itertools
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gfield import Field  # noqa: E402

out = {}


# 1. Lemma 1 on real algorithms (bit-mask fields, as in flip_shared_factor.py).
def small_field(d):
    mod = {2: 0b111, 3: 0b1011}[d]

    def mul(x, y):
        r = 0
        for i in range(d):
            if y >> i & 1:
                r ^= x << i
        for i in range(2 * d - 2, d - 1, -1):
            if r >> i & 1:
                r ^= mod << (i - d)
        return r
    return mul


def karatsuba_terms(d, mul):
    lists = {}
    for i in range(d):
        lists.setdefault(2 * i, []).append((i,))
        for j in range(i + 1, d):
            lists.setdefault(i + j, []).extend([(i, j), (i,), (j,)])
    w = {}
    for k, lst in lists.items():
        xk = 1
        for _ in range(k):
            xk = mul(xk, 2)
        for S in lst:
            w[S] = w.get(S, 0) ^ xk
    return [(sum(1 << i for i in S), sum(1 << i for i in S), w[S]) for S in w if w[S]]


def par(x):
    return bin(x).count("1") & 1


lemma1 = {}
for d, m in ((2, 1), (3, 1), (2, 2), (3, 2)):
    mul = small_field(d)
    q = 1 << d
    inv = {a: next(b for b in range(1, q) if mul(a, b) == 1) for a in range(1, q)}
    terms = [(a, b << (d * c), w << (d * c)) for c in range(m) for a, b, w in karatsuba_terms(d, mul)]

    def act(x, y):
        """x * y for x in GF(2^d) and y in GF(2^d)^m as a bit mask."""
        return sum(mul(x, (y >> (d * c)) & (q - 1)) << (d * c) for c in range(m))

    # the algorithm is right
    assert all(act(a, y) == np.bitwise_xor.reduce([w for p, s, w in terms if par(p & a) and par(s & y)] + [0])
               for a in range(q) for y in range(1 << (d * m)))
    checked = held = 0
    for a in range(1, q):
        active = [t for t in terms if par(t[0] & a)]
        if len(active) != d * m:
            continue
        for p, s, w in active:
            # eta(a^-1) = v^T (a^-1 u), with u = w (output vector) and v = s (form on y)
            checked += 1
            held += par(s & act(inv[a], w))
    lemma1[f"d={d},m={m}"] = {"terms": len(terms), "checked": checked, "held": held}
out["lemma1_on_real_algorithms"] = lemma1

# 2. Lemma 2 in GF(16).
K = Field(4, 0x13)
al = 2
tr = [K.trace(x) for x in range(16)]
inv16 = [0] + [K.inv(x) for x in range(1, 16)]
N = np.zeros((16, 16), dtype=int)
for c in range(1, 16):
    for b in range(1, 16):
        N[c, b] = sum(1 for a in range(1, 16) if tr[K.mul(c, a)] and tr[K.mul(b, inv16[a])])
peak = int(N[1:, 1:].max())
where = sorted({K.log[K.mul(c, b)] for c in range(1, 16) for b in range(1, 16) if N[c, b] == peak})
missing_ok = all(
    K.log[K.mul(c, a1 ^ a2)] in (5, 10)
    for c in range(1, 16) for b in range(1, 16) if N[c, b] == peak
    for a1, a2 in [[a for a in range(1, 16) if tr[K.mul(c, a)] and not tr[K.mul(b, inv16[a])]]])
by_g = {}
for g in range(15):
    vals = {int(N[c, b]) for c in range(1, 16) for b in range(1, 16) if K.log[K.mul(c, b)] == g}
    assert len(vals) == 1
    by_g[g] = vals.pop()
out["lemma2"] = {"max_overlap": peak, "reached_when_log(c*b)_in": where,
                 "missing_pair_sum_in_{a^5,a^10}": missing_ok,
                 "N_by_g": by_g, "sum_over_g": sum(by_g.values()),
                 "gemini_table_matches": [by_g[g] for g in (0, 1, 3, 5, 7)] == [4, 4, 5, 6, 3]}


# 3. Lengths 15 and 16: every shape against Lemma 1's condition.
forms = list(range(1, 16))                       # lambda_c(a) = Tr(c a)
inc = np.array([[tr[K.mul(c, a)] for a in range(1, 16)] for c in forms])   # 15 x 15


def passes(mvec):
    wt = mvec @ inc
    W = [a for a in range(1, 16) if wt[a - 1] == 8]
    for ci, c in enumerate(forms):
        if mvec[ci] == 0:
            continue
        S = [a for a in W if tr[K.mul(c, a)]]
        if S and not any(all(tr[K.mul(b, inv16[a])] for a in S) for b in range(1, 16)):
            return False
    return True


shapes = {}
for r in (15, 16):
    grid = np.array(list(itertools.product((0, 1, 2), repeat=15)), dtype=np.int16)
    grid = grid[grid.sum(1) == r]
    ok = grid[((grid @ inc) >= 8).all(1)]
    survivors = [v for v in ok if passes(v)]
    shapes[str(r)] = {"vectors_with_sum_r": int(len(grid)), "all_weights_ge_8": int(len(ok)),
                      "pass_lemma1_condition": len(survivors)}
    del grid
out["shapes"] = shapes

# 4. The barrier shape at length 17.
barrier_all_pass, weights = True, set()
for i, j in itertools.combinations(range(15), 2):
    mvec = np.ones(15, dtype=np.int16)
    mvec[i] = mvec[j] = 2
    wt = mvec @ inc
    weights.add(tuple(np.bincount(wt, minlength=11)[8:11].tolist()))
    barrier_all_pass &= bool((wt >= 8).all()) and passes(mvec)
out["barrier_17"] = {"pairs": 105, "all_pass_lemma1_condition": barrier_all_pass,
                     "weight_counts_A8_A9_A10": sorted(weights)}

# 5. The overlap in GF(64), for the next brief. With x = c a and g = c b it
# depends only on g: |{x != 0 : Tr(x) = 1, Tr(g / x) = 1}|.
K6 = Field(6, 0x43)
tr6 = [K6.trace(x) for x in range(64)]
H6 = [x for x in range(1, 64) if tr6[x]]
ov = [sum(1 for x in H6 if tr6[K6.mul(K6.exp[g], K6.inv(x))]) for g in range(63)]
out["gf64_overlap"] = {"half_space": len(H6), "values": sorted(set(ov)), "max": max(ov),
                       "log_g_at_max": [g for g in range(63) if ov[g] == max(ov)],
                       "sum_over_g": sum(ov)}
print(json.dumps(out, indent=1, sort_keys=True))
