"""Our own check for the brief of 2026-11-24 (6), section 2: erasing c = ab by measurement: the phase (-1)^(m . ab) equals (-1)^(a^T M_m b),
M_m = sum_s <m, W_s> A_s B_s^T, for the 040 table (written by Claude).

    python3 -I tools/check_packet041_product.py PACKET_040_DIR
"""
import json, sys
import numpy as np
P = sys.argv[1]
terms = json.load(open(f"{P}/multiplication42.json"))["terms"]
MOD = 0x1053
N = 4096
idx = np.arange(N, dtype=np.int64)
def xtime(t):
    t = t << 1
    return np.where(t & 0x1000, t ^ MOD, t)
ref = np.zeros((N, N), dtype=np.int64); t = idx.copy()
for i in range(12):
    ref[:, ((idx >> i) & 1) == 1] ^= t[:, None]; t = xtime(t)
def par(x):
    x = x.copy()
    for s in (8, 4, 2, 1): x ^= x >> s
    return x & 1
rng = np.random.default_rng(411)
ms = [1 << i for i in range(12)] + [int(v) for v in rng.integers(1, N, 52)]
bad = 0
for m in ms:
    # M_m as 12 rows: row i is the mask of b-bits paired with a-bit i
    M = [0] * 12
    for s in terms:
        if par(np.array([m & s["out_mask"]]))[0]:
            for i in range(12):
                if s["a_mask"] >> i & 1: M[i] ^= s["b_mask"]
    lhs = par(ref & m)                                   # m . (ab), all (a, b)
    Mb = np.zeros(N, dtype=np.int64)                     # for each b: the 12-bit vector M b
    for i in range(12):
        Mb |= par(idx & M[i]) << i
    rhs = par(idx[:, None] & Mb[None, :])                # a . (M b)
    bad += int((lhs != rhs).sum())
    cz = sum(bin(r).count("1") for r in M)
print(json.dumps({"outcomes_m": len(ms), "pairs_each": N * N, "mismatches": bad,
                  "max_cz_for_last_m": cz}))
