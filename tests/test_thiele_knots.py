"""Tests for tools/thiele_knots.py: the pair query's update read as Thiele's table."""
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))

import thiele_knots as T  # noqa: E402


def test_field_inverse():
    rng = random.Random(3)
    for _ in range(200):
        x = rng.randrange(1, 1 << 24)
        assert T.lmul(x, T.linv(x)) == 1


def test_knot_constants_are_the_quadratics_differences():
    # q_k(alpha_j) = kappa_k + kappa_j, so the pair query's q is the table's factor
    for k in range(6):
        for j in range(6):
            a = T.alpha(j)
            assert T.lmul(a, a) ^ a ^ T.kappa(k) == T.kappa(k) ^ T.kappa(j)


def test_extraction_and_recurrence_interpolate():
    held, skipped = T.check(10, 40, 7)
    assert skipped == 0 and held == 40


def test_a_wrong_constant_breaks_interpolation(monkeypatch):
    real = T.kappa
    calls = {"n": 0}

    def wrong(k):
        calls["n"] += 1
        return real(k) ^ (1 if k == 2 else 0)   # one knot's constant off by one bit

    rng = random.Random(5)
    r = [rng.randrange(1, 1 << 24) for _ in range(8)]
    monkeypatch.setattr(T, "kappa", wrong)
    heads = T.extraction(r)
    monkeypatch.setattr(T, "kappa", real)
    ok = all((lambda AB: AB[1] != 0 and AB[0] == T.lmul(r[j], AB[1]))(T.convergent_at(heads, j))
             for j in range(8))
    assert calls["n"] > 0 and not ok
