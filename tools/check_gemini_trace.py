"""Our own check of Gemini's theorem on the derivatives of Tr(b/x) (Claude).

Gemini answered (b) of brief 2026-11-25-3 (the answer is kept in
involute-records, not here): for n >= 2 and b != 0 in GF(2^n), some a != 0
makes x -> f(x + a) + f(x) affine, f(x) = Tr(b x^-1), exactly when
n in {2, 3, 4}; for n = 2 and 3 every a works, for n = 4 only a = b. The
proof rests on an exact formula for the univariate coefficients of the
derivative (their Lemma 2). This script checks, with our own arithmetic:

1. the classification, against our computation made before their answer
   (tools/inverse_trace_derivatives.py, n <= 12);
2. Lemma 2: every coefficient of D_a f_1, for every a != 0, n = 3 to 7,
   computed by inversion of the univariate expansion;
3. their explicit derivatives: n = 3, D_a f_b(x) = Tr((b^2 a^4 + b^4 a^2) x
   + b/a) for every a, b, x; n = 4, D_b f_b(x) = Tr(x/b) for every b, x.

    python3 tools/check_gemini_trace.py > result.json
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gfield import Field  # noqa: E402

MODULI = {2: 0x7, 3: 0xB, 4: 0x13, 5: 0x25, 6: 0x43, 7: 0x83, 8: 0x11D,
          9: 0x211, 10: 0x409, 11: 0x805, 12: 0x1053}
out = {}


def f1(K):
    return np.array([K.trace(K.inv(x)) if x else 0 for x in range(K.q)], dtype=np.int64)


# 1. The classification, n = 2 .. 12.
classes = {}
for n, m in MODULI.items():
    K = Field(n, m)
    f = f1(K)
    xs = np.arange(K.q)
    par = np.array([bin(i).count("1") & 1 for i in range(K.q)])
    hits = []
    for a in range(1, K.q):
        g = f[xs ^ a] ^ f
        c = sum(int(g[1 << i] ^ g[0]) << i for i in range(n))
        if (par[xs & c] ^ g[0] == g).all():
            hits.append(a)
    classes[str(n)] = {"affine_derivatives": len(hits), "only_a_equals_1": hits == [1]}
expected = {"2": 3, "3": 7, "4": 1}
out["classification"] = {
    "counts": classes,
    "matches_gemini": all(classes[k]["affine_derivatives"] == expected.get(k, 0) for k in classes)
    and classes["4"]["only_a_equals_1"]}


# 2. Lemma 2: the univariate coefficients of D_a f_1.
def coefficients(K, g):
    """c_k of g(x) = sum c_k x^k on GF(q), for g with values in {0, 1}."""
    q = K.q
    c = [0] * q
    c[0] = int(g[0])
    tot = 0
    for x in range(q):
        if g[x]:
            tot ^= 1
    c[q - 1] = tot                            # sum over all x of g(x): only x^(q-1) survives
    nz = [x for x in range(1, q) if g[x]]
    for k in range(1, q - 1):
        s = 0
        for x in nz:
            s ^= K.exp[((q - 1) - K.log[x] * k % (q - 1)) % (q - 1)]
        c[k] = s
    return c


def lemma2(K, a, k):
    n, q = K.n, K.q
    if k == 0:
        return K.trace(K.inv(a))
    Z = [r for r in range(n) if not (k >> r) & 1]
    if len(Z) <= 1:
        return 0
    s = 0
    for m in Z:
        e = sum(1 << r for r in Z if r != m)
        s ^= K.exp[(K.log[a] * e) % (q - 1)]
    return s


lem = {}
for n in range(3, 8):
    K = Field(n, MODULI[n])
    f = f1(K)
    xs = np.arange(K.q)
    bad = 0
    for a in range(1, K.q):
        g = f[xs ^ a] ^ f
        c = coefficients(K, g)
        bad += sum(c[k] != lemma2(K, a, k) for k in range(K.q))
    lem[str(n)] = {"a_values": K.q - 1, "coefficients_each": K.q, "mismatches": bad}
out["lemma2"] = lem

# 3. The explicit derivatives for n = 3 and n = 4.
K = Field(3, MODULI[3])
bad3 = 0
for b in range(1, 8):
    for a in range(1, 8):
        for x in range(8):
            fb = lambda y: K.trace(K.mul(b, K.inv(y))) if y else 0  # noqa: E731
            lhs = fb(x ^ a) ^ fb(x)
            coef = K.mul(K.mul(b, b), K.mul(K.mul(a, a), K.mul(a, a))) ^ K.mul(K.mul(K.mul(b, b), K.mul(b, b)), K.mul(a, a))
            rhs = K.trace(K.mul(coef, x) ^ K.mul(b, K.inv(a)))
            bad3 += lhs != rhs
K = Field(4, MODULI[4])
bad4 = 0
for b in range(1, 16):
    for x in range(16):
        fb = lambda y: K.trace(K.mul(b, K.inv(y))) if y else 0  # noqa: E731
        bad4 += (fb(x ^ b) ^ fb(x)) != K.trace(K.mul(K.inv(b), x))
out["explicit_derivatives"] = {"n3_cases": 7 * 7 * 8, "n3_mismatches": bad3, "n4_cases": 15 * 16, "n4_mismatches": bad4}
print(json.dumps(out, indent=1))
