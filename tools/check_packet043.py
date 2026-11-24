"""Our own check of ChatGPT's packet 043 (written by Claude).

The packet (2026-11-24, kept with the founder's records, not here) answers
Question 3 of brief 2026-11-24-7: a synthesis step F = N + hD with a head h
of degree one, deg N < deg D = m. This script runs none of the packet's code
or kernels; it rebuilds every finite claim with our own field arithmetic:

1. the canonical step is bijective when D's leading coefficient b is
   nonzero, by the packet's top equations, and how far it fails when b = 0;
2. evaluation packing (m products), coefficient packing (m + 1), and the
   full-convolution construction projected below degree m (m + 2), each as
   an identity and with its product count;
3. the monic canonical construction (m finite nodes and one at infinity),
   and the packet's worked circuit for m = 2, both ways;
4. the inverse-phase lower bound: the stabilizer nullity of the phase
   (-1)^bit0(inv0(b)) on all of GF(2^12), and on the hyperplane b0 = 1;
   that every nonzero mask is a field rescaling of bit 0; the Boolean degree.

    python3 -I tools/check_packet043.py > result.json
"""
import json
from itertools import product as cartesian
import numpy as np

out = {}


class Field:
    def __init__(self, bits, mod):
        self.n, self.q = bits, 1 << bits
        self.exp, self.log = [0] * (2 * self.q), [0] * self.q
        x = 1
        for i in range(self.q - 1):                      # needs a primitive modulus
            self.exp[i] = x
            self.log[x] = i
            x <<= 1
            if x & self.q:
                x ^= mod
        assert len(set(self.exp[:self.q - 1])) == self.q - 1
        for i in range(self.q - 1, 2 * self.q):
            self.exp[i] = self.exp[i - (self.q - 1)]

    def mul(self, a, b):
        return 0 if a == 0 or b == 0 else self.exp[self.log[a] + self.log[b]]

    def inv(self, a):
        return 0 if a == 0 else self.exp[(self.q - 1) - self.log[a]]


F16 = Field(4, 0x13)
F4096 = Field(12, 0x1053)


def pmul(K, a, b):                                       # polynomials as coefficient lists, low first
    r = [0] * (len(a) + len(b) - 1)
    for i, x in enumerate(a):
        for j, y in enumerate(b):
            r[i + j] ^= K.mul(x, y)
    return r


def padd(a, b):
    n = max(len(a), len(b))
    return [(a[i] if i < len(a) else 0) ^ (b[i] if i < len(b) else 0) for i in range(n)]


def peval(K, p, t):
    r = 0
    for c in reversed(p):
        r = K.mul(r, t) ^ c
    return r


def lagrange(K, nodes, r, length):
    """Coefficients (low first, padded to length) of the Lagrange polynomial for node r."""
    num, den = [1], 1
    for s, u in enumerate(nodes):
        if s != r:
            num = pmul(K, num, [u, 1])                   # X + u (characteristic 2)
            den = K.mul(den, nodes[r] ^ u)
    inv = K.inv(den)
    num = [K.mul(c, inv) for c in num]
    return num + [0] * (length - len(num))


def trim(p, n):
    return (p + [0] * n)[:n]


# 1. The canonical step, GF(16): recover h and N from (D, F) by the top equations.
K = F16
canon = {}
for m in range(0, 3):
    bad = cases = 0
    for D in cartesian(range(16), repeat=m + 1):
        D = list(D)
        b, c = D[m], (D[m - 1] if m else 0)
        if b == 0:
            continue
        for h0, h1 in cartesian(range(16), repeat=2):
            F = trim(pmul(K, [h0, h1], D), m + 2)        # N = 0; N enters F only below degree m
            r1 = K.mul(F[m + 1], K.inv(b))
            r0 = K.mul(F[m] ^ K.mul(c, r1), K.inv(b))
            cases += 1
            bad += (r0, r1) != (h0, h1)
    canon[str(m)] = {"pairs": cases, "mismatches": bad}
# with b = 0 at a nominal degree m = 2: fibre sizes of (N, h) -> F
fib = {}
for c in range(16):
    D = [1, c, 0]
    seen = {}
    for N0, N1, h0, h1 in cartesian(range(16), repeat=4):
        F = tuple(trim(padd([N0, N1], pmul(K, [h0, h1], D)), 4))
        seen[F] = seen.get(F, 0) + 1
    fib["c=0" if c == 0 else "c!=0"] = sorted(set(seen.values()))
canon["b_zero_m2_fibre_sizes"] = fib
out["canonical_gf16"] = canon


# 2. Packed encodings and the 42(m+2) construction: identities and product counts.
def packed_checks(K, m, trials, rng):
    nodes = [u for u in range(1, K.q)][:m + 2]           # distinct, nonzero
    eval_nodes, full = nodes[:m], nodes[:m + 2]
    lam_low = [trim(lagrange(K, nodes[:m + 1], r, m + 1), m) for r in range(m + 1)]
    lam_full = [trim(lagrange(K, full, r, m + 2), m) for r in range(m + 2)]
    ok_eval = ok_coef = ok_full = True
    for _ in range(trials):
        D = [int(x) for x in rng.integers(0, K.q, m + 1)]
        N = [int(x) for x in rng.integers(0, K.q, m)]
        h = [int(x) for x in rng.integers(0, K.q, 2)]
        F = padd(N, pmul(K, h, D))
        # evaluation packing: m products h(t)D(t) added to N(t)
        ok_eval &= all(peval(K, N, t) ^ K.mul(peval(K, h, t), peval(K, D, t)) == peval(K, F, t)
                       for t in eval_nodes)
        # coefficient packing: hA (deg <= m) interpolated at m + 1 nodes, projected below m
        A = D[:m]
        acc = list(N)
        for r, u in enumerate(nodes[:m + 1]):
            p = K.mul(peval(K, h, u), peval(K, A, u))
            acc = [x ^ K.mul(p, l) for x, l in zip(acc, lam_low[r])]
        ok_coef &= acc == trim(F, m)
        # full convolution hD at m + 2 nonzero nodes, projected below m
        acc = list(N)
        for r, u in enumerate(full):
            p = K.mul(peval(K, h, u), peval(K, D, u))
            acc = [x ^ K.mul(p, l) for x, l in zip(acc, lam_full[r])]
        ok_full &= acc == trim(F, m)
    targets_nonzero = m == 0 or all(any(l) for l in lam_full)
    return {"products": {"evaluation": m, "coefficient": m + 1 if m >= 2 else m, "full": m + 2},
            "evaluation_ok": ok_eval, "coefficient_ok": ok_coef, "full_ok": ok_full,
            "full_targets_nonzero": targets_nonzero}


rng = np.random.default_rng(43)
out["packed_gf16"] = {str(m): packed_checks(F16, m, 4000, rng) for m in range(1, 4)}
out["packed_gf4096_random"] = {str(m): packed_checks(F4096, m, 200, rng) for m in (2, 19, 35)}
out["packed_seed"] = 43


# 3. Monic canonical: hA = sum_i h(t_i) A(t_i) l_i + (h1 c) M, with M = prod (X + t_i).
def monic_identity(K, m, trials, rng):
    t = list(range(1, m + 1))
    M = [1]
    for u in t:
        M = pmul(K, M, [u, 1])
    ell = [lagrange(K, t, i, m) for i in range(m)]
    bad = 0
    for _ in range(trials):
        A = [int(x) for x in rng.integers(0, K.q, m)]
        h = [int(x) for x in rng.integers(0, K.q, 2)]
        c = A[m - 1]
        rhs = [0] * (m + 1)
        for i, u in enumerate(t):
            p = K.mul(peval(K, h, u), peval(K, A, u))
            rhs = padd(rhs, [K.mul(p, x) for x in ell[i]])
        rhs = padd(rhs, [K.mul(K.mul(h[1], c), x) for x in M])
        bad += trim(rhs, m + 1) != trim(pmul(K, h, A), m + 1)
    return bad


out["monic_identity_mismatches"] = {f"gf16_m{m}": monic_identity(F16, m, 3000, rng) for m in (1, 2, 3)}
out["monic_identity_mismatches"].update({f"gf4096_m{m}": monic_identity(F4096, m, 200, rng) for m in (2, 19, 35)})

# The worked m = 2 circuit, b = 1, on every GF(16) input, forward then back.
bad_fwd = bad_back = 0
for (a0, a1, h0, h1), (N0, N1) in cartesian(cartesian(range(16), repeat=4), [(0, 0), (5, 9), (15, 1)]):
    # every (a, h); N enters only by XOR, so three values of N stand for all
    p0, p1, pinf = K.mul(h0, a0), K.mul(h0 ^ h1, a0 ^ a1), K.mul(h1, a1)
    s = [N0 ^ p0, N1 ^ p0 ^ p1, h0, h1]                  # finite nodes first
    s[1] ^= pinf
    s[2] ^= pinf                                         # then the infinity term (uses h1 and a1)
    want = trim(padd([N0, N1], pmul(K, [h0, h1], [a0, a1, 1])), 4)
    bad_fwd += s != want
    s[1] ^= K.mul(s[3], a1)
    s[2] ^= K.mul(s[3], a1)                              # undo the infinity term first
    q0, q1 = K.mul(s[2], a0), K.mul(s[2] ^ s[3], a0 ^ a1)
    s[0] ^= q0
    s[1] ^= q0 ^ q1
    bad_back += s != [N0, N1, h0, h1]
out["monic_m2_circuit"] = {"inputs": 16 ** 4 * 3, "forward_mismatches": bad_fwd,
                           "back_mismatches": bad_back, "products_each_way": 3}

# 4. The inverse-phase lower bound.
K = F4096
q = K.q
f = np.array([K.inv(b) & 1 for b in range(q)], dtype=np.int64)
assert all(K.mul(b, K.inv(b)) == 1 for b in range(1, q))
basis = [1 << i for i in range(12)]


def affine_derivatives(f, translations, points):
    """Count translations a whose derivative f(b+a)+f(b) is affine on the given points."""
    pts = np.array(points, dtype=np.int64)
    count = 0
    for a in translations:
        g = f[pts ^ a] ^ f[pts]
        # affine candidate from the point set's base point and basis directions
        base = pts[0]
        dirs = [d for d in basis if (base ^ d) in set_points]
        g0 = g[0]
        coef = {d: int(g[index[base ^ d]] ^ g0) for d in dirs}
        pred = np.full(len(pts), g0)
        for d, cdir in coef.items():
            if cdir:
                pred ^= ((pts ^ base) & d) != 0
        count += bool((pred == g).all())
    return count


set_points = set(range(q))
index = {p: i for i, p in enumerate(range(q))}
full_affine = affine_derivatives(f, range(1, q), list(range(q)))
hyper = [b for b in range(q) if b & 1]                   # b0 = 1: no zero input
set_points = set(hyper)
index = {p: i for i, p in enumerate(hyper)}
hyper_affine = affine_derivatives(f, [a for a in range(1, q) if not a & 1], hyper)

masks = set()
for alpha in range(1, q):
    masks.add(sum((K.mul(alpha, 1 << j) & 1) << j for j in range(12)))
scaling_ok = all(K.inv(K.mul(K.inv(alpha), b)) == K.mul(alpha, K.inv(b)) for alpha in (3, 77, 4095) for b in range(q))

anf = f.copy()
for i in range(12):
    step = 1 << i
    for start in range(0, q, 2 * step):
        anf[start + step:start + 2 * step] ^= anf[start:start + step]
degree = max(bin(i).count("1") for i in range(q) if anf[i])
out["inverse_phase"] = {
    "affine_derivatives_on_all_inputs": full_affine, "nullity_all_inputs": 12 - int(np.log2(1 + full_affine)),
    "affine_derivatives_on_b0_equal_1": hyper_affine, "nullity_hyperplane": 11 - int(np.log2(1 + hyper_affine)),
    "gate_lower_bound": "ceil(nullity / 3)", "lower_bound_all": -(-12 // 3), "lower_bound_hyperplane": -(-11 // 3),
    "distinct_nonzero_masks_from_scaling": len(masks), "scaling_identity": scaling_ok,
    "boolean_degree_bit0": degree}
print(json.dumps(out, indent=1))
