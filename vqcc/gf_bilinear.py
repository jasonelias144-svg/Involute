"""A bilinear formula for the product in GF(2^12): c = a * b as
c = W (U a  .*  V b), with as few products (rows of U and V) as we can find.
Written by Claude for Involute.

In a circuit each product costs one temporary AND (one Toffoli, erased by
measurement), and the linear maps U, V and W cost only CNOTs. So the number
of products is the Toffoli price of a multiplication.

Construction: the product a(x) b(x) has degree 22, so it is fixed by its
residues modulo polynomials of total degree 23 (Chinese remaindering, with
"infinity" standing for the top coefficients). Each residue product is a
small polynomial product, done by Karatsuba. We collect those products as
candidates, keep the 12 output bits of a * b mod p in their span (linear
algebra over GF(2) on the 144-dimensional space of bilinear forms), drop
candidates greedily while the span still holds, and solve for W.
Correctness is checked on all 144 pairs of basis elements, which is enough
for a bilinear map.
"""
from __future__ import annotations

import random
from dataclasses import dataclass

from vqcc.dqi_model import MODULUS

N = 12


def _poly_mod(a: int, m: int) -> int:
    dm = m.bit_length() - 1
    while a and a.bit_length() - 1 >= dm:
        a ^= m << (a.bit_length() - 1 - dm)
    return a


def residue_forms(kind: str, arg: int, n: int = N) -> list[int]:
    """Linear forms (masks over a's n coefficients) for the coefficients of
    a residue of a(x):
    - ("x", k): a mod x^k;
    - ("x+1", k): a mod (x+1)^k, in powers of y = x + 1;
    - ("inf", k): the top k coefficients, reversed (a_(n-1), a_(n-2), ...);
    - ("irr", q): a mod q, q an irreducible polynomial (bit mask)."""
    if kind == "x":
        return [1 << j for j in range(arg)]
    if kind == "x+1":
        # coefficient of y^j in a(y + 1) is sum_i C(i, j) a_i; C(i, j) odd iff j & i == j
        return [sum(1 << i for i in range(n) if i & j == j) for j in range(arg)]
    if kind == "inf":
        return [1 << (n - 1 - j) for j in range(arg)]
    if kind == "irr":
        d = arg.bit_length() - 1
        rem = [_poly_mod(1 << i, arg) for i in range(n)]
        return [sum(1 << i for i in range(n) if (rem[i] >> j) & 1) for j in range(d)]
    raise ValueError(kind)


def karatsuba(d: int) -> list[tuple[int, int]]:
    """Products (as masks over d coefficients, for a and for b) of a bilinear
    algorithm for the full product of two d-term polynomials."""
    if d == 1:
        return [(1, 1)]
    if d == 3:
        pairs = [(1, 1), (2, 2), (4, 4), (3, 3), (5, 5), (6, 6)]
        return pairs
    h = (d + 1) // 2
    lo, hi = karatsuba(h), karatsuba(d - h)
    out = list(lo)
    out += [(u << h, v << h) for u, v in hi]
    # (A0 + A1)(B0 + B1): the sum of the halves, coefficient j being j and j + h
    mid = karatsuba(h)
    def lift(m):
        r = 0
        for j in range(h):
            if (m >> j) & 1:
                r |= 1 << j
                if j + h < d:
                    r |= 1 << (j + h)
        return r
    out += [(lift(u), lift(v)) for u, v in mid]
    return out


def _compose(forms: list[int], mask: int) -> int:
    r = 0
    for j, f in enumerate(forms):
        if (mask >> j) & 1:
            r ^= f
    return r


def candidates(parts) -> list[tuple[int, int]]:
    out = []
    for kind, arg in parts:
        forms = residue_forms(kind, arg)
        for u, v in karatsuba(len(forms)):
            out.append((_compose(forms, u), _compose(forms, v)))
    return out


def _outer(u: int, v: int) -> int:
    """The bilinear form a_i b_j summed over i in u, j in v, as a 144-bit vector."""
    r = 0
    for i in range(N):
        if (u >> i) & 1:
            r |= v << (N * i)
    return r


def target_forms(modulus: int = MODULUS) -> list[int]:
    """Bit k of a * b mod p as a bilinear form: sum of a_i b_j over x^(i+j) mod p
    having bit k."""
    out = [0] * N
    for i in range(N):
        for j in range(N):
            r = _poly_mod(1 << (i + j), modulus)
            for k in range(N):
                if (r >> k) & 1:
                    out[k] |= 1 << (N * i + j)
    return out


def _solve(vectors: list[int], targets: list[int]) -> list[int] | None:
    """For each target, a mask of vectors summing to it, or None if one is
    outside their span."""
    basis: dict[int, tuple[int, int]] = {}      # pivot bit -> (vector, combination)
    for t, v in enumerate(vectors):
        comb = 1 << t
        while v:
            p = v.bit_length() - 1
            if p not in basis:
                basis[p] = (v, comb)
                break
            bv, bc = basis[p]
            v ^= bv
            comb ^= bc
    out = []
    for tv in targets:
        comb = 0
        while tv:
            p = tv.bit_length() - 1
            if p not in basis:
                return None
            bv, bc = basis[p]
            tv ^= bv
            comb ^= bc
        out.append(comb)
    return out


@dataclass
class Formula:
    u: list[int]          # forms in a, one per product
    v: list[int]          # forms in b
    w: list[int]          # w[k]: mask of the products summed into bit k of c

    def apply(self, a: int, b: int) -> int:
        prods = [(bin(a & u).count("1") & bin(b & v).count("1") & 1) for u, v in zip(self.u, self.v)]
        c = 0
        for k, m in enumerate(self.w):
            bit = 0
            for t, p in enumerate(prods):
                if (m >> t) & 1:
                    bit ^= p
            c |= bit << k
        return c


def prune(pairs: list[tuple[int, int]], modulus: int = MODULUS, seed: int = 0) -> Formula:
    targets = target_forms(modulus)
    pairs = [p for p in pairs if p[0] and p[1]]
    if _solve([_outer(u, v) for u, v in pairs], targets) is None:
        raise ValueError("the candidates do not span the product")
    rng = random.Random(seed)
    order = list(range(len(pairs)))
    rng.shuffle(order)
    keep = set(range(len(pairs)))
    for t in order:
        trial = sorted(keep - {t})
        if _solve([_outer(*pairs[i]) for i in trial], targets) is not None:
            keep.discard(t)
    kept = [pairs[i] for i in sorted(keep)]
    w = _solve([_outer(u, v) for u, v in kept], targets)
    return Formula([u for u, _ in kept], [v for _, v in kept], w)


PARTS_45 = [("x", 4), ("x+1", 4), ("inf", 3), ("irr", 0b111), ("irr", 0b1011),
            ("irr", 0b1101), ("irr", 0b10011)]


def best_formula(parts=PARTS_45, tries: int = 50, modulus: int = MODULUS) -> Formula:
    best = None
    for s in range(tries):
        f = prune(candidates(parts), modulus, seed=s)
        if best is None or len(f.u) < len(best.u):
            best = f
    return best
