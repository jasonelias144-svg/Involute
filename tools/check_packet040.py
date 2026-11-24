"""Our own check of ChatGPT's packet 040 (written by Claude).

The packet (2026-11-24, kept with the founder's records, not here) gives a
42-product bilinear table for GF(2^12) multiplication in x^12 + x^6 + x^4 +
x + 1, a multiply-into-accumulator circuit, and a 66-AND inverter. This
script reads the packet's JSON as data and runs none of its code:

1. the table, on all 2^24 ordered pairs, against our own multiplication;
2. every gate of the circuit, on all 2^24 pairs with a random accumulator;
3. the inverter's masks, on all 4,096 inputs;
4. the subfield generators the answer names, and two small formulas.

    python3 -I tools/check_packet040.py PACKET_DIR > result.json
"""
import json, sys, time
import numpy as np

P = sys.argv[1]
MOD = 0x1053                      # x^12 + x^6 + x^4 + x + 1
N = 4096
out = {}

def mul(a, b):                    # carryless product, reduced: scalar reference
    r = 0
    for i in range(12):
        if b >> i & 1:
            r ^= a << i
    for i in range(22, 11, -1):
        if r >> i & 1:
            r ^= MOD << (i - 12)
    return r

def xtime(t):                     # vectorised multiply by x
    t = t << 1
    return np.where(t & 0x1000, t ^ MOD, t)

# Reference table, ref[a, b] = a*b, built independently of the scalar function.
idx = np.arange(N, dtype=np.int64)
ref = np.zeros((N, N), dtype=np.int64)
t = idx.copy()
for i in range(12):
    sel = (idx >> i) & 1 == 1
    ref[:, sel] ^= t[:, None]
    t = xtime(t)
assert all(ref[a, b] == mul(a, b) for a, b in [(1, 1), (2, 2048), (4095, 4095), (1234, 3210), (77, 999)])

def parity(x):
    x = x.copy()
    for s in (8, 4, 2, 1):
        x ^= x >> s
    return x & 1

# 1. The 42-term bilinear table, on all 2^24 ordered pairs.
alg = json.load(open(f"{P}/multiplication42.json"))
terms = alg["terms"]
got = np.zeros((N, N), dtype=np.int64)
for s in terms:
    la = parity(idx & s["a_mask"]).astype(bool)
    lb = parity(idx & s["b_mask"]).astype(bool)
    got ^= np.outer(la, lb).astype(np.int64) * s["out_mask"]
out["bilinear"] = {"terms": len(terms), "symmetric": all(s["a_mask"] == s["b_mask"] for s in terms),
                   "pairs": N * N, "mismatches": int((got != ref).sum())}
del got

# 2. The circuit: simulate every gate on all pairs (a, b), with a random accumulator c.
circ = json.load(open(f"{P}/computations/product-001/circuit42.json"))
gates = circ["gates"]
kinds = {}
for g in gates:
    kinds[g[0]] = kinds.get(g[0], 0) + 1
rng = np.random.default_rng(40)
bad = 0
CH = 1 << 20
pairs = np.arange(N * N, dtype=np.int64)
for start in range(0, N * N, CH):
    p = pairs[start:start + CH]
    a, b = p >> 12, p & 0xFFF
    c = rng.integers(0, N, size=len(p))
    w = [((a >> i) & 1).astype(bool) for i in range(12)] + [((b >> i) & 1).astype(bool) for i in range(12)] \
        + [((c >> i) & 1).astype(bool) for i in range(12)]
    for g in gates:
        if g[0] == "cx":
            w[g[2]] = w[g[2]] ^ w[g[1]]
        elif g[0] == "ccx":
            w[g[3]] = w[g[3]] ^ (w[g[1]] & w[g[2]])
        else:
            raise ValueError(g)
    val = lambda lo: sum(w[lo + i].astype(np.int64) << i for i in range(12))
    bad += int(((val(0) != a) | (val(12) != b) | (val(24) != (c ^ ref[a, b]))).sum())
out["circuit"] = {"qubits": circ["qubits"], "gates": kinds, "pairs": N * N, "wrong": bad,
                  "accumulator": "random per pair (seed 40)"}

# 3. The 66-AND inverter: evaluate its masks on all 4,096 inputs.
inv = json.load(open(f"{P}/inversion/run-001/results.json"))["inverter"]
ands = [(int(x, 16), int(y, 16)) for x, y in inv["AND_gate_linear_masks"]]
outs = [int(m, 16) for m in inv["output_linear_masks"]]
vals = [((idx >> i) & 1).astype(np.int64) for i in range(12)]
ok_order = True
for k, (x, y) in enumerate(ands):
    if (x | y) >> (12 + k):          # may use inputs and earlier gates only
        ok_order = False
    def lin(m):
        r = np.zeros(N, dtype=np.int64)
        j = 0
        while m:
            if m & 1:
                r ^= vals[j]
            m >>= 1
            j += 1
        return r
    vals.append(lin(x) & lin(y))
def lin_all(m):
    r = np.zeros(N, dtype=np.int64); j = 0
    while m:
        if m & 1: r ^= vals[j]
        m >>= 1; j += 1
    return r
res = sum(lin_all(m) << i for i, m in enumerate(outs))
prod = ref[idx, res]
out["inverse"] = {"ands": len(ands), "outputs": len(outs), "gates_in_order": ok_order,
                  "zero_maps_to": int(res[0]), "wrong_nonzero": int((prod[1:] != 1).sum())}

# 4. The subfields named in the answer.
w_, u_, v_ = 0x3A9, 0x046, 0x7B2
out["subfields"] = {
    "w^3+w+1": mul(mul(w_, w_), w_) ^ w_ ^ 1,
    "u^2+u+1": mul(u_, u_) ^ u_ ^ 1,
    "v^2+v+u": mul(v_, v_) ^ v_ ^ u_,
    "w^8+w": mul(mul(mul(w_, w_), mul(w_, w_)), mul(mul(w_, w_), mul(w_, w_))) ^ w_,
}

# 5. Small formulas: six-product F8 multiply, three-AND F8 inverse (w^3 = w + 1).
def f8mul(a, b):
    r = 0
    for i in range(3):
        if b >> i & 1: r ^= a << i
    for i in (4, 3):
        if r >> i & 1: r ^= 0b1011 << (i - 3)
    return r
bad8 = 0
for a in range(8):
    for b in range(8):
        a0, a1, a2 = a & 1, a >> 1 & 1, a >> 2 & 1
        b0, b1, b2 = b & 1, b >> 1 & 1, b >> 2 & 1
        p = [a0 & b0, a1 & b1, a2 & b2, (a0 ^ a1) & (b0 ^ b1), (a0 ^ a2) & (b0 ^ b2), (a1 ^ a2) & (b1 ^ b2)]
        c0 = p[0] ^ p[1] ^ p[2] ^ p[5]; c1 = p[0] ^ p[3] ^ p[5]; c2 = p[0] ^ p[1] ^ p[4]
        bad8 += (c0 | c1 << 1 | c2 << 2) != f8mul(a, b)
badinv = 0
for x in range(8):
    a, b, c = x & 1, x >> 1 & 1, x >> 2 & 1
    y = (a ^ b ^ c ^ (b & c)) | ((c ^ (a & b)) << 1) | ((b ^ c ^ (a & c)) << 2)
    badinv += (f8mul(x, y) != 1) if x else (y != 0)
out["small"] = {"f8_six_product_wrong": bad8, "f8_three_and_inverse_wrong": badinv,
                "griesmer_sum": sum(-(-12 // 2 ** j) for j in range(12))}
print(json.dumps(out, indent=1))
