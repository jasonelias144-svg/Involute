"""Our dfthcsos cost model against the verifier's own figures."""
import pytest

from vqcc.dfthcsos_costs import REFERENCE_SCORE, cost, model

# The verifier's heuristic_costs for the reference shape (65, 60, 60), as
# Kaggle run "Involute dfthcsos scan 1" recorded them: outer, inner and
# Givens Toffolis; persistent and temporary qubits.
OFFICIAL = {
    12: (846, 9461, 3450, 90, 544),
    11: (846, 9461, 3150, 90, 544),
    10: (846, 9461, 2850, 90, 544),
    9: (846, 9461, 2550, 90, 544),
    8: (846, 9461, 2250, 90, 544),
    7: (846, 16989, 1950, 90, 370),
    6: (846, 16989, 1650, 90, 370),
}


@pytest.mark.parametrize("brot", sorted(OFFICIAL))
def test_model_terms_equal_the_verifiers(brot):
    m = model(65, 60, 60, brot)
    got = (m.outer_toffoli, m.inner_toffoli, m.givens_toffoli, m.persistent_qubits, m.temporary_qubits)
    assert got == OFFICIAL[brot]


def test_the_reference_family_costs_what_the_verifier_counts():
    # the sample: 12 bits, 8 words a batch, 10 lookups each way
    c = cost(65, 60, 60, 12, J=8)
    assert (c.rows, c.K, c.toffoli, c.qubits) == (3976, 10, 93_237, 730)
    assert c.score(49.301369250574396) == pytest.approx(REFERENCE_SCORE, rel=1e-6)


def test_the_public_best_shape_has_the_qubits_it_reports():
    # (9, 127, 46) at 7 bits and J = 5 reports 405 qubits; its loaders are
    # not ours (13,290 Toffolis in all), so only the qubits are compared
    assert cost(9, 127, 46, 7, J=5).qubits == 405


def test_the_widest_batch_fits_the_cap():
    c = cost(9, 127, 46, 7)
    sel = 11
    assert c.J == 15 and sel + c.J * 7 + sel - 1 <= 128
    with pytest.raises(ValueError):
        cost(9, 127, 46, 7, J=16)


def test_small_b_counts_temporary_qubits_at_the_searched_block():
    # With B = 16 the search picks a block of 2^5 = 32, larger than B. The
    # verifier lowers the block to fit B for its Toffolis only; its qubit
    # count keeps 32: 12 + 31 x 15 = 477 for the lookup, plus 3. Read from
    # the verifier's cost code (inner_state_prep_qubit_cost), not yet an
    # official figure from a run.
    m = model(65, 16, 60, 7)
    assert m.temporary_qubits == 480
