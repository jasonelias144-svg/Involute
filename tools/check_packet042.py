"""Our own check of ChatGPT's packet 042 (written by Claude).

The packet (2026-11-24, kept with the founder's records, not here) answers
Question 2(d) of brief 2026-11-24-6, the synthesis step (N, D, q) -> (D, N + qD),
and Question 2(c), the 66-AND inverse's cleanup and peak qubits. This script
reads the packet's JSON as data and runs none of its code (nor its compiled
kernels). It checks:

1. the 12 phase matrices of the step's correction, against the field itself
   and against the packet-040 table;
2. the step and its inverse in GF(16), every input and every measurement
   outcome, with a small statevector run and two planted faults;
3. the information argument (a computed quotient cannot simply be dropped);
4. the inverse tower's formulas on all 4,096 inputs;
5. the five word programs of the inverse (R, T, J, H, V) against our own
   field arithmetic, every parent assignment, and their Toffoli counts;
6. the two phase constructions: erasing an inverse with 12 CCZs, and
   erasing a quotient with 30 CCZs;
7. the in-place GF(8) inverse, and the smallest Toffoli count for it;
8. the gate counts and peaks of every schedule in the answer, by our own
   bookkeeping of which words are live;
9. the packed-pivot encoding, and two closed forms.

    python3 -I tools/check_packet042.py PACKET_DIR > result.json
"""
import json, sys
from collections import deque
from itertools import permutations
import numpy as np

P = sys.argv[1]
MOD = 0x1053                      # x^12 + x^6 + x^4 + x + 1
N = 4096
out = {}
idx = np.arange(N, dtype=np.int64)


def parity(x):
    x = np.asarray(x, dtype=np.int64).copy()
    for s in (16, 8, 4, 2, 1):
        x ^= x >> s
    return x & 1


def table(mod, bits):              # ref[a, b] = a*b in GF(2^bits), built by shifting
    n = 1 << bits
    i = np.arange(n, dtype=np.int64)
    ref = np.zeros((n, n), dtype=np.int64)
    t = i.copy()
    for k in range(bits):
        ref[:, (i >> k) & 1 == 1] ^= t[:, None]
        t = t << 1
        t = np.where(t & n, t ^ mod, t)
    return ref


ref = table(MOD, 12)
inv = np.zeros(N, dtype=np.int64)
inv[1:] = np.argmax(ref[1:] == 1, axis=1)
assert (ref[idx[1:], inv[1:]] == 1).all()

# 1. The step's correction: M(e_k)[u, v] = bit k of x^u * x^v.
pm = json.load(open(f"{P}/computations/phase-001/phase_matrices.json"))
alg = json.load(open(f"{P}/inputs/multiplication42.json"))
mism_field = mism_table = 0
for k, bm in enumerate(pm["basis_matrices"]):
    assert int(bm["measurement_mask"], 16) == 1 << k
    rows = [int(r, 16) for r in bm["rows_hex"]]
    for u in range(12):
        field_row = sum(((ref[1 << u, 1 << v] >> k) & 1) << v for v in range(12))
        table_row = 0
        for s in alg["terms"]:
            if (s["out_mask"] >> k) & 1 and (s["a_mask"] >> u) & 1:
                table_row ^= s["b_mask"]
        mism_field += rows[u] != field_row
        mism_table += rows[u] != table_row
out["phase_matrices"] = {"rows": 144, "mismatches_vs_field": mism_field, "mismatches_vs_040_table": mism_table}

# 2. The step in GF(16), every (q, D, N) and every outcome m; then a statevector run.
ref16 = table(0x13, 4)
M16 = [[[(ref16[1 << u, 1 << v] >> k) & 1 for v in range(4)] for u in range(4)] for k in range(4)]


def bilinear16(m, q, d):           # q^T M(m) d over GF(2)
    s = 0
    for k in range(4):
        if m >> k & 1:
            for u in range(4):
                for v in range(4):
                    s ^= M16[k][u][v] & (q >> u) & (d >> v) & 1
    return s


bad = 0
for q in range(16):
    for d in range(16):
        for n in range(16):
            n2 = n ^ ref16[q, d]
            for m in range(16):
                bits = lambda x: bin(x).count("1") & 1
                resid = bits(m & n) ^ bits(m & n2) ^ bilinear16(m, q, d)
                bad += resid != 0
out["gf16_step_every_input_and_outcome"] = {"cases": 16 ** 4, "nonzero_residual_phase": bad,
                                           "note": "the correction is a product over coefficients, so this covers every degree"}

rng = np.random.default_rng(42)
H4 = np.array([[(-1) ** bin(a & b).count("1") for b in range(16)] for a in range(16)]) / 4.0
phase_bil = np.array([[[(-1) ** bilinear16(m, q, d) for d in range(16)] for q in range(16)] for m in range(16)])
zsign = np.array([[(-1) ** bin(m & x).count("1") for x in range(16)] for m in range(16)])


def run(direction, drop=None):
    """Register order ref, q, D, old word, fresh word. Forward: old = N, fresh = N'."""
    psi0 = rng.normal(size=(2, 16, 16, 16)) + 1j * rng.normal(size=(2, 16, 16, 16))
    psi0 /= np.linalg.norm(psi0)
    full = np.zeros((2, 16, 16, 16, 16), complex)
    for q in range(16):
        for d in range(16):
            for x in range(16):
                full[:, q, d, x, x ^ ref16[q, d]] = psi0[:, q, d, x]
    meas = np.einsum("mx,rqdxy->mrqdy", H4, full)          # X-measure the old word
    worst = 1.0
    for m in range(16):
        br = meas[m].copy()
        if drop != "Z":
            br *= zsign[m][None, None, None, :]
        if drop != "CZ":
            br *= phase_bil[m][None, :, :, None]
        ideal = np.zeros_like(br)
        for q in range(16):
            for d in range(16):
                for y in range(16):
                    ideal[:, q, d, y] = psi0[:, q, d, y ^ ref16[q, d]]
        p = np.vdot(br, br).real
        fid = abs(np.vdot(ideal, br)) ** 2 / p
        worst = min(worst, fid)
        assert drop or abs(p - 1 / 16) < 1e-12
    return round(worst, 12)


out["gf16_statevector"] = {"seed": 42, "registers": "reference qubit, q, D, N, N' (17 qubits)",
                           "forward_worst_fidelity": run("fwd"), "inverse_worst_fidelity": run("inv"),
                           "drop_Z_worst_fidelity": run("fwd", "Z"), "drop_CZ_worst_fidelity": run("fwd", "CZ")}

# 3. Information: q = N * inv0(D) removed leaves too few distinct outputs.
inv16 = np.zeros(16, dtype=np.int64)
inv16[1:] = np.argmax(ref16[1:] == 1, axis=1)
outs, kept = {}, set()
for n in range(16):
    for d in range(16):
        q = ref16[n, inv16[d]]
        o = (d, n ^ ref16[q, d])
        outs[o] = outs.get(o, 0) + 1
        kept.add(o + (q,))
fib = sorted(outs.values())
qref = ref[idx[:, None], inv[None, :]]                      # q = a * inv0(b) for every (a, b)
newN = ref[qref, idx[None, :]] ^ idx[:, None]                # scalar step: N' = a + q b
largest = max(int(np.bincount(newN[:, b]).max()) for b in range(N))
del newN
out["information"] = {"gf16_pairs": 256, "distinct_with_q": len(kept), "distinct_without_q": len(outs),
                      "fibre_sizes": {str(s): fib.count(s) for s in sorted(set(fib))},
                      "gf4096_scalar_largest_fibre": largest}

# 4. The tower: basis, formulas, and V = inv0(b) on all inputs.
tb = json.load(open(f"{P}/inverse/runs/schedules/tables.json"))
r, u, v = tb["basis"]["r"], tb["basis"]["u"], tb["basis"]["v"]
mul = lambda a, b: int(ref[a, b])
assert mul(mul(r, r), r) ^ r ^ 1 == 0 and mul(u, u) ^ u ^ 1 == 0 and mul(v, v) ^ v ^ u == 0
f8 = [1, r, mul(r, r)]
cols = f8 + [mul(u, c) for c in f8]
cols += [mul(v, c) for c in cols]
out["tower_basis_matches"] = cols == tb["basis"]["basis_columns"]
tower2poly = np.zeros(N, dtype=np.int64)
for t in range(N):
    for i in range(12):
        if t >> i & 1:
            tower2poly[t] ^= cols[i]
assert len(set(tower2poly.tolist())) == N
poly2tower = np.zeros(N, dtype=np.int64)
poly2tower[tower2poly] = idx
el = lambda bits6: int(tower2poly[bits6])                     # 6 tower bits as an F64 element
bad = 0
vals = {}
for b in range(N):
    t = int(poly2tower[b])
    b0, b1 = el(t & 63), el(t >> 6)
    assert b0 ^ mul(b1, v) == b
    R = mul(b0, b0) ^ mul(b0, b1) ^ mul(u, mul(b1, b1))
    tR = int(poly2tower[R]); assert tR < 64
    r0, r1 = el(tR & 7), el(tR >> 3)
    T = mul(r0, r0) ^ mul(r0, r1) ^ mul(r1, r1)
    tT = int(poly2tower[T]); assert tT < 8
    J = int(inv[T]) if T else 0
    H = mul(r0 ^ r1, J) ^ mul(mul(r1, J), u)
    V = mul(b0 ^ b1, H) ^ mul(mul(b1, H), v)
    bad += (V != inv[b]) + (H != (inv[R] if R else 0)) + (J != 0 and mul(J, T) != 1)
    vals[b] = dict(R=tR, T=tT, J=int(poly2tower[J]), H=int(poly2tower[H]), V=int(poly2tower[V]))
out["tower_formulas_all_4096"] = {"mismatches": int(bad)}

# 5. The five word programs, on every parent assignment.
def evaluate(node, x):
    """output_linear_masks[i] packs the linear input bits of output bit i (low bits)
    and, above them, which ANDs feed it; the second part must agree with the columns."""
    y = np.zeros_like(x)
    w = node["input_bits"]
    for i, lm in enumerate(node["output_linear_masks"]):
        y ^= parity(x & (lm & ((1 << w) - 1))) << i
        feeds = [s for s in range(len(node["AND_factors"])) if lm >> (w + s) & 1]
        assert feeds == [s for s, c in enumerate(node["output_columns_by_AND"]) if c >> i & 1]
    for (A, B), col in zip(node["AND_factors"], node["output_columns_by_AND"]):
        y ^= (parity(x & A) & parity(x & B)) * col
    return y


def field_node(name, x):           # our own value of each node on its parents' tower bits
    res = np.zeros_like(x)
    for i, xi in enumerate(x.tolist()):
        if name == "R":
            b = int(tower2poly[xi]); res[i] = vals[b]["R"]
        elif name == "T":
            r0, r1 = el(xi & 7), el(xi >> 3)
            res[i] = poly2tower[mul(r0, r0) ^ mul(r0, r1) ^ mul(r1, r1)]
        elif name == "J":
            e = el(xi); res[i] = poly2tower[inv[e]] if e else 0
        elif name == "H":
            r0, r1, J = el(xi & 7), el((xi >> 3) & 7), el(xi >> 6)
            res[i] = poly2tower[mul(r0 ^ r1, J) ^ mul(mul(r1, J), u)]
        elif name == "V":
            t, h = xi & 4095, xi >> 12
            b0, b1, H = el(t & 63), el(t >> 6), el(h)
            res[i] = poly2tower[mul(b0 ^ b1, H) ^ mul(mul(b1, H), v)]
    return res


nodes = {}
for name, node in tb["nodes"].items():
    x = np.arange(1 << node["input_bits"], dtype=np.int64)
    width_ok = all(A < (1 << node["input_bits"]) and B < (1 << node["input_bits"]) and A and B and A != B
                   for A, B in node["AND_factors"])
    nodes[name] = {"assignments": len(x), "ANDs": len(node["AND_factors"]), "claimed": node["toffoli_cost"],
                   "mismatches": int((evaluate(node, x) != field_node(name, x)).sum()), "factors_ok": width_ok}
out["word_programs"] = nodes
out["word_programs_total_ANDs"] = sum(n["ANDs"] for n in nodes.values())

# 6a. Erasing V with 12 CCZs on (b, R, J): every b, every unit mask (tower coordinates of V).
Rv = np.array([vals[b]["R"] for b in range(N)]); Jv = np.array([vals[b]["J"] for b in range(N)])
Vv = np.array([vals[b]["V"] for b in range(N)]); Hv = np.array([vals[b]["H"] for b in range(N)])
tb_b = poly2tower[idx]                                       # b in tower coordinates
bad = 0
for k in range(12):
    rhs = np.zeros(N, dtype=np.int64)
    for term in tb["substituted_CCZ_terms"]:
        rhs ^= parity(tb_b & term["b_parity_masks_by_V_unit_mask"][k]) & parity(Rv & term["R_parity_mask"]) \
            & parity(Jv & term["J_parity_mask"])
    bad += int((rhs != ((Vv >> k) & 1)).sum())
out["erase_inverse_12_CCZ"] = {"inputs": N, "unit_masks": 12, "terms": len(tb["substituted_CCZ_terms"]),
                               "mismatches": bad}

# 6b. Erasing q = a * V with 30 CCZs on (a, b, H): every (a, b), every unit mask of q.
Vn = tb["nodes"]["V"]
assert not any(lm & ((1 << 18) - 1) for lm in Vn["output_linear_masks"])     # V has no linear part
split = all((A < 4096 and B >> 12 and not B & 4095) or (B < 4096 and A >> 12 and not A & 4095)
            for A, B in Vn["AND_factors"])
x_bH = tb_b | (Hv << 12)
Y = np.stack([parity(x_bH & A) & parity(x_bH & B) for A, B in Vn["AND_factors"]], axis=1)   # [b, l]
wl = [int(tower2poly[c]) for c in Vn["output_columns_by_AND"]]
bad = 0
for k in range(12):
    X = np.stack([(ref[:, w] >> k) & 1 for w in wl], axis=1)                                # [a, l]
    rhs = (X.astype(np.float32) @ Y.T.astype(np.float32)).astype(np.int64) & 1
    bad += int((rhs != ((qref >> k) & 1)).sum())
out["erase_quotient_30_CCZ"] = {"pairs": N * N, "unit_masks": 12, "factors_split_b_H": split, "mismatches": bad}

# 7. The in-place GF(8) inverse, and the fewest Toffolis for it.
def gf8_inv(x):
    e = el(x); return int(poly2tower[inv[e]]) if e else 0


gates = tb["inplace_GF8_gate_list"]


def apply(gs, x):
    for g in gs:
        c = all(x >> i & 1 for i in g["controls"])
        if c:
            x ^= 1 << g["target"]
    return x


target = tuple(gf8_inv(x) for x in range(8))
fwd_ok = all(apply(gates, x) == target[x] for x in range(8))
back_ok = all(apply(gates[::-1], target[x]) == x for x in range(8))
coord = lambda x: tuple(x >> i & 1 for i in range(3))
formula_ok = all(
    (lambda a: (a[0] ^ a[1] ^ a[2] ^ (a[1] & a[2]), a[2] ^ (a[0] & a[1]), a[1] ^ a[2] ^ (a[0] & a[2])))(coord(x))
    == coord(target[x]) for x in range(8))


def min_toffolis(free_x):
    gens = []
    for i in range(3):
        for j in range(3):
            if i != j:
                gens.append((0, lambda x, i=i, j=j: x ^ ((x >> i & 1) << j)))
    if free_x:
        gens += [(0, lambda x, i=i: x ^ (1 << i)) for i in range(3)]
    for t in range(3):
        a, b = [i for i in range(3) if i != t]
        gens.append((1, lambda x, a=a, b=b, t=t: x ^ (((x >> a) & (x >> b) & 1) << t)))
    start = tuple(range(8))
    dist = {start: 0}
    dq = deque([start])
    while dq:
        s = dq.popleft()
        for c, g in gens:
            n = tuple(g(y) for y in s)
            nd = dist[s] + c
            if n not in dist or nd < dist[n]:
                dist[n] = nd
                (dq.appendleft if c == 0 else dq.append)(n)
    return dist[target], len(dist)


cnot_only, states_a = min_toffolis(False)
with_x, states_b = min_toffolis(True)
out["gf8_inverse"] = {"five_gate_circuit_forward": fwd_ok, "reversed_circuit_back": back_ok,
                      "coordinate_formulas": formula_ok, "toffolis_in_circuit": sum(g["toffoli_cost"] for g in gates),
                      "min_toffolis_cnot_ccx": cnot_only, "states_cnot_ccx": states_a,
                      "min_toffolis_with_free_X": with_x, "states_with_free_X": states_b}

# 8. Schedules: our own bookkeeping of gates, live bits and parents.
SIZE = dict(b=12, a=12, R=6, T=3, J=3, H=6, V=12, q=12, s=12)
COST = dict(R=15, T=6, J=3, H=12, V=30, q=42)
PAR = dict(R="b", T="R", J="T", H="RJ", V="bH", q="aV")


def word(w):                        # "R2" -> ("R", "2")
    return w[0], w[1:]


class Book:
    def __init__(self, live=(), avail=(), count=()):
        self.live, self.avail, self.count = set(live), set(avail), set(count)
        self.gates = self.P = 0
        self.pending = set()
        self.peak = self.bits()

    def bits(self):
        return sum(SIZE[word(w)[0]] for w in self.live if word(w)[0] in self.count or w[0] not in "ab")

    def have(self, w):
        return w in self.live or w in self.avail

    def parents(self, w):
        kind, k = word(w)
        if kind == "q" and ("s" + k) in self.live and ("a" + k) not in self.avail:
            return ["s" + k, "V" + k]               # quotient from the saved pivot
        return [p + k for p in PAR[kind]]

    def tick(self):
        self.peak = max(self.peak, self.bits())

    def do(self, *events):
        for ev in events:
            op, w = ev[0], ev[1]
            if op == "c":                            # compute a word from live parents
                assert w not in self.live and all(self.have(p) for p in self.parents(w)), ev
                self.live.add(w); self.gates += COST[word(w)[0]]
            elif op == "e":                          # free erasure: parents live
                assert w in self.live and all(self.have(p) for p in self.parents(w)), ev
                self.live.remove(w)
            elif op == "m":                          # measure now, correct later
                self.live.remove(w); self.pending.add(w)
            elif op == "fix":                        # free delayed correction
                assert w in self.pending and all(self.have(p) for p in self.parents(w)), ev
                self.pending.remove(w)
            elif op == "ccz":                        # charged correction on the given live words
                assert w in self.pending and all(self.have(p) for p in ev[3]), ev
                self.pending.remove(w); self.gates += ev[2]
            elif op == "inplace":                    # T <-> J in place, 3 Toffolis
                assert w in self.live and ev[2] not in self.live
                self.live.remove(w); self.live.add(ev[2]); self.gates += 3
            elif op == "copy":                       # CNOT copy of the pivot into a saved word
                assert ("a" + w[1:]) in self.avail
                self.live.add(w)
            elif op == "uncopy":
                assert ("a" + w[1:]) in self.avail and w in self.live
                self.live.remove(w)
            elif op == "upd":                        # the polynomial update of step k
                k = w
                assert any(x in self.live for x in ("q" + k,)), ev
                self.avail.discard("a" + k); self.P += 1
                self.avail.discard("b" + str(int(k) - 1))
                self.avail |= {"a" + str(int(k) + 1), "b" + str(int(k) + 1)}
            elif op == "undo":
                k = w
                assert ("q" + k) in self.live, ev
                self.avail.discard("a" + str(int(k) + 1)); self.avail.discard("b" + str(int(k) + 1))
                self.avail |= {"a" + k, "b" + str(int(k) - 1)}; self.P += 1
            self.tick()
        return self

    def result(self):
        return {"gates": self.gates, "P": self.P, "peak": self.peak, "live": sorted(self.live),
                "pending": sorted(self.pending)}


def inv_build(k, style):
    w = lambda x: x + k
    if style == 66:
        return [("c", w("R")), ("c", w("T")), ("c", w("J")), ("c", w("H")), ("c", w("V")),
                ("e", w("H")), ("e", w("J")), ("e", w("T")), ("e", w("R"))]
    if style == 69:
        return [("c", w("R")), ("c", w("T")), ("inplace", w("T"), w("J")), ("c", w("H")), ("c", w("V")),
                ("e", w("H")), ("inplace", w("J"), w("T")), ("e", w("T")), ("e", w("R"))]
    if style == 75:
        return [("c", w("R")), ("c", w("T")), ("c", w("J")), ("c", w("H")), ("e", w("J")), ("e", w("T")),
                ("c", w("V")), ("m", w("H")), ("c", w("T")), ("c", w("J")), ("fix", w("H")),
                ("e", w("J")), ("e", w("T")), ("e", w("R"))]


def erase_V(k):                     # 36 gates: measure V, rebuild R, T, J, 12 CCZs
    w = lambda x: x + k
    return [("m", w("V")), ("c", w("R")), ("c", w("T")), ("c", w("J")),
            ("ccz", w("V"), 12, [w("b"), w("R"), w("J")]), ("e", w("J")), ("e", w("T")), ("e", w("R"))]


def erase_q(k):                     # 66 gates: measure q, build R, T, J, H, 30 CCZs
    w = lambda x: x + k
    return [("m", w("q")), ("c", w("R")), ("c", w("T")), ("c", w("J")), ("c", w("H")),
            ("ccz", w("q"), 30, [w("a"), w("b"), w("H")]),
            ("e", w("H")), ("e", w("J")), ("e", w("T")), ("e", w("R"))]


sched = {}
# Clean inverses: total qubits with the input b counted.
for style in (66, 69, 75):
    bk = Book(live={"b1"}, count={"b"}).do(*inv_build("1", style))
    sched[f"inverse_{style}"] = bk.result()
sched["erase_inverse"] = Book(live={"b1", "V1"}, count={"b"}).do(*erase_V("1")).result()
sched["erase_quotient"] = Book(live={"a1", "b1", "q1"}, count={"a", "b"}).do(*erase_q("1")).result()

# Step rows of section 3.5 (extra qubits beyond the polynomial pair; a1, b1 in the pair).
full_graph = [("c", "R1"), ("c", "T1"), ("c", "J1"), ("c", "H1"), ("c", "V1"), ("c", "q1")]
pair = dict(avail={"a1", "b1"})
rows = {}
bk = Book(**pair).do(*full_graph, ("e", "V1"), ("e", "H1"), ("e", "J1"), ("e", "T1"), ("e", "R1"), ("upd", "1"))
f = bk.result(); bk.gates = 0; bk.do(("undo", "1"), *erase_q("1"))
rows["q_only"] = {"forward": f["gates"], "undo": bk.gates, "peak": bk.peak, "end": bk.result()["live"]}
bk = Book(**pair).do(*inv_build("1", 66)[:5], ("e", "H1"), ("e", "J1"), ("e", "T1"), ("e", "R1"), ("c", "q1"),
                     ("upd", "1"))
f = bk.result(); bk.gates = 0; bk.do(("undo", "1"), ("e", "q1"), *erase_V("1"))
rows["q_and_V"] = {"forward": f["gates"], "undo": bk.gates, "peak": bk.peak, "end": bk.result()["live"]}
bk = Book(**pair).do(*full_graph, ("upd", "1"))
f = bk.result(); bk.gates = 0
bk.do(("undo", "1"), ("e", "q1"), ("e", "V1"), ("e", "H1"), ("e", "J1"), ("e", "T1"), ("e", "R1"))
rows["full_word_graph"] = {"forward": f["gates"], "undo": bk.gates, "peak": bk.peak, "end": bk.result()["live"]}
saved_fwd = [("copy", "s1"), ("c", "R1"), ("c", "T1"), ("c", "J1"), ("c", "H1"), ("c", "V1"), ("e", "J1"),
             ("e", "T1")]
bk = Book(**pair).do(*saved_fwd[:1])
bk.avail.discard("a1")                               # q is computed from the saved copy
bk.do(*saved_fwd[1:], ("c", "q1"))
bk.avail.add("a1"); bk.do(("upd", "1"))
bk.do(("e", "q1"), ("e", "V1"), ("c", "T1"), ("c", "J1"), ("e", "H1"), ("e", "J1"), ("e", "T1"), ("e", "R1"))
f = bk.result(); bk.gates = 0
bk.do(*saved_fwd[1:], ("c", "q1"), ("undo", "1"))
bk.avail.discard("a1"); bk.do(("e", "q1")); bk.avail.add("a1")
bk.do(("e", "V1"), ("c", "T1"), ("c", "J1"), ("e", "H1"), ("e", "J1"), ("e", "T1"), ("e", "R1"), ("uncopy", "s1"))
rows["saved_pivot"] = {"forward": f["gates"], "forward_boundary": f["live"], "undo": bk.gates, "peak": bk.peak,
                       "end": bk.result()["live"]}
sched["step_rows"] = rows

# Chains of section 5.3.
chains = {}
step1 = full_graph + [("e", "V1"), ("e", "H1"), ("e", "J1"), ("e", "T1"), ("e", "R1"), ("upd", "1")]
bk = Book(avail={"a1", "b1"}).do(*full_graph, ("upd", "1"))
f = bk.gates; bk.gates = 0
bk.do(("undo", "1"), ("e", "q1"), ("e", "V1"), ("e", "H1"), ("e", "J1"), ("e", "T1"), ("e", "R1"))
chains["1"] = {"forward": f, "reverse": bk.gates, "peak": bk.peak, "end": bk.result()["live"]}

bk = Book(avail={"a1", "b1"}).do(*step1)
bk.do(("c", "R2"), ("c", "T2"), ("c", "J2"), ("c", "H2"), ("c", "V2"), ("e", "J2"), ("e", "T2"), ("c", "q2"),
      ("upd", "2"))
f = bk.gates; bk.gates = 0
bk.do(("undo", "2"), ("e", "q2"), ("e", "V2"), ("c", "T2"), ("c", "J2"), ("e", "H2"), ("e", "J2"), ("e", "T2"),
      ("e", "R2"), ("undo", "1"), *erase_q("1"))
chains["2"] = {"forward": f, "reverse": bk.gates, "peak": bk.peak, "end": bk.result()["live"]}

step2_117 = [("c", "R2"), ("c", "T2"), ("c", "J2"), ("c", "H2"), ("c", "V2"), ("e", "J2"), ("e", "T2"),
             ("c", "q2"), ("e", "V2"), ("c", "T2"), ("c", "J2"), ("e", "H2"), ("e", "J2"), ("e", "T2"),
             ("e", "R2"), ("upd", "2")]
bk = Book(avail={"a1", "b1"}).do(*step1, *step2_117, *inv_build("3", 75), ("c", "q3"), ("upd", "3"))
f = bk.gates; bk.gates = 0
bk.do(("undo", "3"), ("e", "q3"), *erase_V("3"), ("undo", "2"), *erase_q("2"), ("undo", "1"), *erase_q("1"))
chains["3"] = {"forward": f, "reverse": bk.gates, "peak": bk.peak, "end": bk.result()["live"]}
sched["chains"] = chains

# Section 5.6: a scalar pair and all its work within 48 qubits.
bk = Book(avail=set(), live={"a1", "b1"}, count={"a", "b"})
bk.do(*inv_build("1", 75), ("c", "q1"), *erase_V("1"))
sched["scalar_pair_153"] = bk.result()
out["schedules"] = sched

# 9. Packed pivot (section 7) and two closed forms.
def packed_ok(L, h):
    seen = {}
    rng2 = np.random.default_rng(7)
    sample = range(16 ** (2 * L)) if L <= 2 else rng2.integers(0, 16 ** (2 * L), 200000)
    bad = 0
    for z in sample:
        z = int(z)
        Nw = [(z >> (4 * i)) & 15 for i in range(L)]
        Dw = [(z >> (4 * (L + i))) & 15 for i in range(L)]
        if Dw[h] == 0:
            continue
        q = int(ref16[Nw[h], inv16[Dw[h]]])
        enc = tuple(q if i == h else Nw[i] ^ int(ref16[q, Dw[i]]) for i in range(L))
        back = [int(ref16[enc[h], Dw[h]]) if i == h else enc[i] ^ int(ref16[enc[h], Dw[i]]) for i in range(L)]
        bad += back != Nw
        key = (tuple(Dw), enc)
        bad += key in seen and seen[key] != z
        seen[key] = z
    return bad


out["packed_pivot_gf16"] = {"L2_every_pivot_mismatches": sum(packed_ok(2, h) for h in range(2)),
                            "L3_pivot2_sampled_mismatches": packed_ok(3, 2)}
Pk, Dk, ok = 1, 0, True
for k in range(1, 13):
    Pk, Dk = 2 * Pk + Dk, 2 * Dk + Pk
    ok &= Pk == (3 ** k + 1) // 2 and Dk == (3 ** k - 1) // 2
E, ok2 = 0, True
for s in range(2, 30):
    E = (s - 1) + E
    ok2 &= E == s * (s - 1) // 2
out["closed_forms"] = {"bennett_P_k_D_k_to_k12": bool(ok), "restart_P_binom_s_2_to_s29": bool(ok2)}
print(json.dumps(out, indent=1, default=int))
