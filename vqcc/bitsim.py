"""Bit-parallel tracing of kmx circuits: 64 inputs per machine word.

Written by Claude for Involute. Same semantics as `vqcc.kmx`. Used for:
- `invsqrt_errors`: the exact phase error of an `invsqrt` circuit on every
  input, in the verifier's own integer arithmetic (units of 2^-64 turns),
  with every measurement outcome 0, 1 or drawn at random once per input;
- `invsqrt_counts`: the mean Toffolis, T gates and rotations that run;
  `invsqrt_cost`: from them and the precision figures, the verifier's
  cost C and score Q * C;
- `live_counts`: how many qubits are nonzero, in some input, after each
  instruction, to see whether qubits could be shared.

Limits: one draw of the measurement outcomes per input, where the official
verifier draws 64, so this is a fast screen, not a substitute for it.

Usage: python -m vqcc.bitsim circuit.kmx NUM_QUBITS
"""
from __future__ import annotations

import math
import sys

import numpy as np

from .kmx import OUTCOMES, Op, parse, registers, z_pow_class

U1 = np.uint64(1)
SHIFTS = np.arange(64, dtype=np.uint64)
MASK64 = (1 << 64) - 1
INVSQRT_MAX_X = 3133452
PRECISION_BITS = 24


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
        if outcomes not in OUTCOMES:
            raise ValueError(f"outcomes must be one of {OUTCOMES}")
        planes, self.mask = pack(xs, width)
        self.n = len(xs)
        self.w = planes.shape[1]
        self.q = np.zeros((nq, self.w), dtype=np.uint64)
        self.q[:width] = planes
        self.sign = np.zeros(self.w, dtype=np.uint64)       # half turns
        self.acc = np.zeros(self.w * 64, dtype=np.uint64)   # Z_POW, in 2^-64 turns
        self.bad_reset = np.zeros(self.w, dtype=np.uint64)  # lanes where R reset a 1
        lanes = self.w * 64
        self.toffolis = np.zeros(lanes, dtype=np.int64)
        self.t_gates = np.zeros(lanes, dtype=np.int64)
        self.rotations = np.zeros(lanes, dtype=np.int64)
        self.ops, self.outcomes = ops, outcomes
        self.rng = np.random.default_rng(seed)

    def _outcome_plane(self) -> np.ndarray:
        if self.outcomes == "zero":
            return np.zeros(self.w, dtype=np.uint64)
        if self.outcomes == "one":
            return np.full(self.w, MASK64, dtype=np.uint64)
        hi = self.rng.integers(0, 2**32, size=self.w, dtype=np.uint64)
        lo = self.rng.integers(0, 2**32, size=self.w, dtype=np.uint64)
        return (hi << np.uint64(32)) | lo

    def run(self, hook=None, count: bool = False):
        """Run the circuit. With count, tally per input the Toffolis, T gates
        and rotations that run (a conditioned gate counts only when it runs)."""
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
                    if count:
                        kind = z_pow_class(ang)
                        if kind != "clifford":
                            tally = self.t_gates if kind == "t" else self.rotations
                            tally += unpack(m).astype(np.int64)
                elif name == "HMR":
                    b = self._outcome_plane()
                    self.sign ^= m & b & q[a[0]]
                    q[a[0]] &= ~m
                    bits[a[1]] = (bits.get(a[1], zero) & ~m) | (b & m)
                elif name == "R":
                    hit = m & q[a[0]]
                    self.bad_reset |= hit
                    if self.outcomes != "zero":
                        self.sign ^= hit & self._outcome_plane()
                    q[a[0]] &= ~m
                elif name == "BIT_STORE0":
                    bits[a[0]] = bits.get(a[0], zero) & ~m
                elif name == "BIT_STORE1":
                    bits[a[0]] = bits.get(a[0], zero) | m
                elif name == "BIT_INVERT":
                    bits[a[0]] = bits.get(a[0], zero) ^ m
                else:
                    raise ValueError(f"unknown instruction {name}")
                if count and name in ("CCX", "CCZ", "CSWAP"):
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


def invsqrt_reference(xs) -> tuple[np.ndarray, np.ndarray]:
    """The verifier's target (mod 1 turn) and tolerance, in 2^-64 turns:
    r = isqrt(2^130 // x); target = (r + 1) >> 1; tol = min(r >> 25, 2^63)."""
    rs = [math.isqrt((1 << 130) // int(x)) for x in xs]
    target = np.array([((r + 1) >> 1) & MASK64 for r in rs], dtype=np.uint64)
    tol = np.array([min(r >> (PRECISION_BITS + 1), 1 << 63) for r in rs], dtype=np.uint64)
    return target, tol


def invsqrt_errors(ops: list[Op], nq: int, hi: int = INVSQRT_MAX_X, chunk: int = 1 << 18,
                   outcomes: str = "zero", seed: int = 0):
    """Exact phase error of an `invsqrt` circuit on x = 1..hi.

    Returns (error, tolerance, clean): error as int64 and tolerance as
    uint64, both in 2^-64 turns, and clean = x restored, workspace 0 and
    no bad reset, on every input. With "random" outcomes each input gets
    one draw, so a wrong fix-up shows as a half-turn error on about half
    the inputs it touches.
    """
    errs, tols, clean = [], [], True
    for lo in range(1, hi + 1, chunk):
        xs = np.arange(lo, min(hi, lo + chunk - 1) + 1, dtype=np.uint64)
        st = State(ops, nq, xs, outcomes=outcomes, seed=seed + lo).run()
        clean &= (bool(np.array_equal(st.register(0, 22), xs)) and not st.q[22:].any()
                  and not st.bad_reset.any())
        target, tol = invsqrt_reference(xs)
        errs.append((st.phase_units() - target).view(np.int64))  # in [-1/2, 1/2) turns
        tols.append(tol)
    return np.concatenate(errs), np.concatenate(tols), clean


def summarize(err: np.ndarray, tol: np.ndarray, n_rot: float) -> dict:
    """The verifier's precision figures, from errors and tolerances in
    2^-64 turns of x = 1..len(err)."""
    used = np.abs(err).view(np.uint64)
    failing = int((used > tol).sum())
    ratio = used / tol.astype(np.float64)
    margin = tol.astype(np.int64) - used.astype(np.int64)
    i, j = int(np.argmax(ratio)), int(np.argmin(margin))
    min_margin = int(margin[j])
    eps = math.pi * min_margin / 2**64 / n_rot if n_rot and min_margin > 0 else None
    return {
        "failing_inputs": failing,
        "worst_ratio": float(ratio[i]), "worst_x": i + 1,
        "min_margin_turns": min_margin / 2**64, "min_margin_x": j + 1,
        "eps": eps,
        "t_per_rotation": 0.56 * math.log2(1 / eps) + 5.3 if eps else None,
    }


def invsqrt_counts(ops: list[Op], nq: int, step: int = 1, seed: int = 1) -> dict:
    """Mean Toffolis, T gates and rotations that run (random outcomes, one
    draw per input, every `step`-th x)."""
    xs = np.arange(1, INVSQRT_MAX_X + 1, step, dtype=np.uint64)
    st = State(ops, nq, xs, outcomes="random", seed=seed).run(count=True)
    return {"qubits": nq, "toffolis": float(st.toffolis[: st.n].mean()),
            "t_gates": float(st.t_gates[: st.n].mean()),
            "rotations": float(st.rotations[: st.n].mean())}


def invsqrt_cost(counts: dict, s: dict) -> dict:
    """The verifier's C and score from `invsqrt_counts` and `summarize`.
    A circuit with rotations but no precision margin has no finite cost:
    that is an error, not a cost without its rotations."""
    n_rot = counts["rotations"]
    if n_rot and not s["t_per_rotation"]:
        raise ValueError("rotations with no precision margin: the cost is not finite")
    t_total = counts["t_gates"] + (n_rot * s["t_per_rotation"] if n_rot else 0.0)
    c = counts["toffolis"] + t_total / 4
    return {**counts, "C": c, "score": counts["qubits"] * c}


def live_counts(ops: list[Op], nq: int, xs: np.ndarray, width: int = 22, first: int | None = None,
                seed: int = 0) -> np.ndarray:
    """Qubits first..nq-1 (by default the workspace, width..nq-1) that are
    nonzero in some input, after each instruction (random outcomes)."""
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
    """Z_POW instructions that are neither Clifford nor T, in the circuit
    (not the number that run; see `invsqrt_counts` for that)."""
    return sum(1 for op in ops if op.name == "Z_POW" and z_pow_class(op.angle) == "rotation")


def main(argv: list[str]) -> None:
    path, nq = argv[1], int(argv[2])
    regs = registers(path)
    if list(regs) != ["x"] or regs["x"] != list(range(22)):
        raise SystemExit(f"expected one register x on q0..q21, found {regs}")
    ops = parse(path)
    err, tol, clean = invsqrt_errors(ops, nq)
    err_r, tol_r, clean_r = invsqrt_errors(ops, nq, outcomes="random", seed=1)
    counts = invsqrt_counts(ops, nq)
    s = summarize(err, tol, counts["rotations"])
    print(f"clean on every input: {clean}")
    print(f"with random outcomes: clean {clean_r}, same phase on every input {bool(np.array_equal(err, err_r))}")
    for k, v in s.items():
        print(f"{k}: {v}")
    if s["failing_inputs"] == 0 and clean and clean_r and np.array_equal(err, err_r):
        for k, v in invsqrt_cost(counts, s).items():
            print(f"{k}: {v}")


if __name__ == "__main__":
    main(sys.argv)
