"""Tests for tools/check_f4_algorithm.py, the separate check of saved F4 algorithms."""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))

import check_f4_algorithm as C  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")
SAVED = os.path.join(ROOT, "evidence", "runs", "f4-n5-11-terms.json")


def schoolbook(mod):
    n = len(mod) - 1
    terms = []
    for i in range(n):
        for j in range(n):
            c = 0
            for k, ck in enumerate(C.basis_product(i, j, mod)):
                c |= ck << (2 * k)
            if c:
                terms.append([1 << (2 * i), 1 << (2 * j), c])
    return terms


def test_the_saved_11_term_algorithm_is_exact():
    d = json.load(open(SAVED))
    assert len(d["terms"]) == 11 and C.exact(d["terms"], d["modulus"]) and C.irreducible(d["modulus"])


def test_a_planted_fault_is_caught():
    d = json.load(open(SAVED))
    for k in range(len(d["terms"])):
        bad = [t[:] for t in d["terms"]]
        bad[k][2] ^= 2
        assert not C.exact(bad, d["modulus"])


def test_schoolbook_is_exact_and_a_reducible_modulus_is_refused():
    mod = [1, 1, 1]                               # x^2 + x + 1 = (x + w)(x + w^2) over F4
    assert not C.irreducible(mod)
    assert C.irreducible([2, 1, 1])               # x^2 + x + w has no root in F4
    assert C.exact(schoolbook([2, 1, 1]), [2, 1, 1])


def test_the_table_is_a_field():
    for a in range(1, 4):
        assert sorted(C.MUL[a][1:]) == [1, 2, 3]
        for b in range(4):
            for c in range(4):
                assert C.MUL[C.MUL[a][b]][c] == C.MUL[a][C.MUL[b][c]]
                assert C.MUL[a][b ^ c] == C.MUL[a][b] ^ C.MUL[a][c]
