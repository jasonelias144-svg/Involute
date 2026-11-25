"""Our own check of Gemini's theorem on inversion through towers (Claude).

Gemini answered (a) of brief 2026-11-25-4 (the answer is kept in
involute-records, not here): inverting in GF(2^12) by norms along a chain
of divisors 1 = d_0 | ... | d_k = 12, with products in GF(2^d) costing
mu_2(d) ANDs, the Frobenius free and an inverse in GF(8) costing 3, no
chain beats 66, and 1 | 3 | 6 | 12 is the cheapest. Every subfield of
GF(2^12) lives inside it, so every identity below is checked there, on
every element of the field concerned. This script checks:

1. each step's identity: the quadratic step (2->4, 3->6, 6->12), the cubic
   adjugate step (1->3, 2->6, 4->12), the quartic step 3->12 and the
   sextic step 2->12 (their exponent chains), and the base steps by
   Itoh-Tsujii chains (GF(16), GF(64), GF(2^12));
2. the two counting devices: x * x^Q as m squares and C(m, 2) products in
   GF(Q) (any GF(Q)-basis), and the dual-basis extraction of a norm with
   m products in GF(Q);
3. the shortest addition chains l(n) for n <= 11, by exhaustive search;
4. the Griesmer numbers quoted, and mu_2(3) >= 6 from the code bound;
5. every divisor chain's count, from the step costs, at mu_2(12) = 42 and
   34, the minimum, the runner-up, and the three stated inequalities.

    python3 tools/check_gemini_towers.py > result.json
"""
import itertools
import json
import os
import sys
from math import ceil, comb

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gfield import Field  # noqa: E402

L = Field(12, 0x1053)
out = {}


def pw(x, e):
    r, b = 1, x
    while e:
        if e & 1:
            r = L.mul(r, b)
        b = L.mul(b, b)
        e >>= 1
    return r


def frob(x, Q):
    """x^Q for Q a power of 2."""
    return pw(x, Q)


def subfield(d):
    Q = 1 << d
    return [z for z in range(L.q) if frob(z, Q) == z]


SUB = {d: subfield(d) for d in (1, 2, 3, 4, 6, 12)}
assert all(len(SUB[d]) == 1 << d for d in SUB)


def trace_down(z, d, n):
    """Tr from GF(2^n) to GF(2^d) of z (both inside L)."""
    Q, t, y = 1 << d, 0, z
    for _ in range(n // d):
        t ^= y
        y = frob(y, Q)
    return t


def element_of_degree(m, d):
    """Some element of GF(2^(md)) whose degree over GF(2^d) is m."""
    small = set().union(*[set(SUB[e * d]) for e in range(1, m) if m % e == 0 and e * d in SUB])
    return next(z for z in SUB[m * d] if z not in small)


# 1a. The quadratic step d -> 2d: x = u + v w, w^2 + w + g = 0, Tr(g) = 1.
quad = {}
for d in (1, 2, 3, 6):
    Q, F = 1 << d, SUB[d]
    g = next(z for z in F if trace_down(z, 1, d) == 1)
    w = next(z for z in SUB[2 * d] if L.mul(z, z) ^ z ^ g == 0)
    ok = True
    for u in F:
        for v in F:
            x = u ^ L.mul(v, w)
            xq = (u ^ v) ^ L.mul(v, w)
            n = L.mul(u, u) ^ L.mul(u, v) ^ L.mul(g, L.mul(v, v))
            ok &= frob(x, Q) == xq and L.mul(x, xq) == n and n in set(F)
            if x:
                ok &= n != 0 and L.mul(L.inv(n), xq) == L.inv(x)
    quad[f"{d}->{2*d}"] = {"elements": Q * Q, "conjugate_norm_inverse_hold": ok}
out["quadratic_step"] = quad

# 1b. The cubic step d -> 3d (3 does not divide d): a + b al + c al^2, al^3 = al + 1.
cubic = {}
al = next(z for z in SUB[3] if L.mul(L.mul(z, z), z) ^ z ^ 1 == 0)
for d in (1, 2, 4):
    Q, F = 1 << d, SUB[d]
    Fs = set(F)
    ok, cnt = True, 0
    for a in F:
        for b in F:
            for c in F:
                x = a ^ L.mul(b, al) ^ L.mul(c, L.mul(al, al))
                sq = lambda z: L.mul(z, z)  # noqa: E731
                y0 = sq(a) ^ sq(b) ^ sq(c) ^ L.mul(b, c)
                y1 = sq(c) ^ L.mul(a, b)
                y2 = sq(b) ^ sq(c) ^ L.mul(a, c)
                y = y0 ^ L.mul(y1, al) ^ L.mul(y2, L.mul(al, al))
                n = L.mul(a, y0) ^ L.mul(b, y2) ^ L.mul(c, y1)
                ok &= L.mul(x, y) == n and n in Fs
                ok &= y == L.mul(frob(x, Q), frob(x, Q * Q))
                if x:
                    ok &= n != 0 and L.mul(L.inv(n), y) == L.inv(x)
                cnt += 1
    cubic[f"{d}->{3*d}"] = {"elements": cnt, "adjugate_row_norm_inverse_hold": ok}
out["cubic_step"] = cubic

# 1c. The quartic step 3 -> 12 and the sextic step 2 -> 12: their exponent chains.
ok4 = ok6 = True
for x in range(1, L.q):
    Q = 8
    u = L.mul(x, frob(x, Q))
    y = L.mul(frob(x, Q), frob(u, Q * Q))
    ok4 &= y == pw(x, Q + Q**2 + Q**3) and L.mul(x, y) in set(SUB[3])
    Q = 4
    u2 = L.mul(x, frob(x, Q))
    u4 = L.mul(u2, frob(u2, Q * Q))
    y = frob(L.mul(x, frob(u4, Q)), Q)
    ok6 &= y == pw(x, sum(Q**i for i in range(1, 6))) and L.mul(x, y) in set(SUB[2])
out["quartic_step_3_12"] = {"elements": L.q - 1, "chain_gives_x_to_r_minus_1": ok4}
out["sextic_step_2_12"] = {"elements": L.q - 1, "chain_gives_x_to_r_minus_1": ok6}

# 1d. The base steps by Itoh-Tsujii chains: x^(2^(m-1) - 1), then a square.
CHAINS = {4: [1, 2, 3], 6: [1, 2, 4, 5], 12: [1, 2, 4, 5, 10, 11]}
base = {}
for m, ch in CHAINS.items():
    ok, prods = True, None
    for x in SUB[m]:
        if not x:
            continue
        have = {1: x}  # e -> x^(2^e - 1)
        prods = 0
        for e in ch[1:]:
            a = next((a for a in have if e - a in have), None)
            if a is None:
                ok = False
                break
            b = e - a
            have[e] = L.mul(frob(have[a], 1 << b), have[b])
            prods += 1
        ok &= m - 1 in have and L.mul(have[m - 1], have[m - 1]) == L.inv(x)
    base[str(m)] = {"chain": ch, "products": prods, "inverse_holds": ok}
out["base_steps"] = base


# 2. The counting devices, in an explicit GF(Q)-basis of GF(Q^m).
def basis_tools(d, m):
    """Basis 1, t, ..., t^(m-1) of GF(2^(dm)) over GF(2^d); coordinates by an
    F_2-linear solve; lam = the coordinate of 1."""
    F = SUB[d]
    t = element_of_degree(m, d)
    beta = [pw(t, i) for i in range(m)]
    fbasis = []
    span = {0}
    for z in F:
        if z not in span:
            fbasis.append(z)
            span |= {s ^ z for s in span}
    gens = [(i, j, L.mul(fbasis[j], beta[i])) for i in range(m) for j in range(d)]
    # table: each element of GF(2^(dm)) -> its coordinate vector (x_0..x_{m-1}) in F
    table = {}
    for bits in range(1 << (d * m)):
        z, co = 0, [0] * m
        for k, (i, j, g) in enumerate(gens):
            if bits >> k & 1:
                z ^= g
                co[i] ^= fbasis[j]
        table[z] = co
    assert len(table) == 1 << (d * m)
    return beta, table


devices = {}
for d, m in ((1, 4), (1, 6), (2, 3), (3, 2), (3, 4), (2, 6), (6, 2), (4, 3)):
    Q = 1 << d
    beta, co = basis_tools(d, m)
    lam = lambda z: co[z][0]  # noqa: E731
    r = sum(Q**i for i in range(m))
    ok_pair = ok_dual = True
    for x in SUB[d * m]:
        xs = co[x]
        # x * x^Q = sum_i x_i^2 b_i b_i^Q + sum_{i<j} x_i x_j (b_i b_j^Q + b_j b_i^Q)
        s = 0
        for i in range(m):
            s ^= L.mul(L.mul(xs[i], xs[i]), L.mul(beta[i], frob(beta[i], Q)))
        for i, j in itertools.combinations(range(m), 2):
            s ^= L.mul(L.mul(xs[i], xs[j]), L.mul(beta[i], frob(beta[j], Q)) ^ L.mul(beta[j], frob(beta[i], Q)))
        ok_pair &= s == L.mul(x, frob(x, Q))
        # N(x) = sum_i x_i * lam(b_i y), y = x^(r-1): m products in GF(Q)
        y = pw(x, r - 1)
        n = 0
        for i in range(m):
            n ^= L.mul(xs[i], lam(L.mul(beta[i], y)))
        ok_dual &= n == L.mul(x, y) == pw(x, r)
    devices[f"Q=2^{d},m={m}"] = {
        "x_times_xQ_by_squares_and_C(m,2)_products": ok_pair,
        "pair_products": comb(m, 2),
        "norm_by_dual_basis_m_products": ok_dual}
out["counting_devices"] = devices


# 3. Shortest addition chains, exhaustively (iterative deepening over chains).
def l_chain(n):
    if n == 1:
        return 0
    for depth in range(1, n):
        def go(ch):
            if ch[-1] == n:
                return True
            if len(ch) - 1 == depth or ch[-1] << (depth - len(ch) + 1) < n:
                return False
            nxt = sorted({a + b for a in ch for b in ch if ch[-1] < a + b <= n}, reverse=True)
            return any(go(ch + [s]) for s in nxt)
        if go([1]):
            return depth


out["addition_chains"] = {str(n): l_chain(n) for n in range(1, 12)}


# 4. Griesmer numbers.
def griesmer(k, dist):
    return sum(ceil(dist / 2**i) for i in range(k))


out["griesmer"] = {
    "subfield_times_field_d2": {str(m): [griesmer(2, 2 * m), 3 * m] for m in range(1, 7)},
    "(d,m)=(3,2),(4,3),(6,2)": [griesmer(3, 6), griesmer(4, 12), griesmer(6, 12)],
    "mu_2(3) >= g(3,3)": griesmer(3, 3),
    "mu_2(6) >= g(6,6)": griesmer(6, 6)}


# 5. Every chain's count from the step costs.
def step(d, m, mu):
    if d == 1:
        return {2: 0, 3: 3, 4: 2 * mu[4], 6: 3 * mu[6], 12: 5 * mu[12]}[m]
    if m == 2:
        return 3 * mu[d]
    if m == 3:
        return 9 * mu[d]
    if (d, m) == (3, 4):
        return min(6 * mu[3], mu[12]) + mu[12] + 8 * mu[3]
    if (d, m) == (2, 6):
        return min(15 * mu[2], mu[12]) + 2 * mu[12] + 12 * mu[2]
    raise ValueError((d, m))


def chains(n=12):
    def go(c):
        if c[-1] == n:
            yield c
            return
        for e in (2, 3, 4, 6, 12):
            if e > c[-1] and e % c[-1] == 0 and n % e == 0:
                yield from go(c + [e])
    return list(go([1]))


GEMINI = {  # their table: (value at mu_2(12) = 42, value at 34)
    "1|3|6|12": (66, 66), "1|2|6|12": (72, 72), "1|6|12": (90, 90),
    "1|2|4|12": (90, 90), "1|4|12": (99, 99), "1|3|12": (129, 119),
    "1|2|12": (162, 138), "1|12": (210, 170)}
table = {}
for col, m12 in enumerate((42, 34)):
    mu = {1: 1, 2: 3, 3: 6, 4: 9, 6: 15, 12: m12}
    costs = {"|".join(map(str, c)): sum(step(a, b // a, mu) for a, b in zip(c, c[1:])) for c in chains()}
    ranked = sorted(costs.items(), key=lambda kv: kv[1])
    table[f"mu_2(12)={m12}"] = {"chains": len(costs), "costs": costs,
                                "minimum": ranked[0], "runner_up": ranked[1],
                                "unique_minimum": ranked[0][1] < ranked[1][1],
                                "matches_gemini": costs == {k: v[col] for k, v in GEMINI.items()}}
out["chain_table"] = table
mu = {2: 3, 3: 6, 4: 9, 6: 15}
out["stated_inequalities"] = [
    1 + mu[3] < min(3 * mu[2], mu[6]),
    1 + mu[3] + mu[6] < mu[2] + 3 * mu[4],
    all(3 * mu[6] < 5 * mu[3] + min(6 * mu[3], m12) + m12 for m12 in range(34, 43))]

print(json.dumps(out, indent=1, sort_keys=True))
