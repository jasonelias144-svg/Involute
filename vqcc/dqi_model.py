"""A bit-exact classical model of the `dqi` task, as the test oracle for our
decoder circuits. Written by Claude for Involute.

The verifier's contract (`verify_submission_dqi.py`): over GF(2^b) with
primitive element alpha, an error word e (at most l = n // 2 nonzero values
among m positions) gives n syndromes

    S_i = sum_j e_j alpha^((i + 1) j),     i = 0 .. n - 1,

and the circuit must multiply the phase by (-1)^(sum_j popcount(e_j & M_j))
for classical masks M_j, restoring the syndromes. Shots draw the weight k
with probability w_k^2 (the DQI matrix's principal eigenvector), then k
distinct positions, nonzero values and masks uniformly.

Here: the field (log and antilog tables for a given modulus), the shot
distribution, the syndromes as the verifier computes them, a classical
decoder (Berlekamp-Massey for the error locator, Chien search for its
roots, Forney's formula for the values) and the phase. The field's modulus
must be kickmix's own for the model to be bit-exact; MODULUS records the one
read from kickmix (see its comment).
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

M_DEFAULT, N_DEFAULT, DEGREE_DEFAULT = 4095, 70, 12

# GF(2^12) modulus, x^12 + x^6 + x^4 + x + 1. A stand-in, primitive, until
# kickmix's own is read from a Kaggle run; then this line records it.
MODULUS = 0b1_0000_0101_0011


class GF:
    """GF(2^b) with the given modulus (bit i = coefficient of x^i), alpha = x."""

    def __init__(self, degree: int = DEGREE_DEFAULT, modulus: int = MODULUS, primitive: int = 2):
        self.degree, self.modulus, self.q = degree, modulus, 1 << degree
        self.order = self.q - 1
        antilog = np.zeros(self.order, dtype=np.int64)
        x = 1
        for k in range(self.order):
            antilog[k] = x
            x = self._mul_slow(x, primitive)
        if len(set(antilog.tolist())) != self.order:
            raise ValueError(f"{primitive} is not primitive modulo {modulus:#x}")
        self.antilog = antilog
        self.log = np.zeros(self.q, dtype=np.int64)
        self.log[antilog] = np.arange(self.order)
        self.primitive = primitive

    def _mul_slow(self, a: int, b: int) -> int:
        r = 0
        while b:
            if b & 1:
                r ^= a
            b >>= 1
            a <<= 1
            if a >> self.degree:
                a ^= self.modulus
        return r

    def mul(self, a: int, b: int) -> int:
        if a == 0 or b == 0:
            return 0
        return int(self.antilog[(self.log[a] + self.log[b]) % self.order])

    def inv(self, a: int) -> int:
        if a == 0:
            raise ZeroDivisionError("0 has no inverse")
        return int(self.antilog[(-self.log[a]) % self.order])

    def pow(self, a: int, e: int) -> int:
        if a == 0:
            return 0 if e else 1
        return int(self.antilog[(self.log[a] * e) % self.order])


def weight_probs(m: int = M_DEFAULT, max_errors: int = N_DEFAULT // 2, degree: int = DEGREE_DEFAULT,
                 r: int | None = None) -> np.ndarray:
    """P(weight = k), k = 0 .. max_errors: the square of the principal unit
    eigenvector of the DQI tridiagonal matrix, as the verifier computes it."""
    q = 1 << degree
    r = max(1, (q - math.isqrt(q)) // 2) if r is None else r
    k = np.arange(max_errors + 1, dtype=np.float64)
    off = np.sqrt(k[1:] * (m - k[1:] + 1))
    d = (q - 2 * r) / math.sqrt(r * (q - r))
    _, vecs = np.linalg.eigh(np.diag(k * d) + np.diag(off, 1) + np.diag(off, -1))
    w = np.abs(vecs[:, -1])
    return (w / np.linalg.norm(w)) ** 2


@dataclass
class Shot:
    errors: dict[int, int]       # position -> nonzero value
    masks: np.ndarray            # M_0 .. M_{m-1}
    syndromes: np.ndarray        # S_0 .. S_{n-1}
    phase: bool                  # True: the phase is -1


def syndromes(gf: GF, errors: dict[int, int], n: int = N_DEFAULT) -> np.ndarray:
    """S_i = sum_j e_j alpha^((i + 1) j), as the verifier computes them."""
    s = np.zeros(n, dtype=np.int64)
    for pos, val in errors.items():
        for i in range(n):
            s[i] ^= gf.antilog[(gf.log[val] + (i + 1) * pos) % gf.order]
    return s


def phase(errors: dict[int, int], masks: np.ndarray) -> bool:
    return sum(int(v & int(masks[p])).bit_count() for p, v in errors.items()) % 2 == 1


def sample_shot(gf: GF, rng: np.random.Generator, m: int = M_DEFAULT, n: int = N_DEFAULT,
                weight: int | None = None, probs: np.ndarray | None = None) -> Shot:
    """A shot drawn as the verifier draws one (or of a given weight)."""
    if weight is None:
        probs = weight_probs(m, n // 2, gf.degree) if probs is None else probs
        weight = int(rng.choice(len(probs), p=probs))
    pos = rng.choice(m, size=weight, replace=False)
    vals = rng.integers(1, gf.order, size=weight, endpoint=True)
    errors = {int(p): int(v) for p, v in zip(pos, vals)}
    masks = rng.integers(0, gf.order, size=m, endpoint=True)
    return Shot(errors, masks, syndromes(gf, errors, n), phase(errors, masks))


def berlekamp_massey(gf: GF, s: np.ndarray) -> list[int]:
    """The error locator sigma(x) = prod_j (1 - X_j x), lowest degree first,
    from the syndromes (S_i = sum e_j X_j^(i+1), X_j = alpha^j)."""
    sigma, prev = [1], [1]
    L, shift, b = 0, 1, 1
    for k in range(len(s)):
        d = int(s[k])
        for i in range(1, L + 1):
            if i < len(sigma):
                d ^= gf.mul(sigma[i], int(s[k - i]))
        if d == 0:
            shift += 1
            continue
        coef = gf.mul(d, gf.inv(b))
        new = sigma + [0] * max(0, len(prev) + shift - len(sigma))
        for i, c in enumerate(prev):
            new[i + shift] ^= gf.mul(coef, c)
        if 2 * L <= k:
            prev, L, b, shift = sigma, k + 1 - L, d, 1
        else:
            shift += 1
        sigma = new
    while len(sigma) > 1 and sigma[-1] == 0:
        sigma.pop()
    return sigma


def poly_eval(gf: GF, p: list[int], x: int) -> int:
    r = 0
    for c in reversed(p):
        r = gf.mul(r, x) ^ c
    return r


def decode(gf: GF, s: np.ndarray, m: int = M_DEFAULT) -> dict[int, int]:
    """The error word from its syndromes: Berlekamp-Massey, Chien search over
    the m positions, then Forney's formula e_j = Omega(X_j^-1) / sigma'(X_j^-1)
    (characteristic 2, syndromes starting at the first power)."""
    n = len(s)
    sigma = berlekamp_massey(gf, s)
    if len(sigma) == 1:
        return {}
    # Omega = sigma * S mod x^n, S(x) = sum S_i x^i
    omega = [0] * n
    for i, c in enumerate(sigma):
        for k in range(n - i):
            omega[i + k] ^= gf.mul(c, int(s[k]))
    dsigma = [sigma[i] if i % 2 == 1 else 0 for i in range(1, len(sigma))]  # formal derivative
    out = {}
    for j in range(m):
        xinv = gf.antilog[(-j) % gf.order]
        if poly_eval(gf, sigma, int(xinv)) == 0:
            out[j] = gf.mul(poly_eval(gf, omega, int(xinv)), gf.inv(poly_eval(gf, dsigma, int(xinv))))
    if len(out) != len(sigma) - 1:
        raise ValueError("uncorrectable: the locator's degree does not match its roots")
    return out
