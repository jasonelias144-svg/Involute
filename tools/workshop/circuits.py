"""Reversible terminal-phase edits for Claude's signed-digit invsqrt generator."""
from dataclasses import dataclass
from fractions import Fraction
import hashlib

import numpy as np

from vqcc import bitsim
from vqcc.invsqrt_v1 import build
from vqcc.kmx import parse_lines

# R0 is the sign of the final signed remainder. R1..R3 are bits below it.
# D1 is the bit below the highest divisor bit. S0 is the low scale bit.
FEATURES = ("one", "R0", "R1", "R2", "R3", "D1", "S0",
            "R0^R1", "R1^R2", "R0^D1", "R1^D1", "R2^S0")
WEIGHTS = (-8, -4, -2, -1, 1, 2, 4, 8)
MAX_X = bitsim.INVSQRT_MAX_X


@dataclass(frozen=True)
class Design:
    j: int
    steps: int
    terms: tuple = ()

    def __post_init__(self):
        if self.j not in range(12, 17) or self.steps not in range(29, 38):
            raise ValueError("precision or division length outside this edition")
        if len(self.terms) > 3 or tuple(sorted(dict(self.terms).items())) != self.terms:
            raise ValueError("expected at most three unique, ordered predicates")
        if any(f not in FEATURES or w not in WEIGHTS for f, w in self.terms):
            raise ValueError("unknown predicate or phase coefficient")

    def key(self):
        return f"{self.j}/{self.steps}/" + ",".join(f"{f}:{w}" for f, w in self.terms)

    def emit(self):
        def edit(b, r, divisor, scale, one):
            width = len(divisor)
            wires = {"one": one, "D1": divisor[-2], "S0": scale[0]}
            wires.update({f"R{i}": r[width-i] for i in range(4)})
            for feature, weight in self.terms:
                selected = [wires[k] for k in feature.split("^")]
                if len(selected) == 2:
                    b.cx(selected[0], selected[1])
                # Builder takes half-turns. Each unit is 2^-(steps+4) turns.
                b.z_pow(selected[-1], Fraction(weight, 1 << (self.steps + 3)))
                if len(selected) == 2:
                    b.cx(selected[0], selected[1])
        return build(self.j, self.steps, phase_edit=edit)


def panels(seed, size, extras=()):
    rng = np.random.default_rng(seed)
    edges = [int(b)+d for b in [1 << k for k in range(22)] + [MAX_X]
             for d in (-2, -1, 0, 1, 2)]
    squares = [int(k)**2 + d for k in rng.integers(1, 1771, 48) for d in (-1, 0, 1)]
    xs = set(edges + squares + list(extras))
    xs.update(map(int, rng.integers(1, MAX_X+1, size)))
    return np.array(sorted(x for x in xs if 1 <= x <= MAX_X), dtype=np.uint64)


def compile_design(design):
    b = design.emit()
    source = b.to_kmx()
    return source, hashlib.sha256(source.encode()).hexdigest(), b.num_qubits, parse_lines(source.splitlines())


def screen(compiled, xs, outcomes, seed):
    _, digest, nq, ops = compiled
    state = bitsim.State(ops, nq, xs, outcomes=outcomes, seed=seed).run(count=True)
    target, tol = bitsim.invsqrt_reference(xs)
    err = (state.phase_units() - target).view(np.int64)
    stats = bitsim.summarize(err, tol, float(state.rotations[:len(xs)].mean()))
    worst = stats["worst_x"] - 1
    clean = (bool(np.array_equal(state.register(0, 22), xs))
             and not bool(state.q[22:].any()) and not bool(state.bad_reset.any()))
    counts = dict(qubits=nq, toffolis=float(state.toffolis[:len(xs)].mean()),
                  t_gates=float(state.t_gates[:len(xs)].mean()),
                  rotations=float(state.rotations[:len(xs)].mean()))
    cost = None
    if clean and not stats["failing_inputs"] and stats["t_per_rotation"]:
        cost = bitsim.invsqrt_cost(counts, stats)["score"]
    return dict(sha256=digest, n=len(xs), clean=clean, failures=stats["failing_inputs"],
                worst_ratio=stats["worst_ratio"], worst_x=int(xs[worst]),
                signed_error=int(err[worst]), tolerance=int(tol[worst]),
                min_margin_x=int(xs[stats["min_margin_x"]-1]), proxy_cost=cost, **counts)
