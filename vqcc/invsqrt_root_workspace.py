"""Reuse low square-root remainder wires in our 14/34 inverse square root."""

import argparse
from collections import defaultdict
from fractions import Fraction
from functools import partial
from pathlib import Path

import numpy as np

from . import invsqrt_carry, invsqrt_fixed_controls, invsqrt_v1, loader_anf


def xor_residue(b, remainder, root, *, width):
    """XOR -(q|1)^2 modulo 2^width into the width low remainder bits."""
    targets = remainder[:width]
    # Flipping bit width-1 in an odd number does not change its square mod 2^width.
    # q bit zero is forced on. Only q[1:width-1] can enter the lookup.
    address = root[1:width - 1] if width > 2 else []
    values = np.arange(1 << len(address), dtype=np.int64)
    table = (-(2 * values + 1) ** 2) % (1 << width)
    coefficients = loader_anf.anf(loader_anf.word_bits(table[:, None], width))
    outputs = {mask: np.flatnonzero(row).tolist() for mask, row in enumerate(coefficients)
               if np.any(row)}
    for j in outputs.get(0, []):
        b.x(targets[j])

    # Share monomials across all outputs. Keep only one DFS path of product wires live.
    children = defaultdict(list)
    for mask in loader_anf._closure(set(outputs)):
        high_bit = mask.bit_length() - 1
        children[mask ^ (1 << high_bit)].append((mask, high_bit))

    def visit(mask, control):
        for j in outputs.get(mask, []):
            b.cx(control, targets[j])
        for child, index in children[mask]:
            product = b.and_(control, address[index])
            visit(child, product)
            b.unand(product, control, address[index])

    for i, control in enumerate(address):
        visit(1 << i, control)
    return targets


def build(width):
    # The explicit lookup is sized for this width sweep. At j=14 the
    # radicand has 28 trailing zero bits, more than any supported window.
    if width not in range(15):
        raise ValueError("this lookup supports widths 0 through 14")
    steps = invsqrt_carry.STEPS
    circuit = invsqrt_v1.build(14, steps, phase_edit=invsqrt_carry._terminal_phase,
                              center_half_turns=Fraction(-1, 1 << (steps + 1)),
                              division_prefix=partial(xor_residue, width=width) if width else None)
    invsqrt_fixed_controls.fold_controls(circuit)
    return circuit


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("width", type=int)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    circuit = build(args.width)
    circuit.write_kmx(args.output)
    print(f"{circuit.kmx_sha256()}  {args.output}")
