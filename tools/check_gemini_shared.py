"""Our own check of Gemini's theorem R(3, 2) = 12 (Claude).

Gemini answered (a) of brief 2026-11-25-6 (the answer is kept in
involute-records, not here): no F_2-bilinear algorithm of length 11
computes (a, y) -> a * y for a in GF(8) and y in GF(8)^2. Their proof
first forces the shape of the code phi(GF(8)), then reaches a contradiction
by hand. This script replaces the hand step by an exhaustive search.

1. The shape. With multiplicities m_l of the 8 linear forms l on GF(8)
   (l = 0 included) summing to 11 and every a != 0 of weight >= 6 (the
   rank of multiplication by a on GF(8)^2), every solution has m_0 = 0,
   multiplicity 1 on the three nonzero forms vanishing at one a_0 != 0,
   and multiplicity 2 on the other four. All 31,824 vectors are tried.
2. The search. Multiplying a by a_0^-1 (and the outputs back) moves a_0
   to 1, so take a_0 = 1 and the basis 1, al, al^2 (al^3 = al + 1). Group
   the terms by their form: C_l is the sum of the terms whose form is l,
   so rank C_l <= m_l, and sum_l l(a) C_l = M_a for every a, M_a being
   multiplication by a on GF(8)^2 as a 6 x 6 binary matrix. With
   A_0..A_3 the four rank-<=2 sums and B_1..B_3 the three rank-<=1 ones,
   the equations at a = 1, al, al^2 leave X = A_3 and the B's free:
     A_1 = M_al + X + B_1 + B_3,  A_2 = M_al2 + X + B_2 + B_3,
     A_0 = M_c + X + B_1 + B_2    (c = 1 + al + al^2),
   and an algorithm of length 11 exists iff some X of rank <= 2 and B's
   of rank <= 1 make A_0, A_1, A_2 of rank <= 2. Every X is tried
   (2,546,776 matrices of rank <= 2); the B's are then searched among
   all 3,970 matrices of rank <= 1.
3. The search is tested on planted instances: targets built from random
   X, B's and A's of the right ranks; it must find a solution there.
4. The code bound for R(6, 2): the Griesmer number g(6, 12) = 25 and the
   residual [13, 5, >= 6] code, whose non-existence we checked
   exhaustively for packet 045.

    python3 tools/check_gemini_shared.py > result.json
"""
import itertools
import json
import random
from math import ceil

import numpy as np

out = {}


# GF(8) with al^3 = al + 1; elements as 3-bit ints, bit i = coefficient of al^i.
def f8mul(x, y):
    r = 0
    for i in range(3):
        if y >> i & 1:
            r ^= x << i
    for i in (4, 3):
        if r >> i & 1:
            r ^= 0b1011 << (i - 3)
    return r


def mult_matrix(a):
    """Multiplication by a on GF(8)^2 = F_2^6, as 6 row bitmasks (row r, bit c)."""
    cols = []
    for c in range(6):
        y = [0, 0]
        y[c // 3] = 1 << (c % 3)
        cols.append(f8mul(a, y[0]) | (f8mul(a, y[1]) << 3))
    return np.array([sum(((cols[c] >> r) & 1) << c for c in range(6)) for r in range(6)], dtype=np.uint8)


def ranks(R):
    """GF(2) ranks of a stack of 6 x 6 matrices, shape (N, 6) of row bitmasks."""
    R = np.array(R, dtype=np.uint8).copy()
    N = len(R)
    idx = np.arange(N)
    used = np.zeros((N, 6), dtype=bool)
    rank = np.zeros(N, dtype=np.int64)
    for c in range(6):
        bit = ((R >> c) & 1).astype(bool)
        cand = bit & ~used
        has = cand.any(1)
        piv = cand.argmax(1)
        prow = R[idx, piv]
        mask = bit & has[:, None]
        mask[idx, piv] = False
        R = np.where(mask, R ^ prow[:, None], R)
        used[idx[has], piv[has]] = True
        rank += has
    return rank


# 1. The shape of the code.
forms = list(range(8))                      # l <-> bit mask, l(a) = parity(l & a)
par = lambda x: bin(x).count("1") & 1       # noqa: E731
shapes, good = 0, []
for m in itertools.product(range(12), repeat=8):
    if sum(m) != 11:
        continue
    shapes += 1
    if all(sum(m[l] for l in forms if par(l & a)) >= 6 for a in range(1, 8)):
        good.append(m)
forced = True
for m in good:
    ones = {l for l in forms if m[l] == 1}
    twos = {l for l in forms if m[l] == 2}
    lines = [{l for l in range(1, 8) if not par(l & a)} for a in range(1, 8)]
    forced &= m[0] == 0 and len(twos) == 4 and ones in lines and twos == set(range(1, 8)) - ones
out["shape"] = {"multiplicity_vectors_tried": shapes, "valid": len(good),
                "all_have_gemini_shape": forced}


# 2. All matrices of rank <= 1 and <= 2.
def rank_le1():
    mats = [np.zeros(6, dtype=np.uint8)]
    for p in range(1, 64):
        for q in range(1, 64):
            mats.append(np.array([q if p >> r & 1 else 0 for r in range(6)], dtype=np.uint8))
    return np.array(mats)


def rank_le2():
    """Every matrix of rank exactly 2, as u1 w1^T + u2 w2^T over a basis of each
    2-dimensional column space; plus those of rank <= 1."""
    subspaces = set()
    for u1 in range(1, 64):
        for u2 in range(u1 + 1, 64):
            subspaces.add(frozenset({u1, u2, u1 ^ u2}))
    W = np.array([(w1, w2) for w1 in range(1, 64) for w2 in range(1, 64) if w2 != w1], dtype=np.uint8)
    out_ = []
    for S in subspaces:
        u1, u2 = sorted(S)[:2]
        rows = np.zeros((len(W), 6), dtype=np.uint8)
        for r in range(6):
            rows[:, r] = np.where(u1 >> r & 1, W[:, 0], 0) ^ np.where(u2 >> r & 1, W[:, 1], 0)
        out_.append(rows)
    return np.concatenate(out_ + [rank_le1()])


R1 = rank_le1()
R2 = rank_le2()


def search(T1, T2, T0, Xs=R2):
    """All (X, B1, B2, B3) with rank X <= 2, rank B <= 1 and
    rank(T1+X+B1+B3), rank(T2+X+B2+B3), rank(T0+X+B1+B2) all <= 2."""
    keep = (ranks(Xs ^ T1) <= 4) & (ranks(Xs ^ T2) <= 4) & (ranks(Xs ^ T0) <= 4)
    found = []
    for X in Xs[keep]:
        b3ok = (ranks(R1 ^ (T1 ^ X)) <= 3) & (ranks(R1 ^ (T2 ^ X)) <= 3)
        for B3 in R1[b3ok]:
            B1s = R1[ranks(R1 ^ (T1 ^ X ^ B3)) <= 2]
            B2s = R1[ranks(R1 ^ (T2 ^ X ^ B3)) <= 2]
            for B1 in B1s:
                hit = ranks(B2s ^ (T0 ^ X ^ B1)) <= 2
                for B2 in B2s[hit]:
                    found.append((X, B1, B2, B3))
                    if len(found) >= 5:
                        return found, int(keep.sum())
    return found, int(keep.sum())


al, al2 = 0b010, 0b100
M1, Mal, Mal2 = mult_matrix(1), mult_matrix(al), mult_matrix(al2)
Mc = mult_matrix(1 ^ al ^ al2)
assert (Mc == (M1 ^ Mal ^ Mal2)).all()
assert ranks(np.array([mult_matrix(a) for a in range(1, 8)])).tolist() == [6] * 7
assert len(R1) == 1 + 63 * 63 and len(np.unique(R1, axis=0)) == len(R1)
assert len(R2) == len(np.unique(R2, axis=0))
assert (ranks(R2) <= 2).all()
found, survivors = search(Mal, Mal2, Mc)
out["search"] = {"matrices_rank_le1": len(R1), "matrices_rank_le2": len(R2),
                 "X_passing_the_rank_filter": survivors,
                 "length_11_algorithms_found": len(found)}

# 3. Planted instances: the search must find a solution.
rng = random.Random(2026)
planted = []
for trial in range(3):
    X = R2[rng.randrange(len(R2))]
    B1, B2, B3 = (R1[rng.randrange(1, len(R1))] for _ in range(3))
    A0, A1, A2 = (R2[rng.randrange(len(R2))] for _ in range(3))
    T1, T2, T0 = A1 ^ X ^ B1 ^ B3, A2 ^ X ^ B2 ^ B3, A0 ^ X ^ B1 ^ B2
    sub = np.concatenate([R2[rng.sample(range(len(R2)), 20000)], X[None, :]])
    f, _ = search(T1, T2, T0, Xs=sub)
    planted.append(len(f) > 0)
out["planted_instances_found"] = planted


# 4. The code bound for R(6, 2).
def griesmer(k, d):
    return sum(ceil(d / 2 ** i) for i in range(k))


out["R62_code_bound"] = {"griesmer_g(6,12)": griesmer(6, 12),
                         "residual_of_[25,6,12]": [25 - 12, 5, 12 - 12 // 2],
                         "no_[13,5,6]_code": "packet045-check.json (exhaustive)",
                         "griesmer_g(5,12)": griesmer(5, 12)}
print(json.dumps(out, indent=1, sort_keys=True))
