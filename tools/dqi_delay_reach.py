"""How far an early-degree guard reaches (written by Claude, for the review of Involute #97).

    python -m tools.dqi_delay_reach            # classical: every delay d = 1..18
    python -m tools.dqi_delay_reach --trace 8  # trace one delay-8 word through the circuit

A valid 35-error word can delay its first nonzero discrepancy: if the error
values are the coefficients of P(z) = sum_j e_j z^j, with positions 0..34,
then S_k = P(alpha^k), and giving P the roots alpha^k for k = 1..2d-1,
k != d, leaves S_1..S_(2d-1) zero except S_d. That takes 2d - 2 roots of a
polynomial of degree 34, so d <= 18. The classical part reports, for each d,
the rounds in which the oracle's need exceeds the cutoff at each guard
degree g, and the least g with none. The trace part runs the actual circuit
(`tools.check_dqi_early_degree`'s build and readout) on one word at g = 7
and at g = d.
"""
import argparse

import numpy as np

from vqcc.dqi_bm import bm_rounds
from vqcc.dqi_bm_circuit import cutoff
from vqcc.dqi_model import GF, decode, phase, syndromes

GUARDS = (0, 4, 7, 10, 18)


def delayed_word(gf, d, seed, weight=35):
    """A word of `weight` errors at positions 0..weight-1 whose first nonzero
    syndrome among S_1..S_(2d-1) is S_d, or None if this seed gives a zero value."""
    rng = np.random.default_rng(seed)
    roots = 2 * d - 2
    if roots > weight - 1:
        return None
    coeffs = [int(x) for x in rng.integers(1, gf.order + 1, size=weight - roots)]
    for k in range(1, 2 * d):
        if k != d:
            root = int(gf.antilog[k])
            coeffs = [a ^ gf.mul(root, b) for a, b in zip([0] + coeffs, coeffs + [0])]
    return dict(enumerate(coeffs)) if all(coeffs) else None


def words(gf, d, count=1):
    found = []
    for seed in range(7000 + 100 * d, 7200 + 100 * d):
        e = delayed_word(gf, d, seed)
        if e is not None and decode(gf, syndromes(gf, e)) == e:
            found.append(e)
            if len(found) == count:
                break
    return found


def reach(gf):
    rows = []
    for d in range(1, 19):
        for e in words(gf, d, count=2):
            s = syndromes(gf, e)
            assert [k + 1 for k in np.flatnonzero(s[:2 * d - 1])] == [d]
            need = bm_rounds(gf, s).need
            over = {g: [r for r, n in enumerate(need, 1) if n > cutoff(r, early_degree=g)] for g in GUARDS}
            least = next(g for g in range(36) if all(n <= cutoff(r, early_degree=g) for r, n in enumerate(need, 1)))
            rows.append(dict(delay=d, least_guard=least, rounds_over={g: v[:6] for g, v in over.items()}))
    return rows


def trace(gf, d):
    from tools.check_dqi_early_degree import build, readout
    from vqcc.kmx import parse_lines

    e = words(gf, d)[0]
    s = syndromes(gf, e)
    sparse = {0: e[0] & -e[0]}
    masks = np.zeros(gf.order, dtype=np.int64)
    masks[0] = sparse[0]
    expected = int(phase(e, masks))
    out = []
    for g in sorted({7, d}):
        b = build([0], method="tower66", early_degree=g)
        ops = parse_lines(b.lines)
        b.lines.clear()
        out.append(dict(early_degree=g, expected_phase=expected,
                        readout=[readout(b, ops, s, sparse, m) for m in ("zero", "one", "random")]))
    return out


if __name__ == "__main__":
    import json

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--trace", type=int, metavar="D", help="trace one delay-D word at g = 7 and g = D")
    args = parser.parse_args()
    gf = GF()
    print(json.dumps(trace(gf, args.trace) if args.trace else reach(gf), indent=1))
