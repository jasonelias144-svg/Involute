"""Check the fixed-control circuit against its exact parent on the whole input domain."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from tools.check_terminal_borrow import count_unconditional_cost
from vqcc import bitsim, invsqrt_carry, invsqrt_fixed_controls, kmx

PARENT = "bb8b88af79b64de4dce5f4b48aa6752969881f2077c876ecc568c7dc0b0e2922"
SEED = 20261129


def measurement_path(ops):
    # Every classical outcome, condition, and phase must keep its original order.
    return [op for op in ops if op.name not in {"CCX", "CX", "X"}]


def constant_one_uses(ops):
    assert ops[0].name == ops[-1].name == "X" and ops[0].args == ops[-1].args
    wire, = ops[0].args
    uses = 0
    for op in ops[1:-1]:
        if op.name in {"X", "CX", "CCX"}:
            assert wire != op.args[-1]
        elif op.name in {"SWAP", "CSWAP"}:
            assert wire not in op.args[-2:]
        elif op.name in {"HMR", "R"}:
            assert wire != op.args[0]
        if op.name == "CCX" and wire in op.args[:2]:
            uses += 1
    return uses


def check(output):
    circuit = invsqrt_carry.build()
    assert circuit.kmx_sha256() == PARENT
    before = kmx.parse_lines(circuit.lines)
    uses = constant_one_uses(before)
    old_counts = count_unconditional_cost(before)
    tally = invsqrt_fixed_controls.fold_controls(circuit)
    after = kmx.parse_lines(circuit.lines)
    assert measurement_path(before) == measurement_path(after)
    new_counts = count_unconditional_cost(after)
    assert uses == 118 and sum(tally.values()) >= uses
    assert new_counts == {**old_counts, "toffolis": old_counts["toffolis"] - sum(tally.values())}
    assert circuit.registers == [("x", list(range(22)))] and circuit.num_qubits == 115
    report = {
        "source_sha256": PARENT, "candidate_sha256": circuit.kmx_sha256(),
        "candidate_bytes": len(circuit.to_kmx().encode("ascii")),
        "inputs_per_mode": bitsim.INVSQRT_MAX_X, "seed": SEED,
        "rewritten_ccx": dict(tally), "ccx_controlled_by_dedicated_one": uses,
        "same_measurement_condition_and_phase_instructions": True, "modes": {},
    }
    for mode in ("zero", "one", "random"):
        old_errors, old_tol, old_clean = bitsim.invsqrt_errors(before, circuit.num_qubits, outcomes=mode, seed=SEED)
        errors, tol, clean = bitsim.invsqrt_errors(after, circuit.num_qubits, outcomes=mode, seed=SEED)
        mismatches = int(np.count_nonzero(old_errors != errors))
        assert old_clean and clean and not mismatches and np.array_equal(old_tol, tol)
        summary = bitsim.summarize(errors, tol, new_counts["rotations"])
        assert summary["failing_inputs"] == 0
        report["modes"][mode] = {
            "input_restored_and_scratch_clear": bool(clean), "phase_mismatches": mismatches,
            "error_vector_sha256_le_i64": hashlib.sha256(errors.astype("<i8", copy=False).tobytes()).hexdigest(),
            **summary,
        }
        print(mode, "passed", flush=True)
    report["parent_local"] = bitsim.invsqrt_cost({"qubits": circuit.num_qubits, **old_counts}, summary)
    report["candidate_local"] = bitsim.invsqrt_cost({"qubits": circuit.num_qubits, **new_counts}, summary)
    output.write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("output", type=Path)
    check(cli.parse_args().output)
