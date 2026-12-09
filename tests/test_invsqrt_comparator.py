import hashlib

import numpy as np
import pytest

from vqcc import bitsim, invsqrt_comparator, invsqrt_v1, kmx


def test_submitted_v11_bytes_preserved():
    encoded = invsqrt_v1.build().to_kmx().encode("ascii")
    assert hashlib.sha256(encoded).hexdigest() == "0e2d3084b094aae0c15c40664fe1804f5492c273c374e5eb0098a9dbe7a5defa"


@pytest.fixture(scope="module")
def comparator():
    circuit = invsqrt_comparator.build()
    encoded = circuit.to_kmx().encode("ascii")
    assert hashlib.sha256(encoded).hexdigest() == invsqrt_comparator.SHA256
    assert len(encoded) == 461_041
    assert circuit.registers == [("x", list(range(22)))]
    assert circuit.num_qubits == 115
    return kmx.parse_lines(encoded.decode("ascii").splitlines())


@pytest.mark.parametrize("outcomes", ["zero", "one", "random"])
def test_terminal_comparison_on_witnesses(comparator, outcomes):
    xs = np.array([1, 307, 1_048_577, 1_075_369, 2_369_753, 3_133_452], dtype=np.uint64)
    st = bitsim.State(comparator, 115, xs, outcomes=outcomes, seed=405).run(count=True)
    assert np.array_equal(st.register(0, 22), xs)
    assert not st.q[22:].any() and not st.bad_reset.any()
    target, tol = bitsim.invsqrt_reference(xs)
    error = np.abs((st.phase_units() - target).view(np.int64)).astype(np.uint64)
    assert (error <= tol).all()
    assert (tol - error).min() == 126_762_483
    assert (st.toffolis[:st.n] == 2782).all()
    assert (st.t_gates[:st.n] == 1).all()
    assert (st.rotations[:st.n] == 33).all()
