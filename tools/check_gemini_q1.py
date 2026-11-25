"""Our own check of Gemini's answer to Question 1 of brief 2026-11-25-2 (Claude).

Gemini's answer (kept with the founder's records, not here) proves that a
bilinear multiplication algorithm of length r for GF(2^n) gives binary
[r, n, >= n] codes, and concludes mu_2(12) >= 31 (Griesmer) and >= 34 (the
code tables), with a strengthening at n = 4. This script checks the finite
parts with our own code:

1. the Griesmer sum g_2(12, 12) = 31;
2. the [34, 12, 12] binary code that codetables.de stores (its generator
   matrix copied from the table's page): its minimum distance;
3. Gemini's lemma at n = 4: every binary [8, 4, >= 4] code contains the
   all-ones word and has only even weights (all such codes enumerated);
4. the consequence mu_2(4) >= 9 is not recomputed (a search over all
   length-8 algorithms is out of reach here); it agrees with the known
   value mu_2(4) = 9.

The table's upper bound Ub(33, 12) = 11 (Jaffe, 1996) is a published
nonexistence result; it is read from the table, not rederived.

    python3 tools/check_gemini_q1.py > result.json
"""
import json
from itertools import product

out = {}
out["griesmer_12_12"] = sum(-(-12 // 2 ** i) for i in range(12))

G = """100000000001010011101100100011001 0
010000000001000010001111010001101 1
001000000001001101011101111001110 1
000100000001001000001101101110101 0
000010000001010101111110010101111 0
000001000001001000010110001101011 1
000000100001011011100011010111011 1
000000010001001111011001000101001 0
000000001001000110100111100100011 0
000000000101011000011000110111010 0
000000000011000011011110111100000 0
000000000000110110011011111101011 1"""
rows = [int(line.replace(" ", ""), 2) for line in G.splitlines()]
assert len(rows) == 12 and all(r < 2 ** 34 for r in rows)
weights = set()
for coeffs in product((0, 1), repeat=12):
    if any(coeffs):
        w = 0
        for c, r in zip(coeffs, rows):
            if c:
                w ^= r
        weights.add(bin(w).count("1"))
out["code_34_12"] = {"min_distance": min(weights), "weights": sorted(weights),
                     "contains_all_ones": 34 in weights}


# 3. Every binary [8, 4, >= 4] code: does it contain all-ones, with only even weights?
def span(vs):
    s = {0}
    for v in vs:
        s |= {x ^ v for x in s}
    return s


heavy = [v for v in range(1, 256) if bin(v).count("1") >= 4]
codes = set()


def grow(basis, elems, start):
    if len(basis) == 4:
        codes.add(frozenset(elems))
        return
    for i in range(start, len(heavy)):
        v = heavy[i]
        if v in elems:
            continue
        new = elems | {x ^ v for x in elems}
        if all(bin(x).count("1") >= 4 for x in new if x):
            grow(basis + [v], new, i + 1)


grow([], {0}, 0)
out["codes_8_4_4"] = {
    "distinct_codes": len(codes),
    "all_contain_all_ones": all(255 in c for c in codes),
    "all_even_weight": all(bin(x).count("1") % 2 == 0 for c in codes for x in c),
}
print(json.dumps(out, indent=1))
