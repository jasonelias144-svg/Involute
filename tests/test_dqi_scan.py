"""Design A0's scan, traced: on random shots, the phase over the scanned
positions is the parity of M_j AND e_j at the error positions among them,
every word ends as it began, and the workspace ends at 0."""
import random

import numpy as np
import pytest

from vqcc.build import Builder
from vqcc.dqi_model import GF, berlekamp_massey, sample_shot
from vqcc.dqi_scan import POSITIONS, advance, scan, times_xinv
from vqcc.kmx import parse_lines, run


def _word(q, reg):
    return sum(q[x] << i for i, x in enumerate(reg))


def _evaluator(gf, loc, syn):
    """omega_0..omega_34 of sigma S mod z^70 (sigma normalised, degree <= 35)."""
    om = [0] * 35
    for i in range(35):
        for j in range(min(i, len(loc) - 1) + 1):
            om[i] ^= gf.mul(loc[j], int(syn[i - j]))
    return om


def _build(positions, method="itoh-tsujii"):
    b = Builder()
    s = [b.alloc(12) for _ in range(35)]
    om = [b.alloc(12) for _ in range(35)]
    masks = {j: b.classical_register(f"E{j}", 12) for j in positions}
    scan(b, s, om, masks, positions=positions, method=method)
    return b, s, om, masks


def test_times_xinv_and_advance_multiply():
    gf = GF()
    rng = random.Random(1)
    for n in (1, 2, 5, 17, 35, 4094, 4095, 9000):
        b = Builder()
        reg = b.alloc(12)
        out = list(reg)
        if n <= 2:
            for _ in range(n):
                out = times_xinv(b, out)
        else:
            out = advance(b, out, n)
        ops = parse_lines(b.lines)
        for _ in range(20):
            v = rng.randrange(4096)
            q, phase, tof = run(ops, 12, v, width=12)
            want = gf.mul(v, int(gf.antilog[(-n) % gf.order]))
            assert _word(q, out) == want and phase == 0 and tof == 0


COSTS = {"itoh-tsujii": (243, 83), "tower": (92, 66), "tower3": (89, 66), "tower15": (80, 66)}   # Toffolis a position, workspace


@pytest.mark.parametrize("method", sorted(COSTS))
def test_scan_phase_on_random_shots(method):
    gf = GF()
    rng = np.random.default_rng(11)
    for weight in (0, 1, 7, 30, 35):
        shot = sample_shot(gf, rng, weight=weight)
        errs = sorted(shot.errors)
        # the error positions, some neighbours (one-step moves), some others, both ends
        extra = {0, POSITIONS - 1} | {int(x) for x in rng.choice(POSITIONS, 6, replace=False)}
        extra |= {(p + 1) % POSITIONS for p in errs[:3]}
        positions = sorted(set(errs) | extra)
        b, s, om, masks = _build(positions, method)
        loc = berlekamp_massey(gf, shot.syndromes)
        assert len(loc) == weight + 1
        sv = (loc[1:] + [0] * 35)[:35]
        ov = _evaluator(gf, loc, shot.syndromes)
        x = 0
        for reg, v in list(zip(s, sv)) + list(zip(om, ov)):
            for i, qb in enumerate(reg):
                x |= ((v >> i) & 1) << qb
        bits = {bit: (int(shot.masks[j]) >> t) & 1 for j in positions for t, bit in enumerate(masks[j])}
        want = sum(int(shot.masks[j] & e).bit_count() for j, e in shot.errors.items()) % 2
        ops = parse_lines(b.to_kmx().splitlines())
        for outcomes in ("random", "zero", "one"):
            q, phase, tof = run(ops, b.num_qubits, x, width=b.num_qubits, outcomes=outcomes,
                                rng=random.Random(weight), bits_in=bits)
            assert phase % 2 == want, (weight, outcomes)
            assert [_word(q, reg) for reg in s] == sv
            assert [_word(q, reg) for reg in om] == ov
            assert not any(q[840:])
            assert tof == COSTS[method][0] * len(positions)
        assert b.num_qubits == 840 + COSTS[method][1]


def test_scan_registers_and_bits():
    b, s, om, masks = _build([0, 1, 2])
    text = b.to_kmx()
    assert 'REGISTER r0 "E0"' in text and "APPEND_TO_REGISTER b0 r0" in text
    # measurement bits are recycled: three positions use no more than one
    one, _, _, _ = _build([0])
    assert b.num_bits - 3 * 12 == one.num_bits - 12
