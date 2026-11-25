"""Tests for tools/flip_tensor_f4.py and the plus move of tools/flip_tensor.py."""
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))

import flip_tensor  # noqa: E402
import flip_tensor_f4 as F  # noqa: E402
from gfield import Field  # noqa: E402


def test_normal_form():
    V = F.Vec(3)
    for v in range(1, 64):
        u, s = V.norm(v)
        assert V.lead[u] == 1 and V.scale[s][u] == v


def test_flips_and_plus_keep_the_tensor():
    n = 3
    V = F.Vec(n)
    P, school = F.field_setup(n)
    target = F.target_tensor(school, n, V)
    w = F.Walk(school, V, random.Random(4))
    for step in range(4000):
        if step % 40 == 0 or not w.flip():
            w.plus()
        if step % 10 == 0:
            assert F.target_tensor(list(w.terms.values()), n, V) == target


def test_plus_transition_is_not_undone():
    # splitting one term in two was merged back at once; the transition changes the state
    n = 3
    V = F.Vec(n)
    P, school = F.field_setup(n)
    w = F.Walk(school, V, random.Random(2))
    for _ in range(2000):
        w.flip()
    base = list(w.terms.values())
    changed = 0
    for i in range(50):
        a = F.Walk(base, V, random.Random(i))
        before = sorted(a.terms.values())
        a.plus()
        changed += sorted(a.terms.values()) != before
    assert changed >= 45


def test_small_fields_reach_their_minima():
    # mu_4(2) = 3 and mu_4(3) = 5 (Winograd's condition holds for both)
    assert F.run(2, None, 1, 60, max_steps=20000, log=lambda s: None)["best_terms"] == 3
    r = F.run(3, None, 1, 120, max_steps=1500000, log=lambda s: None)
    assert r["valid"] and r["best_terms"] == 5


def test_p1_start_is_the_14_product_algorithm():
    t = F.p1_start()
    V = F.Vec(6)
    P, school = F.field_setup(6)
    assert len(t) == 14 and F.target_tensor(t, 6, V) == F.target_tensor(school, 6, V)


def test_binary_plus_km_keeps_the_tensor_and_moves_where_the_old_plus_does_not():
    K = Field(3, 0b1011)
    school = [(1 << i, 1 << j, K.mul(1 << i, 1 << j)) for i in range(3) for j in range(3)]
    target = flip_tensor.tensor_of(school, 3)
    w = flip_tensor.Walk([list(t) for t in school], random.Random(7))
    for step in range(3000):
        if step % 30 == 0 or not w.flip():
            w.plus_km()
        assert flip_tensor.tensor_of([list(t) for t in w.terms.values()], 3) == target
    # at a state reached by flips alone, compare the two moves from the same seeds
    K16 = Field(4, 0b10011)
    school16 = [(1 << i, 1 << j, K16.mul(1 << i, 1 << j)) for i in range(4) for j in range(4)]
    w = flip_tensor.Walk([list(t) for t in school16], random.Random(3))
    for _ in range(20000):
        w.flip()
    base = [list(t) for t in w.terms.values()]

    def changes(move):
        n = 0
        for i in range(200):
            a = flip_tensor.Walk([list(t) for t in base], random.Random(i))
            before = sorted(map(tuple, a.terms.values()))
            getattr(a, move)()
            n += sorted(map(tuple, a.terms.values())) != before
        return n
    old, new = changes("plus"), changes("plus_km")
    assert old <= 20 and new >= 180
