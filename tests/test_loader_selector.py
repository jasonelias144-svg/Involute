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
    assert all(c['any_anchor_lower_bound'] <= c['best_toffolis'] for c in metrics['search'])


def test_one_shared_product_can_update_every_output_bit():
    # Use two low selector bits and one high enable. When enabled, the two
    # low flags for 01 and 10 drive the same mask across both output words.
    rows = [0, 0, 0, 0, 0, 0xffff, 0xffff, 0]
    circuit = loader_selector.emit(rows, 3, 2, (0, 1), 'first')
    assert sum(line.startswith('CCX ') for line in circuit.lines) == 2
    before = np.zeros((8, 2), dtype=np.uint8)
    after = before.copy()
    after[5:7] = 255
    check_transition(circuit.to_kmx(), circuit.num_qubits, before, after)


def test_pairing_bound_for_every_anchor_on_ragged_synthetic_blocks():
    from itertools import product
    from vqcc.loader_anf import basis

    groups = [[0, 1, 2, 3], [2, 1, 0], [3, 1], [1, 1], [2]]
    bound = loader_selector.anchor_lower_bound(groups)
    assert bound > 0
    for anchor in product(range(4), repeat=4):
        actual = sum(len(basis(loader_selector.residuals(g, anchor)[1])[0]) for g in groups)
        assert actual >= bound
