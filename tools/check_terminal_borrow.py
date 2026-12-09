"""Exhaust the terminal comparator and compare the two own-track KMX generators."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from vqcc import bitsim, invsqrt_carry, invsqrt_comparator, kmx
from vqcc.build import Builder

SEED = 1975


class FixedMeasurements(bitsim.State):
    """Replay a specific sequence of measurement bits in every lane."""

    def __init__(self, ops, qubits, xs, pattern):
        super().__init__(ops, qubits, xs, width=8)
        self.pattern = pattern
        self.consumed = 0

    def _outcome_plane(self):
        bit = (self.pattern >> self.consumed) & 1
        self.consumed += 1
        return np.full(self.w, bitsim.MASK64 if bit else 0, dtype=np.uint64)


def gadget_check():
    builder = Builder()
    raw, threshold, sign = builder.alloc(4), builder.alloc(3), builder.alloc(1)[0]
    invsqrt_carry.terminal_phase(builder, raw, threshold, sign)
    ops = kmx.parse_lines(builder.lines)
    assert sum(op.name == "CCX" for op in ops) == 4
    xs = np.arange(256, dtype=np.uint64)
    signs = xs >> 7
    mags = (xs & 15) ^ (signs * 15)
    thresholds = (xs >> 4) & 7
    needs_phase = (mags > thresholds) == signs
    phase_units = (-(1 << (63 - invsqrt_comparator.STEPS))) & bitsim.MASK64
    expected = needs_phase.astype(np.uint64) * np.uint64(phase_units)
    for pattern in range(16):
        st = FixedMeasurements(ops, builder.num_qubits, xs, pattern).run()
        assert st.consumed == 4 and np.array_equal(st.phase_units(), expected)
        assert np.array_equal(st.register(0, 8), xs)
        assert not st.q[8:].any() and not st.bad_reset.any()

    # The check should spot the sign error if any one live-control fix-up is lost.
    witnesses = []
    for i, op in enumerate(ops):
        if op.name == "CZ":
            mutant = ops[:i] + ops[i + 1:]
            st = FixedMeasurements(mutant, builder.num_qubits, xs, 15).run()
            witnesses.append(int(np.count_nonzero(st.phase_units() != expected)))
    assert len(witnesses) == 4 and min(witnesses) > 0
    return {"inputs": 256, "outcome_patterns": 16, "cases": 4096,
            "fixup_deletion_witness_counts": witnesses}


def count_unconditional_cost(ops):
    counts = {"toffolis": 0, "t_gates": 0, "rotations": 0}
    depth = 0
    cost_kinds = {"t": "t_gates", "rotation": "rotations"}
    for op in ops:
        if op.name == "PUSH_CONDITION":
            depth += 1
        elif op.name == "POP_CONDITION":
            depth -= 1
            assert depth >= 0
        else:
            kind = None
            if op.name in kmx.TOFFOLI_LIKE:
                kind = "toffolis"
            elif op.name == "Z_POW":
                kind = cost_kinds.get(kmx.z_pow_class(op.angle))
            if kind:
                assert depth == 0 and op.cond is None
                counts[kind] += 1
    assert depth == 0
    return counts


def check(output):
    receipt = {"gadget": gadget_check(), "inputs_per_mode": bitsim.INVSQRT_MAX_X}
    base = invsqrt_comparator.build()
    base_bytes = base.to_kmx().encode("ascii")
    receipt["reference_sha256"] = hashlib.sha256(base_bytes).hexdigest()
    assert receipt["reference_sha256"] == invsqrt_comparator.SHA256
    base_ops = kmx.parse_lines(base_bytes.decode().splitlines())
    base_errors, tolerance, clean = bitsim.invsqrt_errors(base_ops, base.num_qubits)
    assert clean
    reference_counts = count_unconditional_cost(base_ops)
    receipt["reference_local"] = bitsim.invsqrt_cost(
        {"qubits": base.num_qubits, **reference_counts},
        bitsim.summarize(base_errors, tolerance, reference_counts["rotations"]))

    candidate = invsqrt_carry.build()
    encoded = candidate.to_kmx().encode("ascii")
    assert candidate.registers == base.registers == [("x", list(range(22)))]
    ops = kmx.parse_lines(encoded.decode().splitlines())
    counts = count_unconditional_cost(ops)
    assert counts == {**reference_counts, "toffolis": reference_counts["toffolis"] - 4}
    assert candidate.num_qubits <= base.num_qubits
    receipt.update(sha256=hashlib.sha256(encoded).hexdigest(), bytes=len(encoded), modes={})
    for mode in ("zero", "one", "random"):
        errors, tol, clean = bitsim.invsqrt_errors(ops, candidate.num_qubits, outcomes=mode, seed=SEED)
        mismatches = int(np.count_nonzero(errors != base_errors))
        assert clean and mismatches == 0 and np.array_equal(tol, tolerance)
        precision = bitsim.summarize(errors, tol, counts["rotations"])
        assert precision["failing_inputs"] == 0
        receipt["modes"][mode] = {"clean": bool(clean), "phase_mismatches": mismatches, **precision}
        print(mode, "passed", flush=True)
    receipt["candidate_local"] = bitsim.invsqrt_cost({"qubits": candidate.num_qubits, **counts}, precision)
    output.write_text(json.dumps(receipt, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    check(parser.parse_args().output)
