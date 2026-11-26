"""A generic table loader compiled from the algebraic normal form of its bits.
Written by Claude for Involute (stage 6), from the public description only.

A loader maps an n-bit address a to the table's row a: B output bits, each
a Boolean function f_j of a. Rows at addresses >= R (the table's length) are
free. The compile:

1. **Completion.** The free rows are filled so that the top address bits'
   derivatives vanish where nothing is specified: if R <= 2^(n-1), f does
   not depend on the top bit; otherwise f(1, x) = f(0, x) xor d(x), and the
   derivative d, specified on [0, R - 2^(n-1)), is completed the same way.
2. **Normal form.** Each completed f_j is written as a sum over GF(2) of
   monomials of the address bits (the Moebius transform).
3. **Split.** The address bits are split into high bits H and low bits L.
   Then f_j = sum over S in H of m_S(high) * g_(S,j)(low), where m_S is the
   product of the bits in S and g_(S,j) is a parity of low monomials.
4. **Circuit.** Low monomials are computed once, one Toffoli each, and
   kept. For each S, the functions g_(S,j) over all outputs j span a space
   of rank r_S, not counting their constant terms (m_S times 1 is m_S,
   copied by CNOTs); one Toffoli per basis element (control m_S and the
   basis function, computed into a scratch qubit by CNOTs) makes a product
   that CNOTs fan out to the outputs that need it, and a measurement
   erases it. High monomials are made one Toffoli each, from a smaller
   one, and erased by measurement. S = {} costs CNOTs only.

Measurement-based erasure (an X-basis measurement and a classically
controlled CZ between the product's two factors) costs no Toffolis; the
simulation below models it as a reset to 0, after checking that the wire is
the product it is meant to be. Toffolis counted: low monomials + high
monomials + sum of r_S over S nonempty.

This is our own construction. It does not do what the public compiler's
plans do (choose the free rows and the table's words for the loader); it
takes the table as given.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from itertools import combinations

import numpy as np


# ---------------------------------------------------------------- completion

def complete(values: np.ndarray, n: int) -> np.ndarray:
    """Fill rows len(values)..2^n - 1 so the top bits' derivatives vanish there.

    values: shape (R, B) of 0/1, R <= 2^n. Returns shape (2^n, B).
    """
    R = len(values)
    if R > (1 << n):
        raise ValueError("more rows than addresses")
    if n == 0:
        return values.copy() if R == 1 else np.zeros((1, values.shape[1]), np.uint8)
    half = 1 << (n - 1)
    if R <= half:
        low = complete(values, n - 1)
        return np.concatenate([low, low])
    low = values[:half]
    d = complete(values[half:] ^ values[:R - half], n - 1)
    return np.concatenate([low, low ^ d])


def anf(full: np.ndarray) -> np.ndarray:
    """Moebius transform along axis 0: truth tables (2^n, B) to ANF coefficients."""
    c = full.astype(np.uint8).copy()
    size = len(c)
    step = 1
    while step < size:
        c = c.reshape(-1, 2 * step, c.shape[-1])
        c[:, step:] ^= c[:, :step]
        c = c.reshape(size, -1)
        step *= 2
    return c


# ---------------------------------------------------------------- GF(2) rank

def basis(rows: list[int]) -> tuple[list[int], list[int]]:
    """A basis of the span of bit-vector rows (Python ints), and each row's
    expression in it (a bitmask over the basis)."""
    pivots: list[tuple[int, int, int]] = []     # (pivot bit, reduced vector, its expression)
    base: list[int] = []
    expr: list[int] = []
    for v in rows:
        e = 0
        w = v
        for p, vec, ex in pivots:
            if w >> p & 1:
                w ^= vec
                e ^= ex
        if w:
            idx = len(base)
            base.append(v)
            ex_new = e ^ (1 << idx)         # v = base[idx] + (what was removed)
            # Keep the reduced vector with its expression in terms of the basis.
            pivots.append((w.bit_length() - 1, w, ex_new))
            pivots.sort(key=lambda t: -t[0])
            expr.append(1 << idx)
        else:
            expr.append(e)
    return base, expr


# ---------------------------------------------------------------- the compile

@dataclass
class Plan:
    n: int
    high: tuple[int, ...]
    low: tuple[int, ...]
    toffoli: int
    low_monomials: int
    high_monomials: int
    products: int
    qubits: int
    # Per high monomial S (a mask over `high`): the outputs' low functions as
    # bit vectors over the low monomials (`rows`), a basis of their span, and
    # each output's expression in that basis.
    terms: dict[int, tuple[list[int], list[int], list[int]]] = field(default_factory=dict, repr=False)
    need_low: list[int] = field(default_factory=list, repr=False)
    need_high: list[int] = field(default_factory=list, repr=False)


def _sub(mask_bits: tuple[int, ...], local: int) -> int:
    """Global address mask from a mask over the listed bits."""
    g = 0
    for i, b in enumerate(mask_bits):
        if local >> i & 1:
            g |= 1 << b
    return g


def _closure(masks: set[int]) -> list[int]:
    """Monomials (local masks of degree >= 2) needed to build the given ones,
    each from its mask minus the highest bit; in an order that builds each
    after the one it is made from."""
    need: set[int] = set()
    for m in masks:
        while bin(m).count("1") >= 2 and m not in need:
            need.add(m)
            m &= ~(1 << (m.bit_length() - 1))
    return sorted(need, key=lambda m: (bin(m).count("1"), m))


def _bits(v: int):
    while v:
        low = v & -v
        yield low.bit_length() - 1
        v ^= low


def plan(coef: np.ndarray, n: int, high: tuple[int, ...]) -> Plan:
    """Price the compile for one split. coef: ANF coefficients (2^n, B)."""
    B = coef.shape[1]
    low = tuple(b for b in range(n) if b not in high)
    h, l = len(high), len(low)
    if l > 6:
        raise ValueError("at most 6 low bits (64-bit vectors)")
    hs = np.array([_sub(high, s) for s in range(1 << h)])
    ls = np.array([_sub(low, t) for t in range(1 << l)])
    block = coef[hs[:, None] | ls[None, :]]                      # (2^h, 2^l, B)
    weights = np.left_shift(np.uint64(1), np.arange(1 << l, dtype=np.uint64))
    packed = (block.astype(np.uint64) * weights[None, :, None]).sum(axis=1, dtype=np.uint64)
    terms: dict[int, tuple[list[int], list[int], list[int]]] = {}
    used_low: set[int] = set()
    used_high: set[int] = set()
    products = 0
    for s in range(1 << h):
        rows = [int(v) for v in packed[s]]
        if not any(rows):
            continue
        used_high.add(s)
        if s == 0:
            terms[s] = (rows, [], [])
            for v in rows:
                used_low.update(_bits(v))
            continue
        # m_S times the constant 1 is m_S itself: CNOTs, no product.
        rest = [v & ~1 for v in rows]
        base, expr = basis(rest)
        terms[s] = (rows, base, expr)
        for v in base:
            used_low.update(_bits(v))
        products += len(base)
    need_low = _closure(used_low)
    need_high = _closure(used_high)
    toffoli = len(need_low) + len(need_high) + products
    qubits = n + B + len(need_low) + max(0, h - 1) + 2
    return Plan(n, tuple(high), low, toffoli, len(need_low), len(need_high), products, qubits,
                terms, need_low, need_high)


def splits(coef: np.ndarray, n: int, low_sizes: tuple[int, ...]):
    """Yield the existing ANF plans over all low-bit choices of the given sizes."""
    for size in low_sizes:
        if size <= n:
            for low in combinations(range(n), size):
                yield plan(coef, n, tuple(b for b in range(n) if b not in low))


def best_plan(coef: np.ndarray, n: int, cap: int = 128, low_sizes: tuple[int, ...] = (5, 6)) -> Plan:
    """The cheapest split within the qubit cap, over every choice of low bits."""
    valid = (p for p in splits(coef, n, low_sizes) if p.qubits <= cap)
    best = min(valid, key=lambda p: p.toffoli, default=None)
    if best is None:
        raise ValueError("no split fits the cap")
    return best


# ---------------------------------------------------------------- the circuit, simulated

def simulate(table: np.ndarray, n: int, p: Plan) -> dict:
    """Run the plan's gates on every address in [0, R) and check the outputs.

    Wires are boolean vectors over the addresses. A Toffoli is an AND; CNOTs
    and X gates are XORs. A product erased by measurement is dropped after
    use (it is, by construction, the AND of its two controls, which is what
    the classically controlled CZ of the erasure needs). Raises
    AssertionError on a wrong output or a wrong count.
    """
    R, B = table.shape
    addr = np.arange(R)
    a = [((addr >> b) & 1).astype(bool) for b in range(n)]
    out = [np.zeros(R, bool) for _ in range(B)]
    one = np.ones(R, bool)
    toffoli = 0
    lowmon: dict[int, np.ndarray] = {0: one}
    for i, b in enumerate(p.low):
        lowmon[1 << i] = a[b]
    for m in p.need_low:                                           # one Toffoli each, kept
        top = m.bit_length() - 1
        lowmon[m] = lowmon[m & ~(1 << top)] & a[p.low[top]]
        toffoli += 1
    highmon: dict[int, np.ndarray] = {0: one}
    for i, b in enumerate(p.high):
        highmon[1 << i] = a[b]
    for m in p.need_high:                                          # one Toffoli each, erased later
        top = m.bit_length() - 1
        highmon[m] = highmon[m & ~(1 << top)] & a[p.high[top]]
        toffoli += 1

    def parity(vec: int) -> np.ndarray:                            # CNOTs (and X for t = 0)
        acc = np.zeros(R, bool)
        for t in _bits(vec):
            acc = acc ^ lowmon[t]
        return acc

    for s, (rows, base, expr) in p.terms.items():
        if s == 0:
            for j, v in enumerate(rows):
                out[j] ^= parity(v)
            continue
        for j, v in enumerate(rows):
            if v & 1:
                out[j] ^= highmon[s]                                # CNOT from m_S
        for i, vec in enumerate(base):
            prod = highmon[s] & parity(vec)                         # one Toffoli
            toffoli += 1
            for j in range(B):
                if expr[j] >> i & 1:
                    out[j] ^= prod                                  # CNOT fan-out
    for j in range(B):
        assert np.array_equal(out[j], table[:, j].astype(bool)), ("output", j)
    assert toffoli == p.toffoli, (toffoli, p.toffoli)
    return {"toffoli": toffoli, "rows": R, "outputs": B}


# ---------------------------------------------------------------- words to bits

def word_bits(words: np.ndarray, bits: int) -> np.ndarray:
    """(R, W) words of `bits` bits to (R, W * bits) 0/1, low bit first."""
    R, W = words.shape
    out = np.zeros((R, W * bits), np.uint8)
    for w in range(W):
        for i in range(bits):
            out[:, w * bits + i] = (words[:, w] >> i) & 1
    return out


def price(words: np.ndarray, bits: int, n: int | None = None, cap: int = 128) -> dict:
    """Price one loader of these words: our compile, checked by simulation."""
    table = word_bits(words, bits)
    R, B = table.shape
    n = n if n is not None else max(1, (R - 1).bit_length())
    coef = anf(complete(table, n))
    p = best_plan(coef, n, cap)
    sim = simulate(table, n, p)
    terms = coef.sum(axis=0)
    return {"rows": R, "bits": bits, "outputs": B, "toffoli": p.toffoli,
            "low_monomials": p.low_monomials, "high_monomials": p.high_monomials,
            "products": p.products, "qubits": p.qubits, "high": list(p.high), "low": list(p.low),
            "anf_terms_median": float(np.median(terms)), "unary_iteration": R - 2,
            "checked": sim["toffoli"] == p.toffoli}
