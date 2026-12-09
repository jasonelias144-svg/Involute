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


def build(positions=None, method: str = "tower", *, early_degree: int = 0) -> Builder:
    """method="tower3": the scan's GF(8) inverse in three products
    (`vqcc.gf_tower.inv_l`), 89 Toffolis a position instead of 92;
    "tower15": also its K-products in fifteen products (`gf_tower.k15`), 80;
    "tower42": tower15 with every GF(2^12) product in 42 products
    (`gf_circuits.crt42_formula`) instead of 44; "tower66": tower42 with
    each tower inverse in 66 Toffolis instead of 78 (`gf_tower.inverse66`). early_degree selects the
    locator coefficient schedule (`dqi_bm_circuit.cutoff`)."""
    assert method in ("tower", "tower3", "tower15", "tower42", "tower66")
    if method in ("tower42", "tower66"):
        from vqcc import gf_circuits, gf_tower
        with gf_circuits.formula("crt42"):
            if method == "tower66":
                with gf_tower.inverse66():
                    return _build(positions, method="tower42", early_degree=early_degree)
            return _build(positions, method=method, early_degree=early_degree)
    return _build(positions, method=method, early_degree=early_degree)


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
