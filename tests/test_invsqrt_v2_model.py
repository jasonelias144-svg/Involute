"""The v2 model (vqcc/invsqrt_v2_model.py), on chosen inputs. The full run
over all inputs is `python -m vqcc.invsqrt_v2_model` (about a minute)."""
import math
import random

import numpy as np

from vqcc.invsqrt_v2_model import MAX_X, Params, evaluate, g_units, isqrt, normalise


def sample():
    rng = random.Random(3)
    xs = {1, 2, 3, 4, 252, MAX_X, 2_739_048, 2_768_880, 3_062_586, 3_069_484}
    xs |= {rng.randrange(1, MAX_X + 1) for _ in range(5000)}
    return np.array(sorted(xs), dtype=np.int64)


def test_normalise_and_root_are_exact():
    x = sample()
    s, m = normalise(x)
    q = isqrt(m)
    for xi, si, mi, qi in zip(x.tolist(), s.tolist(), m.tolist(), q.tolist()):
        assert mi == xi << (2 * si) and (1 << 20) <= mi < (1 << 22)
        assert qi == math.isqrt(mi)


def test_e_is_the_square_defect_of_the_divisor():
    w = g_units(sample(), Params(cut=11))
    assert np.array_equal(w["e"], 4 * w["m"] - w["D"] * w["D"])
    assert (np.abs(w["e"]) <= 2 * w["D"]).all() and (w["D"] % 2 == 1).all()


def test_chosen_parameters_pass_and_a_shorter_table_value_fails():
    x = sample()
    assert evaluate(Params(cut=11), x)["worst"] < 0.9
    # c with 17 bits fails at an input the full run found
    assert evaluate(Params(P=40, cut=11), np.array([2_739_048], dtype=np.int64))["worst"] > 1
    # and 34 division steps are too few at the chosen worst input
    assert evaluate(Params(K=34, cut=11), np.array([3_062_586], dtype=np.int64))["worst"] > 1
