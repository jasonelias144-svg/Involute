"""Own-track inverse square root with a four-bit terminal comparison (14/34)."""

import argparse
import hashlib
from fractions import Fraction
from pathlib import Path

from . import invsqrt_v1
from .build import Builder

STEPS = 34
SHA256 = "57891fd984a5bdc9147405374ea9e02b91eae82e37e9495dbc284b85c9cf8fcb"


def _terminal_phase(builder, remainder, divisor, shift_flags, one):
    # shift_flags and one are part of invsqrt_v1's post-division callback.
    width = len(divisor)
    sign = remainder[width]
    mag = builder.alloc(5)
    threshold = builder.alloc(5)
    top_remainder = remainder[width - 4:width]
    top_divisor = divisor[width - 3:width]

    for src, dst in zip(top_remainder, mag):
        builder.cx(src, dst)
        builder.cx(sign, dst)
    for src, dst in zip(top_divisor, threshold):
        builder.cx(src, dst)

    # The fifth bit of threshold - mag is a borrow exactly when mag > threshold.
    # For sign=0 the phase applies on <=, including ties; for sign=1 it applies on >.
    builder.sub(mag, threshold)
    borrow = threshold[-1]
    builder.cx(sign, borrow)
    builder.x(borrow)
    builder.z_pow(borrow, Fraction(-1, 1 << STEPS))
    builder.x(borrow)
    builder.cx(sign, borrow)
    builder.add(mag, threshold)

    for src, dst in zip(top_divisor, threshold):
        builder.cx(src, dst)
    for src, dst in zip(top_remainder, mag):
        builder.cx(sign, dst)
        builder.cx(src, dst)
    builder.release(threshold)
    builder.release(mag)


def build() -> Builder:
    return invsqrt_v1.build(14, STEPS, phase_edit=_terminal_phase,
                            center_half_turns=Fraction(-1, 1 << (STEPS + 1)))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("output", type=Path, help="destination for the verified KMX bytes")
    args = cli.parse_args()
    encoded = build().to_kmx().encode("ascii")
    digest = hashlib.sha256(encoded).hexdigest()
    if digest != SHA256:
        raise SystemExit(f"Unexpected comparator SHA-256: {digest}")
    args.output.write_bytes(encoded)
    print(f"{digest}  {args.output} ({len(encoded)} bytes)")


if __name__ == "__main__":
    main()
