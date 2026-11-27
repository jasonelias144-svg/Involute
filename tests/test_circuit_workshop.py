"""Pin zero edits and check actual phase changes against an independent scalar model."""
from math import isqrt

import numpy as np
import pytest

from tools.workshop.circuits import Design, compile_design
from vqcc.bitsim import State


def terminal(operand, j, steps):
    scale = (22-operand.bit_length())//2
    divisor = 2*isqrt(operand << (2*(scale+j)))+1
    remainder = 1 << (scale+j+1)
    for _ in range(steps):
        remainder = 2*remainder + (divisor if remainder < 0 else -divisor)
    width = 12+j
    bits = {"one":1, "D1":(divisor >> (width-2)) & 1, "S0":scale&1}
    bits.update({f"R{i}":(remainder>>(width-i)) & 1 for i in range(4)})
    return bits


@pytest.mark.parametrize("design", [
    Design(13,32,(("R0^D1",4),("R2^S0",-2),("one",1))),
    Design(14,35,(("D1",1),("R0",-4),("R1^R2",8))),
    Design(16,30,(("R0^R1",2),("R1^D1",-1),("R3",-8))),
])
def test_terminal_edits(design):
    xs=np.array([1,2,7,61,127,203_587,1_048_577,1_363_657,2_956_933,3_133_452],dtype=np.uint64)
    _, _, nq, plain=compile_design(Design(design.j,design.steps))
    _, _, edited_nq, ops=compile_design(design)
    assert edited_nq==nq
    original=State(plain,nq,xs,outcomes="zero").run()
    edited=State(ops,nq,xs,outcomes="random",seed=83).run()
    assert np.array_equal(edited.register(0,22),xs) and not edited.q[22:].any() and not edited.bad_reset.any()
    for x,difference in zip(map(int,xs),edited.phase_units()-original.phase_units()):
        bits=terminal(x,design.j,design.steps)
        phase=0
        for f,w in design.terms:
            active=sum(bits[b] for b in f.split("^")) % 2
            phase += active*w*(1 << (64-design.steps-4))
        assert int(difference)==phase%(1<<64)


def test_v1_and_v11_calibration():
    assert compile_design(Design(14,37))[1].startswith("d09e097b")
    assert compile_design(Design(14,35))[1].startswith("0e2d3084")


def test_field_emitter_and_fault_detection():
    from tools.workshop.field import checked, original
    terms=original()
    _,metrics=checked(terms)
    assert (metrics["qubits"],metrics["ccx"],metrics["dirty_checks"])==(36,44,212)
    with pytest.raises(ValueError,match="oracle disagrees"):
        checked(terms[1:])
