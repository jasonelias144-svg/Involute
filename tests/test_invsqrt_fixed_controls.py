from fractions import Fraction

import numpy as np
import pytest

from vqcc import bitsim, kmx
from vqcc.build import Builder
from vqcc.invsqrt_fixed_controls import fold_controls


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
