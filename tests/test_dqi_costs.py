"""The dqi cost model: its schedule and its arithmetic."""
from vqcc.dqi_costs import DesignA, cutoffs


def test_cutoffs_follow_half_the_round_plus_one():
    k = cutoffs(1)
    assert len(k) == 70 and k[0] == 2 and k[1] == 2 and k[2] == 3 and k[-1] == 35
    assert all(b - a in (0, 1) for a, b in zip(k, k[1:]))


def test_design_a_adds_up():
    d = DesignA()
    t = d.toffolis()
    assert t == sum(d.stages.values())
    assert d.stages["scan"] == 4024 * 23
    assert d.stages["omega"] == 2 * 1820 * 45
    # 840 syndrome qubits, sigma and tau (2 x 432), temporaries with a 2-entry stack
    assert d.qubits() == 840 + 864 + 36 + 48 + 8 + 3 + 38 + 1


def test_cheaper_products_and_erasures_lower_the_cost():
    base = DesignA().toffolis()
    assert DesignA(mult=54).toffolis() > base > DesignA(undo_inverses=False).toffolis()
    assert 5 < DesignA().ratio() < 15
