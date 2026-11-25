"""Thiele interpolation with the dqi decoder's knots, in our own code (written by Claude).

The public dqi decoder's pair query, (N, D) -> (D + x*N, q*N) with
q = kappa_s + kappa_t, reads as one division-free step of Thiele's table of
reciprocal differences (docs/contexts/01-key-equation.md). This checks that
reading on random data, for simple knots:

  K = GF(2^12) (modulus 0x1053), L = K[theta]/(theta^2 + theta + delta),
  delta = 2048; knot k is the quadratic q_k(x) = x^2 + x + kappa_k with
  kappa_k = delta + t_k^2 + t_k, t_k = 2k (the decoder's q_constant), whose
  root alpha_k = theta + t_k lies in L.

Given values r_j in L at the knots, the extraction computes heads P_k
(linear polynomials over K) using only the pair query's update and one
division per knot. The check: the continued fraction
P_0 + q_0/(P_1 + q_1/(... + q_{n-2}/P_{n-1})), assembled by the three-term
recurrence that the decoder's synthesis uses, has numerator A and
denominator B with A(alpha_j) = r_j * B(alpha_j) and B(alpha_j) != 0 at
every knot: it interpolates the data.

    python3 tools/thiele_knots.py [KNOTS] [TRIALS] [SEED]
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gfield import Field  # noqa: E402

K = Field(12, 0x1053)
DELTA = 2048


def lmul(x, y):
    """Product in L; an element is lo | hi << 12, meaning lo + hi*theta."""
    a0, a1, b0, b1 = x & 0xFFF, x >> 12, y & 0xFFF, y >> 12
    p0, p2 = K.mul(a0, b0), K.mul(a1, b1)
    p1 = K.mul(a0, b1) ^ K.mul(a1, b0)
    return (p0 ^ K.mul(DELTA, p2)) | ((p1 ^ p2) << 12)


def kinv(a):
    return K.exp[(4095 - K.log[a]) % 4095]


def linv(x):
    lo, hi = x & 0xFFF, x >> 12
    conj = (lo ^ hi) | (hi << 12)          # theta -> theta + 1
    n = lmul(x, conj)                      # the norm, in K
    assert n >> 12 == 0 and n
    return lmul(conj, kinv(n))


def kappa(k):
    t = 2 * k
    return DELTA ^ K.mul(t, t) ^ t


def alpha(k):
    return (2 * k) | (1 << 12)             # theta + t_k


def head_at(P, j):
    """A linear polynomial P = (lo, hi) over K, evaluated at alpha_j (the decoder's node_view)."""
    lo, hi = P
    return (lo ^ K.mul(hi, 2 * j)) | (hi << 12)


def head_from_value(v, k):
    """The linear polynomial over K whose value at alpha_k is v."""
    lo, hi = v & 0xFFF, v >> 12
    return (lo ^ K.mul(hi, 2 * k), hi)


def extraction(r):
    """Heads P_k from values r_j, with the pair query's update and one division a knot."""
    n = len(r)
    N = [1] * n                            # the value at knot j is D_j / N_j
    D = list(r)
    heads = []
    for k in range(n):
        v = lmul(D[k], linv(N[k]))         # the one division at knot k
        P = head_from_value(v, k)
        heads.append(P)
        for j in range(k + 1, n):
            x = head_at(P, j)
            q = kappa(k) ^ kappa(j)        # q_k(alpha_j), a public constant in K
            N[j], D[j] = D[j] ^ lmul(x, N[j]), lmul(q, N[j])
    return heads


def convergent_at(heads, j):
    """(A, B) at alpha_j, the continued fraction's numerator and denominator.

    The three-term recurrence of Wallis and Euler, A_k = P_k A_{k-1} + q_{k-1} A_{k-2}
    and the same for B, with A_{-1} = 1, B_{-1} = 0, A_0 = P_0, B_0 = 1: the
    decoder's synthesis step (N, D) -> (D, q*N + P*D), evaluated at one point.
    """
    a = alpha(j)
    A_prev, A = 1, head_at(heads[0], j)
    B_prev, B = 0, 1
    for k in range(1, len(heads)):
        qk = lmul(a, a) ^ a ^ kappa(k - 1)          # q_{k-1}(alpha_j)
        P = head_at(heads[k], j)
        A_prev, A = A, lmul(P, A) ^ lmul(qk, A_prev)
        B_prev, B = B, lmul(P, B) ^ lmul(qk, B_prev)
    return A, B


def check(n=12, trials=200, seed=1):
    rng = random.Random(seed)
    held = skipped = 0
    for _ in range(trials):
        r = [rng.randrange(1, 1 << 24) for _ in range(n)]
        try:
            heads = extraction(r)
        except AssertionError:              # a zero pivot: about 2^-24 a knot
            skipped += 1
            continue
        ok = True
        for j in range(n):
            A, B = convergent_at(heads, j)
            ok = ok and B != 0 and A == lmul(r[j], B)
        held += ok
    return held, skipped


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 12
    trials = int(sys.argv[2]) if len(sys.argv) > 2 else 200
    seed = int(sys.argv[3]) if len(sys.argv) > 3 else 1
    held, skipped = check(n, trials, seed)
    print(f"{n} knots, {trials} trials (seed {seed}): interpolation held in {held}, "
          f"zero pivots skipped {skipped}")
