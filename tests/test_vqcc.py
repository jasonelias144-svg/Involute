"""Tests for the kmx tools (vqcc), on small circuits written here."""
import random
from fractions import Fraction

import numpy as np

from vqcc.bitsim import State, invsqrt_errors, live_counts, rotation_count, summarize
from vqcc.kmx import check_invsqrt, parse_lines, run

# x on q0..q2 (width 3); q3 holds x0 AND x1, gets a rotation, and is then
# erased by measurement with the standard phase fix-up.
AND_ROTATE_ERASE = """
APPEND_TO_REGISTER q0 r0
REGISTER r0 "x"
CCX q0 q1 q3
Z_POW q3 0.125
HMR q3 b0
PUSH_CONDITION if b0
CZ q0 q1
POP_CONDITION
""".splitlines()


def test_measurement_erasure_leaves_only_the_rotation():
    ops = parse_lines(AND_ROTATE_ERASE)
    for x in range(8):
        for outcomes in ("zero", "one"):
            q, phase, tof = run(ops, 4, x, width=3, outcomes=outcomes)
            assert q[3] == 0 and tof == 1
            expected = Fraction(1, 8) if (x & 3) == 3 else 0
            assert phase % 2 == expected


def test_a_missing_fixup_is_seen():
    ops = parse_lines([line for line in AND_ROTATE_ERASE if "CZ" not in line])
    q, phase, _ = run(ops, 4, 3, width=3, outcomes="one")
    assert phase % 2 == Fraction(1, 8) + 1  # the stray half turn


def test_conditions_on_single_instructions_and_blocks():
    ops = parse_lines("""
X q1
HMR q1 b0
BIT_INVERT b0
X q2 if b0
PUSH_CONDITION if b0
X q3
POP_CONDITION
""".splitlines())
    q, _, _ = run(ops, 4, 0, width=1, outcomes="zero")
    assert q[2] == 1 and q[3] == 1
    q, _, _ = run(ops, 4, 0, width=1, outcomes="one")
    assert q[2] == 0 and q[3] == 0


def random_reversible(nq, n, seed):
    rng = random.Random(seed)
    lines = []
    for _ in range(n):
        kind = rng.choice(["X", "CX", "CCX", "SWAP", "CSWAP"])
        k = {"X": 1, "CX": 2, "CCX": 3, "SWAP": 2, "CSWAP": 3}[kind]
        lines.append(kind + " " + " ".join(f"q{i}" for i in rng.sample(range(nq), k)))
    return parse_lines(lines)


def test_bit_parallel_matches_the_scalar_tracer():
    nq, width = 9, 6
    ops = random_reversible(nq, 300, seed=4)
    xs = np.arange(64 + 7, dtype=np.uint64) % (1 << width)
    st = State(ops, nq, xs, width=width).run(count_toffolis=True)
    for lane, x in enumerate(xs):
        q, _, tof = run(ops, nq, int(x), width=width)
        got = [int((st.q[i][lane // 64] >> np.uint64(lane % 64)) & np.uint64(1)) for i in range(nq)]
        assert got == q
        assert st.toffolis[lane] == tof


def test_bit_parallel_phase_matches_the_scalar_tracer():
    ops = parse_lines(AND_ROTATE_ERASE + ["Z q2", "Z_POW q0 1.75"])
    xs = np.arange(8, dtype=np.uint64)
    st = State(ops, 4, xs, width=3).run()
    units = st.phase_units()
    for x in range(8):
        _, phase, _ = run(ops, 4, x, width=3)
        assert int(units[x]) == round((phase % 2) * (1 << 63)) % (1 << 64)


def test_invsqrt_errors_of_a_circuit_that_does_nothing():
    # No gates: the phase is 0, so the error is minus the target.
    err, clean = invsqrt_errors(parse_lines([]), 22, hi=1000)
    assert clean
    x = np.arange(1, 1001, dtype=np.float64)
    want = -np.mod(1 / np.sqrt(x), 1)
    want = np.where(want < -0.5, want + 1, want)
    assert np.allclose(err, want, atol=1e-15)
    s = summarize(err, 0)
    assert s["worst_ratio"] > 1 and s["eps"] is None


def test_scalar_invsqrt_check_agrees_on_a_dirty_circuit():
    ops = parse_lines(["X q30"])
    clean, _, _ = check_invsqrt(ops, 31, 5)
    assert not clean
    _, ok = invsqrt_errors(ops, 31, hi=10)
    assert not ok


def test_live_counts_see_a_borrowed_qubit():
    ops = parse_lines(["CX q0 q3", "CX q0 q3", "CX q1 q4"])
    counts = live_counts(ops, 5, np.arange(8, dtype=np.uint64), width=3)
    assert list(counts) == [1, 0, 1]


def test_rotation_count_skips_clifford_and_t():
    ops = parse_lines(["Z_POW q0 0.5", "Z_POW q0 0.25", "Z_POW q0 1.75", "Z_POW q0 0.125", "Z_POW q0 1.9999"])
    assert rotation_count(ops) == 2


def test_random_outcomes_expose_a_missing_fixup_in_bit_parallel_runs():
    good = parse_lines(AND_ROTATE_ERASE)
    bad = parse_lines([line for line in AND_ROTATE_ERASE if "CZ" not in line])
    xs = np.arange(8, dtype=np.uint64).repeat(64)
    ref = State(good, 4, xs, width=3).run().phase_units()
    assert np.array_equal(State(good, 4, xs, width=3, outcomes="random", seed=2).run().phase_units(), ref)
    got = State(bad, 4, xs, width=3, outcomes="random", seed=2).run().phase_units()
    wrong = got != ref
    assert wrong.any() and not wrong[(xs & 3) != 3].any()
