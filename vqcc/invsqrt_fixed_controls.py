"""Fold fixed Toffoli controls in our 14/34 inverse-square-root generator."""

import argparse
from collections import Counter
from pathlib import Path

from . import invsqrt_carry, kmx
from .build import Builder


class WireValues:
    """Bit sets encode XORs of input bits and opaque products. Bit zero means one."""

    def __init__(self, num_qubits, inputs):
        self.values = [0] * num_qubits
        self.next_symbol = 1
        for wire in inputs:
            self.values[wire] = self.fresh()

    def fresh(self):
        symbol = 1 << self.next_symbol
        self.next_symbol += 1
        return symbol

    def product(self, a, b):
        if a == 0 or b == 0 or a ^ b == 1:
            return 0
        if a == 1 or a == b:
            return b
        if b == 1:
            return a
        # Forget relations involving this product. A missed simplification is safe.
        return self.fresh()


def fold_controls(builder: Builder) -> Counter:
    """Simplify CCX only. Preserve the order of all phases and measurements."""
    inputs = [q for _, wires in builder.registers for q in wires]
    symbols = WireValues(builder.num_qubits, inputs)
    values = symbols.values
    rewritten = []
    counts = Counter()
    depth = 0
    ops = kmx.parse_lines(builder.lines)
    if len(ops) != len(builder.lines):
        raise ValueError("expected a gate-only Builder instruction list")
    for line, op in zip(builder.lines, ops):
        name, wires, _, condition = op
        if name == "PUSH_CONDITION":
            depth += 1
        elif name == "POP_CONDITION":
            depth -= 1
            if depth < 0:
                raise ValueError("unmatched POP_CONDITION")
        elif name in {"Z", "CZ", "CCZ", "NEG", "Z_POW"}:
            pass  # Phase-only instructions leave the wire values alone.
        elif depth or condition is not None:
            raise ValueError(f"unsupported conditional wire update: {name}")
        elif name == "X":
            values[wires[0]] ^= 1
        elif name == "CX":
            a, target = wires
            values[target] ^= values[a]
        elif name == "CCX":
            a, b, target = wires
            product = symbols.product(values[a], values[b])
            if product == 0:
                counts["removed"] += 1
                continue
            if product == 1:
                line = f"X q{target}"
                counts["to_x"] += 1
            elif product == values[a] or product == values[b]:
                control = a if product == values[a] else b
                line = f"CX q{control} q{target}"
                counts["to_cx"] += 1
            values[target] ^= product
        elif name == "CSWAP":
            control, a, b = wires
            flip = symbols.product(values[control], values[a] ^ values[b])
            values[a] ^= flip
            values[b] ^= flip
        elif name == "SWAP":
            a, b = wires
            values[a], values[b] = values[b], values[a]
        elif name in {"HMR", "R"}:
            values[wires[0]] = 0
        else:
            raise ValueError(f"unsupported instruction: {name}")
        rewritten.append(line)
    if depth:
        raise ValueError("unterminated measurement condition")
    builder.lines = rewritten
    return counts


def build() -> Builder:
    circuit = invsqrt_carry.build()
    fold_controls(circuit)
    return circuit


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    circuit = build()
    circuit.write_kmx(args.output)
    print(f"{circuit.kmx_sha256()}  {args.output}")


if __name__ == "__main__":
    main()
