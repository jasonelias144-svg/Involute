"""Price a full width sweep, then check the cheapest circuit against PR 94."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from tools.check_terminal_borrow import count_unconditional_cost
from vqcc import bitsim, invsqrt_fixed_controls, invsqrt_root_workspace, kmx

PARENT = "dbe24048eb2ff5720d24651cbf3c76a13e3a7870e4080fcade98dc895619bba1"
SEED = 1756


def check(output, method):
    baseline = invsqrt_fixed_controls.build()
    assert baseline.kmx_sha256() == PARENT
    ops = kmx.parse_lines(baseline.lines)
    base_errors, tol, base_clean = bitsim.invsqrt_errors(ops, baseline.num_qubits)
    assert base_clean
    summary = bitsim.summarize(base_errors, tol, 33)
    sweep = []
    for width in (range(15) if method == "lookup" else range(1, 27)):
        circuit = invsqrt_root_workspace.build(width, method)
        digest = circuit.kmx_sha256()
        if width == 0:
            assert digest == PARENT
        gate_counts = count_unconditional_cost(kmx.parse_lines(circuit.lines))
        assert gate_counts["rotations"] == 33 and gate_counts["t_gates"] == 1
        price = bitsim.invsqrt_cost({"qubits": circuit.num_qubits, **gate_counts}, summary)
        sweep.append({"width": width, "sha256": digest, **price})
    winner = min(sweep, key=lambda row: row["score"])
    print("sweep", [(r["width"], r["qubits"], r["toffolis"]) for r in sweep], flush=True)
    circuit = invsqrt_root_workspace.build(winner["width"], method)
    candidate_ops = kmx.parse_lines(circuit.lines)
    assert circuit.kmx_sha256() == winner["sha256"]
    assert circuit.registers == baseline.registers
    modes = {}
    for mode in ("zero", "one", "random"):
        errors, tolerance, clean = bitsim.invsqrt_errors(candidate_ops, circuit.num_qubits,
                                                         outcomes=mode, seed=SEED)
        diff = int(np.count_nonzero(errors != base_errors))
        precision = bitsim.summarize(errors, tolerance, winner["rotations"])
        assert np.array_equal(tol, tolerance)
        modes[mode] = {"clean": bool(clean), "phase_mismatches": diff, **precision}
        assert clean and diff == 0 and precision["failing_inputs"] == 0
        print(mode, "passed", flush=True)
    receipt = {"method": method, "parent": PARENT, "sweep_using_parent_precision": sweep, "verified_width": winner["width"],
               "inputs_per_mode": bitsim.INVSQRT_MAX_X, "modes": modes,
               "candidate_bytes": len(circuit.to_kmx().encode("ascii")), "seed": SEED,
               "phase_error_vector_sha256_le_i64": hashlib.sha256(base_errors.astype("<i8").tobytes()).hexdigest()}
    output.write_text(json.dumps(receipt, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--method", choices=("lookup", "square"), default="lookup")
    args = parser.parse_args()
    check(args.output, args.method)
