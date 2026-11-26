"""Both directions of loader 4, with an address product borrowed from a word."""
import numpy as np
import pytest

from tools.kaggle.loader4 import check_transition, measure
from vqcc.loader_transition import select_plans


def test_reuses_a_product_for_the_whole_transition():
    rows = np.arange(40, dtype=np.uint8)
    product = ((rows >> 1) & rows & 1)
    before = (product << 7)[:, None]
    # Both witness bits change on the transition. Their XOR survives.
    after = before ^ (np.uint8(0xc1) * product[:, None])
    circuit, result = measure(before, after)
    assert result["control"]["toffolis"] == 1
    assert result["candidate"]["toffolis"] == 0
    assert result["candidate"]["reused_address_masks"] == [3]
    # The witness also holds outside the training rows' particular register values.
    check_transition(circuit.to_kmx(), circuit.num_qubits, before ^ 0xc0, after ^ 0xc0)
    # Changing the witness on only the return path disqualifies it.
    after[-1] ^= 0x40
    assert not select_plans(before, after)[2]


def test_emitted_anf_works_on_arbitrary_target_words_without_a_witness():
    rng = np.random.default_rng(127)
    before, after = rng.integers(0, 256, (2, 83, 3), dtype=np.uint8)
    circuit, result = measure(before, after)
    assert not result["candidate"]["reused_address_masks"]
    assert result["candidate"]["kmx_sha256"] == result["control"]["kmx_sha256"]
    offset = rng.integers(0, 256, before.shape, dtype=np.uint8)
    check_transition(circuit.to_kmx(), circuit.num_qubits, before ^ offset, after ^ offset)


def test_checker_detects_phase_and_dirty_workspace_with_correct_words():
    rows = np.arange(9, dtype=np.uint8)[:, None]
    circuit, _ = measure(rows, rows)
    text = circuit.to_kmx()
    for gate in ("Z q0", f"X q{circuit.num_qubits}"):
        with pytest.raises(ValueError, match="workspace or phase"):
            check_transition(text + gate + "\n", circuit.num_qubits + 1, rows, rows)
