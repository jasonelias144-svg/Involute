import math

import numpy as np
import pytest

from vqcc import bitsim, invsqrt_fixed_controls, invsqrt_root_workspace as workspace, kmx
from vqcc.build import Builder


def read_wires(state, register):
    value = np.zeros(state.n, dtype=np.uint64)
    for i, wire in enumerate(register):
        value |= bitsim.unpack(state.q[wire])[:state.n] << np.uint64(i)
    return value


@pytest.mark.parametrize("clear", [workspace.xor_residue, workspace.reflect_residue])
def test_actual_signed_square_root_residue_can_be_borrowed(clear):
    b = Builder()
    x = b.alloc(6)
    low, top = b.alloc(8), b.alloc(2)
    one, aux = b.alloc(2)
    pads = b.alloc(2)
    b.x(one)
    rem, q = b.sqrt(low + x + top, one, aux, pads)
    values = np.arange(64, dtype=np.uint64)
    roots = np.array([math.isqrt(int(m) << 8) for m in values], dtype=np.uint64)

    def snapshot():
        return bitsim.State(kmx.parse_lines(b.lines), b.num_qubits, values, width=6,
                            outcomes="random", seed=2026).run()

    before = snapshot()
    residue = read_wires(before, rem)
    assert np.array_equal(read_wires(before, q), roots)
    assert np.array_equal(residue, ((values << 8) - (roots | 1) ** 2) % (1 << len(rem)))
    loan = clear(b, rem, q, width=8)
    borrowed = snapshot()
    assert not read_wires(borrowed, loan).any()
    assert np.array_equal(read_wires(borrowed, q), roots)
    for wire in loan:
        b.cx(q[0], wire)
    for wire in reversed(loan):
        b.cx(q[0], wire)
    assert loan == clear(b, rem, q, width=8)
    restored = snapshot()
    assert np.array_equal(read_wires(restored, rem), residue)
    assert np.array_equal(read_wires(restored, q), roots)
    assert np.array_equal(restored.phase_units(), before.phase_units())


def test_no_loan_preserves_reviewed_bytes():
    assert workspace.build(0).kmx_sha256() == invsqrt_fixed_controls.build().kmx_sha256()


@pytest.mark.parametrize(("method", "width"), [("square", 27), ("lookup", 15), ("typo", 3)])
def test_unsupported_size_or_method(method, width):
    with pytest.raises(ValueError):
        workspace.build(width, method)
