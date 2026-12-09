"""Check both directions of the workspace loan for all relevant root bit patterns."""

import json
from pathlib import Path
import argparse

import numpy as np

from tools.check_invsqrt_phase_paths import input_patterns, phase_path
from vqcc import invsqrt_root_workspace, kmx
from vqcc.build import Builder


def check_gate(borrow, width):
    builder = Builder()
    root = builder.alloc(25)
    rem = builder.alloc(width)
    assert borrow(builder, rem, root, width=width) == rem
    ops = kmx.parse_lines(builder.lines)
    # No high root bit omitted from the table may enter the circuit.
    high = set(root[width - 1:])
    for op in ops:
        quantum = op.args[:1] if op.name == "HMR" else op.args
        assert not high.intersection(quantum)

    lanes = 1 << (width - 1)
    lane_mask = (1 << lanes) - 1
    inputs = input_patterns(width - 1)
    q = np.arange(lanes, dtype=np.int64)
    values = -((q | 1) ** 2) % (1 << width)
    residue = [int.from_bytes(np.packbits((values >> i) & 1, bitorder="little").tobytes(), "little")
               for i in range(width)]
    initial_root = inputs + [0] * (len(root) - len(inputs))
    fixups = 0
    for start, finish in (([0] * width, residue), (residue, [0] * width)):
        wires = initial_root + start + [0] * (builder.num_qubits - 25 - width)
        events = iter(phase_path(ops, wires, lane_mask))
        fixups = 0
        for measurement, measured in events:
            push, _ = next(events)
            correction, predicate = next(events)
            pop, _ = next(events)
            assert (measurement.name, push.name, correction.name, pop.name) == (
                "HMR", "PUSH_CONDITION", "CZ", "POP_CONDITION")
            assert push.cond == measurement.args[1] and measured == predicate
            fixups += 1
        assert wires == initial_root + finish + [0] * (builder.num_qubits - 25 - width)
    return {"width": width, "root_assignments_per_direction": lanes, "directions": 2,
            "measurement_corrections_checked_per_assignment": fixups,
            "preserves_root_and_clears_scratch": True, "all_outcome_phase_corrections_cancel": True}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    destination = parser.parse_args().output
    result = {"lookup": check_gate(invsqrt_root_workspace.xor_residue, 8),
              "square": check_gate(invsqrt_root_workspace.reflect_residue, 17)}
    destination.write_text(json.dumps(result, indent=2) + "\n")
