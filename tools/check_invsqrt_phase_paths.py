"""Compare measurement and phase predicates as exact truth tables for all 22-bit inputs."""

import argparse
import json
from pathlib import Path

from vqcc import invsqrt_carry, invsqrt_fixed_controls, kmx


def input_patterns(width):
    """Pack all 2**width inputs. Bit x of each Python int describes input x."""
    lanes = 1 << width
    patterns = []
    for bit in range(width):
        run = 1 << bit
        pattern = ((1 << run) - 1) << run
        filled = 2 * run
        while filled < lanes:
            pattern |= pattern << filled
            filled *= 2
        patterns.append(pattern)
    return patterns


def phase_path(ops, wires, mask):
    """Yield the exact basis support of each measurement and diagonal gate."""
    depth = 0
    for op in ops:
        name, args, _, condition = op
        if name == "PUSH_CONDITION":
            depth += 1
            yield op, None
        elif name == "POP_CONDITION":
            depth -= 1
            assert depth >= 0
            yield op, None
        elif name == "Z_POW":
            yield op, wires[args[0]]
        elif name == "CZ":
            yield op, wires[args[0]] & wires[args[1]]
        else:
            if depth or condition is not None:
                raise ValueError("basis update depends on an outcome")
            if name == "HMR":
                target, _ = args
                yield op, wires[target]
                wires[target] = 0
            elif name == "X":
                wires[args[0]] ^= mask
            elif name == "CX":
                control, target = args
                wires[target] ^= wires[control]
            elif name == "CCX":
                a, b, target = args
                wires[target] ^= wires[a] & wires[b]
            elif name == "CSWAP":
                control, a, b = args
                flip = wires[control] & (wires[a] ^ wires[b])
                wires[a] ^= flip
                wires[b] ^= flip
            else:
                raise ValueError(f"unexpected opcode in the pinned circuits: {name}")
    assert depth == 0


def check(output):
    old, new = invsqrt_carry.build(), invsqrt_fixed_controls.build()
    before, after = kmx.parse_lines(old.lines), kmx.parse_lines(new.lines)
    assert old.registers == new.registers == [("x", list(range(22)))]
    assert old.num_qubits == new.num_qubits == 115
    width = 22
    # Each chunk fixes the six high bits and tabulates all sixteen low bits.
    low_bits = 16
    lanes = 1 << low_bits
    mask = (1 << lanes) - 1
    patterns = input_patterns(low_bits)
    for prefix in range(1 << (width - low_bits)):
        high = [mask if prefix & (1 << k) else 0 for k in range(width - low_bits)]
        inputs = patterns + high
        original = inputs + [0] * (old.num_qubits - width)
        candidate = original.copy()
        left = phase_path(before, original, mask)
        right = phase_path(after, candidate, mask)
        for first, second in zip(left, right, strict=True):
            if first[0] != second[0]:
                raise AssertionError(f"measurement or phase instructions differ: {first[0]}, {second[0]}")
            if first[1] != second[1]:
                differing = first[1] ^ second[1]
                x = prefix * lanes + (differing & -differing).bit_length() - 1
                raise AssertionError(f"predicate mismatch at input {x}, instruction {first[0]}")
        assert original == candidate, f"final basis mismatch in prefix {prefix}"
    report = {"parent_sha256": old.kmx_sha256(), "candidate_sha256": new.kmx_sha256(),
              "basis_inputs": 1 << width, "chunk_inputs": lanes,
              "checkpoints_per_input": {name: sum(op.name == name for op in before)
                 for name in ("HMR", "CZ", "Z_POW", "PUSH_CONDITION", "POP_CONDITION")},
              "all_checkpoint_predicates_equal": True, "all_final_wire_values_equal": True}
    output.write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    check(parser.parse_args().output)
