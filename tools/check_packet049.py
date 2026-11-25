"""Our own check of ChatGPT's packet 049, the dqi pair queries (written by Claude).

None of the packet's code is run. Its data (the public generator's term
tables and witness parameters, extracted by ChatGPT as JSON) is read as data,
and every claim below is recomputed with our own field arithmetic
(tools/gfield.py) in K = GF(2^12), modulus 0x1053, and
L = K[theta]/(theta^2 + theta + alpha^11).

    python3 tools/check_packet049.py PACKET_DIR TRACE_DIR > result.json

PACKET_DIR is the unpacked packet's 049/ folder; TRACE_DIR holds our own
term lists from the Kaggle trace (tools/pairq_tensor.py): terms_h0.json and
terms_h1306.json. Sections:
 1. every term table in the packet against the closed form
    F_h(H, N) = (H N, (h H + tr H) N^2), h = 1/q (h = 0 for key 0), with the
    output order D (bits 0-23) then Z (bits 24-47);
 2. our own traced term lists against the packet's tables for the same h;
 3. the two-query composition (their (3)), its Boolean degrees, the sharp-head
    identity (5) and the gauge conjugacy Q_h = G_h Q_0 G_h, on random states;
 4. the small leaves (x, y) -> (x y, x y^2) over GF(8) and GF(16): every
    output slice's rank, the code bounds, and our flip walk's upper bounds;
 5. the complete tensors: the slice-rank formula against direct ranks, the
    alpha = 0 family, random slices, and the code-bound arithmetic (67, 87);
 6. the six witnesses: the norm condition, the matched sites (the quartic's
    four) and no vanishing value, and the 180-term search replayed in full;
 7. Frobenius orbits of the current constants;
 8. the score-threshold table.
"""
import hashlib
import json
import os
import random
import sys
from math import ceil

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gfield import Field  # noqa: E402
import flip_tensor  # noqa: E402

PACKET, TRACE = sys.argv[1], sys.argv[2]
K = Field(12, 0x1053)
BETA = K.exp[11]
out = {}


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


# ---------------------------------------------------------------- L arithmetic
def lo(v):
    return v & 0xFFF


def hi(v):
    return v >> 12


def lmul(x, y):
    p0, p2 = K.mul(lo(x), lo(y)), K.mul(hi(x), hi(y))
    p1 = K.mul(lo(x), hi(y)) ^ K.mul(hi(x), lo(y))
    return (p0 ^ K.mul(BETA, p2)) | ((p1 ^ p2) << 12)


def conj(x):            # theta -> theta + 1, the conjugation fixing K
    return (lo(x) ^ hi(x)) | (hi(x) << 12)


def norm(x):
    n = lmul(x, conj(x))
    assert hi(n) == 0
    return n


def linv(x):
    assert x
    return lmul(conj(x), K.inv(norm(x)))


def lpow(x, e):
    r = 1
    while e:
        if e & 1:
            r = lmul(r, x)
        x = lmul(x, x)
        e >>= 1
    return r


def lsqrt(x):
    for _ in range(23):
        x = lmul(x, x)
    return x


def tr(x):              # Tr_{L/K}: the theta coefficient
    return hi(x)


def closed_form(h):
    """Tensor of F_h as a dict (i, j) -> 48-bit output, D = H N in bits 0-23, Z in 24-47."""
    T = {}
    for i in range(24):
        for j in range(24):
            H, N = 1 << i, 1 << j
            d = lmul(H, N)
            z = lmul((lmul(h, H) if h else 0) ^ tr(H), lmul(N, N))
            T[(i, j)] = d | (z << 24)
    return T


def tensor(terms):
    T = {(i, j): 0 for i in range(24) for j in range(24)}
    for a, b, c in terms:
        for i in range(24):
            if a >> i & 1:
                for j in range(24):
                    if b >> j & 1:
                        T[(i, j)] ^= c
    return T


def swap_halves(c):
    return (c >> 24) | ((c & 0xFFFFFF) << 24)


# ---------------------------------------------------------------- 1. tables
data_path = os.path.join(PACKET, "source_recovery", "tensor_data_extracted.json")
D = json.load(open(data_path))
cur = set(D["current_nonzero_q"]) | {0}
sec1 = {"file_sha256": sha(data_path), "tables": 0, "current_tables": 0, "all_equal_closed_form": True,
        "term_counts": {}, "failures": []}
for key, terms in D["tables"].items():
    q = int(key)
    h = 0 if q == 0 else K.inv(q)
    ok = tensor(terms) == closed_form(h)
    sec1["tables"] += 1
    sec1["current_tables"] += q in cur
    sec1["term_counts"][len(terms)] = sec1["term_counts"].get(len(terms), 0) + 1
    if not ok:
        sec1["all_equal_closed_form"] = False
        sec1["failures"].append(q)
sec1["current_literal_covered"] = sorted(set(D["current_literal_q"]) - {int(k) for k in D["tables"]}) == []
sec1["h0_table_terms"] = len(D["tables"]["0"])
out["1_tables_vs_closed_form"] = sec1

# ---------------------------------------------------------------- 2. our trace
sec2 = {}
for name, h in (("terms_h0.json", 0), ("terms_h1306.json", 1306)):
    path = os.path.join(TRACE, name)
    ours = [tuple(t) for t in json.load(open(path))["terms"]]
    # our trace lists outputs in increasing qubit order: the syndrome word Z (qubits 144-167) first,
    # then the carry D (840-863); the generator's order is D then Z
    ours_gen = sorted((a, b, swap_halves(c)) for a, b, c in ours)
    q = 0 if h == 0 else K.inv(h)
    theirs = sorted(tuple(t) for t in D["tables"].get(str(q), []))
    sec2[name] = {"sha256": sha(path), "h": h, "q": q, "q_is_current": q in cur, "terms": len(ours),
                  "same_terms_as_packet_table": ours_gen == theirs,
                  "same_tensor_as_closed_form": tensor(ours_gen) == closed_form(h)}
out["2_our_trace_vs_tables"] = sec2

# ---------------------------------------------------------------- 3. composition, degrees, sharp head, gauge
rng = random.Random(49)


def rand_l():
    return rng.getrandbits(24)


def rand_k_nonzero():
    return rng.randrange(1, 4096)


def query(h, q, H, N, Dv, Z):
    """Their (1): (H; N, D, Z) -> (H; D + H N, q N, q [Z + (h H + tr H) N^2])."""
    return (Dv ^ lmul(H, N), lmul(q, N), lmul(q, Z ^ lmul((lmul(h, H) if h else 0) ^ tr(H), lmul(N, N))))


comp_ok, n_comp = True, 2000
for _ in range(n_comp):
    q = rand_k_nonzero()
    H, J, N, Dv, Z = (rand_l() for _ in range(5))
    N1, D1, Z1 = query(0, q, H, N, Dv, Z)
    N2, D2, Z2 = query(K.inv(q), q, J, N1, D1, Z1)
    U = Dv ^ lmul(H, N)
    b, d = tr(H), tr(J)
    e_N = lmul(q, N) ^ lmul(J, U)
    e_D = lmul(q, U)
    q2 = K.mul(q, q)
    e_Z = lmul(q2, Z) ^ lmul(K.mul(q2, b), lmul(N, N)) ^ lmul(J ^ K.mul(q, d), lmul(U, U))
    comp_ok &= (N2, D2, Z2) == (e_N, e_D, e_Z)
# Boolean degrees with H, J, N scalar bits (0 or 1 in K) and D = Z = 0
q0 = 77
deg = []
for coord in range(3):
    f = {}
    for m in range(8):
        H, J, N = m & 1, m >> 1 & 1, m >> 2 & 1
        r = query(K.inv(q0), q0, J, *query(0, q0, H, N, 0, 0))
        f[m] = r[coord]
    # Moebius transform per output bit; degree = largest monomial with a nonzero coefficient
    best = 0
    for bit in range(24):
        a = [f[m] >> bit & 1 for m in range(8)]
        for i in range(3):
            for m in range(8):
                if m >> i & 1:
                    a[m] ^= a[m ^ (1 << i)]
        for m in range(8):
            if a[m]:
                best = max(best, bin(m).count("1"))
    deg.append(best)
sharp_ok = True
for _ in range(500):
    c, d, kappa = rng.randrange(4096), rng.randrange(4096), rng.randrange(4096)
    eta = rand_l()
    Q = lmul(eta, eta) ^ eta ^ kappa
    J = c ^ lmul(d, eta)
    lhs = J ^ lmul(Q, d)                      # J(eta) + Q(eta) J'(eta), J' = d
    sharp = lsqrt(c ^ K.mul(kappa, d)) ^ lmul(lsqrt(d), eta)
    sharp_ok &= lhs == lmul(sharp, sharp)
gauge_ok = True
for _ in range(1000):
    q = rand_k_nonzero()
    h = rng.randrange(4096)
    H, N, Dv, Z = (rand_l() for _ in range(4))

    def G(N_, D_, Z_):
        return N_, D_, Z_ ^ lmul(h, lmul(N_, D_))

    lhs = query(h, q, H, N, Dv, Z)
    rhs = G(*query(0, q, H, *G(N, Dv, Z)))
    gauge_ok &= lhs == rhs
out["3_composition_degrees_sharp_gauge"] = {
    "composition_(3)_holds": comp_ok, "samples": n_comp, "seed": 49,
    "boolean_degrees_N2_D2_Z2": deg, "sharp_head_identity_(5)": sharp_ok, "sharp_samples": 500,
    "gauge_Q_h_equals_G_h_Q_0_G_h": gauge_ok, "gauge_samples": 1000,
    "gauge_price": {"99+173+99": 99 + 173 + 99, "current_nonzero_query": 183}}


# ---------------------------------------------------------------- 4. small leaves
def rank2(rows):
    rows, r = [x for x in rows if x], 0
    piv = []
    for x in rows:
        for p in piv:
            x = min(x, x ^ p)
        if x:
            piv.append(x)
    return len(piv)


leaves = {}
for n, mod in ((3, 0b1011), (4, 0b10011)):
    F = Field(n, mod)

    def leaf(x, y):
        return F.mul(x, y) | (F.mul(x, F.mul(y, y)) << n)

    # slice of output functional lam: matrix rows i -> mask over j of parity(lam & leaf(e_i, e_j))
    ranks = []
    for lam in range(1, 1 << (2 * n)):
        rows = [sum((bin(lam & leaf(1 << i, 1 << j)).count("1") & 1) << j for j in range(n)) for i in range(n)]
        ranks.append(rank2(rows))
    terms = [(1 << i, 1 << j, leaf(1 << i, 1 << j)) for i in range(n) for j in range(n)]
    span = rank2([leaf(1 << i, 1 << j) for i in range(n) for j in range(n)])
    rng_w = random.Random(n)
    w = flip_tensor.Walk(terms, rng_w)
    target = flip_tensor.tensor_of(terms, 2 * n)
    best, best_terms = len(w), [list(t) for t in w.terms.values()]
    for step in range(400000):
        if not w.flip():
            w.plus()
        if len(w) < best:
            best, best_terms = len(w), [list(t) for t in w.terms.values()]
        if step % 20000 == 19999 and len(w) <= best + 2:
            w.plus()
        if len(w) > best + 10:
            w = flip_tensor.Walk([tuple(t) for t in best_terms], rng_w)
    leaves[f"GF(2^{n})"] = {"min_slice_rank": min(ranks), "slice_rank_counts": {r: ranks.count(r) for r in sorted(set(ranks))},
                            "output_span_dim": span, "flip_walk_upper_bound": best,
                            "walk_result_valid": flip_tensor.tensor_of(best_terms, 2 * n) == target}
leaves["code_bounds"] = {"n=3: a [6, 6, >=2] code": "impossible: the only [6, 6] code is the whole space, distance 1",
                         "n=4: Hamming bound for [11, 8, >=3]": {"2^8 * (1 + 11)": 2 ** 8 * 12, "2^11": 2 ** 11}}
out["4_small_leaves"] = leaves


# ---------------------------------------------------------------- 5. complete tensors: slice ranks
def slice_rank_direct(T, lam):
    rows = [sum((bin(lam & T[(i, j)]).count("1") & 1) << j for j in range(24)) for i in range(24)]
    return rank2(rows)


def absolute_trace(x):      # Tr_{L/F2}(x), as a bit
    t, y = 0, x
    for _ in range(24):
        t ^= y
        y = lmul(y, y)
    assert t in (0, 1)
    return t


def functional_of(alpha, beta):
    """The 48-bit output functional lam(D, Z) = Tr(alpha D) + Tr(beta Z), as a mask."""
    lam = 0
    for r in range(24):
        lam |= absolute_trace(lmul(alpha, 1 << r)) << r
        lam |= absolute_trace(lmul(beta, 1 << r)) << (24 + r)
    return lam


def rank_formula(alpha, beta, c):
    """Rank of A(H) = alpha H + sqrt(beta) sqrt(c H + Tr H), H over the 24 basis vectors."""
    sb = lsqrt(beta)
    cols = [lmul(alpha, 1 << i) ^ lmul(sb, lsqrt((lmul(c, 1 << i) if c else 0) ^ tr(1 << i))) for i in range(24)]
    return rank2(cols)


sec5 = {}
for c, label in ((0, "F_0"), (K.inv(1406), "F_h, q = 1406")):
    T = closed_form(c)
    agree, ranks = True, []
    for k in range(120):
        a = 0 if k < 20 else rand_l()
        b = rand_l() if k % 7 else 0
        if a == 0 and b == 0:
            b = 1
        lam = functional_of(a, b)
        rd, rf = slice_rank_direct(T, lam), rank_formula(a, b, c)
        agree &= rd == rf
        ranks.append(rd)
    fam = sorted({rank_formula(0, rand_l() or 1, c) for _ in range(50)})
    sampled = [rank_formula(rand_l() or 1, rand_l() or 1, c) for _ in range(3000)]
    sec5[label] = {"formula_equals_direct_rank": agree, "checked": 120, "alpha_0_family_ranks": fam,
                   "random_slices_min_rank": min(sampled), "random_slices": 3000,
                   "rank_histogram": {r: sampled.count(r) for r in sorted(set(sampled))}}
sec5["griesmer"] = {"d=12,k=48": sum(ceil(12 / 2 ** i) for i in range(48)),
                    "d=22,k=48": sum(ceil(22 / 2 ** i) for i in range(48))}
out["5_complete_tensor_bounds"] = sec5

# ---------------------------------------------------------------- 6. witnesses
k16 = [x for x in range(4096) if K.pow(x, 16) == x] if hasattr(K, "pow") else None
if k16 is None:
    def kpow(x, e):
        r = 1
        for _ in range(e):
            r = K.mul(r, x)
        return r
    k16 = [x for x in range(4096) if kpow(x, 16) == x]
assert len(k16) == 16
theta = 1 << 12
theta_bar = conj(theta)
units = [1] + [lmul(s ^ theta, linv(s ^ theta_bar)) for s in range(4096)]   # t with t * conj(t) = 1
sec6 = {"F16_in_K": len(k16), "norm_one_values": len(set(units)), "witnesses": {}}
for qs in D["current_witness_q"]:
    g, sites, u, C, A, b = D["witnesses"][str(qs)]
    q = qs
    gb = conj(g)
    alpha_ = 1 ^ K.inv(q)
    norm_ok = norm(lmul(A, linv(b))) == K.mul(alpha_, alpha_)
    matched, zero_value = [], 0
    for idx, r in enumerate(k16):
        x, y = g ^ r, gb ^ r
        v = lmul(u, linv(x)) ^ C
        s = lmul(A, linv(lmul(x, x))) ^ lmul(b, linv(lmul(y, y)))
        if v == 0:
            zero_value += 1
            continue
        ratio = lmul(s, linv(v))
        if ratio and hi(ratio) == 0 and ratio in k16:
            matched.append(r)
    # the 180-term search: b = 1, A = alpha t, t over all 4097 norm-one values; group F_r by F_r^15
    sizes = {}
    for t in units:
        Av = lmul(alpha_, t)
        labels = {}
        for r in k16:
            x, y = g ^ r, gb ^ r
            Fr = lmul(Av, linv(x)) ^ lmul(x, linv(lmul(y, y)))
            lab = lpow(Fr, 15) if Fr else -1
            labels[lab] = labels.get(lab, 0) + 1
        m = max(labels.values())
        sizes[m] = sizes.get(m, 0) + 1
    sec6["witnesses"][str(qs)] = {"g": g, "norm_condition_holds": norm_ok, "matched_sites": len(matched),
                                  "value_vanishes_at": zero_value, "packet_site_list": sites,
                                  "search_parameters": len(units), "largest_class_histogram": sizes}
out["6_witnesses_and_180_search"] = sec6

# ---------------------------------------------------------------- 7. Frobenius orbits
orbit = {}
for q in D["current_nonzero_q"]:
    o, x = set(), q
    for _ in range(12):
        o.add(x)
        x = K.mul(x, x)
    orbit[q] = min(o)
groups = {}
for q, rep in orbit.items():
    groups.setdefault(rep, []).append(q)
out["7_frobenius"] = {"current_nonzero": len(orbit), "orbits": len(groups),
                      "shared_orbits": sorted(sorted(v) for v in groups.values() if len(v) > 1)}

# ---------------------------------------------------------------- 8. score thresholds
rows = []
for extra in (1, 2, 4, 6, 12, 16, 24):
    Qn = 890 + extra
    row = {"extra_qubits": extra}
    for name, T in (("static", 359597), ("mean", 35_933_704_133 / 102_400 + 621_187_126 / 102_400)):
        need = T * (1 - (890 / Qn) ** 2)          # strict improvement: dT > need
        row[name] = int(need) + 1
    row["uniform_per_call"] = -(-row["static"] // 420)
    rows.append(row)
out["8_score_thresholds"] = {"mean_T": 35_933_704_133 / 102_400 + 621_187_126 / 102_400, "rows": rows}

print(json.dumps(out, indent=1, sort_keys=True, default=str))
