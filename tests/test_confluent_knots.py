"""Tests for tools/confluent_knots.py: double knots in the decoder's coordinates, triple knots."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))

import confluent_knots as C  # noqa: E402


def test_double_knots_with_the_decoders_shift_interpolate():
    held, skipped, _ = C.check("double", 6, 20, 1)
    assert skipped == 0 and held == 20


def test_double_knots_without_the_shift_fail():
    held, _, _ = C.check("double-unshifted", 6, 20, 1)
    assert held == 0


def test_projective_jets_interpolate_and_count():
    held, skipped, products = C.check("projective2", 5, 10, 3)
    assert skipped == 0 and held == 10 and products == 8 * 2 * (5 * 4 // 2)
    held, skipped, products = C.check("projective3", 5, 10, 1)
    assert skipped == 0 and held == 10 and products == 13 * 3 * (5 * 4 // 2)


def test_jet_inverse():
    b = [5, 77, 1234]
    one = C.jmul(b, C.jinv(b))
    assert one == [1, 0, 0]
