"""Tests for tools/check_gemini_towers42.py: the checks of Gemini's answer to brief 2026-11-25-13."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))

import check_gemini_towers42 as C  # noqa: E402
from gfield import Field  # noqa: E402


def test_both_42_term_constructions_are_exact():
    built, terms = C.tower_8_4()
    assert built["exact"] and built["length"] == 42 == len(terms)
    built, terms = C.chudnovsky_p1_f4()
    assert built["outer_exact"] and built["F4_products"] == 14 and built["deg_G"] == 11
    assert built["F2_exact"] and built["F2_length"] == 42


def test_a_wrong_term_is_caught():
    K = Field(2, C.MODS[2])
    P = C.first_irreducible(K, 6)
    _, terms = C.chudnovsky_p1_f4()
    a, b, c = terms[5]
    broken = terms[:5] + [(a, b, c ^ 1)] + terms[6:]
    assert not C.tensor_ok(broken, 12, 12, C.ext_mul(K, P))


def test_reduction_builds_valid_shorter_algorithms():
    for d, u in [(1, 3), (2, 2)]:
        found = C.walk_lengths(d, u, seed=1, steps=20000)
        for terms in list(found.values())[:4]:
            new, why = C.reduce_once(terms, d, u)
            assert why == "ok" and len(new) <= len(terms) - 2 * d
            assert C.tensor_ok(new, d * (u - 1), d * (u - 1), C.local_mul(d, u - 1))


def test_truncated_cube_needs_five_products():
    sl = C.slices_of(3, C.local_mul(1, 3))
    assert not C.rank_at_most(sl, 3, 3, 4)


def test_trig_identities_and_weights():
    t = C.trig_checks()
    assert all(v["identity"] for v in t.values())
    assert t["f1"]["w"] == {1: "8", 2: "8"}
    assert t["f3"]["w"] == {1: "1", 2: "1/8"}


def test_counting_agrees_with_the_zeta_function():
    r = C.zeta_selftest(n=15, seed=2)
    assert r["agree"] == r["curves"] == 15


def test_supersingular_curve_over_f4_has_nine_points():
    K16 = Field(4, C.MODS[4])
    F4 = [0, 1, K16.exp[5], K16.exp[10]]
    assert C.hyper_count(K16, F4, [1], [0, 0, 0, 1], 1)[0] == 9


def test_a_singular_model_is_refused():
    K = Field(2, C.MODS[2])
    assert C.hyper_count(K, [0, 1], [0], [1, 1], 1) is None          # h = 0
    # h constant and no x^3 term: singular at infinity
    assert C.hyper_count(K, [0, 1], [1], [1, 1, 0, 0, 1], 1) is None
    assert C.hyper_count(K, [0, 1], [1], [1, 1, 0, 1, 1], 1) is not None


def test_a_wrong_trig_coefficient_is_caught():
    s2 = C.R2(0, 1)
    base = {0: C.R2(1), 1: C.R2(4) * s2}
    wrong = {0: C.R2(17), 1: C.R2(8) * s2, 2: C.R2(15)}          # 16 changed to 15
    cos = {0: {0: C.R2(1)}, 1: {1: C.R2(1)}, 2: {2: C.R2(2), 0: C.R2(-1)}}
    rhs = {}
    for m, v in wrong.items():
        rhs = C.ppoly_add(rhs, C.ppoly_mul({0: v}, cos[m]))
    diff = C.ppoly_add(C.ppoly_mul(base, base), C.ppoly_mul({0: C.R2(-1)}, rhs))
    assert diff != {}
