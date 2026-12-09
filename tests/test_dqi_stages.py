"""Design A's stages after the locator, traced: sigma normalised and omega in
place agree with the classical model, and everything undoes cleanly."""
import io
import random

import numpy as np
import pytest

from vqcc.build import Builder
from vqcc.dqi_bm import batch_syndromes
from vqcc.dqi_bm_circuit import Layout, forward, reverse
from vqcc.dqi_model import GF, berlekamp_massey
from vqcc.dqi_stages import normalise, omega, unnormalise, unomega
from vqcc.kmx import parse_lines, run


def _word(q, reg):
    return sum(q[x] << i for i, x in enumerate(reg))


def _x(S, s):
    x = 0
    for j, reg in enumerate(S):
        for i, qb in enumerate(reg):
            x |= ((int(s[j]) >> i) & 1) << qb
    return x


# inverse gadget: (locator Toffolis, stage Toffolis, qubits)
COSTS = {"itoh-tsujii": (291_902, 58_960, 1_849), "tower": (262_922, 58_700, 1_816)}


@pytest.mark.parametrize("inverse", ["itoh-tsujii", "tower"])
def test_normalise_and_omega_then_undo(inverse):
    gf = GF()
    b = Builder()
    S = [b.alloc(12) for _ in range(70)]
    L = Layout.alloc(b, S, inverse=inverse)
    deferred = forward(b, L)
    s_regs = normalise(b, L.sigma, L.open_inverse)
    omega(b, s_regs, S[:35])
    mid = len(b.lines)
    unomega(b, s_regs, S[:35])
    L.sigma = unnormalise(b, s_regs, L.open_inverse)
    reverse(b, L, deferred)
    b.x(L.sigma[0][0])
    b.x(L.tau[0][0])
    # CI's memory: parsing the 13 to 15 million lines twice, from lists of
    # lines, took this test to 7.3 GB. parse_lines reads each line on its
    # own, so the ops of the text cut before the last len(b.lines) - mid
    # lines are a prefix of all the ops, and the text can be read as a
    # stream. Both were checked equal to the old way on these circuits.
    tail = len(parse_lines(b.lines[mid:]))
    ops = parse_lines(io.StringIO(b.to_kmx()))
    ops_mid = ops[: len(ops) - tail]
    rng = np.random.default_rng(5)
    for w in (3, 30, 35):
        s = batch_syndromes(gf, rng, w, 1)[0]
        loc = berlekamp_massey(gf, s) + [0] * 36
        om = [0] * 70
        for i in range(70):
            for j in range(min(i, 35) + 1):
                om[i] ^= gf.mul(loc[j], int(s[i - j]))
        q, _, _ = run(ops_mid, b.num_qubits, _x(S, s), width=b.num_qubits, outcomes="random",
                      rng=random.Random(w))
        assert [_word(q, reg) for reg in s_regs[1:]] == loc[1:36]
        assert [_word(q, reg) for reg in S[:35]] == om[:35]
        assert [_word(q, reg) for reg in S[35:]] == [int(v) for v in s[35:]]
        assert all(v == 0 for v in om[35:])            # the key equation, in the model
        for outcomes in (("random", "zero", "one") if w == 30 else ("random",)):
            q, phase, tof = run(ops, b.num_qubits, _x(S, s), width=b.num_qubits, outcomes=outcomes,
                                rng=random.Random(w + 1))
            assert [_word(q, reg) for reg in S] == [int(v) for v in s]
            assert not any(q[840:]) and phase % 2 == 0
    locator, stages, qubits = COSTS[inverse]
    assert tof == locator + stages and b.num_qubits == qubits
