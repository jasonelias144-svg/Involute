"""Our model of the `dfthcsos` score's resource counts, to choose a
factorization's shape before training it. Written by Claude for Involute.

The score is lambda_eff x T x Q. The verifier counts:

- T: the angle loaders' Toffolis (simulated, forward and back), plus three
  model terms for the rest of the block encoding: the outer and the inner
  state preparation, and the N - 1 Givens rotations;
- Q: persistent qubits (the model's, plus the loaders' J x brot word
  qubits), plus the larger of the model's temporaries and the loaders'.

The three model terms follow the verifier's cost notes (its
`heuristic_costs`), restated here from their formulas; the tests check them
against the official values at every width from 6 to 12 bits. The loaders
priced here are ours (`vqcc/dfthcsos_v1.py`): one unary-iteration lookup per
batch of J words, rows - 2 Toffolis each way, with sel - 1 temporaries, at
the widest J under the 128-qubit cap.

    python -m vqcc.dfthcsos_costs     # some shapes, priced
"""
from __future__ import annotations

import math
from dataclasses import dataclass

N = 76                 # spatial orbitals of the competition system
WORDS = N - 1          # angle words per row
QUBIT_CAP = 128        # the loaders' width limit
CHI = 10               # keep-value bits of the state preparations
REFERENCE_SCORE = 3_355_599_588.3


def _lg(x: float) -> int:
    return math.ceil(math.log2(x))


def _qrom(L: int, M1: int) -> tuple[int, int]:
    """Best integer k and cost of a lookup over L values of M1 bits."""
    k = max(0.0, 0.5 * math.log2(L / M1))
    cost = lambda k: L / 2 ** k + M1 * (2 ** k - 1)  # noqa: E731
    best = min((math.floor(k), math.ceil(k)), key=cost)
    return best, math.ceil(cost(best))


def _qrom_inverse(L: int) -> tuple[int, int]:
    k = max(0.0, 0.5 * math.log2(L))
    cost = lambda k: L / 2 ** k + 2 ** k - 1  # noqa: E731
    best = min((math.floor(k), math.ceil(k)), key=cost)
    return best, math.ceil(cost(best))


@dataclass(frozen=True)
class Model:
    """The three model terms for a factorization (R, B, C) at `brot` bits."""
    outer_toffoli: int
    inner_toffoli: int
    givens_toffoli: int
    persistent_qubits: int
    temporary_qubits: int

    @property
    def toffoli(self) -> int:
        return self.outer_toffoli + self.inner_toffoli + self.givens_toffoli


def model(R: int, B: int, C: int, brot: int) -> Model:
    Xo = N + R * C
    b1 = _lg(Xo) + CHI
    outer_t = 8 * _lg(Xo) + _qrom(Xo, b1)[1] + b1 + _qrom_inverse(Xo)[1] + b1 + 1
    # inner: the largest lookup block whose temporaries fit under the
    # rotations' own persistent qubits, brot x (N - 1)
    b2 = _lg(B) + CHI + 1
    k2 = _qrom(R * C * B, b2)[0]
    for j in range(k2 + 1):
        k = k2 - j
        if _lg(R * C * math.ceil(B / 2 ** k)) + (2 ** k - 1) * b2 < brot * (N - 1):
            k2 = k
            break
    else:
        raise ValueError("no inner lookup block fits")
    # the verifier counts the temporary qubits at this block size, and only
    # its Toffoli count lowers the block to fit B (inner_state_prep against
    # inner_state_prep_qubit_cost)
    k2_qubits = k2
    while B < 2 ** k2:
        k2 -= 1
    RC = R * C
    inner_t = (RC * math.ceil((B + 1) / 2 ** k2) + 2 ** k2 * b2
               + _qrom(RC, B + 1)[1] + (B + 1) + N + b2 + 8 * _lg(B + 1))
    givens_t = 2 * (N - 1) * (2 * brot - 1)
    k = _qrom(Xo, b1)[0]
    outer_p = b1 + CHI + _lg(Xo) + 2
    outer_tmp = _lg(Xo / 2 ** k) + 2 ** k * b1 + max(0, _lg(Xo) - 2)
    inner_p = b2 + CHI + _lg(R) + 2 + _lg(B + 1) + 2
    inner_tmp = max(0, _lg(B + 1) - 2) + _lg(RC * math.ceil((B + 1) / 2 ** k2_qubits)) + (2 ** k2_qubits - 1) * b2
    return Model(outer_t, inner_t, givens_t, outer_p + inner_p, max(outer_tmp, inner_tmp))


@dataclass(frozen=True)
class Cost:
    rows: int
    J: int
    K: int
    loader_toffoli: int
    toffoli: int
    qubits: int

    def score(self, lambda_eff: float) -> float:
        return lambda_eff * self.toffoli * self.qubits


def cost(R: int, B: int, C: int, brot: int, J: int | None = None) -> Cost:
    """Model terms plus our loaders, at batch J (default: the widest that fits)."""
    rows = N + R * B
    sel = _lg(rows)
    widest = (QUBIT_CAP - sel - (sel - 1)) // brot
    J = widest if J is None else J
    if not 1 <= J <= widest:
        raise ValueError(f"J = {J} does not fit the cap (widest {widest})")
    K = math.ceil(WORDS / J)
    loader_t = 2 * K * (rows - 2)
    m = model(R, B, C, brot)
    qubits = m.persistent_qubits + J * brot + max(m.temporary_qubits, sel - 1)
    return Cost(rows, J, K, loader_t, loader_t + m.toffoli, qubits)


def main() -> None:
    print(f"{'R':>3} {'B':>4} {'C':>3} {'brot':>4} {'rows':>5} {'J':>3} {'T':>7} {'Q':>4}  ratio at lambda_eff 47")
    for R, B, C in ((65, 60, 60), (9, 127, 46), (8, 127, 52), (9, 63, 60), (18, 63, 30)):
        for brot in (7, 8, 10, 12):
            c = cost(R, B, C, brot)
            print(f"{R:>3} {B:>4} {C:>3} {brot:>4} {c.rows:>5} {c.J:>3} {c.toffoli:>7} {c.qubits:>4}"
                  f"  {REFERENCE_SCORE / c.score(47.0):.2f}")


if __name__ == "__main__":
    main()
