"""Our own check of ChatGPT's packet 048 (Claude).

The packet is kept outside this repository; its code was read, never run.
Everything below is our own arithmetic (tools/gfield.py). The tower is the
packet's: F = GF(8) = F2[r]/(r^3 + r + 1), L = F[u]/(u^2 + u + 1),
K = L[v]/(v^2 + v + u).

  C1. the dual-number algebra: L[e]/(e^2) = F[X]/(X^4 + X^2 + 1) with
      u = 1 + X^2, e = 1 + X + X^2; and a 42-AND bilinear algorithm for
      products there (7 points of GF(8), 6 ANDs a point), checked on every
      pair of binary basis elements;
  C2. the descent of the phase: for every nonzero d in K and every basis
      element A, Tr_K(A/d) = Tr_F[inv(T) (p0 r1 + p1 r0)] with
      R = d0^2 + d0 d1 + u d1^2, Delta = A1 d0 + A0 d1 = p0 + p1 u,
      T = r0^2 + r0 r1 + r1^2. The trace on K is computed as the sum of
      the twelve Frobenius powers, independently of the descent;
  C3. the restricted tensor bound: every nonzero J-slice of
      Tr_F[J (p0 r1 + p1 r0)] has binary rank 6, so 4r >= 42 and r >= 11;
  C4. the 17-word interface: Bez(a, b) = M_a^(b) H_b, in ascending
      coordinates (GF(16), random a and b);
  C5. the modular recursion M_A^(b) = Rec_A (I + M_r^(A)) Q_(A,b)^-1, and
      the fused form Bez(b, A) = U_A (Bez(A, r) + H_q) U_A^T, b = qA + r;
  C6. Cartier fixes s': T(s') = s' (so no iterate sends s' to 1);
  C7. the global probe: N(s' + e h) = D + e E over K[x]/(s), with
      D = Res(s, s') = Res(b, a)^4 and E = D [x^(n-1)] h, on squarefree
      split and nonsplit GF(16) locators; and their GF(4) example, where
      the joint variation Res(s + e h, s' + e h') is 1;
  C8. their cost arithmetic.

    python3 tools/check_packet048.py > result.json
"""
import itertools
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gfield import Field, deg, padd, pdivmod, peval, pmul, trim  # noqa: E402

out = {}
rng = random.Random(48)
F = Field(3, 0xB)                      # r^3 = r + 1
fm, fi = F.mul, (lambda x: F.inv(x) if x else 0)


# L = F[u]/(u^2+u+1): pairs (x0, x1) = x0 + x1 u.
def lmul(a, b):
    x0, x1 = a
    y0, y1 = b
    c = fm(x1, y1)                     # u^2 = u + 1
    return (fm(x0, y0) ^ c, fm(x0, y1) ^ fm(x1, y0) ^ c)


def ladd(a, b):
    return (a[0] ^ b[0], a[1] ^ b[1])


U = (0, 1)


# K = L[v]/(v^2+v+u): pairs of L elements.
def kmul(a, b):
    a0, a1 = a
    b0, b1 = b
    c = lmul(a1, b1)                   # v^2 = v + u
    return (ladd(lmul(a0, b0), lmul(c, U)), ladd(ladd(lmul(a0, b1), lmul(a1, b0)), c))


def kadd(a, b):
    return (ladd(a[0], b[0]), ladd(a[1], b[1]))


def kelem(i):
    """The integer i (12 bits) as an element of K: bits 0-2 d0.x0, 3-5 d0.x1, 6-8 d1.x0, 9-11 d1.x1."""
    return ((i & 7, i >> 3 & 7), (i >> 6 & 7, i >> 9 & 7))


ZERO = ((0, 0), (0, 0))
ONE = ((1, 0), (0, 0))
Kall = [kelem(i) for i in range(4096)]


def ktrace(x):
    """Absolute trace: the sum of x^(2^i), i = 0..11; its value must be 0 or 1."""
    t, y = ZERO, x
    for _ in range(12):
        t = kadd(t, y)
        y = kmul(y, y)
    assert t in (ZERO, ONE)
    return int(t == ONE)


def kinv(d):
    """By norm and conjugate, then checked by multiplication."""
    d0, d1 = d
    R = ladd(ladd(lmul(d0, d0), lmul(d0, d1)), lmul(U, lmul(d1, d1)))
    r0, r1 = R
    T = fm(r0, r0) ^ fm(r0, r1) ^ fm(r1, r1)
    Rinv = lmul((r0 ^ r1, r1), (fi(T), 0))      # conj(R) / N(R)
    inv = (lmul(ladd(d0, d1), Rinv), lmul(d1, Rinv))
    assert kmul(d, inv) == ONE
    return inv


# C1. The dual-number algebra and the 42-AND product.
def xmul(a, b):
    """F[X]/(X^4 + X^2 + 1), elements as 4 coefficients of F."""
    p = [0] * 7
    for i in range(4):
        for j in range(4):
            p[i + j] ^= fm(a[i], b[j])
    for k in (6, 5, 4):                # X^4 = X^2 + 1
        c, p[k] = p[k], 0
        p[k - 2] ^= c
        p[k - 4] ^= c
    return p[:4]


def xadd(a, b):
    return [x ^ y for x, y in zip(a, b)]


uhat, eps, one = [1, 0, 1, 0], [1, 1, 1, 0], [1, 0, 0, 0]
relations = {"u^2+u+1=0": xadd(xadd(xmul(uhat, uhat), uhat), one) == [0] * 4,
             "e^2=0": xmul(eps, eps) == [0] * 4}


def enc(x):
    """L[e] -> F[X]/(X^4+X^2+1): (l0 + e l1) with l = x0 + x1 u."""
    (a0, a1), (b0, b1) = x
    out_ = [0] * 4
    for c, basis in ((a0, one), (a1, uhat), (b0, eps), (b1, xmul(uhat, eps))):
        out_ = xadd(out_, [fm(c, z) for z in basis])
    return out_


def lemul(x, y):
    """(l0 + e l1)(m0 + e m1) = l0 m0 + e (l0 m1 + l1 m0)."""
    return (lmul(x[0], y[0]), ladd(lmul(x[0], y[1]), lmul(x[1], y[0])))


elems = [((a, b), (c, d)) for a in range(8) for b in range(8) for c in range(8) for d in range(8)]
enc_bijective = len({tuple(enc(x)) for x in elems}) == 4096
iso_ok = all(enc(lemul(x, y)) == xmul(enc(x), enc(y)) for x in rng.sample(elems, 300) for y in rng.sample(elems, 20))

# The 42-AND algorithm: evaluate at the 7 nonzero points of GF(8), multiply
# there with the 6-term product, interpolate the degree-6 product, reduce.
PTS = list(range(1, 8))


def f8_six(x, y):
    """GF(8) product with 6 ANDs: x_i y_i and (x_i + x_j)(y_i + y_j)."""
    b = [x >> i & 1 for i in range(3)]
    c = [y >> i & 1 for i in range(3)]
    m = [b[0] & c[0], b[1] & c[1], b[2] & c[2],
         (b[0] ^ b[1]) & (c[0] ^ c[1]), (b[0] ^ b[2]) & (c[0] ^ c[2]), (b[1] ^ b[2]) & (c[1] ^ c[2])]
    p = [m[0], m[3] ^ m[0] ^ m[1], m[4] ^ m[0] ^ m[2] ^ m[1], m[5] ^ m[1] ^ m[2], m[2]]
    v = 0
    for k, bit in enumerate(p):
        if bit:
            v ^= F.exp[k % 7]
    return v, 6


def interp7(vals):
    """Coefficients (degree <= 6) of the polynomial with the given values at PTS."""
    from gfield import interpolate
    return interpolate(F, PTS, vals)


def x42(a, b):
    ands = 0
    vals = []
    for t in PTS:
        va, vb = peval(F, a, t), peval(F, b, t)
        v, k = f8_six(va, vb)
        vals.append(v)
        ands += k
    p = trim(interp7(vals), 7)
    for k in (6, 5, 4):
        c, p[k] = p[k], 0
        p[k - 2] ^= c
        p[k - 4] ^= c
    return p[:4], ands


basis = [[(1 << j) if i == k else 0 for i in range(4)] for k in range(4) for j in range(3)]
pairs_ok, ands_used = 0, set()
for a in basis:
    for b in basis:
        prod, n_and = x42(a, b)
        ands_used.add(n_and)
        pairs_ok += prod == xmul(a, b)
out["C1_dual_numbers"] = {**relations, "encoding_bijective": enc_bijective, "ring_iso_on_samples": iso_ok,
                          "42_AND_product_on_basis_pairs": [pairs_ok, len(basis) ** 2],
                          "ANDs": sorted(ands_used)}

# C2. The descent of the phase.
kbasis = [kelem(1 << i) for i in range(12)]
desc_ok = desc_n = 0
for d in Kall[1:]:
    dinv = kinv(d)
    d0, d1 = d
    R = ladd(ladd(lmul(d0, d0), lmul(d0, d1)), lmul(U, lmul(d1, d1)))
    r0, r1 = R
    T = fm(r0, r0) ^ fm(r0, r1) ^ fm(r1, r1)
    for A in kbasis:
        A0, A1 = A
        p0, p1 = ladd(lmul(A1, d0), lmul(A0, d1))
        right = F.trace(fm(fi(T), fm(p0, r1) ^ fm(p1, r0)))
        desc_n += 1
        desc_ok += ktrace(kmul(A, dinv)) == right
# the norm and its derivative from one dual-number product: (d0 + e A0)(d1 + e A1)
dual_ok = all(lemul((d[0], A[0]), (d[1], A[1])) == (lmul(d[0], d[1]), ladd(lmul(A[1], d[0]), lmul(A[0], d[1])))
              for d in rng.sample(Kall, 200) for A in kbasis)
out["C2_descent"] = {"checked": desc_n, "hold": desc_ok, "dual_product_gives_d0d1_and_Delta": dual_ok,
                     "trace_nondegenerate": sum(ktrace(x) for x in Kall) == 2048}


# C3. J-slices of the final trilinear form.
def rank2(rows):
    rows, r = list(rows), 0
    for bit in range(6):
        piv = next((i for i in range(r, len(rows)) if rows[i] >> bit & 1), None)
        if piv is None:
            continue
        rows[r], rows[piv] = rows[piv], rows[r]
        for i in range(len(rows)):
            if i != r and rows[i] >> bit & 1:
                rows[i] ^= rows[r]
        r += 1
    return r


slices = []
for J in range(1, 8):
    rows = []
    for rb in range(6):                # (r0, r1) basis bit
        r0, r1 = (1 << rb, 0) if rb < 3 else (0, 1 << (rb - 3))
        row = 0
        for pb in range(6):
            p0, p1 = (1 << pb, 0) if pb < 3 else (0, 1 << (pb - 3))
            row |= F.trace(fm(J, fm(p0, r1) ^ fm(p1, r0))) << pb
        rows.append(row)
    slices.append(rank2(rows))
out["C3_tensor_bound"] = {"J_slice_ranks": slices, "r_at_least": -(-7 * 6 // 4)}

# C4-C5 over GF(16).
K = Field(4, 0x13)


def bez(f, g, n):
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


def matmul(A, B):
    return [[_dot([A[i][k] for k in range(len(B))], [B[k][j] for k in range(len(B))]) for j in range(len(B[0]))]
            for i in range(len(A))]


def _dot(x, y):
    s = 0
    for a, b in zip(x, y):
        s ^= K.mul(a, b)
    return s


def transpose(A):
    return [list(r) for r in zip(*A)]


def mulmod_matrix(a, b, d):
    """Columns: a x^j mod b, ascending, j < d."""
    cols = []
    for j in range(d):
        t = [0] * j + [1]
        r = pdivmod(K, pmul(K, a, t), b)[1] if deg(pmul(K, a, t)) >= d else trim(pmul(K, a, t), d)
        cols.append(trim(r, d))
    return transpose(cols)


def rand_monic(n):
    return [rng.randrange(16) for _ in range(n)] + [1]


c4 = 0
for _ in range(100):
    d = rng.randrange(2, 7)
    b = rand_monic(d)
    a = [rng.randrange(16) for _ in range(d + 1)]
    c4 += bez(a, b, d) == matmul(mulmod_matrix(a, b, d), bez(b, [1], d))
out["C4_bez_equals_M_H"] = [c4, 100]

c5a = c5b = 0
for _ in range(100):
    dd = rng.randrange(3, 8)
    k = rng.randrange(1, dd)
    b, A = rand_monic(dd), rand_monic(k)
    q, r = pdivmod(K, b, A)
    r = trim(r, k)
    # recursion: t = c + Q_A(b v), deg c < dd - k, deg v < k -> A c + (r v mod A) = A t mod b
    ok = True
    for _ in range(5):
        c = [rng.randrange(16) for _ in range(dd - k)]
        v = [rng.randrange(16) for _ in range(k)]
        Qbv = pdivmod(K, pmul(K, b, v), A)[0]
        t = trim(padd(c, Qbv), dd)
        lhs = trim(pdivmod(K, pmul(K, A, t), b)[1], dd)
        rv = trim(pdivmod(K, pmul(K, r, v), A)[1], k) if deg(pmul(K, r, v)) >= k else trim(pmul(K, r, v), k)
        rhs = trim(padd(pmul(K, A, c), rv), dd)
        ok &= lhs == rhs
    c5a += ok
    # fused: Bez(b, A) = U (Bez(A, r) + H_q) U^T, U(v, c) = v + A c
    g = dd - k
    Ucols = [trim([0] * j + [1], dd) for j in range(k)] + [trim(pmul(K, A, [0] * j + [1]), dd) for j in range(g)]
    Um = transpose(Ucols)
    blk = [[0] * dd for _ in range(dd)]
    BA, Hq = bez(A, r, k), bez(q, [1], g)
    for i in range(k):
        for j in range(k):
            blk[i][j] = BA[i][j]
    for i in range(g):
        for j in range(g):
            blk[k + i][k + j] = Hq[i][j]
    c5b += bez(b, A, dd) == matmul(matmul(Um, blk), transpose(Um))
out["C5_modular_recursion"] = [c5a, 100]
out["C5_fused_bezout"] = [c5b, 100]


# C6. Cartier fixes s'.
def sqrtK(Kf, a):
    for _ in range(Kf.n - 1):
        a = Kf.mul(a, a)
    return a


def cartier(Kf, sig, f):
    a = [sqrtK(Kf, sig[i]) for i in range(0, len(sig), 2)]
    b = [sqrtK(Kf, sig[i]) for i in range(1, len(sig), 2)]
    c = [sqrtK(Kf, f[i]) for i in range(0, len(f), 2)]
    d = [sqrtK(Kf, f[i]) for i in range(1, len(f), 2)]
    return padd(pmul(Kf, b, c), pmul(Kf, a, d))


def deriv(p):
    return [p[i] if i % 2 else 0 for i in range(1, len(p))]


def norm_(p):
    p = list(p)
    while p and not p[-1]:
        p.pop()
    return p


K12 = Field(12, 0x1053)
fix = []
for Kf, n in ((K, 5), (K, 6), (K12, 35)):
    sig = [rng.randrange(Kf.q) for _ in range(n)] + [1]
    fix.append(norm_(cartier(Kf, sig, deriv(sig))) == norm_(deriv(sig)))
out["C6_cartier_fixes_ds"] = fix


# C7. The global probe.
def dmul(x, y):
    return (K.mul(x[0], y[0]), K.mul(x[0], y[1]) ^ K.mul(x[1], y[0]))


def ddet(M, Kf=None):
    """Determinant over K[e]/(e^2) by Leibniz (small n)."""
    global K
    n = len(M)
    tot = (0, 0)
    for perm in itertools.permutations(range(n)):
        p = (1, 0)
        for i in range(n):
            p = dmul(p, M[i][perm[i]])
        tot = (tot[0] ^ p[0], tot[1] ^ p[1])
    return tot


def det(M):
    return ddet([[(x, 0) for x in row] for row in M])[0]


def mult_matrix(g, sig):
    n = deg(sig)
    cols = []
    for j in range(n):
        prod = pmul(K, g, [0] * j + [1])
        cols.append(trim(pdivmod(K, prod, sig)[1] if deg(prod) >= n else prod, n))
    return transpose(cols)


def sylvester(f, g):
    m, n = deg(f), deg(g)
    rows = []
    for i in range(n):
        rows.append([0] * i + [f[m - j] for j in range(m + 1)] + [0] * (n - 1 - i))
    for i in range(m):
        rows.append([0] * i + [g[n - j] for j in range(n + 1)] + [0] * (m - 1 - i))
    return rows


def squarefree(sig):
    a, b = norm_(sig), norm_(deriv(sig))
    while b:
        a, b = b, norm_(pdivmod(K, a, b)[1]) if deg(b) > 0 else []
    return deg(a) == 0


probe = {"cases": 0, "E_is_D_top_h": 0, "D_is_Res_s_ds": 0, "D_is_Res_b_a^4": 0, "nonsplit": 0}
while probe["cases"] < 60:
    n = rng.choice((3, 5))
    sig = rand_monic(n)
    if not squarefree(sig):
        continue
    probe["cases"] += 1
    probe["nonsplit"] += sum(peval(K, sig, x) == 0 for x in range(16)) < n
    h = [rng.randrange(16) for _ in range(n)]
    Md, Mh = mult_matrix(deriv(sig), sig), mult_matrix(h, sig)
    D, E = ddet([[(Md[i][j], Mh[i][j]) for j in range(n)] for i in range(n)])
    probe["E_is_D_top_h"] += E == K.mul(D, h[n - 1])
    probe["D_is_Res_s_ds"] += D == det(sylvester(sig, norm_(deriv(sig))))
    a = [sqrtK(K, sig[i]) for i in range(0, len(sig), 2)]
    b = [sqrtK(K, sig[i]) for i in range(1, len(sig), 2)]
    Rba = det(sylvester(norm_(b), norm_(a))) if deg(norm_(a)) > 0 else K.exp[(K.log[norm_(a)[0]] * deg(b)) % 15]
    probe["D_is_Res_b_a^4"] += D == K.mul(K.mul(Rba, Rba), K.mul(Rba, Rba))
out["C7_global_probe_gf16"] = probe

# their GF(4) example: s = x^3 + 1, h = alpha (x^2 + x), alpha = 2
K4 = Field(2, 0x7)
Ksave, K = K, K4
s3, h3 = [1, 0, 0, 1], [0, 2, 2]
Md, Mh = mult_matrix(deriv(s3), s3), mult_matrix(h3, s3)
fixed = ddet([[(Md[i][j], Mh[i][j]) for j in range(3)] for i in range(3)])
# joint: Res(s + e h, s' + e h') by a dual Sylvester matrix (degrees 3 and 2)
f_ = [(s3[i], (h3 + [0])[i]) for i in range(4)]
g_ = [(deriv(s3)[i], (deriv(h3) + [0, 0])[i]) for i in range(3)]
rows = []
for i in range(2):
    rows.append([(0, 0)] * i + [f_[3 - j] for j in range(4)] + [(0, 0)] * (1 - i))
for i in range(3):
    rows.append([(0, 0)] * i + [g_[2 - j] for j in range(3)] + [(0, 0)] * (2 - i))
joint = ddet(rows)
K = Ksave
out["C7_gf4_example"] = {"fixed_operand_norm": list(fixed), "is_1_plus_alpha_e": fixed == (1, 2),
                         "trace_of_alpha": K4.trace(2), "joint_variation": list(joint), "joint_is_1": joint == (1, 0)}

# C8. Arithmetic.
out["C8_costs"] = {"local_76": 11 + 42 + 6 + 5 + 12, "peak_31": 11 + 12 + 3 + 5,
                   "family_G+W": sorted({g + w for g, w in [(76 + k, 31 - k) for k in range(11)]
                                         + [(78 + k, 29 - k) for k in range(11)]}),
                   "family_W": sorted({w for w in [31 - k for k in range(11)] + [29 - k for k in range(11)]}),
                   "scans": {g: g * 4095 for g in (76, 77, 78, 82, 86, 87, 88)},
                   "saving_vs_79": 3 * 4095, "excess_76": 76 * 4095 - 149045,
                   "break_even_per_site": round(149045 / 4095, 2), "L_threshold": 104000 / (76 - 11),
                   "surround_289": 17 + 108 + 17 + 147, "289x42": 289 * 42,
                   "allowance": 52000 - 289 * 42, "half": (52000 - 289 * 42) / 2, "34x42": 34 * 42,
                   "literal": [122214 + 1428 + 12138, 2 * (122214 + 1428 + 12138)],
                   "fused": [60726 + 1428 + 7602, 2 * (60726 + 1428 + 7602)],
                   "core_split": 34272 + 26454, "scalar_33x66+42x578": 33 * 66 + 42 * 578,
                   "fused_surround": 12138 - 108 * 42, "leaf_63": 42 + 6 + 3 + 12, "leaf_peak_18": 12 + 3 + 3,
                   "dual_vs_separate": [7 * 6, 15 + 30]}
print(json.dumps(out, indent=1, sort_keys=True, default=str))
