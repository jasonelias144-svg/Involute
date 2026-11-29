"""Our first `invsqrt` circuit: a phase of 1/sqrt(x) turns on x = 1 .. 3,133,452.

Written by Claude for Involute; generator code, as the competition's rules
ask (docs/RULES.md). The design (docs/analysis/invsqrt-v1.md):

1. Normalise: m = x * 4^s with s = 0..10, so m has its top pair of bits
   nonzero; s is kept in four flags.
2. Square root in place: D = 2 * isqrt(m * 4^j) + 1, an odd divisor with
   12 + j bits, D ~ 2^(j+1) sqrt(m).
3. Divide R_0 = 2^(s+j+1) by D, by signed digits: 1/sqrt(x) ~ R_0 / D. The
   sign of each remainder is a digit; a rotation on it adds the digit's
   weight to the phase as it appears, and no digit is stored.
4. Undo 3, 2 and 1.
"""
from __future__ import annotations

import sys
from fractions import Fraction

from .build import Builder

WIDTH = 22


def normalise(b: Builder, x: list[int], s: list[int]) -> None:
    """x <- x * 4^s in place, s = 8 s3 + 4 s2 + 2 s1 + s0 the number of
    leading zero pairs (x >= 1)."""
    s0, s1, s2, s3 = s
    b.zero_flag(x[6:22], s3)
    for i in range(6):
        b.cswap(s3, x[i], x[i + 16])
    b.zero_flag(x[14:22], s2)
    for i in range(13, -1, -1):
        b.cswap(s2, x[i], x[i + 8])
    b.zero_flag(x[18:22], s1)
    for i in range(17, -1, -1):
        b.cswap(s1, x[i], x[i + 4])
    b.zero_flag(x[20:22], s0)
    for i in range(19, -1, -1):
        b.cswap(s0, x[i], x[i + 2])


def unnormalise(b: Builder, x: list[int], s: list[int]) -> None:
    s0, s1, s2, s3 = s
    for i in range(20):
        b.cswap(s0, x[i], x[i + 2])
    b.zero_flag(x[20:22], s0)
    for i in range(18):
        b.cswap(s1, x[i], x[i + 4])
    b.zero_flag(x[18:22], s1)
    for i in range(14):
        b.cswap(s2, x[i], x[i + 8])
    b.zero_flag(x[14:22], s2)
    for i in range(6):
        b.cswap(s3, x[i], x[i + 16])
    b.zero_flag(x[6:22], s3)


def place_power(b: Builder, r: list[int], p0: int, s: list[int], undo: bool = False) -> None:
    """r[p0 + s] <- 1 (or back to 0): a one moved by s, with s <= 10."""
    s0, s1, s2, s3 = s
    swaps = [(s3, p0, p0 + 8), (s2, p0, p0 + 4)]
    swaps += [(s1, p, p + 2) for p in (p0, p0 + 4, p0 + 8)]
    swaps += [(s0, p, p + 1) for p in (p0, p0 + 2, p0 + 4, p0 + 6, p0 + 8)]
    if undo:
        for c, a, z in reversed(swaps):
            b.cswap(c, r[a], r[z])
        b.x(r[p0])
    else:
        b.x(r[p0])
        for c, a, z in swaps:
            b.cswap(c, r[a], r[z])


def build(j: int = 14, steps: int = 35, *, phase_edit=None,
          center_half_turns: Fraction | None = None, division_prefix=None) -> Builder:
    """j: extra pairs of root precision (D has 12 + j bits).
    steps: division steps; the digits run to weight 2^-(steps + 1) turn.
    center_half_turns: optional constant phase before the terminal edit.
    division_prefix: optional self-inverse operation on the root remainder. Its first
    call returns borrowed, now-zero wires. Its second restores them after division."""
    b = Builder()
    x = b.alloc(WIDTH)
    b.register("x", x)
    s = b.alloc(4)
    one, t1 = b.alloc(2)
    pads = b.alloc(2)
    low = b.alloc(2 * j)
    top = b.alloc(2)
    b.x(one)

    normalise(b, x, s)
    reg = low + x + top  # m * 4^j, and two qubits for the remainder's sign
    rem, root = b.sqrt(reg, one, t1, pads)
    b.release([t1])  # 0 again; the division may use it
    d = [one] + root  # D = 2 isqrt(m 4^j) + 1
    w = len(d)

    prefix = division_prefix(b, rem, root) if division_prefix else []
    fresh = b.alloc(w + 2 - len(prefix))
    r = prefix + fresh
    place_power(b, r, j + 1, s)
    r = b.div_first(r, d, pads)
    # Digit k is +1 or -1 with weight 2^-(k+1) turn; where it is -1 the
    # phase gains -2^-k turn = -2^(1-k) half turns on top of the constant
    # sum of the weights, which is 1 - 2^-(steps+1) turns.
    for k in range(1, steps):
        r = b.div_step(r, d, pads, Fraction(-1, 2 ** (k - 1)))
    b.z_pow(r[w], Fraction(-1, 2 ** (steps - 1)))  # the last digit, from R's sign
    if center_half_turns is None:
        center_half_turns = Fraction(-1, 2 ** steps)
    b.z_pow(one, center_half_turns)  # centre the truncation error
    if phase_edit is not None:
        phase_edit(b, r, d, s, one)
    for k in range(steps - 1, 0, -1):
        r = b.undiv_step(r, d, pads)
    r = b.undiv_first(r, d, pads)
    place_power(b, r, j + 1, s, undo=True)
    b.release(fresh)
    if division_prefix:
        division_prefix(b, rem, root)

    [t1] = b.alloc(1)
    b.unsqrt(reg, one, t1, pads)
    unnormalise(b, x, s)
    b.x(one)
    return b


def main(argv: list[str]) -> None:
    out = argv[1]
    j = int(argv[2]) if len(argv) > 2 else 14
    steps = int(argv[3]) if len(argv) > 3 else 35
    b = build(j, steps)
    with open(out, "w") as f:
        f.write(b.to_kmx())
    print(f"{out}: {b.num_qubits} qubits, {len(b.lines)} instructions")


if __name__ == "__main__":
    main(sys.argv)
