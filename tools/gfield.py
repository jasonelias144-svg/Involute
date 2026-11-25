"""Shared finite-field arithmetic for our checkers (written by Claude).

Earlier checkers (packets 040 to 043) each carry their own copy of this
arithmetic and are left as they are, so that their recorded outputs stay
reproducible. New checkers import this module instead.

- Field(bits, mod): GF(2^bits) by exp/log tables; needs a primitive modulus.
- Quad(K, kappa): E = K[theta]/(theta^2 + theta + kappa), elements as pairs
  (x, y) meaning x + y*theta; irreducible exactly when Tr(kappa) = 1.
- Polynomials over K as lists of coefficients, lowest degree first.
- rank(): the rank of a matrix over K (Gaussian elimination).
- anf_degree(): the algebraic degree of a Boolean function given as a table.
"""
import numpy as np


class Field:
    def __init__(self, bits, mod):
        self.n, self.q, self.mod = bits, 1 << bits, mod
        self.exp, self.log = [0] * (2 * self.q), [0] * self.q
        x = 1
        for i in range(self.q - 1):
            self.exp[i] = x
            self.log[x] = i
            x <<= 1
            if x & self.q:
                x ^= mod
        assert len(set(self.exp[:self.q - 1])) == self.q - 1, "modulus not primitive"
        for i in range(self.q - 1, 2 * self.q):
            self.exp[i] = self.exp[i - (self.q - 1)]
        self._table = None

    def mul(self, a, b):
        return 0 if a == 0 or b == 0 else self.exp[self.log[a] + self.log[b]]

    def inv(self, a):
        assert a != 0
        return self.exp[(self.q - 1) - self.log[a]]

    def div(self, a, b):
        return self.mul(a, self.inv(b))

    def trace(self, a):
        t, x = 0, a
        for _ in range(self.n):
            t ^= x
            x = self.mul(x, x)
        assert t in (0, 1)
        return t

    def table(self):
        """The full multiplication table as a numpy array (small fields only)."""
        if self._table is None:
            assert self.q <= 4096
            t = np.zeros((self.q, self.q), dtype=np.int64)
            for a in range(1, self.q):
                for b in range(1, self.q):
                    t[a, b] = self.exp[self.log[a] + self.log[b]]
            self._table = t
        return self._table


class Quad:
    """E = K[theta]/(theta^2 + theta + kappa)."""

    def __init__(self, K, kappa):
        assert K.trace(kappa) == 1, "theta^2 + theta + kappa is reducible"
        self.K, self.kappa = K, kappa

    def add(self, u, v):
        return (u[0] ^ v[0], u[1] ^ v[1])

    def mul(self, u, v):
        K = self.K
        m0, m1 = K.mul(u[0], v[0]), K.mul(u[1], v[1])
        m2 = K.mul(u[0] ^ u[1], v[0] ^ v[1])            # three base products
        return (m0 ^ K.mul(self.kappa, m1), m2 ^ m0)

    def mul_schoolbook(self, u, v):
        K = self.K
        a, b, c, e = u[0], u[1], v[0], v[1]
        be = K.mul(b, e)
        return (K.mul(a, c) ^ K.mul(self.kappa, be), K.mul(a, e) ^ K.mul(b, c) ^ be)

    def conj(self, u):
        return (u[0] ^ u[1], u[1])

    def norm(self, u):
        a, b = u
        K = self.K
        return K.mul(a, a) ^ K.mul(a, b) ^ K.mul(self.kappa, K.mul(b, b))

    def inv(self, u):
        n = self.norm(u)
        ni = self.K.inv(n)
        c = self.conj(u)
        return (self.K.mul(c[0], ni), self.K.mul(c[1], ni))

    def div(self, u, v):
        return self.mul(u, self.inv(v))

    def at(self, p):
        """p(theta) for a polynomial p over K: its residue mod q, in E."""
        r = (0, 0)
        for c in reversed(p):
            r = self.add(self.mul(r, (0, 1)), (c, 0))
        return r


def pmul(K, a, b):
    if not a or not b:
        return []
    r = [0] * (len(a) + len(b) - 1)
    for i, x in enumerate(a):
        if x:
            for j, y in enumerate(b):
                r[i + j] ^= K.mul(x, y)
    return r


def padd(a, b):
    n = max(len(a), len(b))
    return [(a[i] if i < len(a) else 0) ^ (b[i] if i < len(b) else 0) for i in range(n)]


def pscale(K, c, a):
    return [K.mul(c, x) for x in a]


def peval(K, p, t):
    r = 0
    for c in reversed(p):
        r = K.mul(r, t) ^ c
    return r


def trim(p, n):
    return (list(p) + [0] * n)[:n]


def deg(p):
    d = -1
    for i, c in enumerate(p):
        if c:
            d = i
    return d


def pdivmod(K, a, b):
    """Quotient and remainder of a by b (b's leading coefficient nonzero)."""
    a = list(a)
    db = deg(b)
    assert db >= 0
    lead_inv = K.inv(b[db])
    qt = [0] * max(1, len(a) - db)
    for i in range(deg(a), db - 1, -1):
        c = K.mul(a[i], lead_inv)
        if c:
            qt[i - db] = c
            for j in range(db + 1):
                a[i - db + j] ^= K.mul(c, b[j])
    return qt, trim(a, db) if db > 0 else []


def lagrange(K, nodes, r):
    """Coefficients (lowest first, length len(nodes)) of the Lagrange polynomial for node r."""
    num, den = [1], 1
    for s, u in enumerate(nodes):
        if s != r:
            num = pmul(K, num, [u, 1])
            den = K.mul(den, nodes[r] ^ u)
    inv = K.inv(den)
    return trim([K.mul(c, inv) for c in num], len(nodes))


def interpolate(K, nodes, values):
    out = [0] * len(nodes)
    for r, v in enumerate(values):
        if v:
            out = padd(out, pscale(K, v, lagrange(K, nodes, r)))
    return trim(out, len(nodes))


def node_poly(K, nodes):
    m = [1]
    for u in nodes:
        m = pmul(K, m, [u, 1])
    return m


def rank(K, rows):
    """Rank over K of a matrix given as a list of rows."""
    m = [list(r) for r in rows]
    rk, cols = 0, (len(m[0]) if m else 0)
    for c in range(cols):
        piv = next((i for i in range(rk, len(m)) if m[i][c]), None)
        if piv is None:
            continue
        m[rk], m[piv] = m[piv], m[rk]
        inv = K.inv(m[rk][c])
        m[rk] = [K.mul(inv, x) for x in m[rk]]
        for i in range(len(m)):
            if i != rk and m[i][c]:
                f = m[i][c]
                m[i] = [x ^ K.mul(f, y) for x, y in zip(m[i], m[rk])]
        rk += 1
    return rk


def anf_degree(table):
    """Algebraic degree of a Boolean function given by its truth table (length 2^k)."""
    a = np.array(table, dtype=np.uint8) & 1
    n = len(a)
    step = 1
    while step < n:
        a = a.reshape(-1, 2 * step)
        a[:, step:] ^= a[:, :step]
        a = a.reshape(-1)
        step *= 2
    idx = np.nonzero(a)[0]
    if len(idx) == 0:
        return -1
    return int(max(bin(int(i)).count("1") for i in idx))
