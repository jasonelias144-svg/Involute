"""Replay the November relay and independently constructed DQI cutoff cases.

From the repo root run python -m tools.check_dqi_early_degree DEGREE.
Add --full-build for the full 4,095-position emission and its resource counts.
Use --full-trace [zero|one|random] to trace the one-bit relay mask at every position.
The normal run traces the actual circuit over the union of nonzero masks.
"""
import argparse
import json
import random
from itertools import islice
from pathlib import Path

import numpy as np

from vqcc.dqi_a1 import build
from vqcc.dqi_bm import bm_rounds
from vqcc.dqi_bm_circuit import cutoff
from vqcc.dqi_model import GF, decode, phase, sample_shot, syndromes
from vqcc.kmx import parse_lines, run

EVIDENCE = Path(__file__).resolve().parents[1] / "evidence"


def delayed_errors(gf, first_nonzero):
    """Create 35 consecutive errors. S_k equals P(alpha**k) for P(z)=sum e_j z**j."""
    rng = np.random.default_rng(20261201 + first_nonzero)
    # Add 2d-2 distinct zeros to a random polynomial of complementary degree.
    coeffs = rng.integers(1, gf.order + 1, size=35 - (2 * first_nonzero - 2)).tolist()
    for k in range(1, 2 * first_nonzero):
        if k != first_nonzero:
            root = int(gf.antilog[k])
            coeffs = [a ^ gf.mul(root, b) for a, b in zip([0] + coeffs, coeffs + [0])]
    assert len(coeffs) == 35 and all(coeffs)
    errors = dict(enumerate(coeffs))
    s = syndromes(gf, errors)
    assert list(np.flatnonzero(s[:2 * first_nonzero - 1]) + 1) == [first_nonzero]
    return errors


def cases(gf):
    fixture = json.loads((EVIDENCE / "audits/dqi-early-degree/relay-fixture.json").read_text())
    relay = {int(p): v for p, v in fixture["errors"].items()}
    assert list(syndromes(gf, relay)[:8]) == fixture["expected_syndrome_prefix"]
    yield "relay_one_bit", relay, {24: 2}
    rng = np.random.default_rng(20261201)
    # Include the four spurious word-model roots and the genuine locations.
    positions = sorted(set(relay) | {62, 1521, 2369, 3257})
    yield "relay_mixed_mask", relay, {p: int(rng.integers(1, 4096)) for p in positions}
    for order in (3, 5, 7):
        # The sum of the k-th powers of this subgroup first becomes 1 at k=order.
        errors = {j * (gf.order // order): 1 for j in range(order)}
        yield f"subgroup_{order}", errors, {0: 1}
    for degree in (5, 7):
        errors = delayed_errors(gf, degree)
        yield f"delayed_{degree}", errors, {0: errors[0] & -errors[0]}
    yield "zero", {}, {0: 1}
    shot = sample_shot(gf, np.random.default_rng(29), weight=31)
    yield "ordinary_31", shot.errors, {p: int(shot.masks[p]) for p in shot.errors}
    shot = json.loads((EVIDENCE / "runs/dqi-failure-1.json").read_text())["shot"]
    errors = dict(zip(shot["positions"], shot["values"]))
    yield "three_retains", errors, {min(errors): 4095}


def full_build(degree):
    b = build(method="tower66", early_degree=degree)
    return dict(early_degree=degree, qubits=b.num_qubits, bits=b.num_bits,
                instructions=len(b.lines), kmx_sha256=b.kmx_sha256(),
                toffoli_equivalents=sum(s.startswith(("CCX", "CCZ", "CSWAP")) for s in b.lines))


def readout(b, ops, s, sparse_masks, mode):
    bits = {}
    for p, mask in sparse_masks.items():
        for i, bit in enumerate(b.bit_registers[p][1]):
            bits[bit] = (mask >> i) & 1
    x = sum(((int(word) >> i) & 1) << q for (_, reg), word in zip(b.registers, s)
            for i, q in enumerate(reg))
    stats = {}
    q, sign, _ = run(ops, b.num_qubits, x, width=b.num_qubits, outcomes=mode,
                     bits_in=bits, rng=random.Random(20261201), stats=stats)
    syndrome_wires = {i for _, reg in b.registers for i in reg}
    dirty = {i for i, bit in enumerate(q) if bit != ((x >> i) & 1)}
    return dict(mode=mode, phase=int(sign % 2), wrong_syndrome_bits=len(dirty & syndrome_wires),
                dirty_ancillas=len(dirty - syndrome_wires), bad_resets=stats["bad_resets"])


def streamed_ops(lines):
    # Small chunks avoid retaining parsed gates or repeatedly collecting the full tape.
    source = iter(lines)
    while chunk := list(islice(source, 128)):
        yield from parse_lines(chunk)


def trace(degree, full_mode=None):
    full_scan = full_mode is not None
    gf = GF()
    panel = list(cases(gf))
    if full_scan:
        panel = panel[:1]  # the one-bit witness
    positions = sorted({p for _, _, masks in panel for p in masks})
    b = build(None if full_scan else positions, method="tower66", early_degree=degree)
    if full_scan:
        ops = streamed_ops(b.lines)
    else:
        ops = parse_lines(b.lines)
        b.lines.clear()
    results = []
    for name, errors, sparse_masks in panel:
        s = syndromes(gf, errors)
        assert decode(gf, s) == errors
        rounds = bm_rounds(gf, s)
        masks = np.zeros(gf.order, dtype=np.int64)
        for p, mask in sparse_masks.items():
            masks[p] = mask
        expected = int(phase(errors, masks))
        modes = (full_mode,) if full_scan else ("zero", "one", "random")
        observations = [readout(b, ops, s, sparse_masks, mode) for mode in modes]
        results.append(dict(case=name, expected_phase=expected,
                            retain_rounds=[r for r, case in enumerate(rounds.case, 1)
                                           if case == "retain"],
                            rounds_over_cutoff=[r for r, need in enumerate(rounds.need, 1)
                                                if need > cutoff(r, early_degree=degree)],
                            readout=observations))
    return dict(early_degree=degree, scan_positions="all_4095" if full_scan else positions, cases=results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("degree", type=int, choices=range(36), metavar="0..35")
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--full-build", action="store_true")
    action.add_argument("--full-trace", nargs="?", const="zero", choices=("zero", "one", "random"))
    args = parser.parse_args()
    result = full_build(args.degree) if args.full_build else trace(args.degree, full_mode=args.full_trace)
    print(json.dumps(result, indent=2))
