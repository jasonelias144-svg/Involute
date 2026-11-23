"""Design A1 for `dqi`: design A0 (`vqcc.dqi_a0`) with each position's
inverse taken through the tower GF(8) < GF(64) < GF(2^12)
(`vqcc.gf_tower`, `vqcc.dqi_scan.position_tower`): 92 Toffolis a position
instead of 243. Written by Claude for Involute.

    python3 -m vqcc.dqi_a1 OUT.kmx
    python3 -m vqcc.dqi_a1 --sha256
"""
from __future__ import annotations

import sys

from vqcc.build import Builder
from vqcc.dqi_a0 import build as _build


def build(positions=None) -> Builder:
    return _build(positions, method="tower")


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
