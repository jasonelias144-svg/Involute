"""GF(2^12) arithmetic as circuits, for the `dqi` decoder. Written by Claude
for Involute; each gadget is tested with our own tracer (`vqcc.kmx`).

Registers are 12 qubits, bit i holding the coefficient of x^i, in the field
of `vqcc.dqi_model` (kickmix's own modulus).

- `mul_acc`: c ^= a * b for quantum a, b, by a bilinear formula
  (`vqcc.gf_bilinear`): per product, its two linear forms are gathered in
  place on one qubit of a and one of b by CNOTs, ANDed into a temporary
  (one Toffoli), added into c by CNOTs, and the temporary erased by
  measurement with a CZ fix-up on the two form qubits. Toffolis: the
  number of products (44); ancillas: one.
- `const_mul_acc`: c ^= K * a for a classical K: CNOTs only.
- `linear_in_place`: a -> M a for an invertible GF(2) matrix M (a constant
  multiple, a square, a square root): CNOTs only, by Gaussian elimination.
"""
from __future__ import annotations

from contextlib import contextmanager
from functools import lru_cache
from itertools import product

from vqcc.build import Builder
from vqcc.dqi_model import GF, MODULUS
from vqcc.gf_bilinear import Formula, _outer, _solve, candidates, prune, target_forms

N = 12

# The candidate pool that prunes to 44 products (see the tests).
POOL_44 = [("x", 3), ("x+1", 3), ("inf", 3), ("irr", 0b111), ("irr", 0b1011),
           ("irr", 0b1101), ("irr", 0b10011), ("irr", 0b11001), ("irr", 0b11111)]


@lru_cache(maxsize=1)
def product_formula() -> Formula:
    """The smallest formula found from POOL_44 over 300 pruning orders."""
    best = None
    pool = candidates(POOL_44)
    for s in range(300):
        f = prune(pool, MODULUS, seed=s)
        if best is None or len(f.u) < len(best.u):
            best = f
    return best


@lru_cache(maxsize=1)
def crt42_formula() -> Formula:
    """A 42-product formula, our construction: GF(2^12) = GF(4)[y]/(p) with
    p of degree 6 over GF(4) = {0, 1, w, w^2}. The product of two quintics
    over GF(4) has 11 coefficients, so it is fixed by its values at the five
    points of P^1(GF(4)) (a GF(4) product each, Karatsuba's 3 ANDs) and its
    residues modulo three irreducible quadratics over GF(4) (a GF(16)
    product each, 3 GF(4) products, 9 ANDs): 15 + 27 = 42, against
    product_formula's 44. The output map W is solved over GF(2) and the
    formula checked on all 144 basis pairs (enough for a bilinear map)."""
    gf = GF()
    mul = gf.mul

    def pw(a, e):
        r = 1
        for _ in range(e):
            r = mul(r, a)
        return r

    w = next(c for c in range(2, 4096) if mul(mul(c, c), c) == 1)
    f4 = [0, 1, w, mul(w, w)]
    y = next(c for c in range(2, 4096) if pw(c, 16) != c and pw(c, 64) != c)
    ypow = [1]
    for _ in range(5):
        ypow.append(mul(ypow[-1], y))
    coord = {}
    for cs in product(f4, repeat=6):
        v = 0
        for c, yp in zip(cs, ypow):
            v ^= mul(c, yp)
        coord[v] = cs
    assert len(coord) == 4096
    bits4 = {0: 0, 1: 1, w: 2, mul(w, w): 3}

    def ev(cs, t):
        r = 0
        for k, c in enumerate(cs):
            r ^= mul(c, pw(t, k))
        return r

    def rem2(cs, g0, g1):           # cs mod z^2 + g1 z + g0, over GF(4)
        cs = list(cs)
        for k in range(len(cs) - 1, 1, -1):
            c, cs[k] = cs[k], 0
            cs[k - 1] ^= mul(c, g1)
            cs[k - 2] ^= mul(c, g0)
        return cs[0], cs[1]

    def form(fn, bit):
        return sum(1 << i for i in range(N) if (bits4[fn(coord[1 << i])] >> bit) & 1)

    def f4_product(fn):             # (g0 + g1 w)(h0 + h1 w): g0 h0, g1 h1, (g0 + g1)(h0 + h1)
        g0, g1 = form(fn, 0), form(fn, 1)
        return [(g0, g0), (g1, g1), (g0 ^ g1, g0 ^ g1)]

    pairs = []
    for t in f4:
        pairs += f4_product(lambda cs, t=t: ev(cs, t))
    pairs += f4_product(lambda cs: cs[5])            # the point at infinity
    quads = [(g0, g1) for g0 in f4 for g1 in f4
             if g0 and all(mul(z, z) ^ mul(g1, z) ^ g0 for z in f4)][:3]
    for g0, g1 in quads:
        for part in (lambda r: r[0], lambda r: r[1], lambda r: r[0] ^ r[1]):
            pairs += f4_product(lambda cs, g0=g0, g1=g1, part=part: part(rem2(cs, g0, g1)))
    W = _solve([_outer(u, v) for u, v in pairs], target_forms(MODULUS))
    assert W is not None and len(pairs) == 42
    f = Formula([u for u, _ in pairs], [v for _, v in pairs], W)
    assert all(f.apply(1 << i, 1 << j) == mul(1 << i, 1 << j) for i in range(N) for j in range(N))
    return f


_KIND = ["kar44"]


@contextmanager
def formula(kind: str):
    """Within the block, mul_acc uses the given formula: "kar44"
    (product_formula, the default) or "crt42" (crt42_formula)."""
    assert kind in ("kar44", "crt42")
    old, _KIND[0] = _KIND[0], kind
    try:
        yield
    finally:
        _KIND[0] = old


def current_formula() -> Formula:
    return crt42_formula() if _KIND[0] == "crt42" else product_formula()


def _gather(b: Builder, reg: list[int], form: int) -> tuple[int, list[tuple[int, int]]]:
    """Put the parity of reg's bits in `form` on one of them; return it and
    the CNOTs to undo."""
    bits = [i for i in range(N) if (form >> i) & 1]
    pivot, rest = bits[0], bits[1:]
    undo = []
    for i in rest:
        b.cx(reg[i], reg[pivot])
        undo.append((reg[i], reg[pivot]))
    return reg[pivot], undo


def mul_acc(b: Builder, a: list[int], bb: list[int], c: list[int], f: Formula | None = None) -> None:
    """c ^= a * b. a, b and c are distinct 12-qubit registers."""
    f = f or current_formula()
    for t, (u, v) in enumerate(zip(f.u, f.v)):
        pa, undo_a = _gather(b, a, u)
        pb, undo_b = _gather(b, bb, v)
        tq = b.and_(pa, pb)
        for k in range(N):
            if (f.w[k] >> t) & 1:
                b.cx(tq, c[k])
        b.unand(tq, pa, pb)
        for s, d in reversed(undo_b):
            b.cx(s, d)
        for s, d in reversed(undo_a):
            b.cx(s, d)


def const_matrix(k: int, gf: GF | None = None) -> list[int]:
    """Columns of multiplication by the constant k: column i is k * x^i."""
    gf = gf or GF()
    return [gf.mul(k, 1 << i) if k else 0 for i in range(N)]


def const_mul_acc(b: Builder, k: int, a: list[int], c: list[int], gf: GF | None = None) -> None:
    """c ^= k * a for a classical constant k."""
    for i, col in enumerate(const_matrix(k, gf)):
        for j in range(N):
            if (col >> j) & 1:
                b.cx(a[i], c[j])


def linear_in_place(b: Builder, cols: list[int], reg: list[int]) -> None:
    """reg -> M reg, M given by its columns (column i is the image of bit i),
    M invertible over GF(2). CNOTs only."""
    n = len(cols)
    rows = [sum(((cols[i] >> r) & 1) << i for i in range(n)) for r in range(n)]
    ops: list[tuple[int, int]] = []          # (src, dst): row dst ^= row src
    for col in range(n):
        piv = next((r for r in range(col, n) if (rows[r] >> col) & 1), None)
        if piv is None:
            raise ValueError("the matrix is not invertible")
        if piv != col:
            rows[col] ^= rows[piv]
            ops.append((piv, col))
        for r in range(n):
            if r != col and (rows[r] >> col) & 1:
                rows[r] ^= rows[col]
                ops.append((col, r))
    # R M = I with R the product of the ops, so M is their product in reverse
    for src, dst in reversed(ops):
        b.cx(reg[src], reg[dst])


def square_matrix(gf: GF | None = None) -> list[int]:
    gf = gf or GF()
    return [gf.mul(1 << i, 1 << i) for i in range(N)]


def linear_acc(b: Builder, cols: list[int], src: list[int], dst: list[int]) -> None:
    """dst ^= M src, M given by its columns. CNOTs only."""
    for i, col in enumerate(cols):
        for j in range(N):
            if (col >> j) & 1:
                b.cx(src[i], dst[j])


@lru_cache(maxsize=1)
def _product_forms() -> tuple[int, ...]:
    from vqcc.gf_bilinear import target_forms
    return tuple(target_forms(MODULUS))


def unmul(b: Builder, x: list[int], y: list[int], r: list[int]) -> None:
    """Erase r = x * y (x, y live and unchanged since) by measurement: each
    bit is measured in the X basis, and its phase kick, a bilinear form in
    x and y, is undone by CZs. No Toffolis; r is released."""
    unmul_sum(b, [(x, y)], r)


def unmul_sum(b: Builder, pairs: list[tuple[list[int], list[int]]], r: list[int]) -> None:
    """Erase r = XOR_i x_i*y_i. All factor registers must still be live."""
    for k, form in enumerate(_product_forms()):
        m = b.hmr(r[k])
        b.push(m)
        for x, y in pairs:
            for i in range(N):
                for j in range(N):
                    if (form >> (N * i + j)) & 1:
                        b.cz(x[i], y[j])
        b.pop()
    b.release(r)


def frobenius(s: int, gf: GF | None = None) -> list[int]:
    """Columns of v -> v^(2^s)."""
    gf = gf or GF()
    cols = []
    for i in range(N):
        v = 1 << i
        for _ in range(s % N):
            v = gf.mul(v, v)
        cols.append(v)
    return cols


def _with_power(b: Builder, x: list[int], s: int, y: list[int], body) -> None:
    """Run body(x', y) with x' = x^(2^s) held in some register, then restore.
    When x is y, x^(2^s) goes in a temporary copy."""
    if s % N == 0 and x is not y:
        body(x, y)
        return
    if x is y:
        tmp = b.alloc(N)
        for i in range(N):
            b.cx(x[i], tmp[i])
        linear_in_place(b, frobenius(s), tmp)
        body(tmp, y)
        linear_in_place(b, frobenius(N - s), tmp)
        for i in range(N):
            b.cx(x[i], tmp[i])
        b.release(tmp)
    else:
        linear_in_place(b, frobenius(s), x)
        body(x, y)
        linear_in_place(b, frobenius(N - s), x)


def inverse_acc(b: Builder, a: list[int], out: list[int]) -> None:
    """out ^= a^-1 (and 0 for a = 0), by Itoh-Tsujii: a^-1 = (a^(2^11 - 1))^2
    through a^3, a^7, a^31, a^1023, a^2047. Five products (220 Toffolis);
    the intermediates are erased by measurement in reverse order. Peak
    ancillas: 61, measured (85 qubits with a and out; see the tests)."""
    regs = []                                   # (r, x, s, y) for each product
    beta = {1: a}
    # beta_k = a^(2^k - 1) = beta_i^(2^s) * beta_l, for k = 2, 3, 5, 10, 11
    plan = [(2, 1, 1, 1), (3, 2, 1, 1), (5, 3, 2, 2), (10, 5, 5, 5), (11, 10, 1, 1)]
    for k, i, s, l in plan:
        r = b.alloc(N)
        x, y = beta[i], beta[l]
        _with_power(b, x, s, y, lambda xx, yy, r=r: mul_acc(b, xx, yy, r))
        beta[k] = r
        regs.append((r, x, s, y))
    linear_acc(b, frobenius(1), beta[11], out)
    for r, x, s, y in reversed(regs):
        _with_power(b, x, s, y, lambda xx, yy, r=r: unmul(b, xx, yy, r))


class OpenInverse:
    """out ^= a^-1 kept open: the Itoh-Tsujii intermediates stay live, so
    `close` erases out with CNOTs (out = (a^(2^11 - 1))^2, linear in the last
    intermediate) and the intermediates by measurement. 220 Toffolis for
    both; 61 ancillas while open. a must not change in between.

    With out=None no output is written: `last` holds a^(2^11 - 1), whose
    square is a^-1 (0 for a = 0), for a caller that can use it as it is
    (the dqi scan's phase, which is bilinear in it)."""

    PLAN = [(2, 1, 1, 1), (3, 2, 1, 1), (5, 3, 2, 2), (10, 5, 5, 5), (11, 10, 1, 1)]

    def __init__(self, b: Builder, a: list[int], out: list[int] | None):
        self.b, self.a, self.out = b, a, out
        self.beta = {1: a}
        self.regs = []
        for k, i, s, l in self.PLAN:
            r = b.alloc(N)
            x, y = self.beta[i], self.beta[l]
            _with_power(b, x, s, y, lambda xx, yy, r=r: mul_acc(b, xx, yy, r))
            self.beta[k] = r
            self.regs.append((r, x, s, y))
        self.last = self.beta[11]
        if out is not None:
            linear_acc(b, frobenius(1), self.beta[11], out)

    def close(self) -> None:
        b = self.b
        if self.out is not None:
            linear_acc(b, frobenius(1), self.beta[11], self.out)
        for r, x, s, y in reversed(self.regs):
            _with_power(b, x, s, y, lambda xx, yy, r=r: unmul(b, xx, yy, r))
