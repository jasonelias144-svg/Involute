"""Our first invsqrt circuit, checked on chosen inputs in every outcome
mode. The full check over all 3,133,452 inputs takes about two minutes:
`python -m vqcc.invsqrt_v1 out.kmx && python -m vqcc.bitsim out.kmx 115`."""
import random

import numpy as np
import pytest

from vqcc.bitsim import State, invsqrt_reference
from vqcc.invsqrt_v1 import build
from vqcc.kmx import parse_lines

MAX_X = 3_133_452


@pytest.fixture(scope="module")
def circuit():
    b = build()
    return b, parse_lines(b.to_kmx().splitlines())


def chosen_inputs():
    xs = {1, 2, 3, MAX_X, MAX_X - 1, 252}
    xs |= {k * k for k in range(1, 1771)}  # perfect squares: the divisor's worst error
    xs |= {1 << k for k in range(22)} | {(1 << k) - 1 for k in range(1, 22)} | {(1 << k) + 1 for k in range(22)}
    rng = random.Random(7)
    xs |= {rng.randrange(1, MAX_X + 1) for _ in range(3000)}
    return np.array(sorted(x for x in xs if x <= MAX_X), dtype=np.uint64)


@pytest.mark.parametrize("outcomes", ["zero", "one", "random"])
def test_v1_is_within_tolerance_and_clean(circuit, outcomes):
    b, ops = circuit
    xs = chosen_inputs()
    st = State(ops, b.num_qubits, xs, outcomes=outcomes, seed=5).run(count=True)
    assert np.array_equal(st.register(0, 22), xs)
    assert not st.q[22:].any() and not st.bad_reset.any()
    target, tol = invsqrt_reference(xs)
    err = (st.phase_units() - target).view(np.int64)
    assert (np.abs(err).view(np.uint64) <= tol).all()
    assert (st.toffolis[: st.n] == 2828).all()


def test_v1_shape(circuit):
    b, _ = circuit
    assert b.num_qubits == 115
    assert b.registers == [("x", list(range(22)))]


def model_phase_units(x: int, j: int = 14, steps: int = 35) -> int:
    """The phase v1 should apply, in 2^-64 turn, from its arithmetic alone:
    -2^-k turn for each negative remainder R_k (k = 1 .. steps), and
    -2^-(steps+1) turn to centre the error."""
    import math
    s, m = 0, x
    while m < 1 << 20:
        m, s = m << 2, s + 1
    d = 2 * math.isqrt(m << (2 * j)) + 1
    r, units = 1 << (s + j + 1), 0
    for k in range(steps + 1):
        if k >= 1 and r < 0:
            units -= 1 << (64 - k)
        if k < steps:
            r = 2 * r + d if r < 0 else 2 * r - d
    units -= 1 << (64 - steps - 1)
    return units % (1 << 64)


def test_v1_phase_is_exactly_the_digit_model(circuit):
    """Pins every angle, the last digit's and the centring one included."""
    b, ops = circuit
    xs = chosen_inputs()
    st = State(ops, b.num_qubits, xs, outcomes="random", seed=9).run()
    got = st.phase_units()
    assert all(int(g) == model_phase_units(int(x)) for g, x in zip(got, xs))


def test_v1_angles_are_written_as_kickmix_reads_them(circuit):
    import re
    b, _ = circuit
    angles = [line.split()[2] for line in b.lines if line.startswith("Z_POW")]
    assert len(angles) == 36  # 35 digits (Z, S, T among them) and the centring
    assert all(re.fullmatch(r"[-+]?[0-9]+\.[0-9]+", a) for a in angles)
