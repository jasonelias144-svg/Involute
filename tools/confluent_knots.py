"""Double and triple knots: questions 1 and 2 of docs/contexts/01-key-equation.md (written by Claude).

Knots and fields as in tools/thiele_knots.py. A node of multiplicity m holds
an m-jet of the interpolated function at its knot alpha_j: value v, first
derivative w and, for m = 3, second (Hasse) derivative u. A step with head P
(a linear polynomial over K) and the node quadratic q replaces phi by
q/(phi - P); at alpha_j + e, q is the public jet c + e + e^2 and P is
x + P'e, with x = P(alpha_j) and P' in K.

Double knots, in the decoder's coordinates (question 1). The target holds
(N, D, Z) with v = D/N and w = Z/N^2 + s*v, where s is a running shift. One
step is the pair query's map,
    (N, D, Z) -> (D + xN, cN, c[Z + (s*x + P')N^2]),  then s -> s + 1/c,
so the decoder's h is the shift s. A node's two words cancel in s
(1/c + 1/c = 0), so h is 0 on a node's first word and 1/c on its second.
Without the shift, the update of Z needs the extra product N*(D + xN).

Triple knots, with projective jets (question 2). The target holds two
3-jets A/B; a step is A' = q B (free), B' = A + P B: the products x*B0,
x*B1, x*B2 in L and P'*B0, P'*B1 (P' in K), 13 products in K. The same form
for double knots needs 8 (x*B0, x*B1, P'*B0).

Each check builds the heads, assembles the continued fraction with each
node's quadratic repeated m times, and tests that it matches every node's
jet, as truncated power series at alpha_j.

    python3 tools/confluent_knots.py
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import thiele_knots as T  # noqa: E402

lmul, linv, kappa, head_at, head_from_value = T.lmul, T.linv, T.kappa, T.head_at, T.head_from_value


def jmul(a, b):
    m = len(a)
    out = [0] * m
    for i in range(m):
        for j in range(m - i):
            out[i + j] ^= lmul(a[i], b[j])
    return out


def jinv(b):
    """1/b for a jet with b[0] != 0 (characteristic 2)."""
    m = len(b)
    i0 = linv(b[0])
    r = [i0] + [0] * (m - 1)
    for k in range(1, m):
        acc = 0
        for i in range(1, k + 1):
            acc ^= lmul(b[i], r[k - i])
        r[k] = lmul(acc, i0)
    return r


def node_heads(jet, k):
    """The m heads of a node from its m-jet at alpha_k: m steps phi -> q/(phi - P).

    At alpha_k, q = e + e^2, and phi - P has no constant term, so each step
    is a limit 0/0 and leaves a jet one order shorter.
    """
    heads, jet = [], list(jet)
    while True:
        P = head_from_value(jet[0], k)
        heads.append(P)
        if len(jet) == 1:
            return heads
        d = [jet[0] ^ head_at(P, k), jet[1] ^ P[1]] + jet[2:]
        assert d[0] == 0
        m = len(jet) - 1
        jet = jmul([1, 1][:m] + [0] * max(0, m - 2), jinv(d[1:1 + m]))


def extraction_double(jets, shifted=True):
    """Double knots in the decoder's coordinates; every query is the pair query's map."""
    n = len(jets)
    N, D, Z = [1] * n, [v for v, w in jets], [w for v, w in jets]   # shift 0 at the start
    heads = []
    for k in range(n):
        inv = linv(N[k])
        jet = [lmul(D[k], inv), lmul(Z[k], lmul(inv, inv))]             # the shift is 0 again here
        heads_k = node_heads(jet, k)
        heads += heads_k
        for j in range(k + 1, n):
            c = kappa(k) ^ kappa(j)
            s = 0
            for P in heads_k:
                x = head_at(P, j)
                h = s if shifted else 0
                N2 = lmul(N[j], N[j])
                N[j], D[j], Z[j] = D[j] ^ lmul(x, N[j]), lmul(c, N[j]), lmul(c, Z[j] ^ lmul(lmul(h, x) ^ P[1], N2))
                s ^= T.kinv(c)
            assert s == 0
    return heads


def extraction_projective(jets):
    """Any multiplicity, projective jets A/B; returns the heads and the products in K."""
    n, m = len(jets), len(jets[0])
    A = [list(j) for j in jets]
    B = [[1] + [0] * (m - 1) for _ in range(n)]
    heads, products = [], 0
    for k in range(n):
        heads_k = node_heads(jmul(A[k], jinv(B[k])), k)
        heads += heads_k
        for j in range(k + 1, n):
            c = kappa(k) ^ kappa(j)
            qjet = ([c, 1, 1] + [0] * m)[:m]
            for P in heads_k:
                x, dP = head_at(P, j), P[1]
                PB = [lmul(x, B[j][i]) ^ (lmul(dP, B[j][i - 1]) if i else 0) for i in range(m)]
                products += 3 * m + 2 * (m - 1)
                A[j], B[j] = jmul(qjet, B[j]), [A[j][i] ^ PB[i] for i in range(m)]
    return heads, products


def interpolates(heads, jets):
    """The continued fraction, each node's quadratic repeated m times, matches every jet."""
    m = len(jets[0])
    for j, jet in enumerate(jets):
        a = T.alpha(j)

        def q(i):
            return ([lmul(a, a) ^ a ^ kappa(i // m), 1, 1] + [0] * m)[:m]

        def P(i):
            return ([head_at(heads[i], j), heads[i][1]] + [0] * m)[:m]

        A_prev, A = [1] + [0] * (m - 1), P(0)
        B_prev, B = [0] * m, [1] + [0] * (m - 1)
        for i in range(1, len(heads)):
            A_prev, A = A, [u ^ v for u, v in zip(jmul(P(i), A), jmul(q(i - 1), A_prev))]
            B_prev, B = B, [u ^ v for u, v in zip(jmul(P(i), B), jmul(q(i - 1), B_prev))]
        if B[0] == 0 or A != jmul(list(jet), B):
            return False
    return True


def check(kind, nodes, trials, seed):
    """kind: 'double', 'double-unshifted' (a planted fault), 'projective2' or 'projective3'."""
    rng = random.Random(seed)
    m = 3 if kind == "projective3" else 2
    held = skipped = products = 0
    for _ in range(trials):
        jets = [[rng.randrange(1, 1 << 24) for _ in range(m)] for _ in range(nodes)]
        try:
            if kind.startswith("double"):
                heads = extraction_double(jets, shifted=(kind == "double"))
            else:
                heads, products = extraction_projective(jets)
        except AssertionError:          # a zero pivot
            skipped += 1
            continue
        held += interpolates(heads, jets)
    return held, skipped, products


if __name__ == "__main__":
    for kind, nodes, trials, seed in (("double", 8, 100, 1), ("double", 17, 30, 2),
                                      ("double-unshifted", 8, 100, 1),
                                      ("projective2", 8, 50, 3), ("projective3", 6, 60, 1),
                                      ("projective3", 11, 10, 2)):
        held, skipped, products = check(kind, nodes, trials, seed)
        extra = f", {products} products in K a run" if products else ""
        print(f"{kind}, {nodes} nodes, seed {seed}: {held} of {trials} interpolate, "
              f"{skipped} zero pivots{extra}")
