"""Design A0 for `dqi`, the whole circuit in the verifier's layout. Written
by Claude for Involute.

The registers are exactly S0..S69 (12 qubits each) and E0..E4094 (12
classical bits each), as the verifier requires. The stages:
1. the locator by Berlekamp-Massey (`dqi_bm_circuit.forward`);
2. sigma normalised, and the evaluator written over S0..S34
   (`dqi_stages`);
3. the scan over all 4095 positions (`dqi_scan`);
4. stage 2 undone, then the locator undone (`reverse`);
5. sigma_0 and tau_0, which start at 1, cleared.

The design and its costs are in docs/analysis/dqi-design-a.md.

    python3 -m vqcc.dqi_a0 OUT.kmx
    python3 -m vqcc.dqi_a0 --sha256

writes the circuit (or only computes its SHA-256) and prints its size.
"""
from __future__ import annotations

import sys

from vqcc.build import Builder
from vqcc.dqi_bm_circuit import Layout, forward, reverse
from vqcc.dqi_scan import POSITIONS, scan
from vqcc.dqi_stages import normalise, omega, unnormalise, unomega

N_SYNDROMES = 70
W = 12


def build(positions=None, method: str = "itoh-tsujii", *, early_degree: int = 0) -> Builder:
    """The whole circuit. `positions` limits the scan (for tests); the
    registers are the verifier's either way. method="tower" is design A1
    (`vqcc.dqi_a1`); "tower3" is A1 with the three-product GF(8) inverse in
    the scan; "tower15" adds fifteen-product K-products there; "tower42" (`vqcc.dqi_a1`)
    is tower15 with the 42-product GF(2^12) multiplier. An optional early_degree
    widens the first locator rounds (see dqi_bm_circuit.cutoff)."""
    b = Builder()
    S = [b.alloc(W) for _ in range(N_SYNDROMES)]
    for i, reg in enumerate(S):
        b.register(f"S{i}", reg)
    masks = {j: b.classical_register(f"E{j}", W) for j in range(POSITIONS)}
    L = Layout.alloc(b, S, inverse="tower" if method in ("tower", "tower3", "tower15", "tower42") else "itoh-tsujii",
                     early_degree=early_degree)
    deferred = forward(b, L)
    s_regs = normalise(b, L.sigma, L.open_inverse)
    omega(b, s_regs, S[:35])          # only the words the scan reads (595 products)
    scan(b, s_regs[1:], S[:35], masks, positions, method=method)
    unomega(b, s_regs, S[:35])
    L.sigma = unnormalise(b, s_regs, L.open_inverse)
    reverse(b, L, deferred)
    b.x(L.sigma[0][0])
    b.x(L.tau[0][0])
    return b


def main(path: str) -> None:
    b = build()
    if path == "--sha256":
        print("sha256", b.kmx_sha256())
    else:
        b.write_kmx(path)
    tof = sum(1 for line in b.lines if line.startswith(("CCX", "CCZ", "CSWAP")))
    print(f"{b.num_qubits} qubits, {b.num_bits} bits, {len(b.lines)} instructions, {tof} Toffolis")


if __name__ == "__main__":
    main(sys.argv[1])
