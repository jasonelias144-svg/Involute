"""Stage 6: what in a dfthcsos angle table makes it cheaper to load (written by Claude).

Reads an `angle_words` table (an .npy file of shape (rows, 75), 8-bit words,
copied out of Kaggle by tools/kaggle/stage6_table.py) and reports, with our
own compiler (vqcc/loader_anf.py):

1. the median number of algebraic-normal-form terms per bit position, with
   random 8-bit words of the same shape (seeded) beside it;
2. for every column, the normal form of bit 7 XOR bit 6, and whether it is
   one product of two address bits on every row;
3. for some loaders (five words each), our compile's cost as published, with
   each bit position randomised in turn, and with bit 0 dropped.

    python3 tools/stage6_bits.py TABLE.npy > result.json
"""
from __future__ import annotations

import json
import sys

import numpy as np

from vqcc import loader_anf as L

N_ADDR = 11


def terms_per_bit(words: np.ndarray) -> list[float]:
    out = []
    for i in range(8):
        coef = L.anf(L.complete(((words >> i) & 1).astype(np.uint8), N_ADDR))
        out.append(float(np.median(coef.sum(axis=0))))
    return out


def top_pair(words: np.ndarray) -> dict:
    """bit 7 XOR bit 6, per column: its normal-form terms, and the address-bit
    pair when it is a single product of two address bits on every row."""
    x = ((words >> 7) & 1) ^ ((words >> 6) & 1)
    coef = L.anf(L.complete(x.astype(np.uint8), N_ADDR))
    rows = np.arange(len(words))
    pairs, holds = [], True
    for col in range(words.shape[1]):
        ms = np.nonzero(coef[:, col])[0]
        bits = [i for i in range(N_ADDR) if len(ms) == 1 and ms[0] >> i & 1]
        if len(bits) != 2:
            holds = False
            pairs.append(None)
            continue
        i, j = bits
        holds &= bool((x[:, col] == (((rows >> i) & 1) & ((rows >> j) & 1))).all())
        pairs.append([i, j])
    return {"terms_per_column": sorted(set(int(t) for t in coef.sum(axis=0))), "pairs": pairs,
            "single_product_on_every_row": holds}


def randomised(words: np.ndarray, loaders: list[int], seed: int) -> list[dict]:
    rng = np.random.default_rng(seed)
    out = []
    for k in loaders:
        blk = words[:, 5 * k:5 * k + 5]
        row = {"loader": k, "as_published": L.price(blk, 8)["toffoli"],
               "bit0_dropped_7bit": L.price(blk >> 1, 7)["toffoli"], "bit_randomised": []}
        for i in range(8):
            row["bit_randomised"].append(L.price(blk ^ (rng.integers(0, 2, blk.shape) << i), 8)["toffoli"])
        out.append(row)
    return out


def main(path: str) -> dict:
    words = np.load(path, allow_pickle=False).astype(np.int64)
    rng = np.random.default_rng(20261124)
    rand = rng.integers(0, 256, size=words.shape)
    return {"shape": list(words.shape),
            "terms_per_bit": terms_per_bit(words), "terms_per_bit_random": terms_per_bit(rand),
            "bit7_xor_bit6": top_pair(words),
            "loaders": randomised(words, [0, 4, 9], seed=3)}


if __name__ == "__main__":
    print(json.dumps(main(sys.argv[1]), indent=1))
