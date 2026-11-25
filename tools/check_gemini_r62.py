"""Our own check of Gemini's theorem 27 <= R(6, 2) <= 30 (Claude).

Gemini answered (a) of brief 2026-11-25-8 (the answer is kept in
involute-records, not here). Their proof:
  Part 1. Every binary [26, 6, >= 12] code has no zero coordinate and all
  its nonzero weights in {12, 16, 20, 24}; so s, the number of codewords of
  weight above 12, is at most 19 (18 by a second count).
  Part 2. In GF(64) a half-space and an inverted half-space share 13 to 20
  elements (Weil's bound on Kloosterman sums).
  Part 3. A length-26 algorithm gives such a code; by their earlier Lemma 1
  each coordinate's weight-12 elements lie in an inverted half-space, so
  each half-space holds at least 12 elements of weight above 12, and double
  counting gives s >= 20: a contradiction.
  Part 4. At length 27 the counting stops: the code with columns
  (F2^2 \\ 0)^3 has weights 12, 14, 18 and every overlap 12.

This script checks:
1. the small codes Part 1 rules out: Griesmer numbers; no [9, 5, >= 4]
   (every 9-subset of F2^4 \\ 0 has three summing to 0, all 5,005 tried;
   8-subsets without are found, as a control);
   no [8, 5, >= 3] or [7, 5, >= 3] (too few distinct columns); [13, 5, >= 6]
   from our exhaustive search for packet 045; their counts in that proof;
2. the Kloosterman identity 4N = 2^d + 1 + S(g) and Weil's bound, for every
   g in GF(16), GF(64) and GF(256), and N in 13..20 at d = 6;
3. Part 1 and Part 3 on real codes: a random search for [26, 6, >= 12] codes
   (they exist); on every code found, the weights, s <= 18, the identity
   sum (wt - 12)^2 = 336 + 32 n2, and a coordinate whose weight-12 elements
   number at least 21 in its half-space, more than any inverted half-space
   can hold. The same search at length 25 finds nothing above distance 11;
4. Part 4's code: its weight distribution and all 27 overlaps;
5. the double-counting arithmetic at lengths 26 and 27;
6. data for the next step (sampling, not proof): Lemma 1's condition at
   length 27. A code's coordinates are functionals on F2^6; which elements
   are inverses depends on how F2^6 is identified with GF(64). For Part 4's
   code under random identifications, and for other [27, 6, >= 12] codes
   found by search, how many of the 27 coordinates have their weight-12
   elements inside one inverted half-space (an algorithm needs all 27).

    python3 tools/check_gemini_r62.py > result.json
"""
import itertools
import json
import os
import random
import sys
from math import ceil, isqrt

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gfield import Field  # noqa: E402

out = {}


def griesmer(k, d):
    return sum(ceil(d / 2 ** i) for i in range(k))


# 1. Small codes.
def caps(size):
    """Subsets of F2^4 \\ 0 of the given size with no three elements summing to 0."""
    n = 0
    for S in itertools.combinations(range(1, 16), size):
        s = set(S)
        if not any((x ^ y) in s for x, y in itertools.combinations(S, 2)):
            n += 1
    return n


out["1_small_codes"] = {
    "griesmer": {"g(5,6)": griesmer(5, 6), "g(4,6)": griesmer(4, 6), "g(6,13)": griesmer(6, 13),
                 "g(5,5)": griesmer(5, 5), "g(6,12)": griesmer(6, 12)},
    "9-subsets_of_F2^4_without_a_zero_3-sum": caps(9),
    "8-subsets_without (control: these exist)": caps(8),
    "distinct_nonzero_columns_F2^3_F2^2": [7, 3],
    "[13,5,6]": "none: evidence/audits/packet045-check.json (exhaustive)",
    "their_[13,5,6]_counts": {"A6,A8": [20, 11], "6*20+8*11": 6 * 20 + 8 * 11, "16*13": 16 * 13,
                              "8*C(13,2)": 8 * 78, "20*C(6,2)+11*C(8,2)": 20 * 15 + 11 * 28},
}

# 2. Kloosterman.
klo = {}
for d, mod in ((4, 0x13), (6, 0x43), (8, 0x11D)):
    K = Field(d, mod)
    q = K.q
    tr = [K.trace(x) for x in range(q)]
    ok, Ns, Smax = True, set(), 0
    for g in range(1, q):
        S = sum((-1) ** (tr[x] ^ tr[K.mul(g, K.inv(x))]) for x in range(1, q))
        N = sum(1 for x in range(1, q) if tr[x] and tr[K.mul(g, K.inv(x))])
        ok &= 4 * N == q + 1 + S
        Ns.add(N)
        Smax = max(Smax, abs(S))
    klo[f"GF({q})"] = {"identity_4N=q+1+S": ok, "max|S|": Smax, "weil_2sqrtq": 2 * isqrt(q),
                       "N_range": [min(Ns), max(Ns)]}
out["2_kloosterman"] = klo

# 3. Real [26, 6, >= 12] codes, by random search.
P = np.array([[bin(a & c).count("1") & 1 for c in range(64)] for a in range(64)], dtype=np.int16)[1:]  # 63 x 64


def weights(cols):
    return P[:, cols].sum(1)


def search(r, rng, tries, steps):
    """Hill climbing on (min weight, -count at min); returns codes reaching d >= 12."""
    found, best_d = [], 0
    for _ in range(tries):
        cols = [rng.randrange(1, 64) for _ in range(r)]
        w = weights(cols)
        score = (int(w.min()), -int((w == w.min()).sum()))
        for _ in range(steps):
            i, c = rng.randrange(r), rng.randrange(1, 64)
            old = cols[i]
            cols[i] = c
            w2 = weights(cols)
            s2 = (int(w2.min()), -int((w2 == w2.min()).sum()))
            if s2 >= score:
                score = s2
            else:
                cols[i] = old
            if score[0] >= 12:
                break
        best_d = max(best_d, score[0])
        if score[0] >= 12:
            found.append(sorted(cols))
    return found, best_d


rng = random.Random(62)
codes, _ = search(26, rng, 300, 4000)
codes = [list(c) for c in {tuple(c) for c in codes}]
K6 = Field(6, 0x43)
tr6 = [K6.trace(x) for x in range(64)]
inv6 = [0] + [K6.inv(x) for x in range(1, 64)]
inv_half = [frozenset(a for a in range(1, 64) if tr6[K6.mul(b, inv6[a])]) for b in range(1, 64)]
part1 = {"codes_found": len(codes), "weights_seen": set(), "s_max": 0, "identity_ok": True,
         "has_coordinate_with_>=21": True, "lemma1_condition_fails_somewhere": True}
for cols in codes:
    w = weights(cols)
    assert w.min() >= 12
    part1["weights_seen"] |= set(int(x) for x in w)
    s = int((w > 12).sum())
    part1["s_max"] = max(part1["s_max"], s)
    n2 = sum(1 for i, j in itertools.combinations(range(26), 2) if cols[i] == cols[j])
    part1["identity_ok"] &= int(((w - 12) ** 2).sum()) == 336 + 32 * n2
    W12 = {a for a in range(1, 64) if w[a - 1] == 12}
    overlaps = [len({a for a in W12 if P[a - 1, c]}) for c in cols]
    part1["has_coordinate_with_>=21"] &= max(overlaps) >= 21
    # in GF(64) with the standard basis: some coordinate's weight-12 elements fit no inverted half-space
    part1["lemma1_condition_fails_somewhere"] &= any(
        not any({a for a in W12 if P[a - 1, c]} <= ih for ih in inv_half) for c in cols)
part1["weights_seen"] = sorted(part1["weights_seen"])
_, best25 = search(25, random.Random(25), 300, 4000)
part1["length_25_best_distance_found"] = best25
out["3_real_[26,6,12]_codes"] = part1

# 4. Part 4's code: columns (x, y, z) with x, y, z nonzero in F2^2.
Lam = [x | y << 2 | z << 4 for x in (1, 2, 3) for y in (1, 2, 3) for z in (1, 2, 3)]
w = weights(Lam)
dist = {int(k): int(v) for k, v in zip(*np.unique(w, return_counts=True))}
W12 = {a for a in range(1, 64) if w[a - 1] == 12}
ov = sorted({len({a for a in W12 if P[a - 1, c]}) for c in Lam})
out["4_length_27_code"] = {"weight_distribution": dist, "s": int((w > 12).sum()), "overlaps_W12_H": ov}

# 5. Arithmetic.
out["5_counting"] = {"excess_26": 26 * 32 - 63 * 12, "s<=": (26 * 32 - 63 * 12) // 4,
                     "26*12": 26 * 12, "s>=": -(-(26 * 12 - 76) // 12),
                     "excess_27": 27 * 32 - 63 * 12, "s>=_at_27": -(-(27 * 12 - 108) // 12),
                     "overlap_bound": [ceil((64 + 1 - 16) / 4), (64 + 1 + 16) // 4]}

# 6. Lemma 1's condition at length 27, sampled.
IH = [sum(1 << a for a in range(1, 64) if tr6[K6.mul(b, inv6[a])]) for b in range(1, 64)]


def passing(cols):
    w = weights(cols)
    W12 = [a for a in range(1, 64) if w[a - 1] == 12]
    n = 0
    for c in cols:
        S = sum(1 << a for a in W12 if P[a - 1, c])
        n += any(S & m == S for m in IH)
    return n


def rand_gl(rng):
    while True:
        rows = [rng.randrange(1, 64) for _ in range(6)]
        basis = []
        for v in rows:
            for b in basis:
                v = min(v, v ^ b)
            if v:
                basis.append(v)
        if len(basis) == 6:
            return rows


def compose(c, rows):
    """The functional a -> c(A a), A having the given rows."""
    m = 0
    for i in range(6):
        if c >> i & 1:
            m ^= rows[i]
    return m


rng6 = random.Random(27)
hist_lam = {}
for _ in range(20000):
    rows = rand_gl(rng6)
    n = passing([compose(c, rows) for c in Lam])
    hist_lam[n] = hist_lam.get(n, 0) + 1
codes27, _ = search(27, random.Random(7), 200, 4000)
codes27 = [list(c) for c in {tuple(c) for c in codes27}]
hist27 = {}
for cols in codes27:
    for _ in range(50):
        rows = rand_gl(rng6)
        n = passing([compose(c, rows) for c in cols])
        hist27[n] = hist27.get(n, 0) + 1
out["6_lemma1_at_27_sampled"] = {
    "part4_code_standard_basis": passing(Lam),
    "part4_code_20000_identifications": dict(sorted(hist_lam.items())),
    "other_codes_found": len(codes27), "identifications_each": 50,
    "other_codes_passing_histogram": dict(sorted(hist27.items())),
    "max_passing_seen": max(list(hist_lam) + list(hist27)), "needed": 27}
print(json.dumps(out, indent=1, sort_keys=True, default=str))
