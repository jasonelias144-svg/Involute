import numpy as np
import pytest

from tools.kaggle.loader4 import check_transition
from tools.kaggle.loader4_selector import measure
from vqcc import loader_selector


@pytest.mark.parametrize('anchor', ['first', 'zero'])
def test_interleaved_selector_on_ragged_blocks(anchor):
    rng = np.random.default_rng(819)
    before, after = rng.integers(0, 256, (2, 45, 2), dtype=np.uint8)
    rows = [int.from_bytes(row.tobytes(), 'little') for row in before ^ after]
    circuit = loader_selector.emit(rows, 6, 2, (0, 2, 5), anchor)
    check_transition(circuit.to_kmx(), circuit.num_qubits, before, after)


@pytest.mark.parametrize('size', [1, 2, 13, 64, 101])
def test_selector_price_matches_emission_and_restores_arbitrary_words(size):
    rng = np.random.default_rng(77)
    before, after, offset = rng.integers(0, 256, (3, size, 2), dtype=np.uint8)
    circuit, metrics = measure(before, after)
    check_transition(circuit.to_kmx(), circuit.num_qubits, before ^ offset, after ^ offset)
    assert metrics['candidate']['toffolis'] == min(c['best_toffolis'] for c in metrics['search'])
