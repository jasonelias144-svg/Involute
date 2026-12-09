"""GF(2^12) as a tower GF(8) < GF(64) < GF(2^12), for a cheap inverse in the
`dqi` scan. Written by Claude for Involute; checked on every element
(tests/test_gf_tower.py).

The fields, all inside kickmix's GF(2^12) (`vqcc.dqi_model.GF`):
- L = GF(8) = {c : c^8 = c}, coordinates over {1, lam, lam^2},
  lam^3 = lam + 1;
- K = GF(64) = {c : c^64 = c} = L(zeta), c = p + q zeta;
- F = GF(2^12) = K(alpha), a = u + v alpha.

**The inverse.** Write conj(a) = a^64 = (u + t v) + v alpha. Then:
- N(a) = a conj(a) = u^2 + t u v + n v^2 lies in K;
- a^-1 = conj(a) / N(a).

One level down, for c = p + q zeta in K:
- N2(c) = c^9 = p^2 + t2 p q + n2 q^2 lies in L;
- c^-1 = c^8 / N2(c), and d^-1 = d^6 = (d^2 d)^2 in L.

Each norm costs one product in the smaller field; squares and conjugates
are linear (CNOTs).

**Bilinear maps.** Every product used is a `Bilinear` map with these
parts:
- products (u_t . A)(v_t . B), with u_t and v_t masks over the bits of
  two registers;
- an output matrix over the products;
- optional linear terms in A.

Coordinate changes and Frobenius powers are folded into the masks. So the
registers stay in kickmix's polynomial basis, except for the small
intermediates.

- `Bilinear.acc` adds the map into an output register. Each product is
  an AND of two gathered parities: one Toffoli, the temporary erased by
  measurement.
- `Bilinear.erase` clears the output by measurement, with CZ (and Z)
  fix-ups and no Toffoli.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from contextlib import contextmanager
from functools import lru_cache

from vqcc.build import Builder
from vqcc.dqi_model import GF

N = 12


@lru_cache(maxsize=1)
def gf() -> GF:
    return GF()


def mul(a: int, b: int) -> int:
    return gf().mul(a, b)


def pw(a: int, e: int) -> int:
    return gf().pow(a, e)


# --- the tower's constants and coordinates -------------------------------

@dataclass(frozen=True)
class Tower:
    lam: int            # in L, lam^3 = lam + 1
    zeta: int           # in K \ L
    t2: int             # zeta + zeta^8 (in L)
    n2: int             # zeta^9 (in L)
    t: int              # alpha + alpha^64 (in K)
    n: int              # alpha^65 (in K)
    L_of: dict          # element of L -> 3-bit coordinates
    K_of: dict          # element of K -> 6-bit coordinates (p bits 0-2, q bits 3-5)
    F_of: dict          # element of F -> 12-bit coordinates (u bits 0-5, v bits 6-11)


@lru_cache(maxsize=1)
def tower() -> Tower:
    alpha = 2
    L = [c for c in range(4096) if pw(c, 8) == c]
    K = [c for c in range(4096) if pw(c, 64) == c]
    lam = next(c for c in L if pw(c, 3) == c ^ 1)
    L_of = {}
    for bits in range(8):
        c = 0
        for i in range(3):
            if (bits >> i) & 1:
                c ^= pw(lam, i)
        L_of[c] = bits
    assert sorted(L_of) == sorted(L)
    zeta = next(c for c in K if c not in L_of)
    t2, n2 = zeta ^ pw(zeta, 8), mul(zeta, pw(zeta, 8))
    K_of = {p ^ mul(q, zeta): L_of[p] | (L_of[q] << 3) for p in L for q in L}
    assert sorted(K_of) == sorted(K)
    t, n = alpha ^ pw(alpha, 64), mul(alpha, pw(alpha, 64))
    F_of = {u ^ mul(v, alpha): K_of[u] | (K_of[v] << 6) for u in K for v in K}
    assert len(F_of) == 4096
    return Tower(lam, zeta, t2, n2, t, n, L_of, K_of, F_of)


@lru_cache(maxsize=None)
def _inv_table(name: str) -> dict:
    T = tower()
    return {v: k for k, v in getattr(T, name).items()}


def L_val(bits: int) -> int:
    return _inv_table("L_of")[bits]


def K_val(bits: int) -> int:
    return _inv_table("K_of")[bits]


# --- bilinear maps --------------------------------------------------------

@dataclass
class Bilinear:
    """out = W (U A .* V B) + Lin A, over GF(2). A has na bits, B nb, out no."""
    na: int
    nb: int
    no: int
    prods: list[tuple[int, int]]            # (u mask over A, v mask over B)
    W: list[int]                            # per output bit: mask over products
    lin: list[int] = field(default_factory=list)   # per output bit: mask over A (linear terms)

    def apply(self, a: int, b: int) -> int:
        vals = [(_par(a & u) & _par(b & v)) for u, v in self.prods]
        out = 0
        for k in range(self.no):
            bit = 0
            for t, x in enumerate(vals):
                if (self.W[k] >> t) & 1:
                    bit ^= x
            if self.lin:
                bit ^= _par(a & self.lin[k])
            out |= bit << k
        return out

    def form(self, k: int) -> list[tuple[int, int]]:
        """The bilinear part of output bit k as pairs (i, j): a_i b_j."""
        m = {}
        for t, (u, v) in enumerate(self.prods):
            if (self.W[k] >> t) & 1:
                for i in range(self.na):
                    if (u >> i) & 1:
                        for j in range(self.nb):
                            if (v >> j) & 1:
                                m[(i, j)] = m.get((i, j), 0) ^ 1
        return sorted(p for p, x in m.items() if x)

    def acc(self, b: Builder, A: list[int], B: list[int], out: list[int]) -> None:
        """out ^= the map of (A, B): one Toffoli per product. A and B must be
        different registers, and out different from both."""
        assert len(A) == self.na and len(B) == self.nb and len(out) == self.no
        for t, (u, v) in enumerate(self.prods):
            pa, undo_a = _gather(b, A, u)
            pb, undo_b = _gather(b, B, v)
            tq = b.and_(pa, pb)
            for k in range(self.no):
                if (self.W[k] >> t) & 1:
                    b.cx(tq, out[k])
            b.unand(tq, pa, pb)
            for s, d in reversed(undo_b):
                b.cx(s, d)
            for s, d in reversed(undo_a):
                b.cx(s, d)
        for k, m in enumerate(self.lin):
            for i in range(self.na):
                if (m >> i) & 1:
                    b.cx(A[i], out[k])

    def erase(self, b: Builder, A: list[int], B: list[int], out: list[int], release: bool = True) -> None:
        """Clear out = the map of (A, B), with A and B unchanged since `acc`:
        each bit measured, its phase undone by CZs (and Zs for the linear
        terms). No Toffoli; out is released unless release=False."""
        for k in range(self.no):
            m = b.hmr(out[k])
            b.push(m)
            for i, j in self.form(k):
                b.cz(A[i], B[j])
            if self.lin:
                for i in range(self.na):
                    if (self.lin[k] >> i) & 1:
                        b.z(A[i])
            b.pop()
        if release:
            b.release(out)


def _par(x: int) -> int:
    return bin(x).count("1") & 1


def _gather(b: Builder, reg: list[int], form: int):
    bits = [i for i in range(len(reg)) if (form >> i) & 1]
    pivot, rest = bits[0], bits[1:]
    undo = []
    for i in rest:
        b.cx(reg[i], reg[pivot])
        undo.append((reg[i], reg[pivot]))
    return reg[pivot], undo


# --- building maps from field functions -----------------------------------

KAR3 = [(0b001, 0b001), (0b010, 0b010), (0b100, 0b100), (0b011, 0b011), (0b101, 0b101), (0b110, 0b110)]
"""Karatsuba for two 3-term polynomials: the six products whose span holds
every coefficient of the product."""


def _compose(mask: int, cols: list[int]) -> int:
    """The form `mask` over coordinates, pulled back through a linear map
    given by columns: coordinate c of the image is sum_i cols[i]_c x_i."""
    out = 0
    for i, col in enumerate(cols):
        if _par(col & mask):
            out |= 1 << i
    return out


def solve(prods: list[tuple[int, int]], na: int, nb: int, target) -> list[int] | None:
    """W such that out_k = sum_t W_kt (u_t A)(v_t B) equals target(a_i, b_j)'s
    bit k on every pair of basis vectors; None if the products do not span."""
    def flat(u, v):
        r = 0
        for i in range(na):
            if (u >> i) & 1:
                r |= v << (nb * i)
        return r
    vecs = [flat(u, v) for u, v in prods]
    no = max(target(1 << i, 1 << j).bit_length() for i in range(na) for j in range(nb))
    tforms = []
    for k in range(no):
        f = 0
        for i in range(na):
            for j in range(nb):
                if (target(1 << i, 1 << j) >> k) & 1:
                    f |= 1 << (nb * i + j)
        tforms.append(f)
    # Gaussian elimination keeping track of combinations
    basis: dict[int, tuple[int, int]] = {}
    for t, v in enumerate(vecs):
        comb = 1 << t
        x = v
        while x:
            h = x.bit_length() - 1
            if h in basis:
                bv, bc = basis[h]
                x ^= bv
                comb ^= bc
            else:
                basis[h] = (x, comb)
                break
    W = []
    for f in tforms:
        x, comb = f, 0
        while x:
            h = x.bit_length() - 1
            if h not in basis:
                return None
            bv, bc = basis[h]
            x ^= bv
            comb ^= bc
        W.append(comb)
    return W


def make(prods, na, nb, target, lin=None) -> Bilinear:
    W = solve(prods, na, nb, target)
    assert W is not None, "the products do not span the map"
    return Bilinear(na, nb, len(W), list(prods), W, lin or [])


# --- the maps the scan uses -----------------------------------------------

def _pull(comp, nbits: int):
    """For a linear map comp: register bits -> 3-bit L-coordinates, return a
    function taking a mask over those coordinates to a mask over the
    register's nbits bits."""
    cols = [comp(1 << i) for i in range(nbits)]
    return lambda m: sum(1 << i for i in range(nbits) if _par(cols[i] & m))


def _kar(pa, pb):
    """Karatsuba's six products for L-coordinate maps pa (on A) and pb (on B)."""
    return [(pa(m1), pb(m2)) for m1, m2 in KAR3]


def _kmul_prods(a_p, a_q, b_p, b_q):
    """The 18 products of a K-product (p + q zeta)(p' + q' zeta), over L."""
    return (_kar(a_p, b_p) + _kar(a_q, b_q)
            + _kar(lambda m: a_p(m) ^ a_q(m), lambda m: b_p(m) ^ b_q(m)))


@lru_cache(maxsize=1)
def k15() -> tuple:
    """Fifteen products (masks over 6-bit K-coordinates, for a and for b)
    whose span holds every K-coordinate of a K-product, against Karatsuba
    over L's eighteen. Our construction: K = GF(4)(eta) with [K : GF(4)] = 3,
    so a product of two quadratics in eta is fixed by its values at the five
    points 0, 1, w, w^2 and infinity of P^1(GF(4)), and each GF(4) product
    is Karatsuba's three ANDs. `make` checks the span on every basis pair."""
    T = tower()
    els = sorted(T.K_of)
    w = next(c for c in els if c not in (0, 1) and pw(c, 3) == 1)
    f4 = [0, 1, w, mul(w, w)]
    eta = next(c for c in els if c not in f4)
    coord = {}
    for c0 in f4:
        for c1 in f4:
            for c2 in f4:
                coord[c0 ^ mul(c1, eta) ^ mul(c2, mul(eta, eta))] = (c0, c1, c2)
    assert len(coord) == 64
    bits4 = {0: 0, 1: 1, w: 2, mul(w, w): 3}

    def form(point, bit):
        m = 0
        for i in range(6):
            c0, c1, c2 = coord[K_val(1 << i)]
            g = c2 if point is None else c0 ^ mul(c1, point) ^ mul(c2, mul(point, point))
            if (bits4[g] >> bit) & 1:
                m |= 1 << i
        return m

    prods = []
    for point in f4 + [None]:                 # None: the point at infinity
        g0, g1 = form(point, 0), form(point, 1)
        prods += [(g0, g0), (g1, g1), (g0 ^ g1, g0 ^ g1)]
    return tuple(prods)


def _kmul15_prods(a_p, a_q, b_p, b_q):
    """The 15 products of a K-product (`k15`), pulled back to the registers
    through the same L-coordinate maps as `_kmul_prods`."""
    return [(a_p(u & 7) ^ a_q(u >> 3), b_p(v & 7) ^ b_q(v >> 3)) for u, v in k15()]


def _Fc(x: int) -> int:
    return tower().F_of[x]


@lru_cache(maxsize=2)
def norm_f(k15_products: bool = False) -> Bilinear:
    """N(D) = u^2 + t u v + n v^2 in K-coordinates; A = D, B = a copy of D,
    both 12 bits in the polynomial basis. Products: one K-product."""
    T = tower()
    def u_of(x): return K_val(_Fc(x) & 63)
    def v_of(x): return K_val(_Fc(x) >> 6)
    def target(a, b):
        return T.K_of[mul(T.t, mul(u_of(a), v_of(b)))]
    pu = _pull(lambda x: _Fc(x) & 7, 12); qu = _pull(lambda x: (_Fc(x) >> 3) & 7, 12)
    pv = _pull(lambda x: (_Fc(x) >> 6) & 7, 12); qv = _pull(lambda x: (_Fc(x) >> 9) & 7, 12)
    lin = [0] * 6
    for i in range(12):
        x = 1 << i
        w = T.K_of[mul(u_of(x), u_of(x)) ^ mul(T.n, mul(v_of(x), v_of(x)))]
        for k in range(6):
            if (w >> k) & 1:
                lin[k] |= 1 << i
    kp = _kmul15_prods if k15_products else _kmul_prods
    return make(kp(pu, qu, pv, qv), 12, 12, target, lin)


@lru_cache(maxsize=1)
def norm_k() -> Bilinear:
    """N2(c) = p^2 + t2 p q + n2 q^2 in L-coordinates; A = c, B = a copy,
    both 6-bit K-coordinates. Products: one L-product."""
    T = tower()
    def target(a, b):
        return T.L_of[mul(T.t2, mul(L_val(a & 7), L_val(b >> 3)))]
    lin = [0] * 3
    for i in range(6):
        p, q = L_val((1 << i) & 7), L_val((1 << i) >> 3)
        w = T.L_of[mul(p, p) ^ mul(T.n2, mul(q, q))]
        for k in range(3):
            if (w >> k) & 1:
                lin[k] |= 1 << i
    return make(_kar(lambda m: m, lambda m: m << 3), 6, 6, target, lin)


@lru_cache(maxsize=1)
def cube_l() -> Bilinear:
    """d^3 = d^2 d in L; A = a copy of d, B = d (3-bit L-coordinates)."""
    T = tower()
    def target(a, b):
        return T.L_of[mul(mul(L_val(a), L_val(a)), L_val(b))]
    sq = _pull(lambda x: T.L_of[mul(L_val(x), L_val(x))], 3)
    return make(_kar(sq, lambda m: m), 3, 3, target)


@lru_cache(maxsize=1)
def inv_l() -> Bilinear:
    """d^-1 in L, 0 -> 0, in three products; A = a copy of d, B = d.

    Gemini's explicit GF(8) inverter (the master packet, dqi Stage 1): for
    d = a + b lam + c lam^2 with lam^3 = lam + 1 (our L's own basis),
    d^-1 = (a + b + c + bc) + (c + ab) lam + (b + c + ac) lam^2. It replaces
    cube_l's six products and the squaring after them. Checked here on all
    eight elements."""
    T = tower()
    f = Bilinear(3, 3, 3, [(0b010, 0b100), (0b001, 0b010), (0b001, 0b100)],  # bc, ab, ac
                 [0b001, 0b010, 0b100], [0b111, 0b100, 0b110])
    for d in range(8):
        v = L_val(d)
        assert f.apply(d, d) == (0 if v == 0 else T.L_of[pw(v, 6)]), d
    return f


@lru_cache(maxsize=1)
def conj_mul() -> Bilinear:
    """conj2(c) g = c^8 g in K-coordinates; A = c (6-bit K), B = g (3-bit L)."""
    T = tower()
    def target(a, b):
        return T.K_of[mul(pw(K_val(a), 8), L_val(b))]
    def p_plus_t2q(x):
        return T.L_of[L_val(x & 7) ^ mul(T.t2, L_val(x >> 3))]
    pa = _pull(p_plus_t2q, 6)
    qa = _pull(lambda x: x >> 3, 6)
    return make(_kar(pa, lambda m: m) + _kar(qa, lambda m: m), 6, 3, target)


@lru_cache(maxsize=2)
def y_map(k15_products: bool = False) -> Bilinear:
    """(Omega W)^64 in the polynomial basis; A = Omega (12 bits, polynomial
    basis), B = W (6-bit K-coordinates). Products: two K-products."""
    def target(a, b):
        return pw(mul(a, K_val(b)), 64)
    pu = _pull(lambda x: _Fc(x) & 7, 12); qu = _pull(lambda x: (_Fc(x) >> 3) & 7, 12)
    pv = _pull(lambda x: (_Fc(x) >> 6) & 7, 12); qv = _pull(lambda x: (_Fc(x) >> 9) & 7, 12)
    bp, bq = (lambda m: m), (lambda m: m << 3)
    kp = _kmul15_prods if k15_products else _kmul_prods
    return make(kp(pu, qu, bp, bq) + kp(pv, qv, bp, bq), 12, 6, target)


@lru_cache(maxsize=1)
def sq3_cols() -> list[int]:
    """Columns of d -> d^2 on GF(8)'s 3-bit coordinates."""
    T = tower()
    return [T.L_of[mul(L_val(1 << i), L_val(1 << i))] for i in range(3)]


@lru_cache(maxsize=1)
def sq3_inv_cols() -> list[int]:
    """Columns of the inverse of squaring on GF(8): d -> d^4 (d^8 = d)."""
    T = tower()
    return [T.L_of[pw(L_val(1 << i), 4)] for i in range(3)]


@lru_cache(maxsize=2)
def conj_f_mul(k15_products: bool = False) -> Bilinear:
    """a^64 W in the polynomial basis; A = a (12 bits, polynomial basis),
    B = W (6-bit K-coordinates). Products: two K-products."""
    T = tower()
    def target(a, b):
        return mul(pw(a, 64), K_val(b))
    def cu(x):          # K-coordinates of conj(x)'s u part: u + t v
        f = _Fc(x)
        return T.K_of[K_val(f & 63) ^ mul(T.t, K_val(f >> 6))]
    pu = _pull(lambda x: cu(x) & 7, 12); qu = _pull(lambda x: cu(x) >> 3, 12)
    pv = _pull(lambda x: (_Fc(x) >> 6) & 7, 12); qv = _pull(lambda x: (_Fc(x) >> 9) & 7, 12)
    bp, bq = (lambda m: m), (lambda m: m << 3)
    kp = _kmul15_prods if k15_products else _kmul_prods
    return make(kp(pu, qu, bp, bq) + kp(pv, qv, bp, bq), 12, 6, target)


def _copy(b: Builder, src: list[int]) -> list[int]:
    out = b.alloc(len(src))
    for x, y in zip(src, out):
        b.cx(x, y)
    return out


def _uncopy(b: Builder, src: list[int], out: list[int]) -> None:
    for x, y in zip(src, out):
        b.cx(x, y)
    b.release(out)


_INVERSE66 = [False]


@contextmanager
def inverse66():
    """Within the block, TowerInverse takes 66 Toffolis instead of 78: its
    K-products in fifteen products (`k15`) and the GF(8) inverse in three
    (`inv_l`). The default is unchanged."""
    old, _INVERSE66[0] = _INVERSE66[0], True
    try:
        yield
    finally:
        _INVERSE66[0] = old


class TowerInverse:
    """out ^= a^-1 (0 for a = 0) through the tower, kept open, with the
    interface of `gf_circuits.OpenInverse`: 78 Toffolis (66 under
    `inverse66`), and `close` erases out and every intermediate by
    measurement (no Toffolis). out must start at 0, and a and out must be as
    they were when `close` is called. Holds 39 ancillas while open
    (OpenInverse holds 60).

    lean=True (2026-11-30): once W = N^-1 is made, the middle of the chain
    (Nc, N2, N2c, C3: 15 qubits) is erased by measurement, and remade when
    `close` needs it, for norm_k's and the GF(8) inverse's products again
    (9 Toffolis under `inverse66`). Only a's copy, N and W stay open: 24
    qubits. With alloc_out=True (and out=None) the output is allocated
    after that erasure, as `self.out`, so it never coexists with the whole
    chain; the inverse then owns it, and `close` and `close_selected`
    release it once cleared, before the chain is remade."""

    def __init__(self, b: Builder, a: list[int], out: list[int] | None,
                 lean: bool = False, alloc_out: bool = False):
        assert not (alloc_out and out is not None)
        self.b, self.a, self.out = b, a, out
        self.fast = _INVERSE66[0]
        self.lean = lean
        self.owns_out = alloc_out
        self.NF, self.CF = norm_f(self.fast), conj_f_mul(self.fast)
        self.ac = _copy(b, a)
        self.N = b.alloc(6)
        self.NF.acc(b, a, self.ac, self.N)           # N = a^65
        self._chain_make()
        self.Wr = b.alloc(6)
        conj_mul().acc(b, self.N, self.C3, self.Wr)  # W = N^8 N2^-1 = N^-1
        if lean:
            self._chain_erase()
        if alloc_out:
            self.out = b.alloc(12)
        if self.out is not None:
            self.CF.acc(b, a, self.Wr, self.out)     # out = a^64 N^-1 = a^-1

    def _chain_make(self) -> None:
        """Nc, N2 = N^9, N2c and C3 = N2^-1, from the live N."""
        from vqcc.gf_circuits import linear_in_place
        b = self.b
        self.Nc = _copy(b, self.N)
        self.N2 = b.alloc(3)
        norm_k().acc(b, self.N, self.Nc, self.N2)    # N2 = N^9
        self.N2c = _copy(b, self.N2)
        self.C3 = b.alloc(3)
        if self.fast:
            inv_l().acc(b, self.N2c, self.N2, self.C3)   # N2^-1, three products
        else:
            cube_l().acc(b, self.N2c, self.N2, self.C3)  # N2^3
            linear_in_place(b, sq3_cols(), self.C3)      # N2^-1

    def _chain_erase(self) -> None:
        """Undo `_chain_make` by measurement (no Toffolis); N stays."""
        from vqcc.gf_circuits import linear_in_place
        b = self.b
        if self.fast:
            inv_l().erase(b, self.N2c, self.N2, self.C3)
        else:
            linear_in_place(b, sq3_inv_cols(), self.C3)
            cube_l().erase(b, self.N2c, self.N2, self.C3)
        _uncopy(b, self.N2, self.N2c)
        norm_k().erase(b, self.N, self.Nc, self.N2)
        _uncopy(b, self.N, self.Nc)

    def close(self, keep_out: bool = False) -> None:
        """Erase the intermediates, and out too unless keep_out."""
        b = self.b
        if self.out is not None and not keep_out:
            self.CF.erase(b, self.a, self.Wr, self.out, release=self.owns_out)
        if self.lean:
            self._chain_make()                       # W's erasure needs C3
        conj_mul().erase(b, self.N, self.C3, self.Wr)
        self._chain_erase()
        self.NF.erase(b, self.a, self.ac, self.N)
        _uncopy(b, self.a, self.ac)

    def close_selected(self, control: int) -> None:
        """Undo a selection between a and out, clear out, and close.

        The caller has applied CSWAP(control, a, out) since opening and
        finished every use of the selected words. The control, ac and Wr
        must still be unchanged. Their live values let us replace the
        inverse CSWAPs with measurements and Clifford corrections.
        Like close(), this restores a and leaves out allocated at zero.
        """
        if self.out is None:
            raise ValueError("close_selected requires an inverse output")
        b = self.b
        # F=ac, G=conj_f_mul(ac, Wr). After selection, a=F+c(F+G),
        # out=G+c(F+G). Keep S=F+G live to correct measuring a.
        for a, out, f in zip(self.a, self.out, self.ac):
            b.cx(a, out)                       # out = S
            m = b.hmr(a)                       # phase m(F+cS)
            b.z(f, cond=m)
            b.cz(control, out, cond=m)
            b.cx(f, out)                       # out = G
        self.CF.erase(b, self.ac, self.Wr, self.out, release=self.owns_out)
        for f, a in zip(self.ac, self.a):
            b.cx(f, a)                         # restore original a=F
        self.close(keep_out=True)              # out already cleared


def tower_inverse_acc(b: Builder, a: list[int], out: list[int]) -> None:
    """out ^= a^-1 (out starting at 0), intermediates erased: 78 Toffolis,
    against `gf_circuits.inverse_acc`'s 220."""
    TowerInverse(b, a, out).close(keep_out=True)
