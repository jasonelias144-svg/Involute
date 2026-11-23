"""The rescaled Berlekamp-Massey for dqi: same roots as textbook BM, and the
batch version agrees with the round-by-round one."""
import numpy as np
import pytest

from vqcc.dqi_bm import batch_rounds, batch_syndromes, bm_rounds
from vqcc.dqi_model import GF, berlekamp_massey, sample_shot


@pytest.fixture(scope="module")
def gf():
    return GF()


def _monic_low(gf, p):
    """Scale so the constant coefficient is 1."""
    c = gf.inv(p[0])
    return [gf.mul(c, x) for x in p]


@pytest.mark.parametrize("weight", [0, 1, 2, 7, 17, 18, 30, 35])
def test_rescaled_bm_finds_the_locator(gf, weight):
    rng = np.random.default_rng(weight)
    for _ in range(3):
        shot = sample_shot(gf, rng, weight=weight)
        rescaled = bm_rounds(gf, shot.syndromes, rescaled=True)
        textbook = bm_rounds(gf, shot.syndromes, rescaled=False)
        locator = berlekamp_massey(gf, shot.syndromes)
        assert _monic_low(gf, rescaled.sigma) == locator
        assert _monic_low(gf, textbook.sigma) == locator
        # the two forms take the same branch and need the same range each round
        assert rescaled.case == textbook.case and rescaled.need == textbook.need
        assert len(locator) - 1 == weight


def test_batch_matches_round_by_round(gf):
    rng = np.random.default_rng(7)
    for weight in [0, 3, 20, 33, 35]:
        s = batch_syndromes(gf, rng, weight, 6)
        batch = batch_rounds(gf, s)
        for k in range(len(s)):
            one = bm_rounds(gf, s[k])
            assert list(batch.need[k]) == one.need
            assert batch.retains[k] == one.case.count("retain")
            assert batch.degree[k] == weight


def test_batch_syndromes_are_the_models(gf):
    from vqcc.dqi_model import syndromes
    rng = np.random.default_rng(3)
    s = batch_syndromes(gf, rng, 9, 1)
    # rebuild the same draw and compare with the model's syndromes
    rng = np.random.default_rng(3)
    pos = rng.integers(0, 4095, size=(1, 9))
    vals = rng.integers(1, gf.order, size=(1, 9), endpoint=True)
    assert len(set(pos[0].tolist())) == 9   # no redraw happened for this seed
    errors = {int(p): int(v) for p, v in zip(pos[0], vals[0])}
    assert list(s[0]) == list(syndromes(gf, errors))
