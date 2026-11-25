"""Checks of Gemini's answer to brief 2026-11-25-13 (written by Claude).

Gemini's Theorem: no bilinear algorithm for GF(2^12) over GF(2) of length 41
or less exists in these families:
  1. subfield towers through GF(8), GF(16), GF(64): 6*7 = 42, 9*5 = 45, 15*3 = 45;
  2. (a lemma) mu_q(F_{q^d}[t]/t^u) >= mu_q(d) + 2d(u - 1);
  3. (a lemma) on any curve over F2, B1 + B2 <= 2g + 4; over F4, B1 <= (8g + 19)/3;
  4. Chudnovsky-type algorithms with non-special divisors, over F2 (>= 42) and
     over F4 for F_{4^6} (>= 14 products in F4, so >= 42 over F2).

Nothing of Gemini's is run. What this computes, in our own code:
  part 1: Winograd's condition for the inner fields; the 6*7 tower built and
          checked as a tensor (42 terms);
  part 2: the lemma's proof run as a construction: from a real algorithm for
          F_{2^d}[t]/t^u (found by our flip walk) it builds one for
          F_{2^d}[t]/t^(u-1) with 2d fewer terms, and we check every result;
          the walk's shortest lengths beside the bound; an exhaustive check
          that F2[t]/t^3 needs 5 products;
  part 3: the trigonometric identities in exact arithmetic, the inequalities in
          fractions, and place counts on every smooth hyperelliptic curve over
          F2 of genus 1 to 4 and over F4 of genus 1 (with a sample at genus 2);
  part 4: the arithmetic, and the P^1/F4 algorithm for F_{4^6} with 14 products
          in F4, built and checked, then composed with Karatsuba's 3 to a
          42-term algorithm over F2, checked as a tensor.

    python3 tools/check_gemini_towers42.py [OUT.json]
"""
import json
import os
import random
import sys
from fractions import Fraction as Fr
from itertools import combinations, product

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import flip_tensor  # noqa: E402
from gfield import Field, deg, lagrange, node_poly, padd, pdivmod, pmul  # noqa: E402

MODS = {1: 0b11, 2: 0b111, 3: 0b1011, 4: 0b10011, 5: 0b100101, 6: 0b1000011}


def par(v):
    return bin(v).count("1") & 1


# ---------------------------------------------------------------- polynomials
def pnorm(p):
    p = list(p)
    while p and p[-1] == 0:
        p.pop()
    return p


def pmod(K, a, m):
    return pnorm(pdivmod(K, a, m)[1]) if deg(a) >= deg(m) else pnorm(a)


def pgcd(K, a, b):
    a, b = pnorm(a), pnorm(b)
    while b:
        a, b = b, pmod(K, a, b)
    return a


def ppow_frob(K, m, times):
    """X^(2^times) mod m, by repeated squaring."""
    r = [0, 1]
    for _ in range(times):
        r = pmod(K, pmul(K, r, r), m)
    return r


def irreducible(K, P):
    """Rabin's test for a monic P of degree n over K = GF(2^k)."""
    n, k = deg(P), K.n
    X = [0, 1]
    if pnorm(padd(ppow_frob(K, P, k * n), X)):
        return False
    for r in {p for p in range(2, n + 1) if n % p == 0 and all(p % s for s in range(2, p))}:
        g = pgcd(K, P, padd(ppow_frob(K, P, k * (n // r)), X))
        if deg(g) > 0:
            return False
    return True


def first_irreducible(K, n):
    for tail in product(range(K.q), repeat=n):
        P = list(tail) + [1]
        if P[0] and irreducible(K, P):
            return P
    raise ValueError


def pack(coeffs, bits):
    v = 0
    for i, c in enumerate(coeffs):
        v |= c << (bits * i)
    return v


def unpack(v, bits, n):
    return [(v >> (bits * i)) & ((1 << bits) - 1) for i in range(n)]


def ext_mul(K, P):
    """Multiplication in K[X]/P on packed integers."""
    n = deg(P)

    def mul(x, y):
        z = pmod(K, pmul(K, unpack(x, K.n, n), unpack(y, K.n, n)), P)
        return pack(z, K.n)
    return mul


def tensor_ok(terms, nl, nr, mul):
    """Exact: the terms compute the bilinear map mul (checked on every pair of basis vectors)."""
    for i in range(nl):
        for j in range(nr):
            acc = 0
            for a, b, c in terms:
                if a >> i & 1 and b >> j & 1:
                    acc ^= c
            if acc != mul(1 << i, 1 << j):
                return False
    return True


def karatsuba_field(K):
    """Karatsuba's symmetric algorithm for GF(2^n), n = 2 or 3: (mask, mask, product) triples."""
    n = K.n
    if n == 2:
        pairs = [(0b01, [0, 1]), (0b10, [1, 2]), (0b11, [1])]
    elif n == 3:
        pairs = [(0b001, [0, 1, 2]), (0b010, [1, 2, 3]), (0b100, [2, 3, 4]),
                 (0b011, [1]), (0b101, [2]), (0b110, [3])]
    else:
        raise ValueError
    # the products a_i b_i and (a_i + a_j)(b_i + b_j), each sent to its powers of alpha
    out = []
    for m, powers in pairs:
        c = 0
        for p in powers:
            c ^= K.exp[p]
        out.append((m, m, c))
    return out


def compose(inner, outer, K, n_out):
    """outer: terms (phi, psi, w) over K (lists of K-coefficients); inner: F2-terms for K.
    Returns F2-terms (masks over n_out*K.n bits) for the composite."""
    k = K.n
    terms = []
    for phi, psi, w in outer:
        for m1, m2, c in inner:
            A = B = 0
            for i in range(n_out):
                for b in range(k):
                    if par(m1 & K.mul(1 << b, phi[i])):
                        A |= 1 << (k * i + b)
                    if par(m2 & K.mul(1 << b, psi[i])):
                        B |= 1 << (k * i + b)
            C = pack([K.mul(c, x) for x in w], k)
            if A and B and C:
                terms.append((A, B, C))
    return terms


def outer_ok(K, P, outer):
    """Exact over K: sum phi_i psi_j w = X^(i+j) mod P on the K-basis."""
    n = deg(P)
    for i in range(n):
        for j in range(n):
            acc = [0] * n
            for phi, psi, w in outer:
                s = K.mul(phi[i], psi[j])
                if s:
                    acc = [a ^ K.mul(s, x) for a, x in zip(acc, w)]
            target = pmod(K, [0] * (i + j) + [1], P)
            if acc != (target + [0] * n)[:n]:
                return False
    return True


# ---------------------------------------------------------------- part 1
def winograd(q, m):
    return m <= Fr(q, 2) + 1


def tower_8_4():
    """F_{8^4} over F8 by 7-point interpolation (6 finite points and infinity), then GF(8) by Karatsuba (6)."""
    K = Field(3, MODS[3])
    P = first_irreducible(K, 4)
    nodes = [0, 1, 2, 3, 4, 5]
    outer = []
    for r, a in enumerate(nodes):
        form = [1] + [K.exp[(K.log[a] * i) % 7] if a else 0 for i in range(1, 4)]
        w = pmod(K, lagrange(K, nodes, r), P)
        outer.append((form, form, (w + [0] * 4)[:4]))
    w = pmod(K, node_poly(K, nodes), P)
    outer.append(([0, 0, 0, 1], [0, 0, 0, 1], (w + [0] * 4)[:4]))
    inner = karatsuba_field(K)
    terms = compose(inner, outer, K, 4)
    return dict(modulus_F8=MODS[3], quartic=P, quartic_irreducible=irreducible(K, P),
                outer_length=len(outer), outer_exact=outer_ok(K, P, outer),
                inner_length=len(inner),
                inner_exact=tensor_ok(inner, 3, 3, K.mul),
                length=len(terms), exact=tensor_ok(terms, 12, 12, ext_mul(K, P))), terms


def part1():
    cases = []
    for d, q, m, inner_mu, src in [(3, 8, 4, 6, "Griesmer g_2(3,3) = 6 and Karatsuba's 6 (here)"),
                                   (4, 16, 3, 9, "the survey's Table 1, mu_2(4) = 9"),
                                   (6, 64, 2, 15, "the survey's Table 1, mu_2(6) = 15"),
                                   (2, 4, 6, 3, "Karatsuba's 3")]:
        w = winograd(q, m)
        outer = 2 * m - 1 if w else None
        cases.append(dict(d=d, outer_field=q, outer_degree=m, winograd_equality=w,
                          outer_mu=outer if w else "2m-1 = %d is not reached; 12 <= mu_4(6) <= 14" % (2 * m - 1),
                          inner_mu=inner_mu, inner_source=src,
                          product=(inner_mu * outer) if w else [inner_mu * 12, inner_mu * 14]))
    built, _ = tower_8_4()
    return dict(cases=cases, tower_8_4_built=built,
                griesmer_g4_6_6=sum(-(-6 // 4 ** i) for i in range(6)))


# ---------------------------------------------------------------- part 2
def local_mul(d, u):
    K = Field(d, MODS[d]) if d > 1 else None

    def mul(x, y):
        xs, ys = unpack(x, d, u), unpack(y, d, u)
        z = [0] * u
        for i in range(u):
            if xs[i]:
                for j in range(u - i):
                    if ys[j]:
                        z[i + j] ^= K.mul(xs[i], ys[j]) if K else (xs[i] & ys[j])
        return pack(z, d)
    return mul


def schoolbook(n, mul):
    out = []
    for i in range(n):
        for j in range(n):
            c = mul(1 << i, 1 << j)
            if c:
                out.append((1 << i, 1 << j, c))
    return out


def basis_pick(vectors, idx, want):
    """Indices (from idx) of `want` vectors that are linearly independent over F2; None if fewer exist."""
    pivots, chosen = {}, []
    for i in idx:
        v = vectors[i]
        while v:
            h = v.bit_length() - 1
            if h in pivots:
                v ^= pivots[h]
            else:
                pivots[h] = v
                chosen.append(i)
                break
        if len(chosen) == want:
            return chosen
    return None


def solve_top(rows, rhs, d):
    """Solve for v (d bits) with par(rows[k] & v) = rhs[k] for k < d (rows independent)."""
    aug = [(rows[k], rhs[k]) for k in range(d)]
    for col in range(d):
        piv = next(k for k in range(col, d) if aug[k][0] >> col & 1)
        aug[col], aug[piv] = aug[piv], aug[col]
        for k in range(d):
            if k != col and aug[k][0] >> col & 1:
                aug[k] = (aug[k][0] ^ aug[col][0], aug[k][1] ^ aug[col][1])
    return sum(aug[k][1] << k for k in range(d))


def reduce_once(terms, d, u):
    """Gemini's radical reduction, as a construction: an algorithm for F_{2^d}[t]/t^u of length r
    gives one for F_{2^d}[t]/t^(u-1) of length at most r - 2d. Returns (terms, report)."""
    sh = d * (u - 1)
    low = (1 << sh) - 1
    T = list(terms)
    S1 = basis_pick([a >> sh for a, _, _ in T], range(len(T)), d)
    if S1 is None:
        return None, "the phi_i on I do not span"
    R1 = [i for i in range(len(T)) if i not in S1]
    S2 = basis_pick([b >> sh for _, b, _ in T], R1, d)
    if S2 is None:
        return None, "the psi_i on I outside S1 do not span"
    keep = [i for i in R1 if i not in S2]

    def lift(forms):
        """For each basis vector e_k of A/I: its preimage in W = common kernel of the forms."""
        rows = [f >> sh for f in forms]
        out = []
        for k in range(sh):
            rhs = [par(f & low & (1 << k)) for f in forms]
            out.append((1 << k) | (solve_top(rows, rhs, d) << sh))
        return out
    L1 = lift([T[i][0] for i in S1])
    L2 = lift([T[i][1] for i in S2])
    assert all(par(T[i][0] & x) == 0 for i in S1 for x in L1)
    assert all(par(T[i][1] & y) == 0 for i in S2 for y in L2)
    new = []
    for i in keep:
        a, b, c = T[i]
        a2 = sum(par(a & L1[k]) << k for k in range(sh))
        b2 = sum(par(b & L2[k]) << k for k in range(sh))
        c2 = c & low
        if a2 and b2 and c2:
            new.append((a2, b2, c2))
    return new, "ok"


def walk_lengths(d, u, seed, steps):
    n, mul = d * u, local_mul(d, u)
    rng = random.Random(seed)
    w = flip_tensor.Walk([list(t) for t in schoolbook(n, mul)], rng)
    found = {}
    for _ in range(steps):
        if not w.flip():
            w.plus()
        L = len(w)
        if L not in found or rng.random() < 0.002:
            found[L] = [tuple(t) for t in w.terms.values()]
    return found


def rank_at_most(slices, nl, nr, r):
    """Exhaustive: is the tensor with these output slices (nl x nr matrices as row-major bit masks)
    of rank <= r over F2? (some r rank-one matrices span a space holding every slice)"""
    ones = sorted({sum(((a >> i & 1) & (b >> j & 1)) << (i * nr + j) for i in range(nl) for j in range(nr))
                   for a in range(1, 1 << nl) for b in range(1, 1 << nr)})
    target = [s for s in slices if s]
    for S in combinations(ones, r):
        span = {0}
        for m in S:
            span |= {x ^ m for x in span}
        if all(s in span for s in target):
            return True
    return False


def slices_of(n, mul):
    out = []
    for k in range(n):
        s = 0
        for i in range(n):
            for j in range(n):
                if mul(1 << i, 1 << j) >> k & 1:
                    s |= 1 << (i * n + j)
        out.append(s)
    return out


MU2 = {1: 1, 2: 3, 3: 6, 4: 9}
RAMBAUD_SYM = {(1, 2): 3, (1, 3): 5, (1, 4): 8, (2, 2): 9, (2, 3): 15, (3, 2): 16, (4, 2): 24}


def part2(steps=400000):
    rows, reductions = [], dict(runs=0, ok=0, failures=[], starts_checked=0, starts_valid=0)
    for d, u in [(1, 2), (1, 3), (1, 4), (2, 2), (2, 3), (3, 2), (4, 2)]:
        bound = MU2[d] + 2 * d * (u - 1)
        found = walk_lengths(d, u, seed=d * 10 + u, steps=steps)
        mul = local_mul(d, u)
        for terms in found.values():                     # every algorithm the walk kept is checked
            reductions["starts_checked"] += 1
            reductions["starts_valid"] += tensor_ok(terms, d * u, d * u, mul)
        shortest = min(found)
        for L, terms in sorted(found.items())[:6]:
            cur, uu, length_ok = list(terms), u, True
            reductions["runs"] += 1
            while uu > 1:
                start = len(cur)
                cur, why = reduce_once(cur, d, uu)
                if cur is None or not tensor_ok(cur, d * (uu - 1), d * (uu - 1), local_mul(d, uu - 1)):
                    reductions["failures"].append(dict(d=d, u=uu, length=start, why=why))
                    length_ok = False
                    break
                length_ok = length_ok and len(cur) <= start - 2 * d
                uu -= 1
            if length_ok and cur is not None and len(cur) >= MU2[d]:
                reductions["ok"] += 1
        rows.append(dict(d=d, u=u, dim=d * u, gemini_bound=bound, alder_strassen=2 * d * u - 1,
                         walk_shortest=shortest, walk_steps=steps,
                         rambaud_sym_upper=RAMBAUD_SYM.get((d, u)),
                         consistent=shortest >= bound))
    ex = dict(algebra="F2[t]/t^3", rank_at_most_4=rank_at_most(slices_of(3, local_mul(1, 3)), 3, 3, 4),
              algebra2="F2[t]/t^2", rank_at_most_2=rank_at_most(slices_of(2, local_mul(1, 2)), 2, 2, 2))
    g2 = [dict(d=d, griesmer=sum(-(-d // 2 ** i) for i in range(d)), two_d=2 * d) for d in range(3, 13)]
    return dict(table=rows, reductions=reductions, exhaustive=ex, griesmer_ge_2d=g2,
                all_griesmer_ge_2d=all(r["griesmer"] >= r["two_d"] for r in g2))


# ---------------------------------------------------------------- part 3
class R2:
    """Exact numbers a + b*sqrt(2) with rational a, b."""
    def __init__(self, a, b=0):
        self.a, self.b = Fr(a), Fr(b)

    def __add__(self, o):
        o = o if isinstance(o, R2) else R2(o)
        return R2(self.a + o.a, self.b + o.b)

    def __mul__(self, o):
        o = o if isinstance(o, R2) else R2(o)
        return R2(self.a * o.a + 2 * self.b * o.b, self.a * o.b + self.b * o.a)

    def __eq__(self, o):
        o = o if isinstance(o, R2) else R2(o)
        return self.a == o.a and self.b == o.b

    def over_sqrt2(self):
        return R2(self.b, self.a / 2)

    def __str__(self):
        if self.b == 0:
            return str(self.a)
        return "%s + %s*sqrt2" % (self.a, self.b) if self.a else "%s*sqrt2" % self.b


def ppoly_add(p, q):
    out = dict(p)
    for k, v in q.items():
        out[k] = out.get(k, R2(0)) + v
    return {k: v for k, v in out.items() if not v == 0}


def ppoly_mul(p, q):
    out = {}
    for i, u in p.items():
        for j, v in q.items():
            out[i + j] = out.get(i + j, R2(0)) + u * v
    return {k: v for k, v in out.items() if not v == 0}


def trig_checks():
    """Each f as a polynomial in c = cos(theta), with cos(m theta) its Chebyshev polynomial; exact in Q(sqrt 2)."""
    s2 = R2(0, 1)
    cos = {0: {0: R2(1)}, 1: {1: R2(1)}, 2: {2: R2(2), 0: R2(-1)}, 3: {3: R2(4), 1: R2(-3)},
           4: {4: R2(8), 2: R2(-8), 0: R2(1)}}
    claims = {
        "f1": ({0: R2(1), 1: R2(4) * s2}, {0: R2(17), 1: R2(8) * s2, 2: R2(16)}, 2),
        "f2": (ppoly_add({0: R2(2), 1: R2(3) * s2}, ppoly_mul({0: R2(2)}, cos[2])),
               {0: R2(15), 1: R2(18) * s2, 2: R2(17), 3: R2(6) * s2, 4: R2(2)}, 2),
        "f3": ({0: R2(1), 1: R2(1)}, {0: R2(Fr(3, 2)), 1: R2(2), 2: R2(Fr(1, 2))}, 4),
    }
    out = {}
    for name, (base, coeffs, q) in claims.items():
        sq = ppoly_mul(base, base)
        rhs = {}
        for m, v in coeffs.items():
            rhs = ppoly_add(rhs, ppoly_mul({0: v}, cos[m]))
        ident = ppoly_add(sq, ppoly_mul({0: R2(-1)}, rhs)) == {}
        w = {}
        for m, v in coeffs.items():
            if m:
                x = v
                for _ in range(m):
                    x = x.over_sqrt2() if q == 2 else x * R2(Fr(1, 2))
                w[m] = str(x)
        out[name] = dict(identity=ident, q=q, c0=str(coeffs[0]), w=w)
    return out


def explicit_bounds(gmax=400):
    """B-coefficients of sum w_m N_m and the right-hand sides, in fractions; the floors by genus."""
    def coeffs(w, M):
        # N_m = sum_{d | m} d B_d
        b = {}
        for m in range(1, M + 1):
            for d in range(1, m + 1):
                if m % d == 0:
                    b[d] = b.get(d, 0) + w.get(m, 0) * d
        return b
    w1 = {1: Fr(8), 2: Fr(8)}
    w2 = {1: Fr(18), 2: Fr(17, 2), 3: Fr(3), 4: Fr(1, 2)}
    w3 = {1: Fr(1), 2: Fr(1, 8)}
    b1, b2, b3 = coeffs(w1, 2), coeffs(w2, 4), coeffs(w3, 2)
    rhs1 = lambda g: 2 * g * 17 + w1[1] * 3 + w1[2] * 5                      # noqa: E731
    rhs2 = lambda g: 2 * g * 15 + w2[1] * 3 + w2[2] * 5 + w2[3] * 9 + w2[4] * 17   # noqa: E731
    rhs3 = lambda g: 2 * g * Fr(3, 2) + w3[1] * 5 + w3[2] * 17               # noqa: E731
    f2_ok = all(min(rhs1(g) / 16, rhs2(g) / 18) < 2 * g + 5 for g in range(gmax))
    f4_ok = all(rhs3(g) / b3[1] == Fr(8 * g + 19, 3) for g in range(gmax))
    return dict(f1_B_coeffs={k: str(v) for k, v in b1.items()}, f1_rhs="34g + %s" % rhs1(0),
                f2_B_coeffs={k: str(v) for k, v in b2.items()}, f2_rhs="30g + %s" % rhs2(0),
                f3_B_coeffs={k: str(v) for k, v in b3.items()}, f3_rhs="3g + %s" % rhs3(0),
                B1_plus_B2_le_2g_plus_4_for_every_g_below=gmax if f2_ok else None,
                f1_alone_enough_up_to_g=max(g for g in range(gmax) if rhs1(g) / 16 < 2 * g + 5),
                f3_gives_8g_plus_19_over_3=f4_ok)


def hyper_count(K, sub, h, f, g):
    """B1, B2 of the curve y^2 + h y = f over the subfield `sub` (its elements, a list) of K,
    or None if the weighted projective model is singular. Counts points over sub and its quadratic
    extension, which must also lie in K."""
    def ev(p, x):
        r = 0
        for c in reversed(p):
            r = K.mul(r, x) ^ c
        return r

    def dvt(p):
        return pnorm([p[i + 1] if (i + 1) % 2 else 0 for i in range(len(p) - 1)])
    h, f = pnorm(h), pnorm(f)
    if not h:
        return None
    hd, fd = dvt(h), dvt(f)
    s = pnorm(padd(pmul(K, pmul(K, hd, hd), f), pmul(K, fd, fd)))
    if deg(pgcd(K, h, s)) > 0:
        return None
    hc = lambda i: h[i] if i < len(h) else 0       # noqa: E731
    fc = lambda i: f[i] if i < len(f) else 0       # noqa: E731
    if hc(g + 1) == 0 and K.mul(K.mul(hc(g), hc(g)), fc(2 * g + 2)) ^ K.mul(fc(2 * g + 1), fc(2 * g + 1)) == 0:
        return None
    counts = []
    for field in (sub, quad_ext(K, sub)):
        m = (len(field)).bit_length() - 1

        def tr(c):
            t, x = 0, c
            for _ in range(m):
                t ^= x
                x = K.mul(x, x)
            return t
        N = 0
        for x in field:
            hx, fx = ev(h, x), ev(f, x)
            if hx == 0:
                N += 1
            else:
                N += 2 if tr(K.mul(fx, K.inv(K.mul(hx, hx)))) == 0 else 0
        a, b = hc(g + 1), fc(2 * g + 2)
        N += 1 if a == 0 else (2 if tr(K.mul(b, K.inv(K.mul(a, a)))) == 0 else 0)
        counts.append(N)
    N1, N2 = counts
    return N1, (N2 - N1) // 2


def quad_ext(K, sub):
    """The elements of the quadratic extension of `sub` inside K."""
    q = len(sub)
    return [x for x in range(K.q) if x == 0 or (K.log[x] * q * q) % (K.q - 1) == K.log[x] % (K.q - 1)]


def direct_count(Km, h, f, g):
    """N over the whole field Km (coefficients 0 or 1): every (x, y) tried, plus the points at infinity."""
    def ev(p, x):
        r = 0
        for c in reversed(p):
            r = Km.mul(r, x) ^ c
        return r
    N = sum(1 for x in range(Km.q) for y in range(Km.q)
            if Km.mul(y, y) ^ Km.mul(ev(h, x), y) == ev(f, x))
    a = h[g + 1] if g + 1 < len(h) else 0
    b = f[2 * g + 2] if 2 * g + 2 < len(f) else 0
    N += sum(1 for Y in range(Km.q) if Km.mul(Y, Y) ^ Km.mul(a, Y) == b)
    return N


def zeta_selftest(n=60, seed=9):
    """Our counting, tested: for genus-2 curves over F2, N1 and N2 fix the zeta function; the N3 and N4
    it predicts must match direct counts over GF(8) and GF(16)."""
    rng, K4 = random.Random(seed), Field(2, MODS[2])
    fields = {m: Field(m, MODS[m]) for m in (1, 2, 3, 4)}
    tested = agree = 0
    while tested < n:
        h = [rng.randrange(2) for _ in range(4)]
        f = [rng.randrange(2) for _ in range(7)]
        if hyper_count(K4, [0, 1], h, f, 2) is None:
            continue
        N = {m: direct_count(fields[m], h, f, 2) for m in (1, 2, 3, 4)}
        q = 2
        s1, s2 = q + 1 - N[1], q * q + 1 - N[2]
        c1 = -s1
        c2 = Fr(s1 * s1 - s2, 2)
        c3, c4 = q * c1, q * q
        s3 = -(c1 * s2 + c2 * s1 + 3 * c3)
        s4 = -(c1 * s3 + c2 * s2 + c3 * s1 + 4 * c4)
        b1, b2 = hyper_count(K4, [0, 1], h, f, 2)
        tested += 1
        agree += (q**3 + 1 - s3 == N[3] and q**4 + 1 - s4 == N[4] and (b1, b2) == (N[1], (N[2] - N[1]) // 2))
    return dict(curves=tested, agree=agree)


def part3(sample_g2_f4=40000, seed=5):
    out = dict(trig=trig_checks(), explicit=explicit_bounds(), counting_selftest=zeta_selftest())
    K = Field(2, MODS[2])                      # F4 holds F2 and its quadratic extension
    F2 = [0, 1]
    curves = []
    for g in range(1, 5):
        best, n, viol, maxb1 = (0, None), 0, 0, 0
        for hb in range(1, 1 << (g + 2)):
            h = [(hb >> i) & 1 for i in range(g + 2)]
            for fb in range(1 << (2 * g + 3)):
                f = [(fb >> i) & 1 for i in range(2 * g + 3)]
                r = hyper_count(K, F2, h, f, g)
                if r is None:
                    continue
                n += 1
                B1, B2 = r
                viol += B1 + B2 > 2 * g + 4
                maxb1 = max(maxb1, B1)
                if B1 + B2 > best[0]:
                    best = (B1 + B2, dict(h=h, f=f, B1=B1, B2=B2))
        curves.append(dict(base="F2", genus=g, smooth_models=n, max_B1=maxb1, max_B1_plus_B2=best[0],
                           bound=2 * g + 4, violations=viol, example=best[1]))
    K16 = Field(4, MODS[4])
    F4 = [0, 1, K16.exp[5], K16.exp[10]]
    rng = random.Random(seed)
    for g, mode in [(1, "all"), (2, "sample")]:
        best, n, viol = (0, None), 0, 0
        nh, nf = g + 2, 2 * g + 3
        if mode == "all":
            it = ((h, f) for h in product(F4, repeat=nh) for f in product(F4, repeat=nf))
        else:
            it = (([rng.choice(F4) for _ in range(nh)], [rng.choice(F4) for _ in range(nf)])
                  for _ in range(sample_g2_f4))
        for h, f in it:
            r = hyper_count(K16, F4, list(h), list(f), g)
            if r is None:
                continue
            n += 1
            B1 = r[0]
            viol += 3 * B1 > 8 * g + 19
            if B1 > best[0]:
                best = (B1, dict(h=list(h), f=list(f), B1=B1, B2=r[1]))
        curves.append(dict(base="F4", genus=g, models=mode, smooth_models=n, max_B1=best[0],
                           bound=str(Fr(8 * g + 19, 3)), violations=viol, example=best[1]))
    w = K16.exp[5]
    special = hyper_count(K16, F4, [1], [0, 0, 0, 1], 1)       # y^2 + y = x^3 over F4
    out["curves"] = curves
    out["y2_plus_y_eq_x3_over_F4"] = dict(B1=special[0], B2=special[1], omega=w)
    out["P1_over_F2"] = dict(B1=3, B2=(5 - 3) // 2)
    return out


# ---------------------------------------------------------------- part 4
def p1_f4_outer():
    """F_{4^6} over F4 on P^1: 4 finite rational points, infinity, and 3 places of degree 2
    (Karatsuba's 3 each): 5 + 9 = 14 products in F4; deg G = 5 + 6 = 11.
    Returns (K, P, quads, Q, outer), outer as (phi, psi, w) lists of F4-coefficients."""
    K = Field(2, MODS[2])
    P = first_irreducible(K, 6)
    quads = [[c0, c1, 1] for c1 in range(4) for c0 in range(4)
             if all((K.mul(x, x) ^ K.mul(c1, x) ^ c0) for x in range(4))]
    Q = quads[:3]
    moduli = [[a, 1] for a in range(4)] + Q
    M = [1]
    for m in moduli:
        M = pmul(K, M, m)

    def idempotent(k):
        Mk = [1]
        for j, m in enumerate(moduli):
            if j != k:
                Mk = pmul(K, Mk, m)
        m = moduli[k]
        for r in product(range(4), repeat=deg(m)):
            r = list(r)
            if pnorm(r) and pmod(K, pmul(K, Mk, r), m) == [1]:
                return pmod(K, pmul(K, Mk, r), M)
        raise ValueError

    def red(p):
        return (pmod(K, p, P) + [0] * 6)[:6]
    outer = []
    for k in range(4):
        a = moduli[k][0]
        form = [K.exp[(K.log[a] * i) % 3] if a else (1 if i == 0 else 0) for i in range(6)]
        outer.append((form, form, red(idempotent(k))))
    outer.append(([0] * 5 + [1], [0] * 5 + [1], red(M)))
    for k in range(4, 7):
        q0, q1 = moduli[k][0], moduli[k][1]
        E = idempotent(k)
        XE = pmod(K, pmul(K, [0, 1], E), M)
        f0 = [(pmod(K, [0] * i + [1], moduli[k]) + [0, 0])[0] for i in range(6)]
        f1 = [(pmod(K, [0] * i + [1], moduli[k]) + [0, 0])[1] for i in range(6)]
        f01 = [x ^ y for x, y in zip(f0, f1)]
        # x^ y^ mod Q = p0 + (p0 + p1 + p2) X + p1 X^2, X^2 = q1 X + q0
        r_p0 = padd(E, XE)                                   # 1 + X
        r_p1 = padd([K.mul(q0, c) for c in E], [K.mul(1 ^ q1, c) for c in XE])
        r_p2 = XE
        outer += [(f0, f0, red(r_p0)), (f1, f1, red(r_p1)), (f01, f01, red(r_p2))]
    return K, P, quads, Q, outer


def chudnovsky_p1_f4():
    """The 14-product algorithm of p1_f4_outer, checked, and composed with Karatsuba's 3 for F4."""
    K, P, quads, Q, outer = p1_f4_outer()
    inner = karatsuba_field(K)
    terms = compose(inner, outer, K, 6)
    return dict(sextic=P, sextic_irreducible=irreducible(K, P), degree2_places_used=Q,
                degree2_places_on_P1=len(quads), rational_places=5,
                deg_G=5 + 2 * len(Q), F4_products=len(outer), outer_exact=outer_ok(K, P, outer),
                inner_length=len(inner), inner_exact=tensor_ok(inner, 2, 2, K.mul),
                F2_length=len(terms), F2_exact=tensor_ok(terms, 12, 12, ext_mul(K, P))), terms


def part4(gmax=200):
    f2 = all(2 * (23 + g) - (2 * g + 4) == 42 for g in range(gmax))
    f4 = all(Fr(3, 2) * (11 + g) - Fr(1, 2) * Fr(8 * g + 19, 3) == 13 + Fr(2 + g, 6) for g in range(gmax))
    per_place = all(2 * m - 1 >= Fr(3, 2) * m for m in range(2, 200)) and 2 * 1 - 1 == Fr(3, 2) - Fr(1, 2)
    clifford = dict(F2=all(g < 12 for g in range(12)), F4=all(g < 6 for g in range(6)))
    built, _ = chudnovsky_p1_f4()
    return dict(F2_bound_is_42_for_every_g=f2, F4_bound_identity=f4, F4_min_at_g0=str(13 + Fr(2, 6)),
                per_place_inequality=per_place, clifford_ranges=clifford, p1_f4_built=built)


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else None
    res = dict(part1=part1(), part2=part2(), part3=part3(), part4=part4())
    text = json.dumps(res, indent=1, default=str)
    if out:
        open(out, "w").write(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
