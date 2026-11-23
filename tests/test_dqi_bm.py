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


def test_retain_rounds_agree_in_every_version(gf):
    rng = np.random.default_rng(21)
    s = batch_syndromes(gf, rng, 25, 3000)
    batch = batch_rounds(gf, s)
    picked = np.where(batch.retains >= 1)[0][:6]
    assert len(picked) >= 3                  # about 1.2% of shots have one
    for k in picked:
        rescaled = bm_rounds(gf, s[k], rescaled=True)
        textbook = bm_rounds(gf, s[k], rescaled=False)
        assert "retain" in rescaled.case and rescaled.case == textbook.case
        assert _monic_low(gf, rescaled.sigma) == berlekamp_massey(gf, s[k])
        assert _monic_low(gf, textbook.sigma) == berlekamp_massey(gf, s[k])
        assert batch.retains[k] == rescaled.case.count("retain")
        assert list(batch.need[k]) == rescaled.need
    assert not batch.misread.any()


def test_schedule_failures_counts_and_weights():
    import importlib.util
    from pathlib import Path
    path = Path(__file__).resolve().parents[1] / "tools" / "dqi_bm_stats.py"
    spec = importlib.util.spec_from_file_location("dqi_bm_stats", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    need = np.ones((2, 70), dtype=np.int8)
    need[1, 0] = 5                           # round 1's cutoff is 2 with extra = 1
    stats = {"30": {"shots": 2, "retains": {0: 1, 3: 1}, "misread": 0}}
    probs = np.zeros(36)
    probs[30] = 0.5
    f = mod.schedule_failures({"30": need}, stats, probs, extra=1, stack=2)
    assert f["events"] == {"cutoff": 1, "stack": 1, "misread": 0}
    assert f["cutoff"] == 0.25 and f["stack"] == 0.25 and f["total"] == 0.5
    assert mod.schedule_failures({"30": need}, stats, probs, extra=1, stack=3)["stack"] == 0
