"""Design A0's whole circuit, traced on a shot: the verifier's registers, the
phase, S restored and every other qubit at 0. The scan is limited to the
error positions and a few others, so that the trace stays short (the full
scan is the same code over every position; tests/test_dqi_scan.py traces it
on its own)."""
import random

import numpy as np
import pytest

from vqcc.dqi_a0 import build
from vqcc.dqi_model import GF, sample_shot
from vqcc.kmx import parse_lines, run


@pytest.mark.parametrize("method,locator,stages,per_position,qubits",
                         [("itoh-tsujii", 353_238, 166_760, 243, 1_849),
                          ("tower", 322_578, 166_476, 92, 1_828),
                          ("tower3", 322_578, 166_476, 89, 1_828),
                          ("tower15", 322_578, 166_476, 80, 1_828),
                          ("tower42", 311_130, 158_916, 80, 1_828),
                          ("tower66", 308_610, 158_892, 80, 1_828)])
def test_whole_circuit_on_a_shot(method, locator, stages, per_position, qubits):
    gf = GF()
    rng = np.random.default_rng(23 if method == "itoh-tsujii" else 29)
    shot = sample_shot(gf, rng, weight=31)
    positions = sorted(set(shot.errors) | {0, 1, 2, 4094})
    if method in ("tower42", "tower66"):
        from vqcc.dqi_a1 import build as build_a1
        b = build_a1(positions, method)
    else:
        b = build(positions, method)
    assert [n for n, _ in b.registers] == [f"S{i}" for i in range(70)]
    assert [n for n, _ in b.bit_registers] == [f"E{j}" for j in range(4095)]
    assert all(len(bits) == 12 for _, bits in b.bit_registers)
    S = [qs for _, qs in b.registers]
    x = 0
    for reg, v in zip(S, shot.syndromes):
        for i, qb in enumerate(reg):
            x |= ((int(v) >> i) & 1) << qb
    bits = {bit: (int(shot.masks[j]) >> t) & 1 for j, (_, reg) in enumerate(b.bit_registers)
            for t, bit in enumerate(reg)}
    ops = parse_lines(b.lines)
    q, phase, tof = run(ops, b.num_qubits, x, width=b.num_qubits, outcomes="random",
                        rng=random.Random(5), bits_in=bits)
    assert phase % 2 == int(shot.phase)
    assert [sum(q[qb] << i for i, qb in enumerate(reg)) for reg in S] == [int(v) for v in shot.syndromes]
    syndrome_qubits = {qb for reg in S for qb in reg}
    assert not any(v for k, v in enumerate(q) if k not in syndrome_qubits)
    assert tof == locator + stages + per_position * len(positions)
    assert b.num_qubits == qubits
