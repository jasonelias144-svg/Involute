"""Bit-parallel tracing of kmx circuits: 64 inputs per machine word.

Written by Claude for Involute. Same semantics as `vqcc.kmx`. Used for:
- `invsqrt_errors`: the exact phase error of an `invsqrt` circuit on every
  input, with every measurement outcome 0 (so phase fix-up blocks are not
  exercised: the official verifier checks those);
- `live_counts`: how many qubits are nonzero, in some input, after each
  instruction (with random measurement outcomes per input), to see whether
  qubits could be shared.

Usage: python -m vqcc.bitsim circuit.kmx NUM_QUBITS
"""
from __future__ import annotations

import math
import sys

import numpy as np

from .kmx import Op, parse

U1 = np.uint64(1)
SHIFTS = np.arange(64, dtype=np.uint64)


def pack(values: np.ndarray, nbits: int) -> tuple[np.ndarray, np.ndarray]:
    """Bit-planes (nbits, W) of `values`, and the mask of real lanes."""
    n = len(values)
    w = (n + 63) // 64
    pad = np.zeros(w * 64, dtype=np.uint64)
    pad[:n] = np.asarray(values, dtype=np.uint64)
    pad = pad.reshape(w, 64)
    planes = np.zeros((nbits, w), dtype=np.uint64)
    for i in range(nbits):
        planes[i] = (((pad >> np.uint64(i)) & U1) << SHIFTS).sum(axis=1, dtype=np.uint64)
    valid = np.zeros(w * 64, dtype=np.uint64)
    valid[:n] = 1
    mask = (valid.reshape(w, 64) << SHIFTS).sum(axis=1, dtype=np.uint64)
    return planes, mask


def unpack(plane: np.ndarray) -> np.ndarray:
    """One bit-plane to a 0/1 array of lanes."""
    return ((plane[:, None] >> SHIFTS) & U1).reshape(-1)


class State:
    def __init__(self, ops: list[Op], nq: int, xs: np.ndarray, width: int = 22,
                 outcomes: str = "zero", seed: int = 0):
        planes, self.mask = pack(xs, width)
        self.n = len(xs)
        self.w = planes.shape[1]
        self.q = np.zeros((nq, self.w), dtype=np.uint64)
        self.q[:width] = planes
        self.sign = np.zeros(self.w, dtype=np.uint64)   # half turns
        self.acc = np.zeros(self.w * 64, dtype=np.uint64)  # Z_POW, in 2^-64 turns
        self.toffolis = np.zeros(self.w * 64, dtype=np.int64)
        self.ops, self.outcomes = ops, outcomes
        self.rng = np.random.default_rng(seed)

    def _random_plane(self) -> np.ndarray:
        hi = self.rng.integers(0, 2**32, size=self.w, dtype=np.uint64)
        lo = self.rng.integers(0, 2**32, size=self.w, dtype=np.uint64)
        return (hi << np.uint64(32)) | lo

    def run(self, hook=None, count_toffolis: bool = False):
        q, zero = self.q, np.zeros(self.w, dtype=np.uint64)
        bits: dict[int, np.ndarray] = {}
        stack = [self.mask]
        for k, (name, a, ang, cond) in enumerate(self.ops):
            if name == "PUSH_CONDITION":
                stack.append(stack[-1] & bits.get(cond, zero))
            elif name == "POP_CONDITION":
                stack.pop()
            else:
                m = stack[-1] if cond is None else stack[-1] & bits.get(cond, zero)
                if name == "X":
                    q[a[0]] ^= m
                elif name == "CX":
                    q[a[1]] ^= m & q[a[0]]
                elif name == "CCX":
                    q[a[2]] ^= m & q[a[0]] & q[a[1]]
                elif name == "SWAP":
                    d = m & (q[a[0]] ^ q[a[1]]); q[a[0]] ^= d; q[a[1]] ^= d
                elif name == "CSWAP":
                    d = m & q[a[0]] & (q[a[1]] ^ q[a[2]]); q[a[1]] ^= d; q[a[2]] ^= d
                elif name == "Z":
                    self.sign ^= m & q[a[0]]
                elif name == "CZ":
                    self.sign ^= m & q[a[0]] & q[a[1]]
                elif name == "CCZ":
                    self.sign ^= m & q[a[0]] & q[a[1]] & q[a[2]]
                elif name == "NEG":
                    self.sign ^= m
                elif name == "Z_POW":
                    units = round(ang * (1 << 63)) % (1 << 64)  # half turns -> 2^-64 turns
                    on = unpack(m & q[a[0]]).astype(bool)
                    self.acc[on] += np.uint64(units)
                elif name == "HMR":
                    b = zero if self.outcomes == "zero" else self._random_plane()
                    self.sign ^= m & b & q[a[0]]
                    q[a[0]] &= ~m
                    bits[a[1]] = (bits.get(a[1], zero) & ~m) | (b & m)
                elif name == "R":
                    q[a[0]] &= ~m
                elif name == "BIT_STORE0":
                    bits[a[0]] = bits.get(a[0], zero) & ~m
                elif name == "BIT_INVERT":
                    bits[a[0]] = bits.get(a[0], zero) ^ m
                else:
                    raise ValueError(f"unknown instruction {name}")
                if count_toffolis and name in ("CCX", "CCZ", "CSWAP"):
                    self.toffolis += unpack(m).astype(np.int64)
            if hook is not None:
                hook(k, name, a, q)
        return self

    def phase_units(self) -> np.ndarray:
        """Total phase of each input, in 2^-64 turns (mod one turn)."""
        return (self.acc + (unpack(self.sign) << np.uint64(63)))[: self.n]

    def register(self, lo: int, hi: int) -> np.ndarray:
        out = np.zeros(self.w * 64, dtype=np.uint64)
        for i in range(lo, hi):
            out |= unpack(self.q[i]) << np.uint64(i - lo)
        return out[: self.n]


def invsqrt_errors(ops: list[Op], nq: int, hi: int = 3133452, chunk: int = 1 << 18,
                   outcomes: str = "zero", seed: int = 0):
    """Exact phase error, in turns, of an `invsqrt` circuit on x = 1..hi.

    Returns (errors as float64, clean: x restored and workspace 0 on every
    input). With outcomes "zero" the fix-up blocks are not exercised; with
    "random" each input gets one random draw of every outcome, so a wrong
    fix-up shows as a half-turn error on about half the inputs it touches.
    """
    errs, clean = [], True
    for lo in range(1, hi + 1, chunk):
        xs = np.arange(lo, min(hi, lo + chunk - 1) + 1, dtype=np.uint64)
        st = State(ops, nq, xs, outcomes=outcomes, seed=seed + lo).run()
        clean &= bool(np.array_equal(st.register(0, 22), xs)) and not st.q[22:].any()
        ph = st.phase_units()
        # Target 2^64 / sqrt(x) mod 2^64, exactly: floor(sqrt(2^128 / x)).
        target = np.array([math.isqrt((1 << 128) // int(x)) & ((1 << 64) - 1) for x in xs],
                          dtype=np.uint64)
        d = (ph - target).astype(np.int64)  # wraps mod 2^64 to a signed difference
        errs.append(d.astype(np.float64) / 2.0**64)
    return np.concatenate(errs), clean


def summarize(err: np.ndarray, n_rot: int) -> dict:
    """The verifier's precision figures from the errors of x = 1..len(err)."""
    x = np.arange(1, len(err) + 1, dtype=np.float64)
    tol = 2.0**-24 / np.sqrt(x)
    ratio = np.abs(err) / tol
    margin = tol - np.abs(err)
    i, j = int(np.argmax(ratio)), int(np.argmin(margin))
    eps = math.pi * float(margin[j]) / n_rot if n_rot else None
    return {
        "worst_ratio": float(ratio[i]), "worst_x": i + 1,
        "min_margin_turns": float(margin[j]), "min_margin_x": j + 1,
        "eps": eps,
        "t_per_rotation": 0.56 * math.log2(1 / eps) + 5.3 if eps and eps > 0 else None,
    }


def live_counts(ops: list[Op], nq: int, xs: np.ndarray, width: int = 22, first: int | None = None,
                seed: int = 0) -> np.ndarray:
    """Qubits first..nq-1 (by default the workspace, width..nq-1) that are
    nonzero in some input, after each instruction."""
    first = width if first is None else first
    st = State(ops, nq, xs, width=width, outcomes="random", seed=seed)
    cur = np.array([bool(st.q[i].any()) for i in range(nq)])
    counts = np.zeros(len(ops), dtype=np.int64)

    def hook(k, name, a, q):
        if name in ("X", "CX", "CCX", "SWAP", "CSWAP", "HMR", "R"):
            for i in (a[:1] if name in ("HMR", "R") else a):
                cur[i] = bool(q[i].any())
        counts[k] = cur[first:].sum()

    st.run(hook)
    return counts


def rotation_count(ops: list[Op]) -> int:
    """Z_POW instructions that are neither Clifford nor T: angles (in half
    turns) that are not a multiple of 1/4. These are the ones the verifier
    prices as synthesized rotations."""
    n = 0
    for op in ops:
        if op.name == "Z_POW" and (op.angle * 4).denominator != 1:
            n += 1
    return n


def main(argv: list[str]) -> None:
    ops = parse(argv[1])
    nq = int(argv[2])
    err, clean = invsqrt_errors(ops, nq)
    s = summarize(err, rotation_count(ops))
    print(f"clean on every input: {clean}")
    for k, v in s.items():
        print(f"{k}: {v}")
    err_r, clean_r = invsqrt_errors(ops, nq, outcomes="random", seed=1)
    same = bool(np.array_equal(err, err_r))
    print(f"with random measurement outcomes: clean {clean_r}, same phase on every input {same}")


if __name__ == "__main__":
    main(sys.argv)
