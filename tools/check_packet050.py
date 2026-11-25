"""Our check of ChatGPT's packet 050, "Smaller Tensor Target and Code Constraints" (written by Claude).

Nothing of the packet's code is run, and its compiled search programs are not
touched; its JSON data files are read as data. Our own arithmetic recomputes:

  A. Psi(X; Y, Z) = (XY, Tr_{E/k}(X) Z), E = GF64 = GF8[u]/(u^2 + u + 1),
     GF8 modulo x^3 + x + 1: our own tensor of it; their 27 local terms against
     it; their 173-term query against our closed form of the pair query at
     h = 0 (the one used for packet 049); their 146 fixed terms plus the 27
     lifted terms against the same; and the lift itself, by lifting the
     tensor of Psi (not their terms) through their three maps, so that any
     shorter dictionary for Psi would lift too.
  B. Their 25-term Phi(X, Y) = (XY, Tr(X) Y^2) and 19-term B(X, Y) =
     (XY, Tr(X) Tr(Y)^2) dictionaries, against our own tensors.
  C. Their 36 integral weight distributions for an even projective
     [34, 12] code with weights 12 to 22: our own exact MacWilliams
     transform, and our own count of the ones the quadratic Gauss condition
     (G = sum A_w (-1)^(w/2) is 0 or +-2^((12 + h)/2)) leaves.

    python3 tools/check_packet050.py PACKET_050_DIR [OUT.json]
"""
import hashlib
import json
import os
import sys
from fractions import Fraction as Fr
from math import comb

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gfield import Field  # noqa: E402

K12 = Field(12, 0x1053)
BETA = K12.exp[11]                 # theta^2 = theta + beta, beta = 2048
K8 = Field(3, 0b1011)


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def par(v):
    return bin(v).count("1") & 1


# ---------------------------------------------------------------- the pair query (as for packet 049)
def lmul(x, y):
    lo = lambda v: v & 0xFFF       # noqa: E731
    hi = lambda v: v >> 12         # noqa: E731
    p0, p2 = K12.mul(lo(x), lo(y)), K12.mul(hi(x), hi(y))
    p1 = K12.mul(lo(x), hi(y)) ^ K12.mul(hi(x), lo(y))
    return (p0 ^ K12.mul(BETA, p2)) | ((p1 ^ p2) << 12)


def closed_form_h0():
    """F_0(H, N) = (H N, Tr_{L/K}(H) N^2): D in bits 0-23, Z in 24-47, on basis pairs."""
    T = {}
    for i in range(24):
        for j in range(24):
            H, N = 1 << i, 1 << j
            T[(i, j)] = lmul(H, N) | (lmul(H >> 12, lmul(N, N)) << 24)
    return T


def tensor(terms, nl, nr):
    T = {(i, j): 0 for i in range(nl) for j in range(nr)}
    for a, b, c in terms:
        for i in range(nl):
            if a >> i & 1:
                for j in range(nr):
                    if b >> j & 1:
                        T[(i, j)] ^= c
    return T


# ---------------------------------------------------------------- E = GF64 over GF8
def emul(x, y):
    a0, a1, b0, b1 = x & 7, x >> 3, y & 7, y >> 3
    p0, p2 = K8.mul(a0, b0), K8.mul(a1, b1)
    p1 = K8.mul(a0, b1) ^ K8.mul(a1, b0)
    return (p0 ^ p2) | ((p1 ^ p2) << 3)            # u^2 = u + 1


def etr(x):
    """Tr_{E/GF8}(a0 + a1 u) = a1, since u + u^8 = u + u^2 = 1."""
    return x >> 3


def esq(x):
    return emul(x, x)


def escale(s, z):
    return K8.mul(s, z & 7) | (K8.mul(s, z >> 3) << 3)


def psi(x, yz):
    y, z = yz & 63, yz >> 6
    return emul(x, y) | (escale(etr(x), z) << 6)


def phi(x, y):
    return emul(x, y) | (escale(etr(x), esq(y)) << 6)


def b_map(x, y):
    t = etr(y)
    return emul(x, y) | (K8.mul(etr(x), K8.mul(t, t)) << 6)


def map_tensor(f, nl, nr):
    return {(i, j): f(1 << i, 1 << j) for i in range(nl) for j in range(nr)}


def check_trace_formula():
    """Tr(x) = x + x^8 equals the u-coefficient, for all 64 elements."""
    def epow(x, e):
        r = 1
        for _ in range(e):
            r = emul(r, x)
        return r
    return all((x ^ epow(x, 8)) == etr(x) for x in range(64))


def part_a(P):
    d = json.load(open(os.path.join(P, "zero_recipe", "run-004", "results.json")))
    out = {"file_sha256": sha(os.path.join(P, "zero_recipe", "run-004", "results.json")),
           "trace_formula_all_64": check_trace_formula()}
    psiT = map_tensor(psi, 6, 12)
    out["local27_terms"] = len(d["local_terms27"])
    out["local27_equals_our_psi"] = tensor(d["local_terms27"], 6, 12) == psiT
    cf = closed_form_h0()
    out["baseline173_terms"] = len(d["baseline_full_physical_terms173"])
    out["baseline173_equals_our_closed_form"] = tensor(d["baseline_full_physical_terms173"], 24, 24) == cf
    rest, block = d["remaining_physical_terms146"], d["physical_terms27"]
    out["remainder146_plus_block27_equals_closed_form"] = tensor(rest + block, 24, 24) == cf
    L, R, O = d["left_X_rows"], d["right_Y_Z_rows"], d["output12_to_physical48_columns"]

    def lift(a, b, c):
        A = B = C = 0
        for k in range(6):
            if a >> k & 1:
                A ^= L[k]
        for k in range(12):
            if b >> k & 1:
                B ^= R[k]
        for k in range(12):
            if c >> k & 1:
                C ^= O[k]
        return A, B, C
    out["their_block27_is_lift_of_their_local27"] = [list(lift(*t)) for t in d["local_terms27"]] == block
    # the lift of the tensor of Psi itself (schoolbook terms), against their block's tensor
    school = [(1 << i, 1 << j, psi(1 << i, 1 << j)) for i in range(6) for j in range(12) if psi(1 << i, 1 << j)]
    lifted = [lift(*t) for t in school]
    out["lift_of_psi_tensor_equals_block_tensor"] = tensor(lifted, 24, 24) == tensor(block, 24, 24)
    out["any_r_term_psi_gives_146_plus_r"] = (out["lift_of_psi_tensor_equals_block_tensor"]
                                              and out["remainder146_plus_block27_equals_closed_form"])

    def f2rank(vs):
        piv = {}
        for v in vs:
            while v:
                h = v.bit_length() - 1
                if h in piv:
                    v ^= piv[h]
                else:
                    piv[h] = v
                    break
        return len(piv)
    out["map_ranks"] = [f2rank(L), f2rank(R), f2rank(O)]
    return out


def part_b(P):
    p = os.path.join(P, "alt_tensor", "phi25-run-001", "results.json")
    d = json.load(open(p))
    phiT = map_tensor(phi, 6, 6)
    bT = map_tensor(b_map, 6, 6)
    return {"file_sha256": sha(p),
            "phi_terms": len(d["terms"]), "phi25_equals_our_phi": tensor(d["terms"], 6, 6) == phiT,
            "b_terms": len(d["mixed_B19"]["terms"]),
            "b19_equals_our_b": tensor(d["mixed_B19"]["terms"], 6, 6) == bT}


def kraw(t, w, n=34):
    return sum((-1) ** j * comb(w, j) * comb(n - w, t - j) for j in range(t + 1))


def part_c(P):
    p = os.path.join(P, "runs", "gemini_integrality_001", "results.json")
    d = json.load(open(p))
    ok, gauss_pass, bad = 0, 0, []
    allowed = {0} | {s * 2 ** e for s in (1, -1) for e in range(6, 13)}
    allowed.discard(-4096)
    for s in d["survivors"]:
        A = {int(w): v for w, v in s["A"].items()}
        support_ok = set(A) <= {0, 12, 14, 16, 18, 20, 22} and A.get(0) == 1 and sum(A.values()) == 4096
        B = [Fr(sum(a * kraw(t, w) for w, a in A.items()), 4096) for t in range(35)]
        good = (support_ok and all(b.denominator == 1 and b >= 0 for b in B) and B[1] == 0 and B[2] == 0
                and [int(b) for b in B] == [int(x) for x in s["B"]])
        ok += good
        if not good:
            bad.append(A)
        G = sum(a * (-1) ** (w // 2) for w, a in A.items())
        gauss_pass += G in allowed
        if (G in allowed) != bool(s["passes_even_quadratic_gauss_condition"]):
            bad.append({"gauss_mismatch": A, "G": G})
    return {"file_sha256": sha(p), "distributions": len(d["survivors"]), "verified_integral_nonnegative": ok,
            "pass_gauss_condition_ours": gauss_pass, "mismatches": bad,
            "completeness_of_36": "not checked here (their enumeration over the stated parameter bounds)"}


def main():
    P = sys.argv[1]
    res = {"A_psi": part_a(P), "B_local_dictionaries": part_b(P), "C_integral_enumerators": part_c(P)}
    text = json.dumps(res, indent=1, default=str)
    if len(sys.argv) > 2:
        open(sys.argv[2], "w").write(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
