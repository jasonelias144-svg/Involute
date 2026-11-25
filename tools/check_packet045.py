"""Our own check of ChatGPT's packet 045 (written by Claude).

The packet (2026-11-25, kept with the founder's records, not here) answers
brief 2026-11-25-1: avenue A (fewer than 42 products for GF(2^12)) and
avenue B (a cheaper clean division in GF(2^24)). It finds no saving; it
proves mu_2(12) >= 33 without code tables, a 42-product obstruction for a
broad family of curve interpolation constructions, five clean division
schedules that trade gates for qubits, a four-product bound for forming
the norm and the conjugate product together, and the exact rate
(q - 1)/q^2 of our packed-map count. This script runs none of the packet's
code; it rebuilds the finite parts with our own:

1. the base case of the elementary bound: no binary [13, 5, >= 6] code
   (every systematic generator searched), and the arithmetic of the
   later steps (sphere packing, pair counting, Griesmer);
2. the packed-map rate: singular exactly when P(t)Q(t) = q1(t) at the new
   node t, for every head pair over GF(16), hence (q - 1)/q^2;
3. the Pfaffian bound: over GF(16)[theta], the only rank-<=2 forms in
   W = <ab, ae + bc, ac + bc + kappa be> are the multiples of ab;
4. the interpolation count for genus 0 and 1: B1 + B2 <= 2g + 4 (every
   elliptic trace), and the genus-0 budget: with local costs at their
   lower bounds, 41 products reach at most 22 evaluation dimensions, not
   the 23 needed;
5. the totals of the division schedules and the 48-bit numerator stage.

The division schedules themselves are not replayed here.

    python3 tools/check_packet045.py > result.json
"""
import json
import os
import sys
from math import comb

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gfield import Field, Quad, peval, rank  # noqa: E402

out = {}


def wt(x):
    return bin(x).count("1")


# 1. No binary [13, 5, >= 6] code. Any linear code has a systematic form
# [I_5 | A] up to column order; rows of A sorted (row and identity-column
# permutations together give an equivalent code). A codeword from a set S of
# rows weighs |S| + wt(xor of their A-parts).
cands = [v for v in range(256) if wt(v) >= 5]
found = []
nodes = 0


def search(chosen, sums):
    """sums: list of (size, xor) for every nonempty subset of chosen rows."""
    global nodes
    nodes += 1
    if len(chosen) == 5:
        found.append(list(chosen))
        return
    start = cands.index(chosen[-1]) + 1 if chosen else 0
    for v in cands[start:]:
        new = [(1, v)] + [(s + 1, x ^ v) for s, x in sums]
        if all(s + wt(x) >= 6 for s, x in new):
            search(chosen + [v], sums + new)
            if found:
                return


search([], [])
pair_count_needed = 8 * comb(13, 2)
pair_count_from_weights = 20 * comb(6, 2) + 11 * comb(8, 2)
sphere = 2 ** 9 * sum(comb(19, i) for i in range(4))
out["lower_bound_33"] = {
    "systematic_13_5_6_codes_found": len(found), "search_nodes": nodes,
    "pair_count_needed_8_choose": pair_count_needed, "pair_count_A6_20_A8_11": pair_count_from_weights,
    "sphere_packing_19_9_radius3": sphere, "space_2_19": 2 ** 19,
    "griesmer_12_13": sum(-(-13 // 2 ** i) for i in range(12)),
    "griesmer_12_12": sum(-(-12 // 2 ** i) for i in range(12))}

# 2. The packed-map rate. S = {0, 1}, T = {0, 1, 2}, t = 2, over GF(16).
K = Field(4, 0x13)


def quad(k):
    return [k, 1, 1]


q0, q1 = quad(8), quad(14)
pw = {x: [1, x, K.mul(x, x)] for x in range(16)}
agree = singular = 0
for P0 in range(16):
    for P1 in range(16):
        for Qa in range(16):
            for Qb in range(16):
                rows = []
                for s in (0, 1):
                    cq, cp = peval(K, q0, s), P0 ^ K.mul(P1, s)
                    rows.append([K.mul(cq, pw[s][i]) for i in range(2)] + [K.mul(cp, pw[s][j]) for j in range(3)])
                for t in (0, 1, 2):
                    c0, cp, cq1, cQ = peval(K, q0, t), P0 ^ K.mul(P1, t), peval(K, q1, t), Qa ^ K.mul(Qb, t)
                    rows.append([K.mul(K.mul(cQ, c0), pw[t][i]) for i in range(2)]
                                + [K.mul(cq1 ^ K.mul(cQ, cp), pw[t][j]) for j in range(3)])
                sing = rank(K, rows) < 5
                crit = K.mul(P0 ^ K.mul(P1, 2), Qa ^ K.mul(Qb, 2)) == peval(K, q1, 2)
                singular += sing
                agree += sing == crit
out["packed_rate"] = {"head_pairs": 65536, "singular": singular, "criterion_agrees": agree,
                      "formula_(q-1)q^2": 15 * 16 ** 2, "rate": singular / 65536, "(q-1)/q^2": 15 / 256}

# 3. The Pfaffian bound. Variables (a, b, c, e); the alternating matrix of
# A ab + B (ae + bc) + C (ac + bc + kappa be); rank <= 2 iff a product of two
# linear forms modulo squares.
kappa = 8
assert K.trace(kappa) == 1
low_rank = []
for A in range(16):
    for B in range(16):
        for C in range(16):
            m = [[0] * 4 for _ in range(4)]
            entries = {(0, 1): A, (0, 3): B, (1, 2): B ^ C, (0, 2): C, (1, 3): K.mul(kappa, C)}
            for (i, j), v in entries.items():
                m[i][j] = v
                m[j][i] = v
            pf = K.mul(m[0][1], m[2][3]) ^ K.mul(m[0][2], m[1][3]) ^ K.mul(m[0][3], m[1][2])
            r = rank(K, m)
            assert (r <= 2) == (pf == 0)
            if r <= 2 and (A, B, C) != (0, 0, 0):
                low_rank.append((A, B, C))
out["pfaffian"] = {"forms": 4095, "nonzero_rank_at_most_2": len(low_rank),
                   "all_multiples_of_ab": all(B == 0 and C == 0 for _, B, C in low_rank)}

# 4. Interpolation counts. Elliptic curves over F2, trace t in [-2, 2]:
# B1 = 3 - t, B2 = (#E(F4) - #E(F2)) / 2 with #E(F4) = 5 - (t^2 - 4).
ell = {}
for t in range(-2, 3):
    n1, n2 = 3 - t, 5 - (t * t - 4)
    ell[str(t)] = (n1 + (n2 - n1) // 2)
# Genus 0: places on P^1 over F2 by degree (monic irreducibles, plus infinity).
def mobius(n):
    res, p = 1, 2
    while p * p <= n:
        if n % p == 0:
            n //= p
            if n % p == 0:
                return 0
            res = -res
        p += 1
    return -res if n > 1 else res


def irreducible_count(d):
    return sum(mobius(d // e) * 2 ** e for e in range(1, d + 1) if d % e == 0) // d


places = {1: 3}
for d in range(2, 13):
    places[d] = irreducible_count(d)


def local_lb(d, u):
    N = d * u
    return N - d + sum(-(-N // 2 ** j) for j in range(d))


# Maximise evaluation dimension sum d*u within a budget of local lower bounds.
budget = 41
best = [0] * (budget + 1)                    # best[c]: max dimension at cost <= c
for d, count in places.items():
    for _ in range(count):
        new = best[:]
        for u in range(1, 24):
            cost = local_lb(d, u)
            if cost > budget:
                break
            for c in range(budget, cost - 1, -1):
                new[c] = max(new[c], best[c - cost] + d * u)
        best = new
out["interpolation"] = {
    "elliptic_B1_plus_B2_by_trace": ell, "max_elliptic": max(ell.values()), "bound_2g_plus_4_g1": 6,
    "genus0_B1_plus_B2": places[1] + places[2], "bound_g0": 4,
    "genus0_max_dimension_budget_41": best[budget], "needed": 23,
    "local_lb_examples": {"F2[t]/t^2": local_lb(1, 2), "F4": local_lb(2, 1), "F8": local_lb(3, 1)}}

# 5. Division totals.
out["division"] = {"base_42_66_126_84": 42 + 66 + 126 + 84, "rows": [318, 318 + 9, 318 + 18, 318 + 21, 318 + 36],
                   "numerator_stage_V_g1_P0_P1_bits": 12 + 12 + 12 + 12,
                   "rebuild_T_J_H": 6 + 3 + 12, "f4_route": 14 * 3, "f8_route": 7 * 6}
print(json.dumps(out, indent=1))
