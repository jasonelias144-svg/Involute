"""Our own check of ChatGPT's packets 046 and 047 (Claude).

The packets are kept outside this repository. Their code was read, never
run; everything below is our own arithmetic (tools/gfield.py). Fields:
GF(4) x^2+x+1, GF(8) x^3+x+1, GF(16) x^4+x+1, GF(64) x^6+x+1 and
GF(4096) x^12+x^6+x^4+x+1 (0x1053, the packets' basis and ours).

Packet 046 (structural converter):
  A1. the brief's percentages against two different totals;
  A2. the GF(8) counterexample: U w + V s = x^6, L = U'w + U w' mod s,
      L(1) = V(1) = 0 while s'(1) = 1;
  A3. every GF(8) pattern of weight 1 to 3 (13,083): the shortcut
      w (U M^-1) is 1 mod s, right exactly when every residue is 1, and
      how often L is not a unit;
  A4. the Frobenius quotient (R^2 + x)/s = s'^-1 mod s, R = x^(q/2) mod s,
      for split squarefree s; and a padded GF(4) locator where it fails;
  A5. the Cartier map C(f) = bc + ad: C(f)^2 = f s' mod s; C^12 = id and
      C^11(1) = s'^-1 for split GF(4096) locators; padded numerators;
  A6. the Bezout/Hankel interface: r = Z^-1 coeff(w), coeff(F) = H r,
      F s' = w mod s, H_ij = s_(i+j+1), V^T Bez(s, g) V = diag(s' g);
  A7. their cost arithmetic.
Packet 047 (phase coordinates, controlled inverse):
  B1. the lemma behind the degree barrier: no A in F_2[t] with
      t^(w+1) | A, deg A < 2b and A(t+1) + A(t) = 1, b = 2^floor(log2 w),
      for w = 1..128; and t^(2b) is one at degree 2b;
  B2. sharpness on repetition codes of length 2w+1, w = 1..10;
  B3. their exact classification of minimum extension degrees: all masks
      for GF(4) radius 1 and GF(8) radius 2, by linear algebra over F_2;
  B4. the coefficient identity [x^(n-1)](C w mod s) = [x^(qn-1)] C w s^(q-1);
  B5. the Boolean degree bound floor(log2(d+1)) + 1 in the monic
      coefficients, on whole truth tables (GF(8), n = 2, 3; GF(16), n = 2);
  B6. their degree-12 witness in GF(4096): 4096 inputs;
  B7. their cubic Cartier counterexample in GF(4096);
  B8. the five-AND controlled GF(8) inverse on all 16 inputs;
  B9. their cost arithmetic.

    python3 tools/check_packets046_047.py > result.json
"""
import itertools
import json
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gfield import (Field, anf_degree, deg, interpolate, padd, pdivmod,  # noqa: E402
                    peval, pmul, pscale, trim)

out = {}


def norm(p):
    p = list(p)
    while p and p[-1] == 0:
        p.pop()
    return p


def pmod(K, a, s):
    return trim(pdivmod(K, a, s)[1], deg(s)) if deg(a) >= deg(s) else trim(a, deg(s))


def deriv(p):
    return [p[i] if i % 2 else 0 for i in range(1, len(p))]


def node_poly(K, roots):
    m = [1]
    for r in roots:
        m = pmul(K, m, [r, 1])
    return m


def mulmod(K, a, b, s):
    return pmod(K, pmul(K, a, b), s)


def inv_mod(K, a, s, roots):
    """a^-1 mod s for split squarefree s, by interpolation at its roots."""
    return interpolate(K, roots, [K.inv(peval(K, a, r)) for r in roots])


def solve(K, A, b):
    """Solve A x = b over K (A square, invertible)."""
    n = len(A)
    M = [list(A[i]) + [b[i]] for i in range(n)]
    for c in range(n):
        piv = next(i for i in range(c, n) if M[i][c])
        M[c], M[piv] = M[piv], M[c]
        iv = K.inv(M[c][c])
        M[c] = [K.mul(iv, x) for x in M[c]]
        for i in range(n):
            if i != c and M[i][c]:
                f = M[i][c]
                M[i] = [x ^ K.mul(f, y) for x, y in zip(M[i], M[c])]
    return [M[i][n] for i in range(n)]


K4, K8, K16, K64 = Field(2, 0x7), Field(3, 0xB), Field(4, 0x13), Field(6, 0x43)
K12 = Field(12, 0x1053)
rng = random.Random(20261125)

# ---------------------------------------------------------------- 046
# A1. Two totals in one brief.
out["A1_brief_arithmetic"] = {
    "converter_104000_over_316000_pct": round(100 * 104000 / 316000, 2),
    "pair_queries_74760_over_316000_pct": round(100 * 74760 / 316000, 2),
    "implied_total_104000_over_29pct": round(104000 / 0.29),
    "file_total": 359597,
    "converter_104000_over_file_pct": round(100 * 104000 / 359597, 2),
    "converter_110498_over_file_pct": round(100 * 110498 / 359597, 2),
    "pair_queries_74760_over_file_pct": round(100 * 74760 / 359597, 2),
    "forum_total_1452_over_0.459pct": round(1452 / 0.00459),
}

# A2. The counterexample in GF(8).
s = [3, 0, 2, 1]
w = [7, 2, 4]
U = [0, 2, 3]
V = [0, 3, 2, 1]
M = [0] * 6 + [1]
roots = [x for x in range(1, 8) if peval(K8, s, x) == 0]
L = pmod(K8, padd(pmul(K8, deriv(U), w), pmul(K8, U, deriv(w))), s)
out["A2_gf8_counterexample"] = {
    "certificate_U_w_plus_V_s_is_x6": norm(padd(pmul(K8, U, w), pmul(K8, V, s))) == M,
    "roots": roots,
    "L": norm(L), "L_is_5x2_plus_5": norm(L) == [5, 0, 5],
    "V_ds_mod_s_equals_L": pmod(K8, pmul(K8, V, deriv(s)), s) == L,
    "L(1)": peval(K8, L, 1), "V(1)": peval(K8, V, 1), "ds(1)": peval(K8, deriv(s), 1),
    "residues_w(r)/s'(r)": [K8.div(peval(K8, w, r), peval(K8, deriv(s), r)) for r in roots],
    "inverse_positions_of_1_2_3": [K8.inv(x) for x in (1, 2, 3)],
}

# A3. Every GF(8) pattern of weight 1 to 3, in residue coordinates.
total = shortcut_right = all_ones = l_nonunit = fwrong_is_1 = 0
x6 = [0] * 6 + [1]
for n in (1, 2, 3):
    for R in itertools.combinations(range(1, 8), n):
        sig = node_poly(K8, R)
        ds = deriv(sig)
        for res in itertools.product(range(1, 8), repeat=n):
            total += 1
            om = interpolate(K8, list(R), [K8.mul(res[i], peval(K8, ds, R[i])) for i in range(n)])
            Uq = mulmod(K8, pmod(K8, x6, sig), inv_mod(K8, om, sig, list(R)), sig)   # U w = x^6 mod s
            Vq, rem = pdivmod(K8, padd(x6, pmul(K8, Uq, om)), sig)
            assert not any(rem)
            Fw = mulmod(K8, om, mulmod(K8, Uq, inv_mod(K8, pmod(K8, x6, sig), sig, list(R)), sig), sig)
            fwrong_is_1 += norm(Fw) == [1]
            right = all(peval(K8, Fw, R[i]) == res[i] for i in range(n))
            shortcut_right += right
            all_ones += all(v == 1 for v in res)
            assert right == all(v == 1 for v in res)
            Lq = padd(pmul(K8, deriv(Uq), om), pmul(K8, Uq, deriv(om)))
            l_nonunit += any(peval(K8, Lq, r) == 0 for r in R)
out["A3_gf8_population"] = {"patterns": total, "F_wrong_is_1_mod_s": fwrong_is_1,
                            "shortcut_right": shortcut_right, "all_residues_1": all_ones,
                            "shortcut_wrong": total - shortcut_right,
                            "L_not_a_unit_with_deg_U_below_n": l_nonunit}


# A4. Frobenius quotient.
def frob_quotient(K, sig):
    n = deg(sig)
    R = pmod(K, [0, 1], sig)
    for _ in range(K.n - 1):                       # x^(q/2) by m-1 squarings
        R = mulmod(K, R, R, sig)
    Q, rem = pdivmod(K, padd(pmul(K, R, R), [0, 1]), sig)
    return Q, not any(rem), n


ok = cnt = 0
for n in (2, 3, 4):
    for R_ in itertools.combinations(range(1, 16), n):
        sig = node_poly(K16, R_)
        Q, divides, _ = frob_quotient(K16, sig)
        cnt += 1
        ok += divides and deg(Q) <= n - 2 and norm(mulmod(K16, Q, deriv(sig), sig)) == [1]
big = []
for _ in range(4):
    R_ = rng.sample(range(1, 4096), 35)
    sig = node_poly(K12, R_)
    Q, divides, _ = frob_quotient(K12, sig)
    big.append(divides and deg(Q) <= 33 and norm(mulmod(K12, Q, deriv(sig), sig)) == [1])
pad = pmul(K4, [1, 1], [2, 1, 1])                   # (x+1)(x^2+x+2) over GF(4), Tr(2) = 1
_, pad_divides, _ = frob_quotient(K4, pad)
out["A4_frobenius_quotient"] = {"gf16_split_locators_deg_2_to_4": cnt, "hold": ok,
                                "gf4096_deg35_samples_hold": big,
                                "gf4_padded_x2+x+2_irreducible": K4.trace(2) == 1,
                                "gf4_padded_s_divides_R2+x": pad_divides}


# A5. Cartier map.
def sqrt(K, a):
    for _ in range(K.n - 1):
        a = K.mul(a, a)
    return a


def halves(K, p):
    """p = a^2 + x b^2: a, b with coefficient square roots."""
    a = [sqrt(K, p[i]) for i in range(0, len(p), 2)]
    b = [sqrt(K, p[i]) for i in range(1, len(p), 2)]
    return a, b


def cartier(K, sig, f):
    a, b = halves(K, sig)
    c, d = halves(K, f)
    return padd(pmul(K, b, c), pmul(K, a, d))


sq_ok = sq_n = 0
for _ in range(300):
    n = rng.randrange(2, 7)
    sig = [rng.randrange(16) for _ in range(n)] + [1]            # any monic, squarefree or not
    f = [rng.randrange(16) for _ in range(n)]
    C = cartier(K16, sig, f)
    sq_n += 1
    sq_ok += deg(C) < n and pmod(K16, pmul(K16, C, C), sig) == mulmod(K16, f, deriv(sig), sig)
per12 = []
for _ in range(3):
    R_ = rng.sample(range(1, 4096), 35)
    sig = node_poly(K12, R_)
    f = [rng.randrange(4096) for _ in range(35)]
    g, one = f, [1]
    for k in range(12):
        g = trim(cartier(K12, sig, g), 35)
        if k < 11:
            one = trim(cartier(K12, sig, one), 35)
    per12.append({"C12_is_id": g == f, "C11(1)_times_ds_is_1": norm(mulmod(K12, one, deriv(sig), sig)) == [1]})
# padded GF(16): s = D h with h two irreducible quadratics; numerators f = h g
quads = [[k, 1, 1] for k in range(1, 16) if K16.trace(k) == 1][:2]
h = pmul(K16, quads[0], quads[1])
D = node_poly(K16, [1, 2, 3])
sig = pmul(K16, D, h)
g = [5, 7, 1]
f = trim(pmul(K16, h, g), 7)
F4, one = f, [1]
for k in range(4):
    F4 = trim(cartier(K16, sig, F4), 7)
    if k < 3:
        one = trim(cartier(K16, sig, one), 7)
out["A5_cartier"] = {"gf16_random_monic_C2_equals_f_ds_mod_s": [sq_ok, sq_n],
                     "gf4096_split_deg35": per12,
                     "gf16_padded_C4_is_id_on_h_multiples": F4 == f,
                     "gf16_padded_C3(1)_times_ds_is_1": norm(mulmod(K16, one, deriv(sig), sig)) == [1]}


# A6. Bezout / Hankel interface.
def bez(K, f, g, n):
    B = [[0] * n for _ in range(n)]
    for k, fk in enumerate(f):
        for l_, gl in enumerate(g):
            c = K.mul(fk, gl)
            if not c or k == l_:
                continue
            s0, dd = min(k, l_), abs(k - l_)
            for m in range(dd):
                B[s0 + m][s0 + dd - 1 - m] ^= c
    return B


def interface(K, sig, om):
    n = deg(sig)
    Z = bez(K, sig, deriv(sig), n)
    H = bez(K, sig, [1], n)
    hankel = all(H[i][j] == (sig[i + j + 1] if i + j + 1 <= n else 0) for i in range(n) for j in range(n))
    r = solve(K, Z, trim(om, n))
    F = [0] * n
    for i in range(n):
        for j in range(n):
            F[i] ^= K.mul(H[i][j], r[j])
    return hankel, mulmod(K, F, deriv(sig), sig) == trim(om, n)


def gcd_is_1(K, a, b):
    a, b = norm(a), norm(b)
    while b:
        a, b = b, norm(pdivmod(K, a, b)[1]) if deg(b) > 0 else []
    return deg(a) == 0


res6 = {"gf16_squarefree_incl_nonsplit": [0, 0], "of_which_nonsplit": 0, "hankel": True,
        "gf4096_deg35_split": []}
for _ in range(200):
    n = rng.randrange(2, 7)
    sig = [rng.randrange(16) for _ in range(n)] + [1]
    if not gcd_is_1(K16, sig, deriv(sig)):
        continue
    res6["of_which_nonsplit"] += sum(peval(K16, sig, x) == 0 for x in range(16)) < n
    om = [rng.randrange(16) for _ in range(n)]
    hk, ok = interface(K16, sig, om)
    res6["hankel"] &= hk
    res6["gf16_squarefree_incl_nonsplit"][0] += ok
    res6["gf16_squarefree_incl_nonsplit"][1] += 1
for _ in range(2):
    sig = node_poly(K12, rng.sample(range(1, 4096), 35))
    om = [rng.randrange(4096) for _ in range(35)]
    res6["gf4096_deg35_split"].append(interface(K12, sig, om)[1])
# V^T Bez(s, g) V = diag(s'(l) g(l)) for split s
R_ = [3, 7, 9, 12]
sig = node_poly(K16, R_)
gpoly = [rng.randrange(16) for _ in range(4)]
B = bez(K16, sig, gpoly, 4)
diag_ok = True
for i, li in enumerate(R_):
    for j, lj in enumerate(R_):
        v = 0
        for a_ in range(4):
            for b_ in range(4):
                v ^= K16.mul(K16.mul(K16.exp[(K16.log[li] * a_) % 15], B[a_][b_]), K16.exp[(K16.log[lj] * b_) % 15])
        want = K16.mul(peval(K16, deriv(sig), li), peval(K16, gpoly, li)) if i == j else 0
        diag_ok &= v == want
res6["vandermonde_diagonalises_bezoutian"] = diag_ok
out["A6_bezout_hankel"] = res6

out["A7_046_costs"] = {"89x4095": 89 * 4095, "107x4095": 107 * 4095,
                       "104000/4095": round(104000 / 4095, 1), "649x42": 649 * 42,
                       "89=36+11+12+30": 36 + 11 + 12 + 30 == 89}

# ---------------------------------------------------------------- 047
# B1. The univariate lemma.
def delta(k):
    """(t+1)^k + t^k over F_2 as a bit mask (Lucas: C(k, j) odd iff j is a submask of k)."""
    return sum(1 << j for j in range(k) if j & ~k == 0)


lemma = {}
for wgt in range(1, 129):
    b = 1 << (wgt.bit_length() - 1)
    basis = {}
    for k in range(wgt + 1, 2 * b):
        v = delta(k)
        while v:
            top = v.bit_length() - 1
            if top in basis:
                v ^= basis[top]
            else:
                basis[top] = v
                break
    v = 1                                              # is 1 in the image?
    while v:
        top = v.bit_length() - 1
        if top not in basis:
            break
        v ^= basis[top]
    lemma[wgt] = (v != 0) and delta(2 * b) == 1         # no solution below 2b; t^(2b) works
out["B1_lemma_w_1_to_128"] = all(lemma.values())


# B2. Repetition codes of length 2w + 1 (perfect): the unique extension's degree.
rep = {}
for wgt in range(1, 11):
    n = 2 * wgt + 1
    S = np.arange(1 << (n - 1), dtype=np.int64)          # s_i = e_i + e_(i+1)
    e = np.zeros_like(S)                                 # e with e_0 = 0, as bits 0..n-1
    cur = np.zeros_like(S)
    for i in range(n - 1):
        cur = cur ^ ((S >> i) & 1)
        e |= cur << (i + 1)
    weight = np.zeros_like(S)
    for i in range(n):
        weight += (e >> i) & 1
    P = (weight > wgt).astype(np.uint8)                  # e_0 of the coset leader
    rep[wgt] = [anf_degree(P), 1 << wgt.bit_length()]
out["B2_repetition_exact_degree_vs_bound"] = rep
out["B2_all_equal"] = all(a == b for a, b in rep.values())


# B3. Minimum extension degree of every mask, by F_2 linear algebra.
def classify(K, t):
    q = K.q
    pos = list(range(1, q))
    errs = [()]
    for wt in range(1, t + 1):
        for P_ in itertools.combinations(pos, wt):
            for vals in itertools.product(range(1, q), repeat=wt):
                errs.append(tuple(zip(P_, vals)))
    nb = 2 * t * K.n                                     # syndrome bits
    syn = []
    for e_ in errs:
        word = 0
        for k in range(2 * t):
            sk = 0
            for r, v in e_:
                sk ^= K.mul(v, K.exp[(K.log[r] * (k + 1)) % (q - 1)])
            word |= sk << (K.n * k)
        syn.append(word)
    assert len(set(syn)) == len(syn)
    N = len(errs)
    E = []                                               # mask coordinates (position, bit)
    for r in pos:
        for i in range(K.n):
            E.append(sum(1 << j for j, e_ in enumerate(errs) if any(rr == r and (v >> i) & 1 for rr, v in e_)))

    def add(basis, v):
        while v:
            top = v.bit_length() - 1
            if top in basis:
                v ^= basis[top]
            else:
                basis[top] = v
                return True
        return False

    basis, dims = {}, {}
    for d in range(nb + 1):
        for S_ in itertools.combinations(range(nb), d):
            m = sum(1 << i for i in S_)
            add(basis, sum(1 << j for j, sw in enumerate(syn) if sw & m == m))
        b2 = dict(basis)
        extra = sum(add(b2, v) for v in E)
        dims[d] = len(E) - extra
        if dims[d] == len(E):
            break
    counts = {}
    for d, dm in dims.items():
        c = (1 << dm) - (1 << dims[d - 1]) if d else 1 << dm
        if c:
            counts[d] = c
    return {"errors": N, "syndrome_bits": nb, "mask_bits": len(E), "dims_by_degree": dims,
            "masks_by_min_degree": counts}


out["B3_gf4_radius1"] = classify(K4, 1)
out["B3_gf8_radius2"] = classify(K8, 2)
out["B3_gf8_matches_packet"] = out["B3_gf8_radius2"]["masks_by_min_degree"] == {0: 1, 1: 4095, 5: 258048, 6: 1835008}


# B4. The coefficient identity.
def coeff_identity(K, trials):
    q, ok = K.q, 0
    for _ in range(trials):
        n = rng.randrange(1, 4)
        sig = [rng.randrange(q) for _ in range(n)] + [1]
        om = [rng.randrange(q) for _ in range(n)]
        C = [rng.randrange(q) for _ in range(rng.randrange(1, q + 1))]
        lhs = pmod(K, pmul(K, C, om), sig)[n - 1] if n else 0
        p = [1]
        for _ in range(q - 1):
            p = pmul(K, p, sig)
        full = pmul(K, pmul(K, C, om), p)
        rhs = full[q * n - 1] if len(full) > q * n - 1 else 0
        ok += lhs == rhs
    return [ok, trials]


out["B4_coefficient_identity"] = {"gf16": coeff_identity(K16, 200), "gf64": coeff_identity(K64, 40)}


# B5. The Boolean degree of Tr [x^(n-1)](C w mod s) in all 2n coefficients.
def phase_degrees(K, n, Cs):
    q, m = K.q, K.n
    T = K.table()
    tr = np.array([K.trace(x) for x in range(q)], dtype=np.uint8)
    idx = np.arange(1 << (2 * n * m), dtype=np.int64)
    sig = [(idx >> (m * i)) & (q - 1) for i in range(n)]
    om = [(idx >> (m * (n + i))) & (q - 1) for i in range(n)]
    found = []
    for C in Cs:
        res = list(om)
        acc = [np.zeros_like(idx) for _ in range(n)]
        for c in C:
            if c:
                acc = [a ^ T[c, r] for a, r in zip(acc, res)]
            top = res[-1]
            res = [T[top, sig[0]]] + [res[i - 1] ^ T[top, sig[i]] for i in range(1, n)]
        found.append(anf_degree(tr[acc[n - 1]]))
    return found


b5 = {}
for K, n in ((K8, 2), (K8, 3), (K16, 2)):
    q = K.q
    mono = [[0] * d + [1] for d in range(q)]
    rand = [[rng.randrange(q) for _ in range(d)] + [rng.randrange(1, q)] for d in range(q) for _ in range(2)]
    dm = phase_degrees(K, n, mono)
    dr = phase_degrees(K, n, rand)
    bound = [(d + 1).bit_length() for d in range(q)]       # floor(log2(d+1)) + 1
    b5[f"GF({q}),n={n}"] = {"monomial_x^d_degree": dm, "bound": bound,
                            "within_bound": all(a <= b for a, b in zip(dm, bound))
                            and all(dr[2 * d + i] <= bound[d] for d in range(q) for i in range(2)),
                            "max_for_deg_C_le_q-2": max(dm[:q - 1] + dr[:2 * (q - 1)])}
out["B5_boolean_degree_bound"] = b5

# B6. The degree-12 witness.
kappas = list(range(2048, 2065))
h = [1]
for k in kappas:
    h = pmul(K12, h, [k, 1, 1])
table = []
for v in range(4096):
    r = 2048 ^ (v & 2047)
    a = 1 ^ (2048 * (v >> 11))
    table.append(K12.trace(K12.mul(a, K12.exp[(K12.log[r] * 2047) % 4095])))
sample_ok = []
for v in rng.sample(range(4096), 6):
    r, a = 2048 ^ (v & 2047), 1 ^ (2048 * (v >> 11))
    sig = pmul(K12, h, [r, 1])
    om = pscale(K12, a, h)
    res = trim(om, 35)
    for _ in range(2047):                                  # x^2047 w mod s
        top = res[34]
        res = [K12.mul(top, sig[0])] + [res[i - 1] ^ K12.mul(top, sig[i]) for i in range(1, 35)]
    sample_ok.append(K12.trace(res[34]) == table[v])
out["B6_degree12_witness"] = {"quadratics_irreducible": all(K12.trace(k) == 1 for k in kappas),
                              "deg_s": deg(h) + 1, "phase_ones": sum(table), "anf_degree": anf_degree(table),
                              "identity_(1)_on_6_vertices": sample_ok}

# B7. The cubic Cartier counterexample.
b7 = {"split": [], "residue_phase_equals_Tr(s^3 a)": True}
tt = []
for u in range(8):
    s_, a = 4 ^ (u & 3), 1 ^ (512 * (u >> 2))
    rts = [x for x in range(4096) if K12.mul(x, x) ^ K12.mul(s_, x) ^ 21 == 0]
    if u < 4:
        b7["split"].append(len(rts) == 2 and 0 not in rts)
    ws = K12.div(a, s_)                                    # N / D' at each root
    ph = K12.trace(K12.mul(ws, K12.exp[(K12.log[rts[0]] * 4) % 4095] ^ K12.exp[(K12.log[rts[1]] * 4) % 4095]))
    b7["residue_phase_equals_Tr(s^3 a)"] &= ph == K12.trace(K12.mul(a, K12.mul(s_, K12.mul(s_, s_))))
    tt.append(ph)
b7["ones"], b7["anf_degree"] = sum(tt), anf_degree(tt)
out["B7_cartier_cubic"] = b7


# B8. The five-AND controlled GF(8) inverse.
def five_and(Kx):
    good = True
    for zz in (0, 1):
        for T_ in range(8):
            t0, t1, t2 = T_ & 1, T_ >> 1 & 1, T_ >> 2 & 1
            q1, q2 = zz & t0, zz & t1
            g1, g2, g3 = q1 & (t1 ^ t2), (zz ^ q1) & t2, q2 & (t0 ^ t2)
            o = (q1 ^ q2 ^ g1 ^ g2 ^ g3) | (g1 ^ g2) << 1 | (q2 ^ g2) << 2
            want = Kx.inv(T_) if zz and T_ else 0
            good &= o == want
    return good


out["B8_five_and_inverse"] = {"r^3=r+1": five_and(K8), "r^3=r^2+1": five_and(Field(3, 0xD))}
out["B9_047_costs"] = {"stages_sum": 11 + 15 + 6 + 5 + 12 + 30, "retained_peak": 11 + 6 + 3 + 5 + 6,
                       "79x4095": 79 * 4095, "80x4095": 80 * 4095, "saving_vs_89": (89 - 79) * 4095,
                       "converter_plus_roots": 104000 + 11 * 4095,
                       "excess_79": 79 * 4095 - (104000 + 11 * 4095),
                       "excess_80": 80 * 4095 - (104000 + 11 * 4095),
                       "tower_36=15+6+3+12": 15 + 6 + 3 + 12, "inverse_66=36+30": 36 + 30,
                       "surround_234x42": 234 * 42, "rowspace_bits": [70 * 12, 4095 * 12]}
print(json.dumps(out, indent=1, sort_keys=True, default=str))
