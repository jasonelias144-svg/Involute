"""Our first `dfthcsos` loaders: the ANGLE_k family for a table of angle words.

Written by Claude for Involute; generator code, as the competition's rules
ask (docs/RULES.md). The verifier's contract (its scoring notes): circuit k
XORs into the word registers the change of batch k from batch k - 1 at the
address in "selection", where batch k of row a is words a[kJ .. kJ + J - 1],
each `brot` bits, zero beyond word 75. Each circuit here is one table lookup
by unary iteration (`Builder.qrom`). The words themselves are not ours: they
come from the factorization the circuits load (for v1, the hosts' baseline,
re-rounded to `brot` bits by `requantize`).
"""
from __future__ import annotations

import math
import pathlib
import sys

from .build import Builder

WORDS_PER_ROW = 75


def requantize(words, brot_from: int, brot: int) -> list[list[int]]:
    """Round each word to `brot` bits (theta / pi = word / 2^(brot - 1)),
    half up; a word that rounds up to 2^brot is 0, the same angle."""
    shift = brot_from - brot
    assert shift >= 0
    if shift == 0:
        return [[int(w) for w in row] for row in words]
    return [[((int(w) + (1 << (shift - 1))) >> shift) % (1 << brot) for w in row] for row in words]


def batches(words: list[list[int]], brot: int, J: int) -> list[list[int]]:
    """batch[k][a]: words kJ .. kJ + J - 1 of row a, word j at bits j*brot."""
    K = math.ceil(WORDS_PER_ROW / J)
    out = []
    for k in range(K):
        col = []
        for row in words:
            v = 0
            for j in range(J):
                t = k * J + j
                if t < WORDS_PER_ROW:
                    w = int(row[t])
                    assert 0 <= w < 1 << brot, f"word {w} does not fit {brot} bits"
                    v |= w << (j * brot)
            col.append(v)
        out.append(col)
    return out


def family(words: list[list[int]], brot: int, J: int) -> list[Builder]:
    rows = len(words)
    nsel = math.ceil(math.log2(rows))
    bs = batches(words, brot, J)
    circuits = []
    for k, col in enumerate(bs):
        delta = col if k == 0 else [a ^ b for a, b in zip(col, bs[k - 1])]
        b = Builder()
        sel = b.alloc(nsel)
        b.register("selection", sel)
        outs = []
        for j in range(J):
            w = b.alloc(brot)
            b.register(f"word_{j}", w)
            outs += w
        b.qrom(sel, delta, outs)
        circuits.append(b)
    return circuits


def main(argv: list[str]) -> None:
    """python -m vqcc.dfthcsos_v1 SUBMISSION_NPZ OUT_DIR BROT J"""
    import numpy as np
    npz, out, brot, J = argv[1], pathlib.Path(argv[2]), int(argv[3]), int(argv[4])
    with np.load(npz, allow_pickle=False) as z:
        words12 = z["angle_words"]
    words = requantize(words12.tolist(), 12, brot)
    out.mkdir(parents=True, exist_ok=True)
    for k, b in enumerate(family(words, brot, J)):
        (out / f"angle_k_{k}.kmx").write_text(b.to_kmx())
        print(f"angle_k_{k}.kmx: {b.num_qubits} qubits, {len(b.lines)} instructions")


if __name__ == "__main__":
    main(sys.argv)
