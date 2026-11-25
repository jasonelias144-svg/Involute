"""Our own check of ChatGPT's packet 044 (written by Claude).

The packet (2026-11-24, kept with the founder's records, not here) answers
Question 4 of brief 2026-11-24-8: a packed replacement for the public
synthesis chain F = q_k N + P D. Its finding is negative: the packed step of
packet 043 does not compose along the chain. This script runs none of the
packet's code, kernels or compiled checker; it rebuilds each finite claim
with our own arithmetic (tools/gfield.py):

1. the fixed quadratics over GF(16) are irreducible and are shifts of q0;
2. the canonical step (N, P) -> F = qN + PD is injective exactly when q does
   not divide D, with a kernel of size |K|^2 otherwise (every D, r = 2, 3);
   recovery P = f/d, N = (F + PD)/q on samples;
3. the local packing H_i = q(t_i)N(t_i) + P(t_i)D(t_i) and its reading
   F = I + M S, S = (I + P D)/M at theta, both ways, on samples;
4. the two-step collisions: the packet's GF(16) family; the packet's two
   general witnesses for every pair of node sets (S, T); our own count of
   the head pairs for which the two-step packed map is singular; and the
   coefficient-packing family;
5. the quadratic-field product with three base products;
6. the quotient-phase identity <mu, f/d> = Tr(s/n), on every input and
   mask over GF(16)[theta], and on samples over GF(2^12)[theta];
7. which measurement corrections in the 396-gate recovery are Clifford
   (Boolean degree at most 2);
8. the packet's totals and counts, recomputed.

    python3 tools/check_packet044.py > result.json
"""
import json
import os
import sys
from itertools import combinations

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gfield import (Field, Quad, anf_degree, deg, interpolate, node_poly, padd,  # noqa: E402
                    pdivmod, peval, pmul, pscale, rank, trim)

out = {}
rng = np.random.default_rng(44)
K16 = Field(4, 0x13)
K12 = Field(12, 0x1053)


def quad(kappa):
    return [kappa, 1, 1]                                  # X^2 + X + kappa


# 1. The fixed quadratics over GF(16).
K = K16
kap = {"q0": 8, "q1": 14, "q2": 15}
shift = {}
for t in (0, 2, 4):
    shift[str(t)] = 8 ^ K.mul(t, t) ^ t                  # q0(X + t) = X^2 + X + (8 + t^2 + t)
out["quadratics_gf16"] = {
    "trace_of_constant": {k: K.trace(v) for k, v in kap.items()},
    "roots": {k: [t for t in range(16) if peval(K, quad(v), t) == 0] for k, v in kap.items()},
    "q0_shifted_by_0_2_4": shift,
}
kappa12 = next(k for k in range(1, 4096) if K12.trace(k) == 1)
out["gf4096_quadratic_constant_used"] = kappa12


# 2. The canonical step: kernel of (N, P) -> qN + PD for every D.
def canonical_kernels(K, kappa, r):
    q, E = quad(kappa), Quad(K, kappa)
    bad = divisible = 0
    for code in range(K.q ** (r + 1)):
        D = [(code // K.q ** i) % K.q for i in range(r + 1)]
        cols = [trim(pmul(K, q, [0] * i + [1]), r + 2) for i in range(r)]
        cols += [trim(pmul(K, [0] * j + [1], D), r + 2) for j in range(2)]
        rows = [[c[i] for c in cols] for i in range(r + 2)]
        kernel_dim = (r + 2) - rank(K, rows)
        div = E.at(D) == (0, 0)
        divisible += div
        bad += kernel_dim != (2 if div else 0)
    return {"denominators": K.q ** (r + 1), "divisible_by_q": divisible, "mismatches": bad}


out["canonical_kernel_gf16"] = {f"r{r}": canonical_kernels(K16, 8, r) for r in (2, 3)}


def canonical_recovery(K, kappa, r, trials):
    q, E = quad(kappa), Quad(K, kappa)
    bad = skipped = 0
    for _ in range(trials):
        N = [int(x) for x in rng.integers(0, K.q, r)]
        D = [int(x) for x in rng.integers(0, K.q, r + 1)]
        P = [int(x) for x in rng.integers(0, K.q, 2)]
        F = trim(padd(pmul(K, q, N), pmul(K, P, D)), r + 2)
        d, f = E.at(D), E.at(F)
        if d == (0, 0):
            skipped += 1
            continue
        p = E.div(f, d)
        num = padd(F, pmul(K, list(p), D))
        Nq, rem = pdivmod(K, num, q)
        bad += list(p) != P or any(rem) or trim(Nq, r) != N
    return {"trials": trials, "skipped_q_divides_D": skipped, "mismatches": bad}


out["canonical_recovery"] = {
    "gf16_r2": canonical_recovery(K16, 8, 2, 20000), "gf16_r3": canonical_recovery(K16, 8, 3, 20000),
    "gf4096_r2": canonical_recovery(K12, kappa12, 2, 500), "gf4096_r19": canonical_recovery(K12, kappa12, 19, 100),
    "gf4096_r34": canonical_recovery(K12, kappa12, 34, 50)}


# 3. The local packing and its reading.
def local_packing(K, kappa, r, trials):
    q, E = quad(kappa), Quad(K, kappa)
    nodes = list(range(r)) if r <= K.q else None
    M = node_poly(K, nodes)
    q_at = [peval(K, q, t) for t in nodes]
    bad_fwd = bad_back = 0
    for _ in range(trials):
        N = [int(x) for x in rng.integers(0, K.q, r)]
        D = [int(x) for x in rng.integers(0, K.q, r + 1)]
        P = [int(x) for x in rng.integers(0, K.q, 2)]
        F = trim(padd(pmul(K, q, N), pmul(K, P, D)), r + 2)
        H = [K.mul(q_at[i], peval(K, N, t)) ^ K.mul(peval(K, P, t), peval(K, D, t)) for i, t in enumerate(nodes)]
        I = interpolate(K, nodes, H)
        S = E.div(E.add(E.at(I), E.mul(E.at(P), E.at(D))), E.at(M))
        Fr = trim(padd(I, pmul(K, M, list(S))), r + 2)
        bad_fwd += Fr != F
        Nt = [K.div(H[i] ^ K.mul(peval(K, P, t), peval(K, D, t)), q_at[i]) for i, t in enumerate(nodes)]
        bad_back += interpolate(K, nodes, Nt) != N
    return {"trials": trials, "q_nonzero_at_nodes": all(q_at), "reading_mismatches": bad_fwd,
            "undo_mismatches": bad_back}


out["local_packing"] = {
    "gf16_r2": local_packing(K16, 8, 2, 5000), "gf16_r3": local_packing(K16, 8, 3, 5000),
    "gf16_r4": local_packing(K16, 8, 4, 5000), "gf4096_r2": local_packing(K12, kappa12, 2, 300),
    "gf4096_r19": local_packing(K12, kappa12, 19, 40), "gf4096_r34": local_packing(K12, kappa12, 34, 20)}


# 4. Two-step collisions over GF(16), r = 2, with q0 and q1.
K = K16
q0, q1 = quad(8), quad(14)
E0, E1q = Quad(K, 8), Quad(K, 14)


def two_step(A, B, P, Q):
    C = padd(pmul(K, q0, A), pmul(K, P, B))
    E = padd(pmul(K, q1, B), pmul(K, Q, C))
    return trim(C, 4), trim(E, 5)


def nonsingular(B, C):
    return E0.at(B) != (0, 0) and E1q.at(C) != (0, 0)


# (a) The packet's family: S = {0, 1}, T = {0, 1, 2}, B = bX(X + 1), P = 1, Q = q1(2).
S0, T0 = [0, 1], [0, 1, 2]
Qc = peval(K, q1, 2)
packed, canon, ok = set(), set(), True
for b in range(1, 16):
    C, E = two_step([0, 0], [0, b, b], [1, 0], [Qc, 0])
    packed.add((tuple(peval(K, C, s) for s in S0), (1, 0), tuple(peval(K, E, t) for t in T0), (Qc, 0)))
    canon.add((tuple(C), tuple(E)))
    ok &= nonsingular([0, b, b], C)
out["collision_family_gf16"] = {"q1_at_2": Qc, "distinct_packed": len(packed), "packed": [list(map(list, p)) for p in packed][0],
                                "distinct_canonical": len(canon), "all_nonsingular": ok}


# (b) The packet's general witnesses, for every 2-node S and 3-node T.
def witness(S, T):
    new = [t for t in T if t not in S]
    if len(new) <= 2:
        H = pmul(K, [new[0], 1], [new[-1], 1])           # split monic quadratic vanishing on the new nodes
        return [0, 0], node_poly(K, S), [1, 0], padd(q1, H)
    s0, s1 = S
    t0, t1, t2 = T
    B = pmul(K, [s1, 1], [t0, 1])
    R = pmul(K, [t1, 1], [t2, 1])
    h = K.div(peval(K, q1, s0), peval(K, R, s0))
    num = padd(q1, pscale(K, h, R))
    Q, rem = pdivmod(K, num, [s0, 1])
    assert not any(rem)
    return [0, 0], B, [s0, 1], Q


cases = failures = 0
for S in combinations(range(16), 2):
    for T in combinations(range(16), 3):
        A, B, P, Q = witness(list(S), list(T))
        C, E = two_step(A, B, P, trim(Q, 2))
        good = (deg(Q) <= 1 and deg(B) <= 2 and any(C) and nonsingular(B, C)
                and all(peval(K, C, s) == 0 for s in S) and all(peval(K, E, t) == 0 for t in T))
        cases += 1
        failures += not good
out["general_witnesses_gf16"] = {"node_set_pairs": cases, "failures": failures}


# (c) Our own count: for S = {0,1}, T = {0,1,2}, for which heads (P, Q) is the
# K-linear packed map (A, B) -> (C(S), E1(T)) singular, and does its kernel
# then hold an input on which both quadratic residues are nonzero?
def nullspace(rows, ncols):
    m = [list(r) for r in rows]
    piv_cols, rk = [], 0
    for c in range(ncols):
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
        piv_cols.append(c)
        rk += 1
    basis = []
    for free in (c for c in range(ncols) if c not in piv_cols):
        v = [0] * ncols
        v[free] = 1
        for i, pc in enumerate(piv_cols):
            v[pc] = m[i][free]                           # characteristic 2: minus is plus
        basis.append(v)
    return basis


pw = {x: [1, x, K.mul(x, x)] for x in range(16)}
singular = singular_bad = 0
kernel_dims = {}
for P0 in range(16):
    for P1 in range(16):
        for Qa in range(16):
            for Qb in range(16):
                rows = []
                for s in S0:
                    cq, cp = peval(K, q0, s), P0 ^ K.mul(P1, s)
                    rows.append([K.mul(cq, pw[s][i]) for i in range(2)] + [K.mul(cp, pw[s][j]) for j in range(3)])
                for t in T0:
                    c0, cp, cq1, cQ = peval(K, q0, t), P0 ^ K.mul(P1, t), peval(K, q1, t), Qa ^ K.mul(Qb, t)
                    rows.append([K.mul(K.mul(cQ, c0), pw[t][i]) for i in range(2)]
                                + [K.mul(cq1 ^ K.mul(cQ, cp), pw[t][j]) for j in range(3)])
                basis = nullspace(rows, 5)
                if not basis:
                    continue
                singular += 1
                kernel_dims[len(basis)] = kernel_dims.get(len(basis), 0) + 1
                # search the kernel for a nonsingular input (all of it when small)
                found = False
                for coeffs in np.ndindex(*([16] * len(basis))):
                    if not any(coeffs):
                        continue
                    v = [0] * 5
                    for c, bv in zip(coeffs, basis):
                        v = [x ^ K.mul(int(c), y) for x, y in zip(v, bv)]
                    A, B = v[:2], v[2:]
                    C, _ = two_step(A, B, [P0, P1], [Qa, Qb])
                    if nonsingular(B, C):
                        found = True
                        break
                singular_bad += found
out["packed_map_singular_heads_gf16"] = {
    "head_pairs": 16 ** 4, "singular": singular, "kernel_dimensions": kernel_dims,
    "singular_with_a_nonsingular_collision": singular_bad}

# (c') The same count on larger fields, by sampling heads: does the singular
# fraction fall like 1/|K| (a per-step failure rate like a leading-pivot division)?
def singular_rate(Kf, k0, samples):
    qa, qb = quad(k0), quad(k0 ^ Kf.mul(2, 2) ^ 2)      # q1 = q0 shifted by 2
    Ea, Eb = Quad(Kf, k0), Quad(Kf, k0 ^ Kf.mul(2, 2) ^ 2)
    hits = with_collision = 0
    for _ in range(samples):
        P0, P1, Qa, Qb = (int(x) for x in rng.integers(0, Kf.q, 4))
        rows = []
        for s_ in S0:
            cq, cp = peval(Kf, qa, s_), P0 ^ Kf.mul(P1, s_)
            pws = [1, s_, Kf.mul(s_, s_)]
            rows.append([Kf.mul(cq, pws[i]) for i in range(2)] + [Kf.mul(cp, pws[j]) for j in range(3)])
        for t in T0:
            c0, cp, cq1, cQ = peval(Kf, qa, t), P0 ^ Kf.mul(P1, t), peval(Kf, qb, t), Qa ^ Kf.mul(Qb, t)
            pwt = [1, t, Kf.mul(t, t)]
            rows.append([Kf.mul(Kf.mul(cQ, c0), pwt[i]) for i in range(2)]
                        + [Kf.mul(cq1 ^ Kf.mul(cQ, cp), pwt[j]) for j in range(3)])
        if rank(Kf, rows) < 5:
            hits += 1
    return {"field_size": Kf.q, "samples": samples, "singular": hits, "rate": hits / samples,
            "one_over_field_size": 1 / Kf.q}


out["packed_map_singular_rate_sampled"] = {
    "gf16_exact_rate": singular / 16 ** 4,
    "gf256": singular_rate(Field(8, 0x11D), next(k for k in range(1, 256) if Field(8, 0x11D).trace(k) == 1), 100000),
    "gf4096": singular_rate(K12, kappa12, 400000)}

# (d) Coefficient packing: B = bX^2, P = 1, Q = kappa1.
packed, canon, ok = set(), set(), True
for b in range(1, 16):
    C, E = two_step([0, 0], [0, 0, b], [1, 0], [14, 0])
    packed.add((tuple(C[:2]), tuple(E[:3])))
    canon.add((tuple(C), tuple(E)))
    ok &= nonsingular([0, 0, b], C)
out["coefficient_collision_gf16"] = {"distinct_packed_low_parts": len(packed), "distinct_canonical": len(canon),
                                     "all_nonsingular": ok}


# 5. The quadratic-field product with three base products.
E = Quad(K16, 8)
bad = sum(E.mul((a, b), (c, e)) != E.mul_schoolbook((a, b), (c, e))
          for a in range(16) for b in range(16) for c in range(16) for e in range(16))
E12 = Quad(K12, kappa12)
bad12 = 0
for _ in range(20000):
    u, v = tuple(int(x) for x in rng.integers(0, 4096, 2)), tuple(int(x) for x in rng.integers(0, 4096, 2))
    bad12 += E12.mul(u, v) != E12.mul_schoolbook(u, v)
out["three_product_rule"] = {"gf16_pairs": 65536, "gf16_mismatches": bad, "gf4096_samples": 20000,
                             "gf4096_mismatches": bad12}


# 6. The quotient-phase identity <mu, f/d> = Tr(s/n).
def parity(x):
    return bin(x).count("1") & 1


def trace_duals(K):
    dual = {}
    for u in range(K.q):
        m = sum(K.trace(K.mul(u, 1 << i)) << i for i in range(K.n))
        dual[m] = u
    return dual


def s_of(K, kappa, d, f, u, v):
    a, b = d
    c, e = f
    return K.mul(a, K.mul(u, c) ^ K.mul(v, e)) ^ K.mul(b, K.mul(u ^ v, c) ^ K.mul(K.mul(u, kappa), e))


dual16 = trace_duals(K16)
par16 = np.array([parity(x) for x in range(16)])
ok_dual = len(dual16) == 16 and all(K16.trace(K16.mul(dual16[m], x)) == parity(m & x) for m in range(16) for x in range(16))
T16 = K16.table()
tr16 = np.array([K16.trace(x) for x in range(16)])
inv16 = np.array([0] + [K16.inv(x) for x in range(1, 16)])
ds = [(a, b) for b in range(16) for a in range(16) if (a, b) != (0, 0)]
fs = [(c, e) for e in range(16) for c in range(16)]
A_ = np.array([[d[0] for _ in fs] for d in ds])
B_ = np.array([[d[1] for _ in fs] for d in ds])
C_ = np.array([[f[0] for f in fs] for _ in ds])
Ee = np.array([[f[1] for f in fs] for _ in ds])
quo = [[E.div(f, d) for f in fs] for d in ds]
X_ = np.array([[p[0] for p in row] for row in quo])
Y_ = np.array([[p[1] for p in row] for row in quo])
Nn = T16[A_, A_] ^ T16[A_, B_] ^ T16[8, T16[B_, B_]]
assert (Nn != 0).all()
bad_phase = 0
for m0 in range(16):
    for m1 in range(16):
        u, v = dual16[m0], dual16[m1]
        lhs = par16[m0 & X_] ^ par16[m1 & Y_]
        s = T16[A_, T16[u, C_] ^ T16[v, Ee]] ^ T16[B_, T16[u ^ v, C_] ^ T16[T16[u, 8], Ee]]
        rhs = tr16[T16[s, inv16[Nn]]]
        bad_phase += int((lhs != rhs).sum())
dual12 = trace_duals(K12)
bad12 = 0
for _ in range(20000):
    d = tuple(int(x) for x in rng.integers(0, 4096, 2))
    if d == (0, 0):
        continue
    f = tuple(int(x) for x in rng.integers(0, 4096, 2))
    m0, m1 = (int(x) for x in rng.integers(0, 4096, 2))
    p = E12.div(f, d)
    lhs = parity(m0 & p[0]) ^ parity(m1 & p[1])
    s = s_of(K12, kappa12, d, f, dual12[m0], dual12[m1])
    bad12 += lhs != K12.trace(K12.div(s, E12.norm(d)))
out["quotient_phase_identity"] = {
    "trace_duals_bijective_gf16": ok_dual, "trace_duals_gf4096": len(dual12),
    "gf16_cases": len(ds) * len(fs) * 256, "gf16_mismatches": bad_phase,
    "gf4096_samples": 20000, "gf4096_mismatches": bad12}


# 7. Which corrections are Clifford: Boolean degree of each measured word as a
# function of the words it is corrected from (GF(16)[theta], words of 8 bits).
def word(p):
    return p[0] | (p[1] << 4)


def split(x):
    return (x & 15, x >> 4)


def max_degree(fn, nvars, nbits):
    vals = [fn(i) for i in range(1 << nvars)]
    tables = [[(v >> k) & 1 for v in vals] for k in range(nbits)]
    return max(anf_degree(t) for t in tables)


norm_deg = max_degree(lambda i: E.norm(split(i)), 8, 4)
g_deg = max_degree(lambda i: word(E.mul(E.conj(split(i & 255)), split(i >> 8))), 16, 8)
f_deg = max_degree(lambda i: word(E.mul(split(i & 255), split(i >> 8))), 16, 8)
V_deg = max_degree(lambda i: (K16.inv(E.norm(split(i))) if i else 0), 8, 4)
out["correction_degrees_gf16"] = {
    "norm_n_from_d": norm_deg, "g_from_d_f": g_deg, "f_from_d_P": f_deg, "V_inverse_norm_from_d": V_deg,
    "clifford_means_at_most": 2}


# 8. The packet's totals and counts.
rs = range(2, 35)
sr = sum(rs)
recovery = [42 + 66, 0, 126, 42, 42, 0, 42 + 36]
out["totals"] = {
    "sum_r": sr, "sum_r_plus_2": sum(r + 2 for r in rs), "sum_r_plus_3": sum(r + 3 for r in rs),
    "conversion_126_plus_192": 126 + 192, "quotient_phase_42_84_66": 42 + 84 + 66,
    "recovery_396": sum(recovery),
    "clean_packed_forward": 42 * sr + 33 * 318, "clean_full_convolution_forward": 42 * sum(r + 2 for r in rs) + 33 * 192,
    "clean_undo": 42 * sr + 33 * 396,
    "split_minus_full_convolution": 42 * 33,
    "live_words_identity_852": sorted({12 * (2 * r + 3) + 24 * (34 - r) for r in rs}),
    "full_chain_history_qubits": 2 * 33 * 12,
    "union_bound": 33 / 2 ** 24, "expected_shots_hit": 33 * 102400 / 2 ** 24,
    "linear_pivot_first_moment": 33 * 102400 / 4096,
    "public_forward_by_our_reading": "42 * 660 = 27,720 plus 280 in small surcharges (docs/analysis/dqi-portfolio-decoder.md)"}
print(json.dumps(out, indent=1))
