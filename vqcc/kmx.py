"""Read kickmix text circuits (.kmx) and trace them on basis states.

Written by Claude for Involute. The gate semantics are our reading of the
kickmix documentation, the competition paper (its appendix A) and the
verifiers' source; they reproduce the official verifier's results on the
reference and the best public `invsqrt` circuits (worst error, where it
occurs, mean Toffolis). The official verifier stays the judge.

Semantics on a basis state:
- X, CX, CCX, SWAP, CSWAP change bits; CCX, CCZ and CSWAP count as Toffolis.
- Z, CZ, CCZ add half a turn when all their qubits are 1; NEG always does.
- Z_POW q t adds t half turns when q is 1. The verifier classes the angle:
  a multiple of 1/2 is Clifford (free), an odd multiple of 1/4 is a T gate,
  anything else is a rotation that has to be synthesized.
- HMR q b measures q in the X basis and resets it: outcome b, and a half
  turn if b = 1 and q was 1.
- R q resets q. A reset of a 1 is an error: kickmix then flips the phase
  at random. We count it as a bad reset, and with random outcomes we also
  flip the phase at random, as kickmix does.
- BIT_STORE0 b, BIT_STORE1 b and BIT_INVERT b set and flip classical bits.
- `... if b` conditions one instruction on b; PUSH_CONDITION if b ...
  POP_CONDITION conditions a block. A gate that does not run costs nothing.

Instruction numbers are 0-based and count only the instructions `parse`
keeps (register declarations and INFO_TAG lines are left out).
"""
from __future__ import annotations

import random
from fractions import Fraction
from typing import Callable, Iterable, NamedTuple

SKIPPED = ("APPEND_TO_REGISTER", "REGISTER", "INFO_TAG")
TOFFOLI_LIKE = ("CCX", "CCZ", "CSWAP")
OUTCOMES = ("zero", "one", "random")


class Op(NamedTuple):
    name: str
    args: tuple[int, ...]
    angle: Fraction | None  # half turns, for Z_POW
    cond: int | None        # classical bit index, or None


def z_pow_class(half_turns: Fraction) -> str:
    """The verifier's classes: 'clifford' (free), 't' or 'rotation'."""
    if half_turns % Fraction(1, 2) == 0:
        return "clifford"
    if half_turns % Fraction(1, 4) == 0:
        return "t"
    return "rotation"


def parse_lines(lines: Iterable[str]) -> list[Op]:
    ops = []
    for line in lines:
        t = line.split()
        if not t or t[0].startswith("#"):
            continue
        cond = None
        if len(t) >= 3 and t[-2] == "if":
            cond = int(t[-1][1:])
            t = t[:-2]
        name, args = t[0], t[1:]
        if name in SKIPPED:
            continue
        if name == "Z_POW":
            ops.append(Op(name, (int(args[0][1:]),), Fraction(args[1]), cond))
        else:
            ops.append(Op(name, tuple(int(a[1:]) for a in args), None, cond))
    return ops


def parse(path: str) -> list[Op]:
    with open(path) as f:
        return parse_lines(f)


def registers_of_lines(lines: Iterable[str]) -> dict[str, list[int]]:
    """Named registers: {name: [qubit indices, in order]}. Classical bits
    appended to a register are left out."""
    pending: dict[str, list[int]] = {}
    named: dict[str, list[int]] = {}
    for line in lines:
        t = line.split()
        if len(t) == 3 and t[0] == "APPEND_TO_REGISTER" and t[1].startswith("q"):
            pending.setdefault(t[2], []).append(int(t[1][1:]))
        elif len(t) >= 3 and t[0] == "REGISTER":
            named[" ".join(t[2:]).strip('"')] = pending.get(t[1], [])
    return named


def registers(path: str) -> dict[str, list[int]]:
    with open(path) as f:
        return registers_of_lines(f)


def run(ops: list[Op], nq: int, x: int, width: int = 22, outcomes: str = "zero",
        rng: random.Random | None = None,
        watch: Callable[[int, list[int], Fraction], None] | None = None,
        stats: dict | None = None, bits_in: dict[int, int] | None = None):
    """Trace one input. Returns (qubits, phase in half turns, Toffolis run).

    outcomes: "zero", "one" or "random" for every HMR. `watch(k, q, phase)`
    is called after every instruction, executed or skipped. If `stats` is
    a dict, it receives the counts of T gates and rotations that ran and of
    bad resets (R on a 1). `bits_in` gives classical bits their starting
    values (the rest start at 0), as the verifier writes `dqi`'s masks.
    """
    if outcomes not in OUTCOMES:
        raise ValueError(f"outcomes must be one of {OUTCOMES}")
    q = [0] * nq
    for i in range(width):
        q[i] = (x >> i) & 1
    bits: dict[int, int] = dict(bits_in or {})
    phase = Fraction(0)
    tof = t_gates = rotations = bad_resets = 0
    stack: list[bool] = []
    rng = rng or random.Random(1)
    for k, (name, a, ang, cond) in enumerate(ops):
        if name == "POP_CONDITION":
            stack.pop()
        elif name == "PUSH_CONDITION":
            stack.append(all(stack) and bits.get(cond, 0) == 1)
        elif not all(stack) or (cond is not None and bits.get(cond, 0) != 1):
            pass
        elif name == "X":
            q[a[0]] ^= 1
        elif name == "CX":
            q[a[1]] ^= q[a[0]]
        elif name == "CCX":
            q[a[2]] ^= q[a[0]] & q[a[1]]
            tof += 1
        elif name == "SWAP":
            q[a[0]], q[a[1]] = q[a[1]], q[a[0]]
        elif name == "CSWAP":
            if q[a[0]]:
                q[a[1]], q[a[2]] = q[a[2]], q[a[1]]
            tof += 1
        elif name == "Z":
            phase += q[a[0]]
        elif name == "CZ":
            phase += q[a[0]] & q[a[1]]
        elif name == "CCZ":
            phase += q[a[0]] & q[a[1]] & q[a[2]]
            tof += 1
        elif name == "Z_POW":
            kind = z_pow_class(ang)
            t_gates += kind == "t"
            rotations += kind == "rotation"
            if q[a[0]]:
                phase += ang
        elif name == "NEG":
            phase += 1
        elif name == "HMR":
            b = {"zero": 0, "one": 1}.get(outcomes)
            if b is None:
                b = rng.getrandbits(1)
            if b and q[a[0]]:
                phase += 1
            q[a[0]] = 0
            bits[a[1]] = b
        elif name == "R":
            if q[a[0]]:
                bad_resets += 1
                if outcomes == "random":
                    phase += rng.getrandbits(1)
                elif outcomes == "one":
                    phase += 1
            q[a[0]] = 0
        elif name == "BIT_STORE0":
            bits[a[0]] = 0
        elif name == "BIT_STORE1":
            bits[a[0]] = 1
        elif name == "BIT_INVERT":
            bits[a[0]] = bits.get(a[0], 0) ^ 1
        else:
            raise ValueError(f"unknown instruction {name}")
        if watch is not None:
            watch(k, q, phase)
    if stats is not None:
        stats.update(t=t_gates, rotations=rotations, bad_resets=bad_resets)
    return q, phase, tof


def check_invsqrt(ops: list[Op], nq: int, x: int, **kw):
    """(clean, error / tolerance, Toffolis) for one input of `invsqrt`.

    The target is 1/sqrt(x) turns, the tolerance 2^-24/sqrt(x) turns.
    Float arithmetic: for a quick look only; `bitsim.invsqrt_errors` is
    the exact check over every input. Clean means x restored, workspace
    0 and no bad reset.
    """
    stats: dict = {}
    q, phase, tof = run(ops, nq, x, stats=stats, **kw)
    turns = float((phase / 2) % 1)
    target = x ** -0.5
    err = (turns - target + 0.5) % 1 - 0.5
    restored = sum(v << i for i, v in enumerate(q[:22])) == x
    clean = restored and not any(q[22:]) and stats["bad_resets"] == 0
    return clean, err / (2.0 ** -24 * target), tof
