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


def reflect_residue(b, remainder, root, *, width):
    """Map r to -(q|1)^2 - r modulo 2^width; this exchanges the residue and zero."""
    target = remainder[:width]
    for bit in target:
        b.x(bit)
    # ~r = -r-1. Subtract u^2-1 for u = q|1. The products involving
    # bit zero of u contribute 2^(j+1) q[j], j >= 1.
    if width > 2:
        b.sub(root[1:width - 1], target[2:])
    one, zero = b.alloc(2)
    b.x(one)
    for i in range(1, (width + 1) // 2):
        # The row contains q[i] at 2i and q[i]*q[j] at i+j+1 for j>i.
        suffix = target[2 * i:]
        row = ([one, zero] + root[i + 1:i + len(suffix) - 1])[:len(suffix)]
        b.csub(root[i], row, suffix)
    b.x(one)
    b.release([one, zero])
    return target



def build(width, method="lookup"):
    # The lookup grows exponentially. The square emitter needs width-1 root
    # bits. Both families stay inside the 28 trailing zeros of the radicand.
    if method == "lookup" and width in range(15):
        clear = xor_residue
    elif method == "square" and width in range(1, 27):
        clear = reflect_residue
    else:
        raise ValueError("lookup supports widths 0..14; square supports widths 1..26")
    steps = invsqrt_carry.STEPS
    circuit = invsqrt_v1.build(14, steps, phase_edit=invsqrt_carry._terminal_phase,
                              center_half_turns=Fraction(-1, 1 << (steps + 1)),
                              division_prefix=partial(clear, width=width) if width else None)
    invsqrt_fixed_controls.fold_controls(circuit)
    return circuit


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("width", type=int)
    parser.add_argument("output", type=Path)
    parser.add_argument("--method", choices=("lookup", "square"), default="lookup")
    args = parser.parse_args()
    circuit = build(args.width, args.method)
    circuit.write_kmx(args.output)
    print(f"{circuit.kmx_sha256()}  {args.output}")
