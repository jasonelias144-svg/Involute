"""Stage 6: what in a dfthcsos angle table makes it cheaper to load (written by Claude).

Reads an `angle_words` table (an .npy file of shape (rows, 75), 8-bit words,
copied out of Kaggle by tools/kaggle/stage6_table.py) and reports, with our
own compiler (vqcc/loader_anf.py):

1. the median number of algebraic-normal-form terms per bit position, with
   random 8-bit words of the same shape (seeded) beside it;
2. for every column, the normal form of bit 7 XOR bit 6, and whether it is
   one product of two address bits on every row;
3. for some loaders (five words each), our compile's cost on their batch,
   with each bit position randomised in turn, and with bit 0 dropped;
4. what each loader actually loads, by the verifier's contract
   (vqcc/dfthcsos_v1.py): loader k XORs in the change of batch k from batch
   k - 1 (loader 0 its batch). For every loader: our compile's cost on that
   change at 8 bits, and at 7 bits (each word rounded to the nearest of 128
   before the change is taken); and whether bit 7 equals bit 6 in every
   change.

    python3 tools/stage6_bits.py TABLE.npy [--brief OTHER.npy ...] > result.json

A table after --brief gets items 1 and 2 only.
"""
from __future__ import annotations

import hashlib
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


def changes(words: np.ndarray) -> list[np.ndarray]:
    """What loader k loads: batch k XOR batch k - 1 (loader 0: batch 0)."""
    batches = [words[:, 5 * k:5 * k + 5] for k in range(words.shape[1] // 5)]
    return [batches[0]] + [batches[k] ^ batches[k - 1] for k in range(1, len(batches))]


def loaders_by_contract(words: np.ndarray) -> list[dict]:
    w7 = ((words + 1) >> 1) & 127
    out = []
    for k, (d8, d7) in enumerate(zip(changes(words), changes(w7))):
        out.append({"loader": k, "toffoli_8bit": L.price(d8, 8)["toffoli"], "toffoli_7bit": L.price(d7, 7)["toffoli"],
                    "bit7_equals_bit6": bool((((d8 >> 7) & 1) == ((d8 >> 6) & 1)).all())})
    return out


def table_hash(words: np.ndarray) -> str:
    return hashlib.sha256(words.astype(np.uint8).tobytes()).hexdigest()


def main(path: str, brief: list[str] = ()) -> dict:
    words = np.load(path, allow_pickle=False).astype(np.int64)
    rng = np.random.default_rng(20261124)
    rand = rng.integers(0, 256, size=words.shape)
    out = {"table_sha256": table_hash(words), "shape": list(words.shape),
           "terms_per_bit": terms_per_bit(words), "terms_per_bit_random": terms_per_bit(rand),
           "bit7_xor_bit6": top_pair(words),
           "loaders": randomised(words, [0, 4, 9], seed=3),
           "by_contract": loaders_by_contract(words)}
    out["others"] = []
    for other in brief:
        w = np.load(other, allow_pickle=False).astype(np.int64)
        out["others"].append({"table_sha256": table_hash(w), "terms_per_bit": terms_per_bit(w),
                              "bit7_xor_bit6": top_pair(w)})
    return out


if __name__ == "__main__":
    args = sys.argv[1:]
    brief = args[args.index("--brief") + 1:] if "--brief" in args else []
    print(json.dumps(main(args[0], brief), indent=1))
