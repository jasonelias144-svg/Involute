from fractions import Fraction

import numpy as np
import pytest

from tools.check_invsqrt_phase_paths import input_patterns, phase_path
from vqcc import bitsim, kmx
from vqcc.build import Builder
from vqcc.invsqrt_fixed_controls import build, fold_controls


def traced(builder, outcomes):
    inputs = np.arange(8, dtype=np.uint64)
    return bitsim.State(kmx.parse_lines(builder.lines), builder.num_qubits, inputs,
                        width=3, outcomes=outcomes, seed=43).run()


@pytest.mark.parametrize("outcomes", ["zero", "one", "random"])
def test_rewrites_with_inputs_scratch_swaps_and_live_measurement_phases(outcomes):
    b = Builder()
    a, c, swap = b.alloc(3)
    b.register("inputs", [a, c, swap])
    zero, one, copy, target = b.alloc(4)
    b.x(one)
    b.ccx(zero, a, target)              # zero
    b.ccx(one, a, target)               # a
    b.cx(a, copy)
    b.ccx(a, copy, target)              # a * a
    b.x(copy)
    b.ccx(a, copy, target)              # a * (1 + a)
    b.cswap(swap, a, c)
    temp = b.and_(a, c)                 # fresh nonlinear value
    b.z_pow(temp, Fraction(1, 8))
    b.unand(temp, a, c)
    b.ccx(temp, one, target)            # measured wire now zero
    b.x(copy)
    b.cx(a, copy)                       # CSWAP changed a in some lanes
    b.ccx(copy, c, target)
    b.x(zero)
    b.ccx(zero, one, target)            # unconditional X

    before = traced(b, outcomes)
    tally = fold_controls(b)
    assert tally["removed"] >= 3 and tally["to_cx"] >= 2 and tally["to_x"] == 1
    after = traced(b, outcomes)
    assert np.array_equal(before.q, after.q)
    assert np.array_equal(before.phase_units(), after.phase_units())
    assert np.array_equal(before.bad_reset, after.bad_reset)


def test_refuses_conditional_basis_update_without_modifying_builder():
    b = Builder()
    a, t = b.alloc(2)
    b.register("inputs", [a])
    m = b.hmr(a)
    b.push(m)
    b.x(t)
    b.pop()
    original = b.lines.copy()
    with pytest.raises(ValueError, match="conditional wire update"):
        fold_controls(b)
    assert b.lines == original


def test_pinned_own_circuit_rebuilds_with_its_single_register():
    candidate = build()
    assert candidate.registers == [("x", list(range(22)))]
    assert candidate.num_qubits == 115
    assert candidate.kmx_sha256() == "dbe24048eb2ff5720d24651cbf3c76a13e3a7870e4080fcade98dc895619bba1"


def test_independent_checker_sees_a_bad_phase_correction_with_clean_output():
    lines = ["CCX q0 q1 q3", "HMR q3 b0", "PUSH_CONDITION if b0", "CZ q0 q1", "POP_CONDITION"]
    # Alter the correction while preserving every measurement and final bit.
    mutant = lines.copy()
    mutant[3] = "CZ q0 q2"
    left = input_patterns(3) + [0]
    right = left.copy()
    old = list(phase_path(kmx.parse_lines(lines), left, 255))
    new = list(phase_path(kmx.parse_lines(mutant), right, 255))
    assert old[0][1] == new[0][1] == 0b10001000
    assert old[2][1] ^ new[2][1] == 0b00101000
    assert left == right == [0b10101010, 0b11001100, 0b11110000, 0]
