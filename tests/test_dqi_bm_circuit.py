"""The Berlekamp-Massey circuit, traced on shots from the classical model and
compared with the rescaled algorithm round for round."""
import random

import numpy as np
import pytest

from vqcc.build import Builder
from vqcc.dqi_bm import batch_syndromes
from vqcc.dqi_bm_circuit import Layout, forward
from vqcc.dqi_model import GF
from vqcc.kmx import parse_lines, run


def reference(gf, s, rounds=70):
    """sigma, tau (72 coefficients), d and the stack after `rounds` rounds."""
    sigma, tau = [1] + [0] * 71, [1] + [0] * 71
    d, stack = 0, []
    for r in range(1, rounds + 1):
        tau = [0] + tau[:-1]
        dsig = max(i for i, c in enumerate(sigma) if c)
        disc = 0
        for i in range(min(dsig, r - 1) + 1):
            disc ^= gf.mul(sigma[i], int(s[r - 1 - i]))
        if disc == 0:
            d += 1
            continue
        alpha = gf.mul(disc, sigma[0])
        if d >= 0:
            ia = gf.inv(alpha)
            sigma, tau, d = [t ^ gf.mul(ia, x) for t, x in zip(tau, sigma)], sigma, -d
        else:
            sigma = [x ^ gf.mul(alpha, t) for x, t in zip(sigma, tau)]
            stack.append((disc, r))
            d += 1
    return sigma, tau, d, stack


COSTS = {"itoh-tsujii": (163_844, 291_902, 1_849), "tower": (153_904, 262_922, 1_816)}


@pytest.fixture(scope="module", params=sorted(COSTS))
def circuit(request):
    b = Builder()
    S = [b.alloc(12) for _ in range(70)]
    L = Layout.alloc(b, S, inverse=request.param)
    forward(b, L)
    return b, L, parse_lines(b.to_kmx().splitlines()), request.param


def _word(q, reg):
    return sum(q[x] << i for i, x in enumerate(reg))


def _shots(gf):
    rng = np.random.default_rng(11)
    shots = [batch_syndromes(gf, rng, w, 1)[0] for w in (0, 5, 30, 35)]
    # one with a retain round (about 1% of shots)
    for _ in range(2000):
        s = batch_syndromes(gf, rng, 25, 1)[0]
        if reference(gf, s)[3]:
            shots.append(s)
            break
    return shots


def test_forward_matches_the_rescaled_algorithm(circuit):
    gf = GF()
    b, L, ops, inverse = circuit
    shots = _shots(gf)
    assert len(shots) == 5
    for s in shots:
        x = 0
        for j, reg in enumerate(L.S):
            for i, qb in enumerate(reg):
                x |= ((int(s[j]) >> i) & 1) << qb
        q, phase, tof = run(ops, b.num_qubits, x, width=b.num_qubits, outcomes="random",
                            rng=random.Random(int(s[0])))
        sigma, tau, d, stack = reference(gf, s)
        assert [_word(q, reg) for reg in L.sigma] == sigma[:36]
        assert all(c == 0 for c in sigma[36:])
        folded = [0] * 36
        for j, c in enumerate(tau):
            folded[j % 36] ^= c
        assert [_word(q, reg) for reg in L.tau] == folded
        assert _word(q, L.d) == d % 256
        got_stack = [(_word(q, dd), _word(q, rr)) for dd, rr in L.stack]
        assert got_stack == (stack + [(0, 0), (0, 0)])[:2]
        # every temporary was measured out
        live = set(q_ for reg in L.S + L.sigma + L.tau for q_ in reg) | set(L.d)
        live |= {q_ for dd, rr in L.stack for q_ in dd + rr}
        assert not any(q[k] for k in range(b.num_qubits) if k not in live)
    assert tof == COSTS[inverse][0]        # the forward pass, every shot


@pytest.mark.parametrize("inverse", sorted(COSTS))
def test_forward_then_reverse_restores_everything(inverse):
    from vqcc.dqi_bm_circuit import reverse
    gf = GF()
    b = Builder()
    S = [b.alloc(12) for _ in range(70)]
    L = Layout.alloc(b, S, inverse=inverse)
    deferred = forward(b, L)
    t_forward = None
    reverse(b, L, deferred)
    b.x(L.sigma[0][0])
    b.x(L.tau[0][0])
    ops = parse_lines(b.to_kmx().splitlines())
    for s in _shots(gf):
        x = 0
        for j, reg in enumerate(S):
            for i, qb in enumerate(reg):
                x |= ((int(s[j]) >> i) & 1) << qb
        for outcomes in ("random", "zero", "one"):
            q, phase, tof = run(ops, b.num_qubits, x, width=b.num_qubits, outcomes=outcomes,
                                rng=random.Random(int(s[1]) + 7))
            assert [_word(q, reg) for reg in S] == [int(v) for v in s]
            assert not any(q[840:]), "an ancilla is left set"
            assert phase % 2 == 0
    assert tof == COSTS[inverse][1] and b.num_qubits == COSTS[inverse][2]


@pytest.mark.parametrize("first_nonzero", [4, 5])
def test_guarded_first_replace_and_uncompute(first_nonzero):
    """A delayed first discrepancy must write the top coefficient and undo it."""
    from vqcc.dqi_bm_circuit import reverse

    b = Builder()
    words = [b.alloc(12) for _ in range(first_nonzero)]
    layout = Layout.alloc(b, words, inverse="tower", early_degree=first_nonzero)
    deferred = forward(b, layout, rounds=first_nonzero)
    x = 1 << words[-1][0]
    q, _, _ = run(parse_lines(b.lines), b.num_qubits, x, width=b.num_qubits)
    assert [_word(q, reg) for reg in layout.sigma] == [
        int(j in (0, first_nonzero)) for j in range(36)
    ]

    reverse(b, layout, deferred, rounds=first_nonzero)
    b.x(layout.sigma[0][0])
    b.x(layout.tau[0][0])
    stats = {}
    q, phase, _ = run(parse_lines(b.lines), b.num_qubits, x, width=b.num_qubits,
                      outcomes="random", rng=random.Random(20261201), stats=stats)
    assert sum(bit << i for i, bit in enumerate(q)) == x
    assert phase % 2 == 0
    assert stats["bad_resets"] == 0


def test_guard_reads_only_the_previous_rounds_written_coefficients():
    from vqcc.dqi_bm_circuit import cutoff

    b = Builder()
    layout = Layout.alloc(b, [], early_degree=7)
    # Round eleven begins with degree seven. Round thirteen writes degree
    # eight for the first time, which the discrepancy can read in round fourteen.
    assert [layout.discrepancy_degree(r, 1) for r in (1, 7, 11, 13, 14)] == [0, 6, 7, 7, 8]
    assert cutoff(13, early_degree=7) == 8
    assert [cutoff(r) for r in (1, 4, 70)] == [2, 3, 35]
    for degree in (-1, 36):
        with pytest.raises(ValueError, match="early_degree"):
            cutoff(4, early_degree=degree)


def test_guarded_first_seven_rounds_on_all_binary_syndrome_prefixes():
    """Exercise zero, retain and replace paths through the omitted top products."""
    gf = GF()
    b = Builder()
    words = [b.alloc(12) for _ in range(7)]
    layout = Layout.alloc(b, words, inverse="tower", early_degree=7)
    forward(b, layout, rounds=7)
    ops = parse_lines(b.lines)
    for pattern in range(128):
        s = [(pattern >> i) & 1 for i in range(7)]
        x = sum(v << reg[0] for v, reg in zip(s, words))
        q, _, _ = run(ops, b.num_qubits, x, width=b.num_qubits)
        sigma, tau, d, _ = reference(gf, s, rounds=7)
        assert [_word(q, reg) for reg in layout.sigma] == sigma[:36]
        assert [_word(q, reg) for reg in layout.tau] == tau[:36]
        assert _word(q, layout.d) == d % 256


def test_seven_degree_guard_recovers_all_35_locator_roots_on_each_delayed_input():
    from tools.check_dqi_early_degree import cases
    from vqcc import gf_circuits, gf_tower
    from vqcc.dqi_model import syndromes

    gf = GF()
    b = Builder()
    words = [b.alloc(12) for _ in range(70)]
    layout = Layout.alloc(b, words, inverse="tower", early_degree=7)
    with gf_circuits.formula("crt42"), gf_tower.inverse66():
        forward(b, layout)
    ops = parse_lines(b.lines)
    errors_by_case = {name: errors for name, errors, _ in cases(gf)}
    for name in ("relay_one_bit", "delayed_5", "delayed_7"):
        errors = errors_by_case[name]
        s = syndromes(gf, errors)
        x = sum(int(v) << reg[0] for reg, v in zip(words, s))
        q, _, _ = run(ops, b.num_qubits, x, width=b.num_qubits)
        locator = [_word(q, reg) for reg in layout.sigma]
        # Independent of BM: sigma/sigma[0] must be the product of (1 + X_j*z).
        expected = [1]
        for pos in errors:
            xj = int(gf.antilog[pos])
            expected = [a ^ gf.mul(xj, c) for a, c in zip(expected + [0], [0] + expected)]
        assert locator[0] != 0
        assert locator == [gf.mul(locator[0], c) for c in expected]
