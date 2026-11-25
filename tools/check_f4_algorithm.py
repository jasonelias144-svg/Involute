"""A separate check of an F4 algorithm saved by tools/flip_tensor_f4.py (written by Claude).

It shares no code with the walk. Its own F4 table, F4 = F2[w]/(w^2 + w + 1)
with 0, 1, w, w^2 as 0, 1, 2, 3, and its own polynomial arithmetic check that
the saved terms compute multiplication in F4[X]/P on every pair of basis
elements, and that P is irreducible (no monic factor of degree up to n/2,
tried one by one).

The file is the walk's output: {"n": n, "modulus": [p_0, ..., p_n], "terms":
[[a, b, c], ...]}, with coordinate i of a vector in bits 2i and 2i + 1.

    python3 tools/check_f4_algorithm.py RESULT.json [RESULT.json ...]
"""
import json
import sys
from itertools import product

MUL = [[0, 0, 0, 0],
       [0, 1, 2, 3],
       [0, 2, 3, 1],
       [0, 3, 1, 2]]


def coords(v, n):
    return [(v >> (2 * i)) & 3 for i in range(n)]


def reduce_mod(r, mod):
    """r modulo the monic mod, both coefficient lists over F4, lowest degree first."""
    r, n = r[:], len(mod) - 1
    for k in range(len(r) - 1, n - 1, -1):
        c = r[k]
        if c:
            for t in range(n + 1):
                r[k - n + t] ^= MUL[c][mod[t]]
    return r[:n]


def basis_product(i, j, mod):
    n = len(mod) - 1
    r = [0] * (2 * n - 1)
    r[i + j] = 1
    return reduce_mod(r, mod)


def irreducible(mod):
    n = len(mod) - 1
    for deg in range(1, n // 2 + 1):
        for low in product(range(4), repeat=deg):
            if not any(reduce_mod(mod, list(low) + [1])):
                return False
    return True


def exact(terms, mod):
    n = len(mod) - 1
    for i in range(n):
        for j in range(n):
            got = [0] * n
            for a, b, c in terms:
                s = MUL[coords(a, n)[i]][coords(b, n)[j]]
                if s:
                    for k, ck in enumerate(coords(c, n)):
                        got[k] ^= MUL[s][ck]
            if got != basis_product(i, j, mod):
                return False
    return True


def check(path):
    d = json.load(open(path))
    n, mod, terms = d["n"], d["modulus"], d["terms"]
    return {"n": n, "terms": len(terms), "modulus_monic": len(mod) == n + 1 and mod[-1] == 1,
            "modulus_irreducible": irreducible(mod), "exact_on_all_basis_pairs": exact(terms, mod)}


def main():
    for p in sys.argv[1:]:
        print(p, json.dumps(check(p)))


if __name__ == "__main__":
    main()
