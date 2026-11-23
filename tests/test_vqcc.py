"""Tests for the kmx tools (vqcc), on small circuits written here."""
import math
import random
from fractions import Fraction

import numpy as np
import pytest

from vqcc.bitsim import (State, invsqrt_cost, invsqrt_errors, invsqrt_reference, live_counts,
                         rotation_count, summarize)
from vqcc.kmx import check_invsqrt, parse_lines, registers_of_lines, run, z_pow_class

# x on q0..q2 (width 3); q3 holds x0 AND x1, gets a rotation, and is then
# erased by measurement with the standard phase fix-up.
AND_ROTATE_ERASE = """
APPEND_TO_REGISTER q0 r0
APPEND_TO_REGISTER q1 r0
APPEND_TO_REGISTER q2 r0
REGISTER r0 "x"
CCX q0 q1 q3
Z_POW q3 0.125
HMR q3 b0
PUSH_CONDITION if b0
CZ q0 q1
POP_CONDITION
""".splitlines()


def lane(plane, i):
    return int((plane[i // 64] >> np.uint64(i % 64)) & np.uint64(1))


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


def test_registers_are_read_in_order():
    assert registers_of_lines(AND_ROTATE_ERASE) == {"x": [0, 1, 2]}


def test_conditions_on_single_instructions_and_blocks():
    ops = parse_lines("""
X q1
HMR q1 b0
BIT_INVERT b0
X q2 if b0
PUSH_CONDITION if b0
X q3
POP_CONDITION
BIT_STORE1 b1
X q4 if b1
""".splitlines())
    q, _, _ = run(ops, 5, 0, width=1, outcomes="zero")
    assert q[2] == 1 and q[3] == 1 and q[4] == 1
    q, _, _ = run(ops, 5, 0, width=1, outcomes="one")
    assert q[2] == 0 and q[3] == 0 and q[4] == 1


def test_unknown_outcomes_are_refused():
    with pytest.raises(ValueError):
        run([], 1, 0, width=1, outcomes="ones")
    with pytest.raises(ValueError):
        State([], 1, np.arange(2, dtype=np.uint64), width=1, outcomes="ones")


def test_a_reset_of_a_one_is_flagged_by_both_tracers():
    ops = parse_lines(["CX q0 q1", "R q1"])
    stats = {}
    run(ops, 2, 1, width=1, stats=stats)
    assert stats["bad_resets"] == 1
    st = State(ops, 2, np.arange(2, dtype=np.uint64), width=1).run()
    assert lane(st.bad_reset, 0) == 0 and lane(st.bad_reset, 1) == 1
    # A clean reset (of a 0) is not flagged.
    ok = parse_lines(["CX q0 q1", "CX q0 q1", "R q1"])
    assert not State(ok, 2, np.arange(2, dtype=np.uint64), width=1).run().bad_reset.any()


def test_z_pow_classes_match_the_verifier():
    assert z_pow_class(Fraction(1, 2)) == "clifford"
    assert z_pow_class(Fraction(7, 4)) == "t"
    assert z_pow_class(Fraction(1, 8)) == "rotation"
    ops = parse_lines(["Z_POW q0 0.5", "Z_POW q0 0.25", "Z_POW q0 1.75", "Z_POW q0 0.125", "Z_POW q0 1.9999"])
    assert rotation_count(ops) == 2


def random_circuit(nq, n, seed, phases=True):
    """Random instructions of every kind, with blocks and inline conditions.
    R acts only on a qubit just cleared, so no reset is bad."""
    rng = random.Random(seed)
    lines, depth, nbits = [], 0, 4
    kinds = ["X", "CX", "CCX", "SWAP", "CSWAP"]
    if phases:
        kinds += ["Z", "CZ", "CCZ", "Z_POW", "NEG", "HMR", "BIT_INVERT", "BIT_STORE0", "BIT_STORE1", "R", "PUSH", "POP"]
    arity = {"X": 1, "CX": 2, "CCX": 3, "SWAP": 2, "CSWAP": 3, "Z": 1, "CZ": 2, "CCZ": 3}
    for _ in range(n):
        kind = rng.choice(kinds)
        cond = f" if b{rng.randrange(nbits)}" if phases and rng.random() < 0.15 else ""
        if kind in arity:
            lines.append(kind + " " + " ".join(f"q{i}" for i in rng.sample(range(nq), arity[kind])) + cond)
        elif kind == "Z_POW":
            lines.append(f"Z_POW q{rng.randrange(nq)} {rng.choice(['0.5', '0.25', '1.75', '0.125', '0.0625', '1.9375'])}{cond}")
        elif kind == "NEG":
            lines.append("NEG" + cond)
        elif kind == "HMR":
            lines.append(f"HMR q{rng.randrange(nq)} b{rng.randrange(nbits)}")
        elif kind in ("BIT_INVERT", "BIT_STORE0", "BIT_STORE1"):
            lines.append(f"{kind} b{rng.randrange(nbits)}{cond}")
        elif kind == "R":
            t = rng.randrange(nq)
            lines += [f"HMR q{t} b{rng.randrange(nbits)}", f"R q{t}"]
        elif kind == "PUSH":
            lines.append(f"PUSH_CONDITION if b{rng.randrange(nbits)}"); depth += 1
        elif kind == "POP" and depth:
            lines.append("POP_CONDITION"); depth -= 1
    lines += ["POP_CONDITION"] * depth
    return parse_lines(lines)


@pytest.mark.parametrize("seed", range(4))
@pytest.mark.parametrize("outcomes", ["zero", "one"])
def test_bit_parallel_matches_the_scalar_tracer(seed, outcomes):
    nq, width = 9, 6
    ops = random_circuit(nq, 400, seed)
    xs = np.arange(64 + 7, dtype=np.uint64) % (1 << width)
    st = State(ops, nq, xs, width=width, outcomes=outcomes).run(count=True)
    units = st.phase_units()
    for i, x in enumerate(xs):
        stats = {}
        q, phase, tof = run(ops, nq, int(x), width=width, outcomes=outcomes, stats=stats)
        assert [lane(st.q[j], i) for j in range(nq)] == q
        assert int(units[i]) == round((phase % 2) * (1 << 63)) % (1 << 64)
        assert st.toffolis[i] == tof
        assert st.t_gates[i] == stats["t"] and st.rotations[i] == stats["rotations"]
        assert lane(st.bad_reset, i) == 0 and stats["bad_resets"] == 0


def test_reference_values_follow_the_verifier_formula():
    xs = [1, 2, 3, 252, 2588411, 3133452]
    target, tol = invsqrt_reference(xs)
    for x, t, e in zip(xs, target, tol):
        r = math.isqrt((1 << 130) // x)
        assert int(t) == ((r + 1) >> 1) % (1 << 64)
        assert int(e) == min(r >> 25, 1 << 63)
        assert abs(int(e) / 2**64 - 2**-24 / math.sqrt(x)) < 1e-18


def test_invsqrt_errors_of_a_circuit_that_does_nothing():
    # No gates: the phase is 0, so the error is minus the target (mod 1 turn).
    err, tol, clean = invsqrt_errors(parse_lines([]), 22, hi=1000)
    assert clean
    target, _ = invsqrt_reference(range(1, 1001))
    assert np.array_equal(err, (np.uint64(0) - target).view(np.int64))
    s = summarize(err, tol, 0)
    assert s["failing_inputs"] > 0 and s["eps"] is None


def test_summarize_on_known_errors():
    tol = np.full(4, 1000, dtype=np.uint64)
    err = np.array([0, -900, 500, 100], dtype=np.int64)
    s = summarize(err, tol, 2)
    assert s["failing_inputs"] == 0
    assert s["worst_x"] == 2 and s["worst_ratio"] == 0.9
    assert s["min_margin_x"] == 2 and s["min_margin_turns"] == 100 / 2**64
    assert s["eps"] == math.pi * 100 / 2**64 / 2
    assert s["t_per_rotation"] == 0.56 * math.log2(1 / s["eps"]) + 5.3


def test_scalar_invsqrt_check_agrees_on_a_dirty_circuit():
    ops = parse_lines(["X q30"])
    clean, _, _ = check_invsqrt(ops, 31, 5)
    assert not clean
    _, _, ok = invsqrt_errors(ops, 31, hi=10)
    assert not ok


def test_live_counts_see_a_borrowed_qubit():
    ops = parse_lines(["CX q0 q3", "CX q0 q3", "CX q1 q4"])
    counts = live_counts(ops, 5, np.arange(8, dtype=np.uint64), width=3)
    assert list(counts) == [1, 0, 1]


def test_random_outcomes_expose_a_missing_fixup_in_bit_parallel_runs():
    good = parse_lines(AND_ROTATE_ERASE)
    bad = parse_lines([line for line in AND_ROTATE_ERASE if "CZ" not in line])
    xs = np.arange(8, dtype=np.uint64).repeat(64)
    ref = State(good, 4, xs, width=3).run().phase_units()
    assert np.array_equal(State(good, 4, xs, width=3, outcomes="random", seed=2).run().phase_units(), ref)
    got = State(bad, 4, xs, width=3, outcomes="random", seed=2).run().phase_units()
    wrong = got != ref
    assert wrong.any() and not wrong[(xs & 3) != 3].any()


def test_a_bad_reset_flips_the_phase_under_outcomes_one_and_random():
    ops = parse_lines(["CX q0 q1", "R q1"])
    assert run(ops, 2, 1, width=1, outcomes="zero")[1] % 2 == 0
    assert run(ops, 2, 1, width=1, outcomes="one")[1] % 2 == 1
    seen = {run(ops, 2, 1, width=1, outcomes="random", rng=random.Random(s))[1] % 2 for s in range(40)}
    assert seen == {0, 1}
    xs = np.ones(128, dtype=np.uint64)
    assert (State(ops, 2, xs, width=1, outcomes="one").run().phase_units() == np.uint64(1 << 63)).all()
    units = State(ops, 2, xs, width=1, outcomes="random", seed=3).run().phase_units()
    assert set(units.tolist()) == {0, 1 << 63}


def test_registers_leave_out_classical_bits():
    lines = ["APPEND_TO_REGISTER q0 r0", "APPEND_TO_REGISTER b0 r0", "APPEND_TO_REGISTER q1 r0", 'REGISTER r0 "x"']
    assert registers_of_lines(lines) == {"x": [0, 1]}


def test_a_cost_without_margin_is_refused():
    counts = {"qubits": 3, "toffolis": 10.0, "t_gates": 1.0, "rotations": 2.0}
    with pytest.raises(ValueError):
        invsqrt_cost(counts, {"t_per_rotation": None})
    got = invsqrt_cost(counts, {"t_per_rotation": 20.0})
    assert got["C"] == 10.0 + (1.0 + 2 * 20.0) / 4 and got["score"] == 3 * got["C"]
    assert invsqrt_cost({**counts, "rotations": 0.0}, {"t_per_rotation": None})["C"] == 10.25
