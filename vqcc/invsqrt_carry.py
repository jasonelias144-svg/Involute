"""Own-track 14/34 inverse square root with a borrow-only terminal comparison."""

import argparse
from fractions import Fraction
from hashlib import sha256
from pathlib import Path

from . import invsqrt_v1
from .build import Builder
from .invsqrt_comparator import STEPS


def terminal_phase(b: Builder, raw: list[int], threshold: list[int], sign: int):
    """Phase on (magnitude > threshold) == sign, and restore all input wires.

    raw and threshold contain four and three little-endian bits respectively.
    A negative sign complements raw to obtain the magnitude used by the divider.
    """
    for bit in raw:
        b.cx(sign, bit)

    # Borrow from threshold - magnitude. At each bit we need the majority
    # of the magnitude bit, the complemented threshold bit and the old borrow.
    b.x(threshold[0])
    borrows = [b.and_(raw[0], threshold[0])]
    for i in (1, 2):
        previous = borrows[-1]
        b.x(threshold[i])
        b.cx(previous, raw[i])
        b.cx(previous, threshold[i])
        product = b.and_(raw[i], threshold[i])
        b.cx(previous, product)
        borrows.append(product)

    # The threshold's high bit is zero, so the last borrow is high OR previous.
    high, previous = raw[3], borrows[-1]
    borrow = b.and_(high, previous)
    b.cx(high, borrow)
    b.cx(previous, borrow)
    b.cx(sign, borrow)
    b.x(borrow)
    b.z_pow(borrow, Fraction(-1, 1 << STEPS))
    b.x(borrow)
    b.cx(sign, borrow)

    # Restore each product and erase it while both of its controls are live.
    b.cx(previous, borrow)
    b.cx(high, borrow)
    b.unand(borrow, high, previous)
    for i in (2, 1):
        previous, product = borrows[i - 1], borrows[i]
        b.cx(previous, product)
        b.unand(product, raw[i], threshold[i])
        b.cx(previous, threshold[i])
        b.cx(previous, raw[i])
        b.x(threshold[i])
    b.unand(borrows[0], raw[0], threshold[0])
    b.x(threshold[0])
    for bit in raw:
        b.cx(sign, bit)


def _terminal_phase(b, remainder, divisor, shift_flags, one):
    width = len(divisor)
    terminal_phase(b, remainder[width - 4:width], divisor[-3:], remainder[width])


def build() -> Builder:
    return invsqrt_v1.build(14, STEPS, phase_edit=_terminal_phase,
                            center_half_turns=Fraction(-1, 1 << (STEPS + 1)))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("output", type=Path, help="destination for the generated KMX bytes")
    args = cli.parse_args()
    encoded = build().to_kmx().encode("ascii")
    args.output.write_bytes(encoded)
    print(f"{sha256(encoded).hexdigest()}  {args.output} ({len(encoded)} bytes)")


if __name__ == "__main__":
    main()
