"""The classical dqi model: the field, the shot distribution, and decoding."""
import numpy as np
import pytest

from vqcc.dqi_model import GF, decode, phase, sample_shot, syndromes, weight_probs


@pytest.fixture(scope="module")
def gf():
    return GF()


def test_field_laws(gf):
    rng = np.random.default_rng(0)
    a, b, c = (int(x) for x in rng.integers(1, gf.q, size=3))
    assert gf.mul(a, b) == gf._mul_slow(a, b)
    assert gf.mul(a, gf.mul(b, c)) == gf.mul(gf.mul(a, b), c)
    assert gf.mul(a, b ^ c) == gf.mul(a, b) ^ gf.mul(a, c)
    assert all(gf.mul(x, gf.inv(x)) == 1 for x in range(1, gf.q))
    assert gf.pow(gf.primitive, gf.order) == 1


def test_weight_distribution_is_the_verifiers():
    p = weight_probs()
    assert p.shape == (36,) and abs(p.sum() - 1) < 1e-12
    k = np.arange(36)
    # concentrated at 27 to 35 (mean about 31), weights 16 and 17 about 1e-7
    assert 30.9 < p @ k < 31.2
    assert p[16] < 2e-7 and p[17] < 1e-6 and p[30:].sum() > 0.75


def test_decoding_recovers_every_weight(gf):
    rng = np.random.default_rng(1)
    for weight in [0, 1, 2, 5, 16, 17, 30, 34, 35]:
        shot = sample_shot(gf, rng, weight=weight)
        assert decode(gf, shot.syndromes) == shot.errors
        assert phase(decode(gf, shot.syndromes), shot.masks) == shot.phase


def test_syndromes_are_linear(gf):
    rng = np.random.default_rng(2)
    e1 = sample_shot(gf, rng, weight=3).errors
    e2 = sample_shot(gf, rng, weight=4).errors
    if set(e1) & set(e2):
        pytest.skip("overlapping positions")
    assert np.array_equal(syndromes(gf, {**e1, **e2}), syndromes(gf, e1) ^ syndromes(gf, e2))


def test_the_field_is_kickmixs():
    # Read from kickmix on Kaggle ("Involute dqi probe 1"): modulus 4179,
    # primitive element 2, these powers of it and these products.
    gf = GF()
    assert gf.modulus == 4179 and gf.primitive == 2
    assert [gf.pow(2, k) for k in range(20)] == [1, 2, 4, 8, 16, 32, 64, 128, 256, 512, 1024, 2048, 83, 166,
                                                332, 664, 1328, 2656, 1171, 2342]
    for a, b, ab in [(3, 5, 15), (4095, 4095, 3978), (2048, 2, 83), (1234, 3210, 285), (2, 2, 4), (77, 2049, 967)]:
        assert gf.mul(a, b) == ab
